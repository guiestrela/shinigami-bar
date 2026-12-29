# Changelog

## [1.0.8] - Source candidate

### Fixed

- Show the highest available OpenCode usage limit in the bar, including the
  7-day window when 5-hour utilization is zero.
- Identify Hermes 5-hour and 7-day limits as not provided when its usage source
  omits them; do not estimate percentages from session data.

## [1.0.7] - 2026-12-22

### Fixed

- Keep the Wallpapers V2 bar glyph in the configured content tone when its
  capsule uses a filled surface.
- Center the Indicators glyph inside its pill in both V1 and V2, using the
  supplied external empty-state glyph without extra spaces in both presentations.
- Show the V2 Fill Color palette even while Surface is None, and identify G13
  as Display Manager in the Icons catalog.
- Keep Launcher settings previews synchronized with the selected wordmark or
  icon.
- Keep saved V2 widget assignments while providers are temporarily unavailable,
  and reconcile missing slots when the widget registry or saved state is ready.
- Include Indicators, OneDrive, and Wallpaper Manager in the default V2 layout
  without fixing their positions; users can move them like other widgets.

## [1.0.6] - Source candidate

### Changed

- Source-checkout updates query official GitHub `main` directly and use a
  managed remote checkout, independent of the original installation checkout.
- Quick Access' Videos picker includes the default Videos folder and the active
  Wallpaper Manager folder or folders.
- Display Manager resolution, scale, rotation, and text-size options use bounded
  scroll lists so opening them does not keep growing the panel.
- OneDrive labels recent files as local modifications; that list does not claim
  the files have completed cloud sync.
- AI usage now preserves Codex cost totals and their currency when emitted by
  the usage source, while leaving absent or malformed values unavailable.
- Calendar installation provisions a pinned Caldir runtime, and the calendar
  panel offers direct Google OAuth setup without changing bar ownership.
- Status displays enabled native tray-section widgets in its output-local tray
  drawer and avoids duplicating matching tray application icons.

### Fixed

- Keep Control Center detail navigation responsive while changing settings
  sections, including Logo.
- Battery reports discharging from the battery's own UPower state, including
  when a connected adapter cannot keep up with system load.
- Keep the exact `1.0.2` source checkout eligible for a transactional update to
  `1.0.3`.
- Advance the clean managed checkout to verified official `main` before
  checking whether the installed source identity is admitted.
- Admit the exact `1.0.4` source checkout for update to `1.0.5`; historical
  `0.2.x` package and checkout identities are no longer admitted.
- Control Center Health enables **Update bar** only when an update is available.
- Calendar's **Connect Google** action now launches its guarded OAuth command
  through an explicit shell in Omarchy's terminal, and has a visible idle-state
  outline and readable label.
- Wallpaper Manager saves settings against the current public bar entry so a
  stale panel snapshot cannot overwrite newer settings.
- Wallpaper Manager's Single-mode video picker prepares one poster at a time to
  avoid stalling the shared shell process.
- OneDrive recognizes the client's `IN SYNC`, `NOT IN SYNC`, and
  `INDETERMINATE` results and preserves support for the older text output.

## [1.0.1] - 2026-12-02

### Added

- Control Center Health indicates when a source or package update is available.
- Health offers a guarded source-checkout update action.

### Fixed

- Admit exact installed source predecessors before transactional updates.

## [1.0.0] - 2026-12-02

### Changed

- Quick Access keeps its theme, screenshot, and video pickers and no longer exposes an Idle Inhibitor toggle. Stay Awake remains available through Indicators.
- Indicators reuses the former Quick Access idle glyph in place of the three-dot marker when no indicator is active, in both V1 and V2.

### Fixed

- Launcher: render the transparent Shinigami mark with the size, alignment, and foreground color used by the other launcher icons. Keep the original artwork in the Plugins summary.
- Launcher: render the wordmark from the original high-resolution artwork, scale Control Center previews to the available card height, and slightly enlarge the bar wordmark to 20 px.
- Wallpapers: use the standard V1 capsule, and show **Shinigami Wallpapers** with an image icon in the plugin catalog.
- OneDrive: show a cloud icon in the plugin catalog without changing icons for similarly named third-party plugins.
- Lifecycle: preserve healthy managed widget order during repair and recognize verified source predecessors by their exact revision and payload digests.
- Packaging: keep the release tests and AUR checker aligned with the lifecycle predecessor contract.
