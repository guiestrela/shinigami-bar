#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo_root/tests/lib/baselines.sh"
shinigami_load_omarchy_baseline
omarchy_path=$OMARCHY_PATH
quickshell_bin=${QUICKSHELL_BIN:-/usr/bin/quickshell}
tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/calendar-agenda-refresh.XXXXXX")
trap 'rm -rf -- "$tmpdir"' EXIT

fail() { printf 'calendar agenda refresh regression failed: %s\n' "$*" >&2; exit 1; }
[[ -d $omarchy_path/shell ]] || fail "Omarchy shell not found: $omarchy_path/shell"
[[ -x $quickshell_bin ]] || fail "Quickshell not found: $quickshell_bin"
mkdir -p "$tmpdir/runtime" "$tmpdir/home" "$tmpdir/data" "$tmpdir/bin"
chmod 700 "$tmpdir/runtime" "$tmpdir/home" "$tmpdir/data"
cp -a -- "$repo_root/shinigami.state" "$tmpdir/shinigami.state"
cp -a -- "$repo_root/shinigami.center" "$tmpdir/shinigami.center"
cp -a -- "$omarchy_path/shell/Commons" "$tmpdir/Commons"
cp -a -- "$omarchy_path/shell/Ui" "$tmpdir/Ui"
install -m 0644 "$repo_root/tests/fixtures/ShinigamiPanelTest.qml" \
  "$tmpdir/shinigami.center/ShinigamiPanel.qml"
install -m 0644 "$repo_root/tests/calendar-agenda-refresh-smoke.qml" \
  "$tmpdir/shell.qml"
install -m 0755 "$repo_root/tests/fixtures/calendar-caldir-inert" \
  "$tmpdir/bin/caldir"

set +e
output=$(timeout 12 env \
  HOME="$tmpdir/home" \
  XDG_CONFIG_HOME="$tmpdir/home/config" \
  XDG_DATA_HOME="$tmpdir/data" \
  XDG_CACHE_HOME="$tmpdir/home/cache" \
  XDG_STATE_HOME="$tmpdir/home/state" \
  PATH="$tmpdir/bin:$PATH" \
  CALENDAR_AGENDA_STUB_LOG="$tmpdir/caldir.log" \
  QT_QPA_PLATFORM=offscreen \
  QT_QUICK_BACKEND=software \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="${CALENDAR_TEST_RUNTIME_DIR:-$tmpdir/runtime}" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
rc=$?
set -e
printf '%s\n' "$output"
[[ $rc -eq 0 ]] || fail "Quickshell exited $rc"
grep -F 'CALENDAR_AGENDA_REFRESH_PASS' <<<"$output" >/dev/null \
  || fail "calendar refresh success marker missing"
if grep -Eq 'TypeError|ReferenceError|Binding loop|Unable to assign|Internal error' \
    <<<"$output"; then
  fail "QML runtime warning or error detected"
fi
[[ -f $tmpdir/caldir.log ]] || fail "inert calendar command was not invoked"
[[ $(wc -l <"$tmpdir/caldir.log") -eq 1 ]] \
  || fail "expected exactly one inert agenda request"
grep -Fx -- '--json events --from 2026-11-01 --to 2026-11-30' \
  "$tmpdir/caldir.log" >/dev/null || fail "agenda request arguments changed"
printf 'calendar agenda refresh regression passed\n'
