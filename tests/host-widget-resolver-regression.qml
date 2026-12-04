import QtQuick
import "../shinigami.bar/services" as Services

Item {
  id: root

  function fail(message) {
    console.error("host-widget-resolver-regression:", message)
    Qt.exit(1)
    throw new Error(message)
  }

  QtObject {
    id: fakePluginRegistry

    signal pluginsChanged()
    property string selectedId: "omarchy.test"
    property var installedPlugins: ({
      "omarchy.test": {
        id: "omarchy.test", name: "Original",
        kinds: ["bar-widget"],
        entryPoints: { barWidget: "ResolverTestWidget.qml" }
      },
      "local.test": {
        id: "local.test", name: "Local clone",
        kinds: ["bar-widget"],
        omarchy: { clonedFrom: "omarchy.test" },
        entryPoints: { barWidget: "ResolverReplacementWidget.qml" }
      }
    })

    function resolveEnabledId(id) {
      return id === "omarchy.test" ? selectedId : id
    }
    function entryPointUrl(manifest, kind) {
      return manifest && kind === "barWidget" && manifest.entryPoints
        ? Qt.resolvedUrl("fixtures/" + manifest.entryPoints.barWidget) : ""
    }
  }

  QtObject {
    id: legacyRegistry
    signal pluginsChanged()
    readonly property var installedPlugins: fakePluginRegistry.installedPlugins
    function entryPointUrl(manifest, kind) {
      return fakePluginRegistry.entryPointUrl(manifest, kind)
    }
  }

  QtObject {
    id: fakeBar
    property var pluginRegistry: fakePluginRegistry
    property var barWidgetRegistry: ({
      widgets: { "omarchy.test": { component: null } }
    })
  }

  QtObject {
    id: scopedPluginRegistry
    readonly property string pluginId: "shinigami.bar"
  }

  QtObject {
    id: scopedWidgetRegistry
    property int revision: 1
    property var widgets: ({
      "shinigami.update-center": ({
        component: null,
        metadata: {
          pluginId: "shinigami.update-center",
          firstParty: false,
          sourceDir: root.fixtureSourceDirectory(
            "fixtures/plugins/shinigami.update-center")
        }
      }),
      "omarchy.tray": ({
        component: null,
        metadata: {
          pluginId: "omarchy.tray",
          firstParty: true,
          sourceDir: root.fixtureSourceDirectory(
            "fixtures/omarchy/shell/plugins/bar/widgets")
        }
      })
    })
  }

  QtObject {
    id: scopedBar
    property var pluginRegistry: scopedPluginRegistry
    property var barWidgetRegistry: scopedWidgetRegistry
    property string omarchyPath: root.fixtureSourceDirectory("fixtures/omarchy")
    property var layoutConfig: ({
      left: [{id: "shinigami.status"}], centerBegin: [], center: [],
      centerEnd: [], right: [],
      tray: [
        {id: "shinigami.update-center", enabled: false},
        {id: "omarchy.tray", enabled: false}
      ]
    })
    function entryId(value) {
      return String(value && typeof value === "object" ? value.id : value || "")
    }
  }

  Services.HostWidgetResolver { id: resolver; bar: fakeBar }

  Services.HostWidgetResolver { id: scopedResolver; bar: scopedBar }

  function fixtureSourceDirectory(relative) {
    const resolved = String(Qt.resolvedUrl(relative))
    return decodeURIComponent(resolved.replace(/^file:\/\//, "").replace(/\/$/, ""))
  }

  Timer {
    interval: 0
    running: true
    onTriggered: {
      const first = resolver.ensureComponent("omarchy.test")
      if (!first || first.status !== Component.Ready
          || first !== resolver.componentFor("omarchy.test"))
        return root.fail("original manifest/component resolution")
      const item = first.createObject(null)
      if (!item || item.marker !== "resolver-owned")
        return root.fail("original fixture creation")
      item.destroy()
      fakePluginRegistry.pluginsChanged()
      if (resolver.ensureComponent("omarchy.test") !== first)
        return root.fail("settings-only refresh recreated the component")
      if (resolver.ensureComponent("omarchy.missing") !== null)
        return root.fail("missing manifest resolved")

      fakePluginRegistry.selectedId = "local.test"
      if (resolver.componentFor("omarchy.test") !== null)
        return root.fail("stale original survived clone selection")
      fakePluginRegistry.pluginsChanged()
      const clone = resolver.ensureComponent("omarchy.test")
      if (!clone || clone === first
          || resolver.manifestFor("omarchy.test").id !== "local.test")
        return root.fail("enabled clone or its metadata was not selected")
      const cloneItem = clone.createObject(null)
      if (!cloneItem || cloneItem.marker !== "resolver-replaced")
        return root.fail("clone component content")
      cloneItem.destroy()
      fakePluginRegistry.pluginsChanged()
      if (resolver.ensureComponent("omarchy.test") !== clone)
        return root.fail("unchanged clone refresh replaced its handle")

      // Disabling a clone makes the host choose the original again.
      fakePluginRegistry.selectedId = "omarchy.test"
      fakePluginRegistry.pluginsChanged()
      if (!resolver.ensureComponent("omarchy.test")
          || resolver.manifestFor("omarchy.test").id !== "omarchy.test")
        return root.fail("clone disable did not restore host resolution")

      // A removal race must not turn an unavailable selected clone into an
      // unauthorized original. The host can select the original afterwards.
      fakePluginRegistry.selectedId = "local.test"
      fakePluginRegistry.installedPlugins = ({
        "omarchy.test": fakePluginRegistry.installedPlugins["omarchy.test"]
      })
      fakePluginRegistry.pluginsChanged()
      if (resolver.ensureComponent("omarchy.test") !== null
          || resolver.componentFor("omarchy.test") !== null)
        return root.fail("missing selected clone fell back to the original")
      fakePluginRegistry.selectedId = ""
      if (resolver.ensureComponent("omarchy.test") !== null
          || resolver.manifestFor("omarchy.test") !== null)
        return root.fail("explicit host refusal fell back to original")

      // Older hosts without clone resolution retain direct lookup.
      fakeBar.pluginRegistry = legacyRegistry
      resolver.syncRegistry()
      if (!resolver.ensureComponent("omarchy.test"))
        return root.fail("legacy registry without clone API")

      const update = scopedResolver.embeddedComponentFor(
        "shinigami.status", "shinigami.update-center")
      const tray = scopedResolver.embeddedComponentFor(
        "shinigami.status", "omarchy.tray")
      if (!update || !tray || update.status !== Component.Ready
          || tray.status !== Component.Ready)
        return root.fail("unplaced scoped Update Center and Tray components")
      const updateItem = update.createObject(null)
      const trayItem = tray.createObject(null)
      if (!updateItem || updateItem.marker !== "embedded-update-center"
          || !trayItem || trayItem.marker !== "embedded-omarchy-tray")
        return root.fail("scoped embedded component content")
      updateItem.destroy()
      trayItem.destroy()
      if (scopedResolver.embeddedComponentFor(
          "shinigami.center", "omarchy.tray") !== null)
        return root.fail("embedded widget escaped its owner allowlist")

      scopedBar.layoutConfig = ({
        left: [{id: "shinigami.status"}, {id: "shinigami.update-center"}],
        centerBegin: [], center: [], centerEnd: [], right: [],
        tray: [{id: "omarchy.tray", enabled: false}]
      })
      if (scopedResolver.embeddedComponentFor(
          "shinigami.status", "shinigami.update-center") !== null)
        return root.fail("visible standalone Update Center was embedded twice")
      console.log("host widget resolver regression passed")
      Qt.quit()
    }
  }
}
