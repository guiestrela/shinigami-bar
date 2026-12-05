#!/usr/bin/env python3
"""Regression coverage for Codex through Omarchy's account dispatcher."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
CODEX_SHIM = REPO_ROOT / "shinigami.ai/scripts/compat-bin/codex"


class CodexCompatibilityDispatcherTests(unittest.TestCase):
    def test_app_server_reaches_real_codex_without_recursive_shim(self) -> None:
        with tempfile.TemporaryDirectory(prefix="shinigami-codex-compat-") as temp:
            root = Path(temp)
            dispatchers = root / "agent-accounts" / "bin"
            real_bin = root / "real-bin"
            dispatchers.mkdir(parents=True)
            real_bin.mkdir()
            log = root / "arguments.json"

            (dispatchers / "codex").write_text(
                "#!/usr/bin/env bash\n"
                'exec "$ACCOUNT_EXEC" codex "$@"\n'
            )
            account_exec = root / "account-exec"
            account_exec.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                '[[ ${1:-} == codex ]] || exit 91\n'
                "shift\n"
                'dispatchers=${TEST_DISPATCHERS:?}\n'
                'filtered=\n'
                'IFS=: read -r -a entries <<<"${PATH:-}"\n'
                'for entry in "${entries[@]}"; do\n'
                '  [[ $entry == "$dispatchers" ]] && continue\n'
                '  filtered+="${filtered:+:}$entry"\n'
                'done\n'
                'PATH="$filtered" exec "$(PATH="$filtered" type -P codex)" "$@"\n'
            )
            (real_bin / "codex").write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                'with open(os.environ["CODEX_ARGUMENTS"], "w") as stream:\n'
                "    json.dump(sys.argv[1:], stream)\n"
            )
            for path in (dispatchers / "codex", account_exec, real_bin / "codex"):
                path.chmod(0o755)

            env = dict(os.environ)
            env.update(
                {
                    "ACCOUNT_EXEC": str(account_exec),
                    "CODEX_ARGUMENTS": str(log),
                    "PATH": ":".join(
                        map(str, (CODEX_SHIM.parent, dispatchers, real_bin))
                    )
                    + ":/usr/bin:/bin",
                    "SHINIGAMI_AI_REAL_CODEX": str(dispatchers / "codex"),
                    "TEST_DISPATCHERS": str(dispatchers),
                }
            )
            result = subprocess.run(
                [
                    str(CODEX_SHIM),
                    "-s",
                    "read-only",
                    "-a",
                    "untrusted",
                    "app-server",
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                json.loads(log.read_text()),
                ["-s", "read-only", "-a", "never", "app-server"],
            )


if __name__ == "__main__":
    unittest.main()
