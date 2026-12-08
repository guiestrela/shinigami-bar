# Configuration

Status: user reference

Shinigami keeps Omarchy-owned shell configuration and suite bookkeeping
separate.

## Omarchy shell configuration

The active bar, plugin activation, bar layout, and Shinigami settings live in:

```text
~/.config/omarchy/shell.json
```

Shinigami settings live in the unique `plugins[]` entry whose `id` is
`shinigami.state`. That entry has `shinigamiStateSchemaVersion: 1` and a
`shinigami` object with `version: 1`. State validates the canonical envelope and
normalizes its settings for presentation; invalid canonical storage makes State
unavailable rather than silently falling back. The settings include:

- V1 and V2 widget order, explicit V1 base/extra slot roles, and split
  boundaries;
- per-widget enabled state and appearance;
- bar style and semantic accent;
- V1 border, shadow, and Radius 12/6 settings;
- V2 Bar border and Panels settings (Panels includes tooltip borders);
- Frost transparency for V1 and V2 Notch;
- workspace mode and presentation;
- G1 launcher identity;
- image and media picker styles;
- the selected thermal sensor and its persisted Celsius or Fahrenheit display;
- V1 Reactor mode, selected through **Bars → Gap Animations** from nine direct
  preview tiles;
- independent V1 and V2 layout-protection preferences.

Use the Control Center for normal changes. Manual JSON edits can be rejected or
normalized when they violate the schema. Setters accept queued changes; only
matching file readback confirms persistence. Unknown fields in the State entry,
including nested settings, survive ordinary settings writes.

### Frost and optional compositor blur

**Bars → Frost** makes the V1 shell or V2 Notch translucent (alpha 0.68).
It does not enable compositor blur. Full, Fit, and Dock retain their fixed
shell shadows, which would mask the transparency, so they do not offer a
Frost option. Notch remains shadowless. Saved Frost settings and panel
surfaces remain unchanged.

For optional background blur on Hyprland 0.56, add the following to your own
Lua configuration after the defaults. This enables global blur and applies a
layer rule only to the `shinigami-bar` namespace. Enabling global blur affects
every transparent window, not just layers with other blur rules. The alpha
threshold below excludes the transparent area outside the shell from layer
blur. Shinigami does not install or change compositor rules.

```lua
hl.config({ decoration = { blur = { enabled = true } } })
hl.layer_rule({
    name = "shinigami-bar-blur",
    match = { namespace = "^shinigami-bar$" },
    blur = true,
    ignore_alpha = 0.1,
})
```

The fields are defined in the [Hyprland 0.56 Lua rule parser](https://github.com/hyprwm/Hyprland/blob/36b2e0cfe0c6094dbc47bd42a437431315bb3087/src/config/lua/bindings/LuaBindingsConfigRules.cpp)
and its [configuration example](https://github.com/hyprwm/Hyprland/blob/36b2e0cfe0c6094dbc47bd42a437431315bb3087/example/hyprland.lua).
This optional compositor effect is separate from Frost's transparency.

### Appearance IPC

Maintainer automation must name the owning appearance profile explicitly:

```text
qs ipc -p /usr/share/omarchy/shell call shinigami-suite \
  setWidgetAppearanceForVariant G1 v2 widgetPadding '"roomy"'
```

The accepted variants are `v1` and `v2`. Variant-scoped values such as display
mode, color, border, padding, radius, and opacity are stored only below the
matching `widgets.Gx.appearance.<variant>` object. Updating one profile cannot
change the other profile.

The legacy `setWidgetAppearance` IPC method remains available only for the
group-wide `separator` boolean. It returns `variant-required` for scoped
appearance keys instead of writing an ignored top-level fallback.

### V1 layout slots

V1 keeps seven base slots on the left, one in the center, and seven on the
right. **Bars → Edit slots** exposes those positions as drop targets and allows
up to two additional slots on each outer side and one in the center (two
center positions total; default: G8 alone). The existing `+` appears in
edit mode; adding the second position does not move G8. A saved one-position
center stays unchanged until you explicitly add a slot. Only empty extra slots
can be removed. A two-position center exposes the same positional split marker,
hit target, and spacing as the outer regions. Existing configurations without
`splits.center` migrate it to a disabled boolean array matching the center order;
the settings schema remains version 1.

- `+` adds an empty slot up to nine positions per outer side or two in the center.
- Dragging a group onto an occupied slot swaps the two groups; dragging it onto
  an empty slot moves it there and leaves its former base position available.
- Base positions remain locked drop targets. Only an empty extra position can
  be removed.
- A disabled, hardware-unavailable, or responsively hidden V1 group remains a
  compact proxy while editing, so its position can still be changed.
- Splits remain positional in all three regions. Adding or removing a slot
  resizes that region's split array in the same validated transaction while
  preserving the other regions and both section boundaries.
- **Restore layout** returns V1 to its fixed `7 / 1 / 7` default and removes
  every extra position.

### Layout protection

The Bars page places the **Lock V1 layout** or **Lock V2 layout** toggle
between the active profile's Edit and Restore buttons. The three controls stay
side by side, while the toggle track makes the lock state directly visible.
The preferences are independent and default to off, preserving direct live
editing for existing users.

When protection is on, direct split, divider, and section-boundary clicks on
the bar are ignored outside **Edit slots** or **Edit layout**. Entering the
matching edit mode temporarily permits those changes; leaving it with Escape
or an outside click protects the layout again. Deliberate Control Center
actions such as Split all, Merge all, and Restore layout remain available.

Existing fixed-layout configurations migrate without changing group order or
split values. Order, slot roles, and split arrays are accepted as one unit; an
invalid partial layout falls back as a unit instead of combining mismatched
pieces.

Installing an additional compatible bar widget creates one stable V1 group
named from the plugin ID (for example `G:example.weather`). The group is added
to an outer extra slot by default and participates in the same drag/drop
transactions as G1–G15. A center-bound provider can instead use an explicitly
added empty center slot. Its identity never depends on installation order, so
restarts, V1/V2 switching, and multi-monitor rendering cannot renumber it.
Removing a provider directly from an extra removes that slot atomically. If
it is in a base position, automatic repair requires exactly one occupied extra
containing a fixed group. When several extras are occupied, removal is refused
without changing the layout: the saved layout has no history to identify the
correct return slot. Move the provider back into an extra, then remove it.
The Control Center checks this before starting plugin uninstall. Direct external
Omarchy commands are outside this bar-layout transaction. No saved layout is
migrated. At most two extra positions per outer side are accepted. When all
four are occupied, an outer-bound unrelated widget is rejected instead of
silently consuming the center or rendering outside V1's managed layout.

New managed V1 family replacements require single-instance providers.
An `allowMultiple` family provider is refused without changing layout, registry
enablement or family state. These checks use the actually selected clone when
one is active, not the original manifest. A valid active clone keeps its own
ID and entry settings when explicitly added as a managed family provider.
Existing explicit placements are not converted on load; unrelated multi-instance
widgets and V2 retain their allocation/removal behavior.

A newly placed family alternative is different: it uses one displaced fixed
slot, such as G6 for an Audio replacement, without consuming an extra position.
That slot keeps its saved position and split/drag identity. The alternative
keeps its own settings and standard provider surface. Only one provider can
use a fixed slot; further providers need their own positions. Existing dynamic
placements from earlier versions remain where the user put them and are not
converted automatically. Family replacement neither adds a position nor changes
the layout schema. Separately, a center-bound unrelated provider can use an
already added empty center slot; automatic plugin placement never expands the
center. Other additions retain the existing outer-slot allocation.

On narrow outputs, unassigned provider widths count toward the existing
responsive stages. Center extras also reduce the space available to the
clock/weather group, as does a widget in the optional second center slot.
This corrects the budget; it does not add an overflow menu
or new hiding priorities, and content wider than the final stage can still
exceed the available space.

## Picker routing

The **Themes & Wallpapers** choice controls which provider handles Omarchy's
authoritative menu actions:

- **Omarchy** runs the original Quattro carousel action;
- **Tanzaku** opens the Shinigami Tanzaku picker;
- **Hearthstone** opens the Shinigami Hearthstone picker.

During installation, Shinigami adds reversible overrides for Quattro's
authoritative `style.theme` / `style.background` (or `appearance.theme` / `appearance.background`) actions to the official
user extension at `~/.config/omarchy/extensions/omarchy-menu.jsonc`. Existing
user and plugin entries remain in place, updates are idempotent, and uninstall
removes only the Shinigami-managed block. Shinigami does not patch Quattro,
Hyprland bindings, or files below `/usr/share/omarchy`.

The existing Quattro shortcuts and App Menu actions therefore open the chosen
Shinigami provider. If the quick-access service is unavailable, declines the
request, or **Omarchy** is selected, routing falls back to the native Omarchy
picker.

`shinigami-suite deactivate` remembers the Theme & Wallpaper provider and selects **Omarchy** while the stock bar is active.
`shinigami-suite activate` restores the remembered provider. Screenshots & Videos is independent and retained.
`deactivate --keep-layout` continues to select **Omarchy** without remembering the provider.

The Quick Access **Videos** picker searches the configured Videos location and
the Wallpaper Manager folders active for the current displays. Its video list
is separate from the theme and wallpaper provider choice above.

## Bar ownership

`bar.id` selects the active full-bar host. Shinigami and Omarchy retain separate
layout snapshots through the suite's continuity manager.

- **Quick** in the Control Center switches between V1, V2, and Omarchy Bar.
- **Bars** configures only the currently active Shinigami generation.
- `shinigami-suite deactivate` selects Omarchy while retaining Shinigami.
- `shinigami-suite activate` restores Shinigami and its managed layout.
- `omarchy bar reset` selects the stock host without a full defaults reset.
- `omarchy bar defaults` replaces the complete `bar` object and its layout,
  but retains canonical State service-entry settings.
- Native disable/removal of State deletes its entry. Use suite lifecycle
  commands; `uninstall --keep-settings` retains the complete dormant entry.

`bar.transparent` belongs to the stock `omarchy.bar` and does not control
Shinigami V1 or V2. Shinigami's own surface appearance is configured separately,
including Frost where available. Suite
install, update, activation, deactivation, and migration preserve an existing
preference unchanged, so returning to `omarchy.bar` restores its previous
transparent or opaque presentation.

## Plugin installation and suite state

Installed plugin payloads live under:

```text
${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/plugins/shinigami.*/
```

Suite ownership, revision, payload hashes, and transaction recovery data live
under:

```text
${XDG_STATE_HOME:-$HOME/.local/state}/shinigami/
```

Transient cache data lives under:

```text
${XDG_CACHE_HOME:-$HOME/.cache}/shinigami/
```

Do not add repository-root imports, private sibling imports, or undeclared
state paths to installed plugins. The only cross-plugin QML imports are the
exact, declared State runtime and passive-presentation modules.

## Launcher icon

In **Control Center → Configure → Logo**, select **Icon**, then choose
**Shinigami**. The transparent mark follows the launcher's size, alignment, and
foreground color, including the contrast color used with a custom fill. The
logo in the **Plugins** summary is provider artwork and is not changed by this
setting.

The bar wordmark is a separate high-resolution runtime asset and remains
visible when the launcher is in text mode. The Cocktail Bar artwork in the
project README is documentation branding; changing it does not alter the
installed wordmark or icon.

## Theme ownership

Omarchy owns the active theme and its color files. Shinigami maps those colors to
semantic presentation tokens and owns its geometry, typography, component
states, and interaction behavior.

The configured accent stores a semantic role such as `color01`, not a raw
color value. Theme changes therefore update Shinigami without rewriting personal
settings.

## Defaults

The current defaults are defined by
[`shinigami.state/ShinigamiConfig.js`](../shinigami.state/ShinigamiConfig.js)
and the suite profile in
[`contracts/plugin-suite-v1.json`](../contracts/plugin-suite-v1.json).
Machine-readable contracts, not prose examples, are authoritative.
