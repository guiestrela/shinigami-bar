# AGENTS.md

## Scope

These instructions apply to the entire Shinigami Shell repository.

## Product contracts

- Shinigami is a native Omarchy Quattro plugin suite running inside the existing Quickshell process.
- Preserve the authoritative 27-plugin contract and one-production-process ownership model.
- Preserve both supported presentations: V1 (`shinigami`) and V2 (`full`, `fit`, `dock`, and `notch`).
- Do not change established colors, geometry, typography, icons, or animations unless the task explicitly requests a visual redesign.
- Keep Audio and Network IPC ownership unique. Hidden official backend components must never expose a duplicate visible bar or panel surface.
- For a Shinigami service that substitutes an Omarchy backend, lifecycle install/update/repair must disable the native backend transactionally, record its prior enabled state, and restore that state on deactivation or uninstall. Status must report an enabled conflicting backend as configuration drift; never resolve it by toggling suite roots individually.
- Header icon actions in Shinigami panels must remain tab-focusable and provide keyboard plus assistive-technology activation; keyboard focus must use the shared cursor styling.
- Keep panel, popout, and connected-surface ownership output-local; do not replace physical multi-output evidence with fixture claims.
- Shinigami AI reads Hermes account limits through `hermes usage --json` and OpenCode Go limits through the authenticated local `opencode api GET /api/experimental/usage/limits` API. Preserve provider window labels, never infer a fixed duration for a rolling window, and label OpenCode local-token fallbacks as soft caps.
- Quick Access Videos includes the standard Videos location and folders configured for active Wallpaper Manager displays. Read those folders from the public bar configuration; do not reach into another plugin's private state.
- Display Manager resolution, scale, rotation, and text-size option lists stay bounded and scroll within the panel.
- In the V2 Icons editor, keep the Fill Color palette available even when Surface is None so users can select a color before enabling Fill or Both; the stored color remains visually inactive until a fill surface is enabled.
- Wallpaper Manager's V2 bar glyph must use the configured widget content tone for filled surfaces, matching other V2 widgets; preserve the V1 accent behavior.
- Center active Indicators glyphs by laying out only visible grid columns and centering text in the full icon cell; preserve the existing Night Light glyph. The external empty-state marker uses the supplied literal glyph without extra spaces in both V1 and V2.
- Represent the G13 widget as Display Manager in the Icons catalog; brightness is one Display Manager capability, not the widget's identity.
- Wallpaper Manager writes must start from the current public bar entry and preserve unrelated settings. Rapid per-display mode toggles update the UI immediately but coalesce into one final config write; when switching to shared mode, seed its entry from the display active when the toggle sequence began. Status must expose pool-load completion so an in-flight empty pool is shown as scanning, not as an empty folder. Single-mode video poster preparation stays serialized so media previews cannot launch a decoder per visible tile.
- Calendar Google setup uses the pinned Caldir runtime and a Shinigami-owned direct-OAuth action. Do not install or invoke the upstream calendar widget setup flow: it can replace the configured clock/bar owner and edit `shell.json` outside the suite transaction. Omarchy's `omarchy-launch-terminal` executes a program plus argv; wrap compound shell scripts with `bash -lc` rather than passing shell syntax as a bare command.
- Render enabled native `layout.tray` bar widgets inside Shinigami Status's output-local tray drawer; preserve their native section and suppress duplicate matching StatusNotifierItems rather than relocating or dropping them.
- OneDrive sync verification parses the client's explicit `Overall status` values (`IN SYNC`, `NOT IN SYNC`, and `INDETERMINATE`) and preserves supported legacy text output. Verification remains a manual point-in-time check; recent-file activity reflects local modification times and must not imply upload completion.
- Control Center Health enables **Update bar** only after its read-only availability check reports an update.
- Do not modify `/usr/share/omarchy` during routine Shinigami development. For an explicitly user-authorized host-integration fix, make the corresponding source-level change in Omarchy when its source checkout is available and keep any installed-system patch reproducible in this repository. Installed host edits require explicit user authorization and do not count as compatibility evidence. Compatibility claims must remain revision-bound to the pinned host baselines.
- Before **every Omarchy-related project edit or update**—including implementation, UI/QML, packaging, host integration, compatibility changes, and fixes—verify and record the target machine's currently installed Omarchy version from that host (check both the installed package identity, such as `pacman -Q omarchy omarchy-settings`, and `/usr/share/omarchy/version`). Perform this check during the current task before editing; never rely on a version remembered from an earlier task or reported by a container, runner, or another machine. For changes depending on host behavior or source, also verify the exact official Omarchy source commit corresponding to the installed package; a matching release label alone is insufficient. If the package identity and version-file text differ, compare the file with `version` at that exact official source commit. When package identity and source revision are verified and the installed file exactly matches the official commit, record the marker as non-authoritative legacy metadata and use the package identity plus source revision for baseline selection; do not edit `/usr/share/omarchy/version`. If package identity cannot be established, the file differs from the official source, or the exact source revision cannot be established, do not prepare or apply a host-dependent change and do not claim compatibility—report the mismatch and obtain the target host's version/revision first.

## Source changes

- Read the relevant architecture, development, and release documentation before changing lifecycle, packaging, IPC, or host integration.
- Keep canonical and vendored QML/JavaScript copies synchronized. Run the repository sync/check scripts rather than editing generated copies independently.
- Preserve transactional install, update, repair, rollback, recovery, activation, deactivation, and uninstall behavior.
- Treat `Git is current, but the suite rejected this update. The installed plugins were left unchanged.` as a failed update. “Git is current” describes only the checkout; it does not mean the suite accepted or installed the source. Do not report success or retry the update blindly. Keep the installed suite untouched, capture the displayed error and check results, inspect suite health and installed plugin state, then correct the reported cause before attempting the supported suite update/repair path again. Never work around rejection by copying files into installed plugin roots or toggling suite roots individually.
- Treat `The official GitHub source rejected the installed suite identity` the same way: do not retry or add a static admission entry based only on the supported-label list or version string. Capture the read-only `status` identity summary (suite version, source revision, suite payload digest, settings-storage version, and plugin count). A source checkout may use rolling admission only through the exact official-main ancestry and payload checks below; packages still require an exact static identity. Stop for supervised recovery if neither path verifies the state. Never admit an unknown revision or payload without independently verified official ancestry and exact digest evidence.
- Keep exact explicitly supported package identities and selected static source-checkout predecessors in `contracts/lifecycle-predecessors-v1.json`, with recomputed per-plugin and aggregate payload digests. Shinigami 1.0.6 statically admits the exact 1.0.4 checkout `4d83718c2958383190a9821ccd5bf41db7f21752` as `source-1.0.4-4d83718`; other source checkouts are eligible only for the rolling source admission described below. Historical 0.2.x package identities remain excluded from static install admission. Keep the contract and admission tests synchronized when changing static predecessor support.
- Before every source-checkout update, run the read-only `status` command from the candidate source tree. The Control Center remote updater must use only `https://github.com/guiestrela/shinigami-bar.git` branch `main`, prepare its managed checkout under `$XDG_DATA_HOME/shinigami/source-checkout`, and leave the install-time checkout untouched. Keep only the exact stable package identities and explicitly selected source-checkout predecessors needed for supported upgrades in `contracts/lifecycle-predecessors-v1.json`; historical beta/prerelease package identities remain excluded from install admission. Rolling source-checkout admission may be independent of the suite-version label only when the exact installed revision is an ancestor of verified official `main`, its archived settings-storage version and default plugin roster match the candidate, and recomputed digests for all plugin payloads match the installed state and live markers. The installed state must still match the exact suite version and revision archived at that commit. This rule never admits package installs, foreign commits, altered plugin bytes, incompatible settings storage or plugin rosters, or incomplete or symlinked state. Do not use version ranges, wildcard revisions, or the install-state digest alone as authority. If `status` rejects the identity, keep installed plugins untouched and diagnose the exact cause before any update preview or live mutation.
- After any suite update, verify its explicit success result and the installed suite version/source identity and required-plugin activation before claiming the running installation was updated. Source-control status, passing source tests, and a current Git checkout are not installation evidence.
- Keep runtime fixtures isolated from production. They must use exact temporary paths and dedicated service ownership, must never stop, restart, mutate, or signal the production shell, and must prove complete cleanup.
- Runtime fixtures that admit current suite providers must derive their valid manifest and implementation versions from `VERSION` or the runtime's `suiteVersion`; preserve explicitly invalid versions in negative controls. Give Quickshell fixtures short private temporary runtime paths so Unix-domain IPC socket paths remain within system limits, and do not suppress IPC errors.
- Set `LC_ALL=C.UTF-8` for Quickshell CLI fixtures whose stdout is parsed as JSON or plain state; Qt's non-UTF-8 locale warning can otherwise precede and corrupt the command output.
- Reject malformed, incomplete, symlinked, or ambiguous recovery state before mutating live files or stopping the shell.
- Do not commit runtime state, local captures, temporary wrappers, credentials, generated caches, or reports stored outside this repository.

## Candidate version and package identity

- Read the candidate version from `VERSION`. Keep package metadata, the suite contract, all 27 manifests, QML `suiteVersion` and `implementationVersion` literals, release notes, changelog, PKGBUILD, and `.SRCINFO` aligned with it.
- After changing any file inside a plugin directory—including manager/helper scripts, QML, icons, vendored copies, or executable bits—recompute identity digests from the final tree before proposing a commit. Use `PluginSpec.payload_digest()` and `suite_payload_digest()` from `scripts/shinigami_suite/model.py` to compare all 27 plugin digests and the suite digest with `public-<version>` in `contracts/lifecycle-predecessors-v1.json`; when an unpublished candidate changes, update the affected `pluginDigests`, aggregate `payloadDigest`, and expected digest in `tests/test_package_release.py` together. A changed Control Center manager script changes the package payload even if the user-facing change seems diagnostic-only. Matching version strings alone cannot establish package identity.
- Investigate any mismatch against the intended changes. For an authorized, unpublished candidate, update only the affected `pluginDigests` entries and `payloadDigest` together with the expected digest in `tests/test_package_release.py`. Preserve historical identities and exact source predecessors. If the version has been published, advance the version according to `docs/development/release.md`.

## Validation

Run targeted tests first, then the applicable release gates. The release runbook is `docs/development/release.md`.

- `./scripts/run-container-contract-tests` is a Git-checkout-only tool, not a
  release archive entry. The image build may use the network; the test run
  disables networking. It runs only the host-independent
  package, manager, suite, lifecycle-admission, health, INC013, documentation,
  and production-boundary tests in a network-disabled container. This is
  source-level evidence only; it does not replace pinned Omarchy host gates,
  Quickshell runtime acceptance, or physical/credential-backed release gates.
- Before any test run, run the independent `client-agent` first. It simulates a user against available user-facing surfaces, reports usability and UI defects to the team leader, and does not implement fixes. If there is no user-facing surface or it is inaccessible, it reports that limitation before other tests begin.
- Run tests in an isolated sandbox or project-supported fixture whenever available; never use production state as a test environment. Iterate through test, diagnose, fix, and rerun the relevant checks until they pass or a concrete blocker is identified.
- After validation, tell the user which checks passed and which were not run; do not imply unrun checks passed.
- After a project modification passes validation, review and update this `AGENTS.md` with any project guidance or constraints changed by the work. Do not create an `AGENTS.md` where none exists unless asked.

For version or plugin payload changes, start with these checks.

```bash
python3 tests/test_package_release.py -k test_versions_and_all_plugin_manifests_agree -k test_lifecycle_contract_pins_exact_release_identities
python3 tests/test_shinigami_suite.py -k current_package
```

The AI component regression requires the pinned Omarchy Agents source tree.
Use a clean checkout at `ac2690cd7be4f47e4a255f5e2e78d904d436b068` and select
the `agents-current` baseline explicitly:

```bash
SHINIGAMI_OMARCHY_BASELINE_PROFILE=agents-current \
  OMARCHY_PATH=/path/to/omarchy-v4.5.0 ./tests/ai-plugin-regression.sh
```

Do not let this gate fall back to installed `/usr/share/omarchy` or substitute
a different host revision. It creates an isolated fixture under `/tmp`; if the
runner cannot write there, use an approved test execution path rather than
weakening the gate or testing against production state.

Core source gates include:

```bash
git diff --check
python3 tests/test_package_release.py
python3 tests/test_shinigami_suite.py
python3 tests/test_lifecycle_admission.py
python3 tests/test_shinigami_health.py
python3 tests/test_shinigami_manager.py
./tests/onedrive-plugin-regression.sh
./tests/quick-access-plugin-regression.sh
./tests/brightness-plugin-regression.sh
python3 tests/test_wallpaper_playback_gates.py
./tests/third-party-integration-regression.sh
# Requires a running Wayland session; starts isolated fixture shells.
./tests/shinigami-suite-quattro-runtime.sh
./scripts/check-aur-package
```

For host-facing changes, run all four pinned compatibility gates. The complete
host gates also require the clean v4.5.0 Agents checkout for their AI subgate:

```bash
SHINIGAMI_AGENTS_OMARCHY_PATH=/tmp/omarchy-v4.5.0 \
  ./tests/omarchy-installed-package-contract-regression.sh
SHINIGAMI_AGENTS_OMARCHY_PATH=/tmp/omarchy-v4.5.0 \
SHINIGAMI_INSTALLED_SOURCE_OMARCHY_PATH=/tmp/omarchy-v4.5.0 \
  ./tests/omarchy-installed-source-parity-contract-regression.sh
SHINIGAMI_AGENTS_OMARCHY_PATH=/tmp/omarchy-v4.5.0 \
  ./tests/omarchy-agents-contract-regression.sh
SHINIGAMI_AGENTS_OMARCHY_PATH=/tmp/omarchy-v4.5.0 \
SHINIGAMI_FORWARD_COMPAT_OMARCHY_PATH=/tmp/omarchy-forward-compat-551dc629 \
  ./tests/omarchy-forward-compat-contract-regression.sh
```

The forward reference is exactly `551dc62969046709e7c6176dbdbccacce580a487`;
its admission does not transfer fixture evidence to a live or differently packaged host.
Native catalog resource validation separately retains v4.0.4 (`c668141e`), supplied
through `SHINIGAMI_NATIVE_CATALOG_OMARCHY_PATH`; do not substitute the stable 4.5.0 checkout.
Source parity and Agents pin `ac2690cd7be4f47e4a255f5e2e78d904d436b068`;
the installed-package gate pins Omarchy and Omarchy Settings 4.5.0-3.
The exact Omarchy 4.6.1 workstation snapshot is separately pinned at
`9cf54d3968224fa84cb3e8e8c326b62a0f6f4a6c` with package identities
`omarchy 4.6.1-1`, `omarchy-settings 4.6.1-1`, and
`quickshell 0.3.2.r7.g2b4501a-15`. Use it only for matching current-host
regressions, for example:

```bash
SHINIGAMI_OMARCHY_BASELINE_PROFILE=installed-package \
  SHINIGAMI_OMARCHY_BASELINE_VERSION=4.6.1 \
  ./tests/network-plugin-regression.sh
```

The same snapshot also supports the isolated panel-geometry gate; this synthetic
component check does not establish physical Wayland or multi-monitor acceptance:

```bash
SHINIGAMI_OMARCHY_BASELINE_PROFILE=installed-package \
  SHINIGAMI_OMARCHY_BASELINE_VERSION=4.6.1 \
  ./tests/panel-window-geometry-regression.sh
```

This workstation baseline does not replace the release compatibility pins or
establish physical acceptance for Omarchy 4.6.1.

Live acceptance must record what was actually exercised and must not claim unavailable hardware, credentials, multi-monitor, nested-compositor, or clean-chroot evidence as passed. Physical hardware gates require raw setup details, relevant command output, screenshots or video, and sanitized logs; fixtures cannot replace them.

## Change delivery approvals

Treat each delivery phase as a separate authorization boundary. Approval for one
phase never authorizes a later phase, and a bundled request must still be
confirmed immediately before each phase begins.

1. **Branch or worktree preparation:** show the intended branch and worktree
   path, then obtain explicit approval before creating, deleting, or resetting
   either one.
2. **Commit:** show the files or staged diff, validation result, and proposed
   English commit message, then obtain explicit approval before creating the
   local commit.
3. **Push:** report the exact commit hashes, source branch, and destination
   remote branch, then obtain a new explicit approval before pushing.
4. **Pull request:** show the proposed base, head, title, body summary, and any
   issue-closing keywords, then obtain a new explicit approval before creating,
   editing, commenting on, or otherwise mutating the PR.
5. **Merge:** wait for the required checks and reviews, report their results and
   the intended merge method, then obtain a new explicit approval before
   merging. Do not treat PR approval or a general request to finish as merge
   authorization.

Issue comments, labels, and closure are independent GitHub writes and require
separate explicit approval. Read-only status and CI inspection do not require
approval. If authorization is unclear, stop at the current phase and ask.

## Release safety

- Do not push, tag, publish a release, update Omarchy, log out, or reboot unless explicitly authorized.
- Never move an already published tag. If a published candidate needs code changes, advance the version and create a new immutable release.
- Build release archives from a clean accepted commit and verify archive, inventory, package checksum, PKGBUILD, and `.SRCINFO` agreement before publication.
- Require clean-commit release evidence and an independent review with zero actionable findings before release approval.
- Keep prerelease and stable release classification consistent with validated SemVer.
