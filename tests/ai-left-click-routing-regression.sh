#!/usr/bin/env bash

set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
omarchy_path=${SHINIGAMI_AI_CLICK_OMARCHY_PATH:-/usr/share/omarchy}
qmltestrunner=${QML_TEST_RUNNER:-/usr/lib/qt6/bin/qmltestrunner}
tmp_base=${TMPDIR:-/tmp}
log_parent=${SHINIGAMI_AI_CLICK_LOG_DIR:-$tmp_base/shinigami-ai-leftclick-logs}

fail() {
  printf 'AI left-click regression failed: %s\n' "$*" >&2
  exit 1
}

[[ -x $qmltestrunner ]] || fail "qmltestrunner not found: $qmltestrunner"
[[ -r $omarchy_path/shell/Ui/WidgetButton.qml ]] \
  || fail "host WidgetButton.qml not found under $omarchy_path"
[[ -r $omarchy_path/shell/plugins/agents/manifest.json ]] \
  || fail "current Omarchy Agents manifest not found under $omarchy_path"

python3 - "$omarchy_path/shell/plugins/agents/manifest.json" <<'PY'
import json
import sys

manifest = json.load(open(sys.argv[1], encoding="utf-8"))
assert manifest.get("id") == "omarchy.agents", manifest.get("id")
widget = manifest.get("barWidget", {})
aliases = set(widget.get("aliases", []))
provider_ids = set(widget.get("defaults", {}).get("providers", {}))
required_ids = {
    "claude", "codex", "grok", "kimi", "cursor", "copilot", "muse",
    "agy", "hermes", "devin", "qwen", "opencode",
}
missing = sorted(required_ids - provider_ids)
if missing:
    raise SystemExit("mapped provider IDs missing from Omarchy manifest: " + ", ".join(missing))
if not {"agents", "model-usage"} <= aliases:
    raise SystemExit("expected Agents widget aliases are missing")
if aliases & provider_ids:
    raise SystemExit("widget aliases unexpectedly overlap provider IDs")
print("AGENT_PROVIDER_IDS=" + ",".join(sorted(provider_ids)))
print("AGENT_WIDGET_ALIASES=" + ",".join(sorted(aliases)))
PY

mkdir -p -- "$tmp_base" "$log_parent"
run_dir=$(mktemp -d "$tmp_base/shinigami-ai-leftclick.XXXXXX")
log_dir=$(mktemp -d "$log_parent/run.XXXXXX")
log_file="$log_dir/qmltestrunner.log"
cleanup() { rm -rf -- "$run_dir"; }
trap cleanup EXIT

mkdir -m 700 -p \
  "$run_dir/home" "$run_dir/runtime" \
  "$run_dir/xdg/config" "$run_dir/xdg/cache" \
  "$run_dir/xdg/state" "$run_dir/xdg/data" \
  "$run_dir/qml-modules/qs/Commons" "$run_dir/qml-modules/qs/Ui"
cp -- "$repo_root/tests/fixtures/ai-left-click-qml/qs/Commons/Color.qml" \
  "$repo_root/tests/fixtures/ai-left-click-qml/qs/Commons/Style.qml" \
  "$repo_root/tests/fixtures/ai-left-click-qml/qs/Commons/qmldir" \
  "$run_dir/qml-modules/qs/Commons/"
cp -- "$repo_root/tests/fixtures/ai-left-click-qml/qs/Ui/Panel.qml" \
  "$repo_root/tests/fixtures/ai-left-click-qml/qs/Ui/OpticalGlyph.qml" \
  "$repo_root/tests/fixtures/ai-left-click-qml/qs/Ui/qmldir" \
  "$run_dir/qml-modules/qs/Ui/"
# Exercise Omarchy's real host button and MouseArea; never edit the installed file.
cp -- "$omarchy_path/shell/Ui/WidgetButton.qml" \
  "$run_dir/qml-modules/qs/Ui/WidgetButton.qml"

command=("$qmltestrunner" -input "$repo_root/tests/ai-left-click-routing-smoke.qml")
{
  printf 'COMMAND:'
  printf ' %q' "${command[@]}"
  printf '\nPRIVATE_HOME=%s\nPRIVATE_RUNTIME=%s\n' \
    "$run_dir/home" "$run_dir/runtime"
  printf 'OMARCHY_WIDGET_SOURCE=%s\n' "$omarchy_path/shell/Ui/WidgetButton.qml"
  printf 'COMMAND_RUNNER=QtObject capture only; no terminal/provider launch\n\n'
} >"$log_file"

set +e
env \
  HOME="$run_dir/home" \
  XDG_RUNTIME_DIR="$run_dir/runtime" \
  XDG_CONFIG_HOME="$run_dir/xdg/config" \
  XDG_CACHE_HOME="$run_dir/xdg/cache" \
  XDG_STATE_HOME="$run_dir/xdg/state" \
  XDG_DATA_HOME="$run_dir/xdg/data" \
  DBUS_SESSION_BUS_ADDRESS="unix:path=$run_dir/dbus-session" \
  DISPLAY= WAYLAND_DISPLAY= \
  QT_QPA_PLATFORM=offscreen \
  QT_QPA_PLATFORMTHEME= \
  QT_QUICK_BACKEND=software \
  QML_DISABLE_DISK_CACHE=1 \
  QML_IMPORT_PATH="$run_dir/qml-modules" \
  QML2_IMPORT_PATH="$run_dir/qml-modules" \
  "${command[@]}" >>"$log_file" 2>&1
status=$?
set -e
printf '\nAI_LEFT_CLICK_TEST_EXIT=%s\n' "$status" >>"$log_file"
cat "$log_file"
printf 'AI_LEFT_CLICK_TEST_LOG=%s\n' "$log_file"
exit "$status"
