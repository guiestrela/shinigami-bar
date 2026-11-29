#!/usr/bin/env python3
"""Defensive OneDrive privacy regressions using inert journal/cache fixtures."""

import argparse
import importlib.util
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
STATUS_PATH = ROOT / "shinigami.onedrive/integration/onedrive-status.py"
PRIVATE_FIXTURE = "FIXTURE_PRIVATE_PATH_DO_NOT_RENDER"

spec = importlib.util.spec_from_file_location("onedrive_status_fixture", STATUS_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("could not load OneDrive status helper")
status = importlib.util.module_from_spec(spec)
spec.loader.exec_module(status)


def journal_line(message, timestamp):
    return json.dumps({
        "MESSAGE": message,
        "__REALTIME_TIMESTAMP": str(timestamp * 1_000_000),
    })


class OneDrivePrivacyRegressionTests(unittest.TestCase):
    def test_journal_errors_have_fixed_category_text_and_keep_timestamp_severity(self):
        cases = (
            (f"ERROR: sync failed at {PRIVATE_FIXTURE}", "generic", "Sync error", "error"),
            (f"FATAL: sync stopped at {PRIVATE_FIXTURE}", "fatal", "Fatal sync error", "fatal"),
            (
                f"ERROR: sync aborted; a --resync is required for {PRIVATE_FIXTURE}",
                "resync",
                "Manual resync required",
                "error",
            ),
            (
                f"ERROR: upload integrity failure at {PRIVATE_FIXTURE}",
                "integrity",
                "Upload integrity failure",
                "error",
            ),
            (
                f"ERROR: authentication token is invalid at {PRIVATE_FIXTURE}",
                "auth",
                "Authentication required",
                "error",
            ),
            (
                f"ERROR: failed sending data to the peer at {PRIVATE_FIXTURE}",
                "connection",
                "Connection error",
                "error",
            ),
            (
                f"ERROR: request timed out at {PRIVATE_FIXTURE}",
                "timeout",
                "Operation timed out",
                "error",
            ),
            (f"ERROR: unclassified details at {PRIVATE_FIXTURE}", "generic", "Sync error", "error"),
        )
        for timestamp, (message, category, title, severity) in enumerate(cases, 100):
            with self.subTest(category=category, timestamp=timestamp):
                captured = []

                def fake_command(argv, timeout=None):
                    captured.append((argv, timeout))
                    return 0, journal_line(message, timestamp)

                with patch.object(status, "command_output", side_effect=fake_command):
                    result = status.journal_state("onedrive.service", now=timestamp + 1)

                self.assertEqual(captured[0][0][0], "journalctl")
                self.assertEqual(captured[0][1], 5)
                event = result["events"][0]
                self.assertEqual(result["lastError"], {
                    "generic": "OneDrive reported a sync error",
                    "fatal": "OneDrive reported a fatal sync error",
                    "resync": "OneDrive requires a manual resync",
                    "integrity": "OneDrive reported an upload integrity failure",
                    "auth": "OneDrive authentication needs attention",
                    "connection": "OneDrive connection failed",
                    "timeout": "OneDrive operation timed out",
                }[category])
                self.assertEqual(event["kind"], "error")
                self.assertEqual(event["severity"], severity)
                self.assertEqual(event["category"], category)
                self.assertEqual(event["ts"], timestamp)
                self.assertIs(event["recovered"], False)
                self.assertEqual(event["title"], title)
                self.assertEqual(event["detail"], "")
                self.assertNotIn("text", event)
                self.assertNotIn(PRIVATE_FIXTURE, json.dumps(result))

    def test_discovery_failure_reports_fixed_status(self):
        service = (STATUS_PATH.parent / "Service.qml").read_text(encoding="utf-8")
        discovery = service.split("id: discoveryProcess", 1)[1]
        failure = discovery.split("if (exitCode !== 0)", 1)[1].split("return", 1)[0]
        self.assertIn('root.discoveryError = "Could not list OneDrive accounts"', failure)
        self.assertNotIn("discoveryStderr.text", failure)

    def test_journal_accepts_warning_and_critical_but_ignores_benign_warning(self):
        lines = "\n".join((
            journal_line("WARNING: synchronization needs attention", 100),
            journal_line("WARNING: unable to send notification", 101),
            journal_line("CRITICAL: synchronization stopped", 102),
        ))
        with patch.object(status, "command_output", return_value=(0, lines)):
            result = status.journal_state("onedrive.service", now=103)
        self.assertEqual(
            [(row["ts"], row["severity"]) for row in result["events"]],
            [(102, "fatal"), (100, "warning")],
        )
        self.assertTrue(result["lastError"])

    def test_recovered_journal_error_keeps_time_and_fixed_recovery_text(self):
        lines = "\n".join((
            journal_line(f"ERROR: upload integrity failure at {PRIVATE_FIXTURE}", 100),
            journal_line("Sync with Microsoft OneDrive is complete", 120),
        ))
        with patch.object(status, "command_output", return_value=(0, lines)):
            result = status.journal_state("onedrive.service", now=121)

        event = next(row for row in result["events"] if row["kind"] == "error")
        self.assertEqual(result["lastError"], "")
        self.assertEqual(event["category"], "integrity")
        self.assertEqual(event["severity"], "error")
        self.assertEqual(event["ts"], 100)
        self.assertIs(event["recovered"], True)
        self.assertEqual(event["title"], "Upload integrity failure — recovered")
        self.assertEqual(event["detail"], "The issue has cleared.")
        self.assertNotIn(PRIVATE_FIXTURE, json.dumps(result))

    def test_legacy_cache_is_sanitized_before_return_and_persist(self):
        with tempfile.TemporaryDirectory(prefix="onedrive-privacy-cache-") as temp:
            cache_path = Path(temp) / "status-cache.json"
            cache_path.write_text(json.dumps({
                "remoteError": f"quota request failed at {PRIVATE_FIXTURE}; API response {PRIVATE_FIXTURE}",
                "remoteStatus": f"ERROR: remote status included {PRIVATE_FIXTURE}",
                "lastError": f"ERROR: old cached journal text {PRIVATE_FIXTURE}",
                "activity": [{
                    "kind": "error",
                    "ts": 95,
                    "title": f"ERROR: {PRIVATE_FIXTURE}",
                    "detail": f"diagnostic {PRIVATE_FIXTURE}",
                    "path": f"/private/{PRIVATE_FIXTURE}",
                }],
                "usedBytes": 41,
                "quotaBytes": 100,
                "quotaKnown": True,
                "quotaCheckedTs": 90,
                "syncStatusCheckedTs": 91,
                "remoteCheckedTs": 91,
            }), encoding="utf-8")

            cache = status.load_cache(cache_path)
            self.assertNotIn("lastError", cache)
            self.assertNotIn("activity", cache)
            self.assertEqual(cache["quotaError"], "Cloud quota check failed")
            self.assertEqual(cache["syncStatusError"], "Cloud sync check failed")
            self.assertEqual(cache["remoteStatus"], "Could not determine")
            self.assertEqual(
                cache["remoteError"],
                "Cloud quota check failed; Cloud sync check failed",
            )
            self.assertEqual(cache["quotaCheckedTs"], 90)
            self.assertEqual(cache["syncStatusCheckedTs"], 91)
            self.assertEqual(cache["usedBytes"], 41)
            self.assertEqual(cache["quotaBytes"], 100)

            cache["remoteError"] = f"quota failure at {PRIVATE_FIXTURE}; sync failure at {PRIVATE_FIXTURE}"
            cache["quotaError"] = f"quota failure at {PRIVATE_FIXTURE}"
            cache["syncStatusError"] = f"sync failure at {PRIVATE_FIXTURE}"
            cache["remoteStatus"] = f"ERROR: {PRIVATE_FIXTURE}"
            cache["lastError"] = f"old journal error {PRIVATE_FIXTURE}"
            cache["activity"] = [{"kind": "error", "title": PRIVATE_FIXTURE}]
            status.save_cache(cache_path, cache)
            persisted = cache_path.read_text(encoding="utf-8")
            self.assertNotIn(PRIVATE_FIXTURE, persisted)
            saved = json.loads(persisted)
            self.assertNotIn("lastError", saved)
            self.assertNotIn("activity", saved)
            self.assertEqual(saved["quotaError"], "Cloud quota check failed")
            self.assertEqual(saved["syncStatusError"], "Cloud sync check failed")

    def test_build_status_sanitizes_journal_and_legacy_cache_but_keeps_file_activity(self):
        with tempfile.TemporaryDirectory(prefix="onedrive-privacy-status-") as temp:
            root = Path(temp)
            confdir = root / "account"
            confdir.mkdir()
            (confdir / "refresh_token").write_text("inert-fixture", encoding="utf-8")
            state_root = root / "state"
            state_root.mkdir()
            cache_path = state_root / "status-cache.json"
            cache_path.write_text(json.dumps({
                "remoteError": f"quota failure at {PRIVATE_FIXTURE}; API failure {PRIVATE_FIXTURE}",
                "quotaError": f"quota error {PRIVATE_FIXTURE}",
                "syncStatusError": f"sync error {PRIVATE_FIXTURE}",
                "remoteStatus": f"ERROR: {PRIVATE_FIXTURE}",
                "lastError": f"old journal text {PRIVATE_FIXTURE}",
                "activity": [{"kind": "error", "title": PRIVATE_FIXTURE}],
                "usedBytes": 41,
                "quotaBytes": 100,
                "quotaKnown": True,
                "quotaCheckedTs": 90,
                "syncStatusCheckedTs": 91,
            }), encoding="utf-8")
            args = argparse.Namespace(
                scope=status.USER_SCOPE,
                service=status.DEFAULT_SERVICE,
                confdir=None,
                resume_unit=None,
                limit=10,
                remote=False,
                quota=False,
                sync_status=False,
            )
            service = {
                "serviceAvailable": True,
                "running": True,
                "enabled": True,
                "activeState": "active",
                "subState": "running",
                "serviceResult": "success",
                "serviceExitStatus": 0,
                "serviceFailed": False,
                "resyncRequired": False,
            }
            fake_journal = journal_line(
                f"ERROR: upload integrity failure at {PRIVATE_FIXTURE}", 100
            )
            with ExitStack() as stack:
                stack.enter_context(patch.object(status.shutil, "which", return_value="/fixture/onedrive"))
                stack.enter_context(patch.object(status, "default_confdir", return_value=confdir))
                stack.enter_context(patch.object(status, "client_config", return_value={
                    "syncDir": "/fixture/sync",
                    "syncMode": "Two-way",
                    "clientVersion": "fixture-client",
                }))
                stack.enter_context(patch.object(status, "service_state", return_value=service))
                stack.enter_context(patch.object(status, "resume_timer_state", return_value=0))
                stack.enter_context(patch.object(status, "state_dir", return_value=state_root))
                stack.enter_context(patch.object(status, "scan_recent", return_value=[{
                    "name": "fixture-file.txt",
                    "path": "/fixture/sync/fixture-file.txt",
                    "folder": "/",
                    "modifiedTs": 99,
                    "sizeBytes": 12,
                }]))
                stack.enter_context(patch.object(status, "command_output", return_value=(0, fake_journal)))
                result = status.build_status(args)

            self.assertEqual(result["lastError"], "OneDrive reported an upload integrity failure")
            self.assertEqual(result["quotaError"], "Cloud quota check failed")
            self.assertEqual(result["syncStatusError"], "Cloud sync check failed")
            self.assertEqual(result["remoteStatus"], "Could not determine")
            self.assertEqual(
                result["remoteError"],
                "Cloud quota check failed; Cloud sync check failed",
            )
            errors = [row for row in result["activity"] if row["kind"] == "error"]
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["category"], "integrity")
            self.assertEqual(errors[0]["severity"], "error")
            self.assertEqual(errors[0]["ts"], 100)
            self.assertEqual(errors[0]["title"], "Upload integrity failure")
            self.assertEqual(errors[0]["detail"], "")
            self.assertEqual(errors[0]["path"], "")
            files = [row for row in result["activity"] if row["kind"] == "file"]
            self.assertEqual(files[0]["title"], "fixture-file.txt")
            self.assertEqual(files[0]["path"], "/fixture/sync/fixture-file.txt")
            self.assertNotIn(PRIVATE_FIXTURE, json.dumps(result))

            saved_text = cache_path.read_text(encoding="utf-8")
            self.assertNotIn(PRIVATE_FIXTURE, saved_text)
            saved = json.loads(saved_text)
            self.assertNotIn("lastError", saved)
            self.assertNotIn("activity", saved)

    def test_normal_cloud_status_and_error_results_remain_fixed_and_timed(self):
        cache = {}
        status.apply_quota_result(
            cache, 0,
            "Used: 1 MB (100 bytes)\nTotal: 2 MB (200 bytes)",
            123,
        )
        status.apply_sync_status_result(
            cache, 0,
            "There are no pending changes and local data matches the data online",
            124,
        )
        status.update_cloud_compatibility(cache)
        self.assertIs(cache["quotaKnown"], True)
        self.assertEqual(cache["usedBytes"], 100)
        self.assertEqual(cache["quotaBytes"], 200)
        self.assertEqual(cache["remoteStatus"], "Up to date")
        self.assertEqual(cache["quotaCheckedTs"], 123)
        self.assertEqual(cache["syncStatusCheckedTs"], 124)
        self.assertEqual(cache["remoteCheckedTs"], 124)
        self.assertEqual(cache["quotaError"], "")
        self.assertEqual(cache["syncStatusError"], "")

        status.apply_quota_result(cache, 1, f"raw error {PRIVATE_FIXTURE}", 130)
        status.apply_sync_status_result(cache, 1, f"raw error {PRIVATE_FIXTURE}", 131)
        self.assertEqual(cache["quotaError"], "Cloud quota check failed")
        self.assertEqual(cache["syncStatusError"], "Cloud sync check failed")
        self.assertNotIn(PRIVATE_FIXTURE, json.dumps(cache))


if __name__ == "__main__":
    unittest.main(verbosity=2)
