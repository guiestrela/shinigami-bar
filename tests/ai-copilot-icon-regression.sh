#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo_root/tests/lib/baselines.sh"
source "$repo_root/tests/lib/host-diagnostics.sh"
shinigami_load_omarchy_baseline
omarchy_path=$OMARCHY_PATH
quickshell_bin=${QUICKSHELL_BIN:-/usr/bin/quickshell}
tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/shinigami-copilot-icon.XXXXXX")
runtime_dir=""
render_dir=${SHINIGAMI_COPILOT_RENDER_DIR:-}
rhi_backend=${SHINIGAMI_TEST_RHI_BACKEND:-software}
render_env=()
case $rhi_backend in
  opengl) render_env+=(QT_QUICK_BACKEND=rhi QSG_RHI_BACKEND=opengl LIBGL_ALWAYS_SOFTWARE=1) ;;
  software) render_env+=(QT_QUICK_BACKEND=software QSG_RHI_BACKEND=software) ;;
  *) printf 'AI Copilot source/tint smoke failed: unsupported RHI backend %s\\n' "$rhi_backend" >&2; exit 1 ;;
esac

cleanup() {
  rm -rf -- "$tmpdir"
  [[ -z $runtime_dir ]] || rm -rf -- "$runtime_dir"
}
trap cleanup EXIT

fail() { printf 'AI Copilot source/tint smoke failed: %s\n' "$*" >&2; exit 1; }
[[ -d $omarchy_path/shell ]] || fail "Omarchy shell not found: $omarchy_path/shell"
[[ -x $quickshell_bin ]] || fail "Quickshell not found: $quickshell_bin"
copilot_asset="$repo_root/shinigami.ai/assets/copilot-white.svg"
if [[ -f $copilot_asset ]]; then
  expected_copilot_sha=36c11822536c7a024280f3e5d3f3479b507c7ea0f5b44a34c70402eff759f3fb
  actual_copilot_sha=$(sha256sum "$copilot_asset" | cut -d ' ' -f 1)
  [[ $actual_copilot_sha == "$expected_copilot_sha" ]] \
    || fail "bundled Copilot artwork bytes changed: $actual_copilot_sha"
fi
[[ -f $omarchy_path/shell/plugins/agents/assets/copilot.svg ]] \
  || fail "host Copilot asset not found"
[[ -f $omarchy_path/shell/plugins/agents/assets/copilot-light.svg ]] \
  || fail "host light Copilot asset not found"

mkdir -p "$tmpdir/home/config" "$tmpdir/home/cache" \
  "$tmpdir/home/data" "$tmpdir/home/state"
[[ -z $render_dir ]] || mkdir -p "$render_dir"
runtime_dir=$(mktemp -d "/run/user/$(id -u)/qsc-copilot-icon.XXXXXX")
chmod 700 "$runtime_dir"
shinigami_stage_suite_runtime "$repo_root" "$tmpdir"
cp -a -- "$repo_root/shinigami.ai" "$tmpdir/ai"
cp -a -- "$omarchy_path/shell/Commons" "$tmpdir/Commons"
cp -a -- "$omarchy_path/shell/Ui" "$tmpdir/Ui"
install -m 0644 "$repo_root/tests/ai-copilot-icon-smoke.qml" "$tmpdir/shell.qml"

set +e
output=$(timeout 30 env \
  "${render_env[@]}" \
  HOME="$tmpdir/home" \
  XDG_CONFIG_HOME="$tmpdir/home/config" \
  XDG_CACHE_HOME="$tmpdir/home/cache" \
  XDG_DATA_HOME="$tmpdir/home/data" \
  XDG_STATE_HOME="$tmpdir/home/state" \
  XDG_RUNTIME_DIR="$runtime_dir" \
  SHINIGAMI_TEST_OMARCHY_PATH="$omarchy_path" \
  SHINIGAMI_TEST_RENDER_DIR="$render_dir" \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  DISPLAY= \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
rc=$?
set -e
printf '%s\n' "$output"
[[ $rc -eq 0 ]] || fail "isolated actual-QML smoke exited $rc"
grep -F 'ai Copilot source/tint smoke passed' <<<"$output" >/dev/null \
  || fail "source/tint success marker missing"
if grep -E ' WARN| ERROR|CRITICAL|TypeError|ReferenceError|Unable to assign' <<<"$output" \
    | host_filter_startup_diagnostics \
      -e 'Unable to find hyprland socket. Cannot connect to hyprland.' \
      -e '$HYPRLAND_INSTANCE_SIGNATURE is unset. Cannot connect to hyprland.' >/dev/null; then
  fail "isolated actual-QML smoke emitted a runtime warning or error"
fi
printf 'AI Copilot source/tint smoke passed\n'
[[ -z $render_dir ]] || printf 'Optional QML capture directory: %s\n' "$render_dir"
