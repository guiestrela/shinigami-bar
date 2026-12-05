#!/usr/bin/env bash

set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
quickshell_bin=${QUICKSHELL_BIN:-/usr/bin/quickshell}
python_bin=${PYTHON_BIN:-/usr/bin/python3}
[[ -x $quickshell_bin ]] || {
  printf 'health update detach smoke failed: Quickshell is unavailable\n' >&2
  exit 1
}
[[ -x $python_bin ]] || {
  printf 'health update detach smoke failed: Python is unavailable\n' >&2
  exit 1
}

tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/shinigami-health-update-detach.XXXXXX")
trap 'rm -rf -- "$tmpdir"' EXIT
mkdir -m 700 "$tmpdir/home" "$tmpdir/runtime" "$tmpdir/cache"

"$python_bin" -I - "$tmpdir" "$python_bin" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
python = sys.argv[2]
marker = root / "detached-child-finished"
child = (
    "import pathlib,time; time.sleep(1); "
    f"pathlib.Path({str(marker)!r}).write_text('finished', encoding='utf-8')"
)
source = """import QtQuick
import Quickshell
ShellRoot {
  Component.onCompleted: {
    Quickshell.execDetached(%s)
  }
}
""" % json.dumps([python, "-c", child])
(root / "shell.qml").write_text(source, encoding="utf-8")
PY

set +e
QT_QPA_PLATFORM=offscreen \
WAYLAND_DISPLAY= \
HOME="$tmpdir/home" \
XDG_CONFIG_HOME="$tmpdir/home/.config" \
XDG_CACHE_HOME="$tmpdir/cache" \
XDG_RUNTIME_DIR="$tmpdir/runtime" \
QML_IMPORT_PATH="${QML_IMPORT_PATH:+$QML_IMPORT_PATH:}/usr/lib/qt6/qml" \
QML2_IMPORT_PATH="${QML2_IMPORT_PATH:+$QML2_IMPORT_PATH:}/usr/lib/qt6/qml" \
timeout --signal=TERM --kill-after=1s 0.4s \
  "$quickshell_bin" --path "$tmpdir/shell.qml" \
  >"$tmpdir/quickshell.log" 2>&1
shell_status=$?
set -e
if [[ $shell_status -ne 124 ]]; then
  cat "$tmpdir/quickshell.log" >&2
  printf 'health update detach smoke failed: fixture shell exit was %s, expected timeout 124\n' \
    "$shell_status" >&2
  exit 1
fi

if ! "$python_bin" -I - "$tmpdir/detached-child-finished" <<'PY'
import sys
import time
from pathlib import Path

marker = Path(sys.argv[1])
deadline = time.monotonic() + 4
while time.monotonic() < deadline:
    try:
        if marker.read_text(encoding="utf-8") == "finished":
            raise SystemExit(0)
    except FileNotFoundError:
        pass
    time.sleep(0.05)
raise SystemExit(1)
PY
then
  cat "$tmpdir/quickshell.log" >&2
  printf 'health update detach smoke failed: child did not survive Quickshell exit\n' >&2
  exit 1
fi

printf 'health update detach smoke passed\n'
