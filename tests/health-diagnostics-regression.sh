#!/usr/bin/env bash

set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

python3 "$repo_root/tests/test_shinigami_health.py"
python3 "$repo_root/tests/test_shinigami_git_update.py"
"$repo_root/tests/health-update-detach-smoke.sh"

health_runner="$repo_root/shinigami.control-center/manager/shinigami-health"
health_contract="$repo_root/docs/health-diagnostics.md"
health_service="$repo_root/shinigami.control-center/HealthService.qml"
bar_widget="$repo_root/shinigami.control-center/BarWidget.qml"
control_panel="$repo_root/shinigami.control-center/ControlCenterPanel.qml"
health_page="$repo_root/shinigami.control-center/ControlMainPage.qml"

[[ -x $health_runner ]] || {
  printf 'health diagnostics regression failed: runner is not executable\n' >&2
  exit 1
}

for contract in \
  '"schemaVersion": 1' \
  '"overall": overall' \
  '"checks": [asdict(check) for check in self.checks]' \
  '["git", "ls-remote", "--exit-code", "--heads",' \
  'SOURCE_REMOTE_URL' \
  '"GIT_CONFIG_NOSYSTEM": "1"' \
  '"GIT_ALLOW_PROTOCOL": "https"' \
  '"SHINIGAMI_HEALTH_FETCH_TIMEOUT", 12' \
  '["qs", "list", "--all", "--json"]' \
  '[str(command), "shell", "ping"]' \
  'def read_runtime_log(self) -> str:' \
  'raw = self.read_runtime_log()' \
  'SENSITIVE_PATTERNS' \
  'OWNER_SHINIGAMI' \
  'def attribute_source' \
  'def is_omarchy_path' \
  'runtime-errors-omarchy' \
  'runtime-errors-sensitive' \
  'suppressed_sensitive' \
  'issue_eligible=owner == OWNER_SHINIGAMI'; do
  rg -Fq "$contract" "$health_runner" || {
    printf 'health diagnostics regression failed: missing %s\n' "$contract" >&2
    exit 1
  }
done

if rg -Uq '"qs",\s*"log"' "$health_runner"; then
  printf 'health diagnostics regression failed: Health must not call qs log\n' >&2
  exit 1
fi

for contract in \
  'function runChecks(fetchUpdates)' \
  'function ensureFresh(maxAgeSeconds)' \
  'function acceptUpdateStatus(raw)' \
  '"timeout", "--signal=TERM", "--kill-after=1s", "16s"' \
  'if (running || healthCommand === "") return false' \
  'Quickshell.execDetached([' \
  '"SHINIGAMI_GIT_UPDATE_STATUS_FILE=" + updateStatusPath' \
  '"SHINIGAMI_GIT_UPDATE_REQUEST_ID=" + updateRequestId' \
  'watchChanges: true' \
  'Number(parsed.schemaVersion || 0) !== 1' \
  'typeof parsed.summary !== "string"' \
  'Array.isArray(parsed.checks)' \
  'const owners = ["shinigami", "omarchy", "third-party", "unknown"]' \
  'normalized.issueEligible = normalized.owner === "shinigami"' \
  'function sanitizeDiagnosticText(value, limit)' \
  'const sensitive = /authorization|cookie|credential|password|secret|ssid|token/i' \
  'return "[sensitive diagnostic redacted]"'; do
  rg -Fq "$contract" "$health_service" || {
    printf 'health diagnostics regression failed: missing service contract %s\n' \
      "$contract" >&2
    exit 1
  }
done

rg -Fq 'HealthService { id: healthState }' "$bar_widget" \
  || { printf 'health diagnostics regression failed: lifecycle owner missing\n' >&2; exit 1; }
rg -Fq 'if (opened) healthState.ensureFresh(300)' "$bar_widget" \
  || { printf 'health diagnostics regression failed: open refresh missing\n' >&2; exit 1; }
rg -Fq 'required property var healthService' "$control_panel" \
  || { printf 'health diagnostics regression failed: panel facade missing\n' >&2; exit 1; }
for contract in \
  'function ownerLabel(owner)' \
  'String(check.status || "") !== "error"' \
  'check.issueEligible === true' \
  'String(check.owner || "") !== "shinigami"'; do
  rg -Fq "$contract" "$health_page" || {
    printf 'health diagnostics regression failed: missing UI attribution contract %s\n' \
      "$contract" >&2
    exit 1
  }
done

if rg -q 'Timer\s*\{' "$health_service"; then
  printf 'health diagnostics regression failed: health service must not poll\n' >&2
  exit 1
fi

if rg -q 'gh (issue create|api)|api\.github\.com|requests\.post|curl .*api\.github' \
    "$health_runner" "$health_page"; then
  printf 'health diagnostics regression failed: Health must not perform GitHub writes\n' >&2
  exit 1
fi

rg -Fq 'Lock**, **Suspend**, **Reboot**, and **Shutdown** remain in Omarchy' \
  "$health_contract" || {
    printf 'health diagnostics regression failed: retired actions undocumented\n' >&2
    exit 1
  }

rg -Fq 'Update bar' "$health_page" \
  || { printf 'health diagnostics regression failed: source update action missing\n' >&2; exit 1; }
rg -Fq 'shinigami-git-update' "$health_service" \
  || { printf 'health diagnostics regression failed: Git update helper missing\n' >&2; exit 1; }
if rg -Fq 'id: gitUpdateProbe' "$health_service"; then
  printf 'health diagnostics regression failed: updater is still tied to Quickshell lifetime\n' >&2
  exit 1
fi
for contract in \
  'installed identity against that current candidate' \
  "updater's dry run and transactional update" \
  'ancestor of verified official `main`' \
  'recomputed plugin payloads match the installed state and live markers' \
  'Package installs cannot use rolling admission'; do
  rg -Fq "$contract" "$health_contract" \
    || { printf 'health diagnostics regression failed: update admission docs missing %s\n' "$contract" >&2; exit 1; }
done

printf 'health diagnostics regression passed\n'
