#!/usr/bin/env python3
"""Security and durability contracts for the detached source updater."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import stat
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "shinigami.control-center/manager/shinigami-git-update"
LOADER = importlib.machinery.SourceFileLoader("shinigami_git_update", str(SCRIPT))
SPEC = importlib.util.spec_from_loader("shinigami_git_update", LOADER)
assert SPEC is not None and SPEC.loader is not None
UPDATER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UPDATER)


class UpdateStatusFileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="shinigami-git-update-")
        self.runtime = Path(self.temp.name) / "runtime"
        self.runtime.mkdir(mode=0o700)
        self.status = self.runtime / UPDATER.STATUS_NAME
        self.environment = patch.dict(
            os.environ,
            {
                "XDG_RUNTIME_DIR": str(self.runtime),
                "SHINIGAMI_GIT_UPDATE_STATUS_FILE": str(self.status),
                "SHINIGAMI_GIT_UPDATE_REQUEST_ID": "request_123",
            },
        )
        self.environment.start()

    def tearDown(self) -> None:
        self.environment.stop()
        self.temp.cleanup()

    def test_suite_command_returns_bounded_preflight_diagnostic(self) -> None:
        result = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="fallback output", stderr="Rejected: host inventory drift\n"
        )
        with patch.object(UPDATER.subprocess, "run", return_value=result):
            succeeded, diagnostic = UPDATER.suite_command(
                REPOSITORY, "update", "--dry-run", timeout=180
            )
        self.assertFalse(succeeded)
        self.assertEqual(diagnostic, "Rejected: host inventory drift")

    def test_suite_command_diagnostic_is_bounded_and_printable(self) -> None:
        result = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="x" * 190 + "\x1b[31msecret"
        )
        with patch.object(UPDATER.subprocess, "run", return_value=result):
            succeeded, diagnostic = UPDATER.suite_command(
                REPOSITORY, "update", "--dry-run", timeout=180
            )
        self.assertFalse(succeeded)
        self.assertEqual(len(diagnostic), 180)
        self.assertTrue(diagnostic.isprintable())

    def test_status_path_is_bound_to_the_user_runtime_directory(self) -> None:
        self.assertEqual(UPDATER.update_status_path(), self.status)

    def test_status_file_is_private_and_atomically_replaced(self) -> None:
        UPDATER.write_update_status(
            self.status, "running", "Updating Shinigami bar…", "request_123", 100
        )
        first = json.loads(self.status.read_text(encoding="utf-8"))
        self.assertEqual(first["status"], "running")
        self.assertEqual(first["requestId"], "request_123")
        self.assertEqual(stat.S_IMODE(self.status.stat().st_mode), 0o600)

        UPDATER.write_update_status(
            self.status, "updated", "Shinigami bar updated.", "request_123", 100
        )
        final = json.loads(self.status.read_text(encoding="utf-8"))
        self.assertEqual(final["status"], "updated")
        self.assertEqual(final["startedEpoch"], 100)
        self.assertEqual(
            [entry.name for entry in self.runtime.iterdir()], [self.status.name]
        )

    def test_status_path_rejects_an_unexpected_destination(self) -> None:
        with patch.dict(
            os.environ,
            {"SHINIGAMI_GIT_UPDATE_STATUS_FILE": str(self.runtime / "other.json")},
        ):
            with self.assertRaises(UPDATER.UpdateError):
                UPDATER.update_status_path()

    def test_status_path_rejects_a_symlink_destination(self) -> None:
        outside = Path(self.temp.name) / "outside.json"
        self.status.symlink_to(outside)
        with self.assertRaises(UPDATER.UpdateError):
            UPDATER.update_status_path()

    def test_status_path_rejects_a_symlink_runtime_directory(self) -> None:
        alias = Path(self.temp.name) / "runtime-link"
        alias.symlink_to(self.runtime, target_is_directory=True)
        with patch.dict(
            os.environ,
            {
                "XDG_RUNTIME_DIR": str(alias),
                "SHINIGAMI_GIT_UPDATE_STATUS_FILE": str(alias / UPDATER.STATUS_NAME),
            },
        ):
            with self.assertRaises(UPDATER.UpdateError):
                UPDATER.update_status_path()

    def test_request_id_is_bounded(self) -> None:
        with self.assertRaises(UPDATER.UpdateError):
            UPDATER.write_update_status(
                self.status, "running", "Updating", "../bad", 100
            )

    def test_lock_rejection_is_persisted_for_the_ui(self) -> None:
        output = StringIO()
        with patch.object(
            UPDATER, "lock_context",
            side_effect=UPDATER.UpdateError("A Git update is already running."),
        ), redirect_stdout(output):
            result = UPDATER.main()
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(output.getvalue())["status"], "error")
        saved = json.loads(self.status.read_text(encoding="utf-8"))
        self.assertEqual(saved["requestId"], "request_123")
        self.assertEqual(saved["status"], "error")
        self.assertEqual(
            saved["message"], "A Git update is already running."
        )


if __name__ == "__main__":
    unittest.main()
