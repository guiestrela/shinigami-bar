import QtQuick
import QtQuick.Window
import Quickshell
import "center" as Center

ShellRoot {
  id: root

  property int phase: 0

  function fail(message) {
    console.error("calendar-agenda-refresh-smoke:", message)
    Qt.exit(1)
  }

  function findObject(item, predicate) {
    if (!item) return null
    if (predicate(item)) return item
    const children = item.children || []
    for (let index = 0; index < children.length; index++) {
      const found = findObject(children[index], predicate)
      if (found) return found
    }
    return null
  }

  function findRefreshButton() {
    return findObject(calendar, item => "tooltipText" in item
      && item.tooltipText === "Refresh agenda")
  }

  function findGoogleAction() {
    const label = findObject(calendar, item => "text" in item
      && item.text === "Connect Google")
    return label ? label.parent : null
  }

  QtObject {
    id: fakeBar
    property string position: "top"
    property color foreground: "#eeeeee"
    property color urgent: "#d75f5f"
    property string fontFamily: "monospace"
    property int barSize: 35
    property bool vertical: false
    property var shell: null
    property var commands: []
    function run(command) { commands = commands.concat([String(command)]) }
  }

  QtObject {
    id: clockFixture
    property date date: new Date(2026, 10, 30, 12, 0, 0)
  }

  QtObject {
    id: ownerFixture
    property bool opened: false
    function close() { opened = false }
    function switchPanel(_direction) {}
  }

  Window {
    id: testWindow
    visible: true
    width: 420
    height: 500
    color: "#0e0e15"

    Item {
      id: anchor
      width: 1
      height: 1
      x: 2
      y: 2
    }

    Center.CalendarPanel {
      id: calendar
      anchors.centerIn: parent
      anchorItem: anchor
      bar: fakeBar
      ownerWidget: ownerFixture
      clockService: clockFixture
    }
  }

  Timer {
    id: checkTimer
    interval: 50
    repeat: true
    running: true
    onTriggered: {
      if (root.phase === 0) {
        if (calendar.agendaReader.running)
          return root.fail("calendar unexpectedly launched an agenda process while closed")
        ownerFixture.opened = true
        root.phase = 1
        return
      }

      const action = root.findRefreshButton()
      if (!action)
        return root.fail("actual CalendarPanel agenda button was not found")
      if (root.phase === 1 && calendar.agendaReader.running) return
      const googleAction = root.findGoogleAction()
      const googleMouse = googleAction ? root.findObject(googleAction,
        item => "hoverEnabled" in item && item.hoverEnabled === true
          && "cursorShape" in item) : null
      if (!googleAction || !googleMouse || !googleMouse.enabled
          || !googleAction.activeFocusOnTab || googleAction.border.width !== 1)
        return root.fail("Connect Google is not visibly interactive and keyboard reachable")
      const mouse = root.findObject(action, item => "hoverEnabled" in item
        && item.hoverEnabled === true && "cursorShape" in item)
      if (!mouse || action.tooltipText !== "Refresh agenda"
          || action.width !== 24 || action.height !== 24
          || Math.abs(action.x + action.width - action.parent.width) > 0.1
          || action.y !== 0 || mouse.width !== action.width
          || mouse.height !== action.height
          || mouse.cursorShape !== Qt.PointingHandCursor)
        return root.fail("agenda button position, hover, or hit area changed")

      if (root.phase === 1) {
        if (!action.enabled || !mouse.enabled
            || !("iconName" in action) || action.iconName !== "refresh"
            || action.iconText !== "")
          return root.fail("agenda action is missing the Material Symbols Sharp refresh glyph")
        const glyph = root.findObject(action, item => "fill" in item
          && item.font.family === "Material Symbols Sharp")
        const pending = root.findObject(action, item => "renderType" in item
          && item.renderType === Text.NativeRendering)
        if (!glyph || glyph.font.family !== "Material Symbols Sharp"
            || glyph.font.pixelSize !== 16 || glyph.fill !== 0
            || !pending || pending.text !== "" || pending.visible)
          return root.fail("refresh glyph or idle/pending display state is incorrect")
        console.log("CALENDAR_REFRESH_GEOMETRY action=" + action.width + "x"
          + action.height + " x=" + action.x + " right="
          + (action.x + action.width) + "/" + action.parent.width
          + " hit=" + mouse.width + "x" + mouse.height
          + " glyph=" + glyph.text + " family=" + glyph.font.family
          + " size=" + glyph.font.pixelSize + " pendingVisible=" + pending.visible)
        mouse.clicked(null)
        root.phase = 2
        return
      }

      if (root.phase === 2) {
        if (!calendar.agendaReader.running) return
        const pending = root.findObject(action, item => "renderType" in item
          && item.renderType === Text.NativeRendering)
        const glyph = root.findObject(action, item => "fill" in item
          && item.font.family === "Material Symbols Sharp")
        if (!pending || pending.text !== "…" || !pending.visible
            || !glyph || glyph.text !== "" || glyph.visible || action.enabled)
          return root.fail("pending ellipsis/disabled action state was not preserved")
        console.log("CALENDAR_REFRESH_PENDING ellipsisVisible=" + pending.visible
          + " refreshVisible=" + glyph.visible + " actionEnabled=" + action.enabled)
        root.phase = 3
        return
      }

      if (root.phase === 3) {
        if (calendar.loadedMonth !== calendar.monthStart) return
        if (calendar.agendaMessage !== "" || calendar.agendaEvents.length !== 0)
          return root.fail("inert agenda completion failed")
        googleMouse.clicked(null)
        if (fakeBar.commands.length !== 1
            || !fakeBar.commands[0].startsWith("omarchy-launch-terminal bash -lc '")
            || fakeBar.commands[0].indexOf("connect google --hosted=false") < 0
            || ownerFixture.opened)
          return root.fail("Connect Google did not launch its guarded OAuth command: "
            + JSON.stringify(fakeBar.commands))
        console.log("CALENDAR_AGENDA_REFRESH_PASS month=" + calendar.loadedMonth
          + " agendaEvents=" + calendar.agendaEvents.length + " googleOAuth=launched"
          + " stubLog=" + Quickshell.env("CALENDAR_AGENDA_STUB_LOG"))
        checkTimer.stop()
        Qt.quit()
      }
    }
  }
}
