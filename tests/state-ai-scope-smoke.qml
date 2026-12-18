pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import "state" as StatePlugin

// Regression for the AI provider switcher: the public state write must move
// exactly widgets.G7["shinigami.ai"].aiTool. The Python runner builds a
// normalized full shell.json with a wallpaper bar entry, a wallpaper state
// group and presentation fields, then diffs the file before/after this test.
// EXPECT_REJECT=1 is used by the negative control that injects an unrelated
// presentation mutation; the state service must refuse the whole write.
ShellRoot {
  id: root
  property var document: null
  property bool attempted: false
  property bool writing: false
  property bool expectReject: Quickshell.env("EXPECT_REJECT") === "1"

  function check(value, message) {
    if (value) return
    console.error("ai-scope:", message)
    Qt.exit(1)
    throw new Error(message)
  }

  function copy(value) { return JSON.parse(JSON.stringify(value)) }

  function publish(value) {
    root.document = root.copy(value)
    fakeShell.barConfig = root.copy(root.document.bar)
    writer.setText(JSON.stringify(root.document))
  }

  QtObject {
    id: fakeShell
    readonly property string pluginId: "shinigami.state"
    property var shellConfig: ({})
    property var barConfig: ({})
    function updateEntryInline(id, entry) {
      root.check(id === pluginId && entry.id === pluginId, "foreign entry write")
      const next = root.copy(root.document)
      if (JSON.stringify(next.plugins[0]) === JSON.stringify(entry)) return false
      next.plugins[0] = entry
      root.publish(next)
      return true
    }
    function mutateShellConfig(_callback) { root.check(false, "legacy writer used"); return false }
  }

  FileView {
    id: writer
    path: Quickshell.env("XDG_CONFIG_HOME") + "/omarchy/shell.json"
    atomicWrites: true
    onLoaded: root.document = JSON.parse(text())
  }

  StatePlugin.Service {
    id: state
    omarchyPath: Quickshell.env("OMARCHY_PATH")
    shell: fakeShell
    manifest: ({id: "shinigami.state",
      version: Quickshell.env("SHINIGAMI_TEST_SUITE_VERSION"), kinds: ["service"]})
  }

  function attempt() {
    if (root.attempted || !state.ready || !root.document) return
    root.attempted = true
    const group = root.document.plugins[0].shinigami.widgets.G7
    const current = group["shinigami.ai"].aiTool
    const target = current === "opencode" ? "claude" : "opencode"
    const ok = state.setWidgetSetting("G7", "shinigami.ai", "aiTool", target)
    if (!ok) {
      if (root.expectReject) {
        console.error("ai-scope: refused as expected")
        Qt.exit(0)
        return
      }
      console.error("ai-scope: unexpected refusal")
      Qt.exit(1)
      return
    }
    root.writing = true
  }

  Timer {
    interval: 100; repeat: true; running: true
    onTriggered: {
      if (!root.attempted) {
        if (!state.ready) {
          if (root.expectReject) {
            console.error("ai-scope: refused as expected (not ready)")
            Qt.exit(0)
          }
          return
        }
        if (root.document) root.attempt()
        return
      }
      if (root.writing && !state.writePending
          && (state.writeStatus === "confirmed" || state.writeStatus === "unchanged")) {
        if (root.expectReject) {
          console.error("ai-scope: unexpected success")
          Qt.exit(1)
          return
        }
        console.error("ai-scope: confirmed")
        Qt.exit(0)
      } else if (root.writing && state.writeStatus === "idle") {
        console.error("ai-scope: write did not confirm")
        Qt.exit(1)
      }
    }
  }
}
