import QtQuick
import Quickshell
import "status" as Status

ShellRoot {
  QtObject {
    id: tokens
    property color panelBackground: "#191716"
    property color panelBorder: "#3f3d39"
    property int panelBorderWidth: 1
    property int panelRadius: 12
    property int tileRadius: 8
    property bool shadowEnabled: false
    property color pillShadow: "#88000000"
    property color sumi: "#77716b"
    property color sumiHi: "#aaa39b"
    property color separator: "#3f3d39"
    property color fillIdle: "#241f1d"
    property color fillHover: "#382e2b"
    property color fillActive: "#493834"
    property color fillPrimaryHover: "#d78870"
  }

  QtObject {
    id: fakeBar
    property string position: "top"
    property int barSize: 35
    property string fontFamily: "monospace"
    property color foreground: "#eee9e4"
    property color urgent: "#e06c75"
    property var visualTokens: tokens
    property var activePopout: null
    function requestPopout(owner) { activePopout = owner }
    function releasePopout(owner) {
      if (activePopout === owner) activePopout = null
    }
    function targetBelongsToWindow(_target, _window) { return false }
  }

  Item { id: anchor; width: 24; height: 24 }

  QtObject {
    id: fakeOwner
    property bool trayDrawerOpen: true
    function closeTrayDrawer() { trayDrawerOpen = false }
    function closeTrayAppMenu() {}
    function trayItemName(item) { return String(item.title || "Fixture App") }
    function openTrayAppMenu(_item, _anchor) { return false }
  }

  QtObject {
    id: fakeTray
    readonly property var pinnedApp: ({
      id: "pinned-app", title: "Pinned App", menu: null, icon: ""
    })
    readonly property var drawerApp: ({
      id: "drawer-app", title: "Drawer App", menu: null, icon: ""
    })
    readonly property var hiddenApp: ({
      id: "hidden-app", title: "Hidden App", menu: null, icon: ""
    })
    property var allItems: [pinnedApp, drawerApp, hiddenApp]
    property var pinnedIds: ["pinned-app"]
    property var hiddenIds: ["hidden-app"]
    property var drawerItems: [drawerApp]
    property int drawerCount: 1
    property var pinnedItems: [pinnedApp]
    function togglePin(id) {
      let next = pinnedIds.slice()
      const index = next.indexOf(id)
      if (index >= 0) next.splice(index, 1)
      else next.push(id)
      pinnedIds = next
    }
    function toggleHide(id) {
      let next = hiddenIds.slice()
      const index = next.indexOf(id)
      if (index >= 0) next.splice(index, 1)
      else next.push(id)
      hiddenIds = next
    }
    function openTrayMenu(_item, _anchor, _mouse) { return true }
  }

  Status.TrayDrawerPanel {
    id: panel
    ownerWidget: fakeOwner
    trayBackend: fakeTray
    anchorItem: anchor
    bar: fakeBar
  }

  Timer {
    interval: 180
    running: true
    repeat: true
    onTriggered: {
      if (panel.managedItems.length !== 3
          || !panel.itemIsPinned(fakeTray.pinnedApp)
          || !panel.itemIsHidden(fakeTray.hiddenApp)) {
        console.error("tray management did not include and classify all icons")
        Qt.exit(1)
        return
      }
      if (!panel.togglePin(fakeTray.pinnedApp)
          || panel.itemIsPinned(fakeTray.pinnedApp)
          || !panel.togglePin(fakeTray.drawerApp)
          || !panel.itemIsPinned(fakeTray.drawerApp)
          || !panel.toggleHide(fakeTray.hiddenApp)
          || panel.itemIsHidden(fakeTray.hiddenApp)) {
        console.error("tray pin/hide actions did not toggle their matching item")
        Qt.exit(1)
        return
      }
      console.log("tray management smoke passed")
      stop()
      Qt.quit()
    }
  }
}
