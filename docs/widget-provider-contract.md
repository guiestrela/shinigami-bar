# Widget provider contract

Shinigami treats widgets that provide the same exclusive desktop capability as
alternative providers, not as independent modules. This prevents duplicate
clocks, workspace controls, media controls, network controls, and similar
always-on bar functions.

Quattro's `barWidget.allowMultiple: false` remains authoritative for duplicate
instances of the same plugin ID. In the legacy manifest route, cross-provider
equivalence can be declared with one or more semantic capabilities:

```json
{
  "barWidget": {
    "allowMultiple": false,
    "semanticCapabilities": ["clock"]
  }
}
```

A Shinigami suite plugin declares the capabilities it owns and its preferred
region under `x-shinigami`:

```json
{
  "x-shinigami": {
    "suiteId": "hancore.shibumi",
    "role": "G8",
    "capabilities": ["clock", "weather"],
    "preferredRegion": "center"
  }
}
```

In that legacy route, third-party plugins may alternatively use
`x-shinigami.capabilities`. Capability
names are lowercase, provider-neutral identifiers. A newly discovered plugin
sharing a capability with an installed Shinigami group is presented as a
replacement and is placed in that group's preferred region. Complementary
capabilities without a conflict remain independently installable.

The scoped Quattro host classifies providers from known IDs and their native
registry ancestry. The manifest fields above do not declare a replacement in
that route. A widget that is not classified as a replacement may still be
hosted independently if its registered bar-widget component is eligible.

Known Quattro plugin IDs are mapped to capabilities for backward compatibility
because their current manifests predate this extension. A provider declaring
multiple conflicting capabilities replaces every matching Shinigami group. For
example, `omarchy.power` replaces both G12 Battery and G14 Power Profile.

The host layout is shared by V1 and V2. Activating an alternative therefore
disables all of its replacement groups in both presentations, and startup
reconciliation repairs provider state written by older single-presentation
versions. Immediate Undo restores the exact prior V1/V2 activation state;
deleting an active provider plugin restores its Shinigami replacement groups.

The five Quattro compatibility siblings assigned by `OptionalGroups` have one
owner at a time. Plain legacy entries remain children of their fixed group. Eligible
third-party entries explicitly added by the plugin catalog with
`shinigamiModule: true` render through the dynamic V1 slot or the assigned V2
dynamic group; assigned or consumed modules remain under their existing
provider-specific handling. Entries not yet assigned to a V2 group remain in
the V2 unassigned deck. The catalog recognizes either form as installed.

Only manifests with a resolvable `entryPoints.barWidget` are accepted by the
bar host. Service-only plugins remain available to widgets through Quattro's
service registry but cannot be inserted as empty visual slots. In particular,
`omarchy.notifications` is a keep-loaded service consumed by Shinigami Status;
the installable Quattro presentation alternatives for that family are
`omarchy.indicators` and `omarchy.tray`.

Registry mutations may briefly make an otherwise valid entry point
unavailable. On scoped hosts every Shinigami `WidgetSlot` binds the exact
`barWidgetRegistry.widgets[id].component` directly and performs the existing
bounded missing-component retry. Repeated snapshots with an identical handle
do not touch the Loader; a real handle replacement makes one new submission.
Older full-registry hosts use the separately activated URL resolver and its
legacy revision/retry path. Shinigami Status is the only composite scoped
presentation: while its G3 owner is configured, an explicit owner-bound lookup
admits only `shinigami.update-center` and `omarchy.tray`. Direct lookup
still refuses those unconfigured child IDs, and no other nested consumer gains
registry access.

The embedded tray backend receives the complete current host layout. Shinigami
Status renders configured `tray`-section bar widgets inside its tray drawer;
the backend uses that layout to avoid duplicating StatusNotifierItems already
represented by those widgets. Other layout sections remain available to
Omarchy's tray-item ownership rules as well. Status requests each slot through
the Bar's `createTrayDrawerWidgetSlot` API, preserving plugin boundaries while
passing the selected output name and drawer width for local panel routing.
