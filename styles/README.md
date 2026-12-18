# Bar Style Contract

> **Document status: Normative supporting contract.** This file defines how a
> selectable bar presentation may extend Shinigami without duplicating feature
> ownership. `../ARCHITECTURE.md` remains authoritative.

A bar style is a presentation package, not a second implementation of Shinigami.
Adding a style must not copy services, widget behavior, panel state, output
lifecycle, split logic, drag-and-drop, or persistence.

Each production style lives under `shinigami.bar/styles/<id>/` and provides:

```text
Style.qml
BarSurface.qml
TooltipSurface.qml
VisualTokens.qml
```

`Style.qml` implements contract version 1 and exposes:

```text
styleId
displayName
sizeHorizontal
sizeVertical
tooltipGap
colorTransitionDuration
fontFamily
foreground
barForeground
background
urgent
exclusiveSizeHorizontal
visualTokens
barSurfaceComponent
tooltipSurfaceComponent
```

The style root receives the shared `bar` facade. Surfaces may render shared
widgets and components through that facade, but they must not own a
`PanelWindow`, `Variants`, `Process`, service singleton, or host configuration
writer.

The registered `styleId` selects a presentation component, not a bar plugin.
The current registry exposes only `shinigami`. V2 `full`, `fit`, `dock`, and
`notch` are shell presentation modes carried by shared visual tokens; they are
not additional style-registry IDs or independent feature owners.

`visualTokens` is the presentation contract consumed by shared widget views.
It owns density, typography, pill/chrome geometry, motion durations, and
theme-derived colors. Runtime services and widget behavior must not depend on
the active style.

The G7 AI usage panel remains a shared feature surface across bar styles. Its
provider data, refresh lifecycle, and availability rules belong to
`shinigami.ai`, not to a style package. Optional Codex spend rows use the
shared panel/detail-row treatment and appear only for valid values supplied by
the host record; styles must not fabricate costs or change their availability.

To add a style:

1. Add its directory and all four contract files listed above.
2. Register its id, display name, and `Style.qml` source in
   `shinigami.bar/styles/StyleRegistry.qml`.
3. Run `tests/style-contract-regression.sh` and the normal contract suite.
4. Execute the full position, scaling, multi-monitor, panel, and lifecycle
   matrix for the new style.

Unknown configured style ids resolve to `shinigami`. Only the active style is
loaded.
