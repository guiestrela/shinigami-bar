#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
quickshell_bin=${QUICKSHELL_BIN:-/usr/bin/quickshell}
capture_path=${SHINIGAMI_WORDMARK_CAPTURE:-}
tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/shinigami-wordmark-preview.XXXXXX")

cleanup() { rm -rf -- "$tmpdir"; }
trap cleanup EXIT

fail() { printf 'wordmark preview regression failed: %s\n' "$*" >&2; exit 1; }
[[ -x $quickshell_bin ]] || fail "Quickshell not found: $quickshell_bin"
[[ -d $repo_root/shinigami.control-center ]] || fail "Control Center source is missing"

mkdir -p "$tmpdir/home/config" "$tmpdir/home/cache" \
  "$tmpdir/home/data" "$tmpdir/home/state" "$tmpdir/runtime"
chmod 700 "$tmpdir/runtime"
mkdir -p "$tmpdir/control/assets"
cp -- "$repo_root/shinigami.control-center/WordmarkPreview.qml" \
  "$repo_root/shinigami.control-center/ShinigamiWordmark.qml" \
  "$repo_root/shinigami.control-center/FlatTintedImage.qml" "$tmpdir/control/"
for asset in bob2.png bob3.png omacom-text.png arch-header-arch.png \
    arch-header-linux.png logo-tint.frag.qsb; do
  cp -- "$repo_root/shinigami.control-center/assets/$asset" \
    "$tmpdir/control/assets/$asset"
done
if [[ -f $repo_root/shinigami.control-center/assets/shinigami-wordmark.png ]]; then
  cp -- "$repo_root/shinigami.control-center/assets/shinigami-wordmark.png" \
    "$tmpdir/control/assets/shinigami-wordmark.png"
  cp -- "$repo_root/shinigami.control-center/assets/shinigami-wordmark-mask.png" \
    "$tmpdir/control/assets/shinigami-wordmark-mask.png"
fi
install -m 0644 "$repo_root/tests/wordmark-preview-smoke.qml" "$tmpdir/shell.qml"
if [[ -n $capture_path ]]; then
  mkdir -p "$(dirname -- "$capture_path")"
fi

set +e
output=$(timeout 30 env \
  HOME="$tmpdir/home" \
  XDG_CONFIG_HOME="$tmpdir/home/config" \
  XDG_CACHE_HOME="$tmpdir/home/cache" \
  XDG_DATA_HOME="$tmpdir/home/data" \
  XDG_STATE_HOME="$tmpdir/home/state" \
  XDG_RUNTIME_DIR="$tmpdir/runtime" \
  SHINIGAMI_WORDMARK_CAPTURE="$capture_path" \
  QT_QPA_PLATFORM=offscreen \
  QT_QUICK_BACKEND=software \
  WAYLAND_DISPLAY= \
  DISPLAY= \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
rc=$?
set -e
printf '%s\n' "$output"
[[ $rc -eq 0 ]] || fail "isolated actual-QML preview exited $rc"
grep -F 'WORDMARK_PREVIEW_SMOKE_PASS' <<<"$output" >/dev/null \
  || fail "actual-QML preview success marker missing"

asset="$repo_root/shinigami.control-center/assets/shinigami-wordmark.png"
if [[ -f $asset ]]; then
  expected=7ad4f8c166acbeab3f8d9c3ae1bf74cfafa76501dde22ea773c74c44ee827391
  actual=$(sha256sum "$asset" | cut -d ' ' -f 1)
  [[ $actual == "$expected" ]] || fail "source art bytes changed: $actual"
fi
printf 'Wordmark preview QML regression passed\n'
if [[ -n $capture_path ]]; then
  if [[ -s $capture_path ]]; then
    printf 'Exact-size preview PNG: %s\n' "$capture_path"
  else
    printf 'Optional QML capture unavailable: %s\n' "$capture_path"
  fi
fi
