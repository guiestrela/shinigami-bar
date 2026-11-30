import QtQuick

import QtQuick.Window
import Quickshell
import "ai" as Ai

ShellRoot {
  id: root
  property int phase: 0
  property int captures: 0
  property int captureFailures: 0
  property var providerRecord: ({
    providerId: "copilot", providerName: "GitHub Copilot", ready: true
  })

  function fail(message) {
    console.error("ai-copilot-icon-smoke:", message)
    Qt.exit(1)
  }

  function descendants(item) {
    let result = []
    const children = item && item.children ? item.children : []
    for (let index = 0; index < children.length; index++) {
      result.push(children[index])
      result = result.concat(descendants(children[index]))
    }
    return result
  }

  function marks() {
    return root.descendants(widget).filter(item => "resolvedSource" in item)
  }

  function capture(name, target) {
    const directory = Quickshell.env("SHINIGAMI_TEST_RENDER_DIR")
    if (directory === "") return
    const path = directory + "/" + name
    const item = target || previewWindow.contentItem
    if (!item.grabToImage(function(result) {
      if (!result.saveToFile(path)) {
        root.captureFailures++
        console.log("COPILOT_CAPTURE_UNAVAILABLE save=" + path)
        return
      }
      root.captures++
      console.log("COPILOT_CAPTURE_PNG " + path)
    }, Qt.size(item.width, item.height))) {
      root.captureFailures++
      console.log("COPILOT_CAPTURE_UNAVAILABLE grab=" + name)
    }
  }

  function providerIconItem() {
    return root.descendants(widget).find(item =>
      item.width === widget.providerIconSlotWidth
      && item.height === widget.providerIconSlotHeight
      && "inkLeft" in item && "inkRight" in item)
  }

  QtObject {
    id: aiServiceFixture
    property string omarchyPath: Quickshell.env("SHINIGAMI_TEST_OMARCHY_PATH")
    property var providers: [root.providerRecord]
    readonly property var selectedProvider: root.providerRecord
    function usagePercent(_provider) { return 65 }
    function tooltipText() { return "GitHub Copilot · test fixture" }
    function refreshAll(_force) { return false }
    function cycleTool(_direction) { return false }
  }

  Item {
    id: fakeBar
    property bool vertical: false
    property int barSize: 35
    property string position: "top"
    property string fontFamily: "monospace"
    property color foreground: "#f0f0f0"
    property color barForeground: foreground
    property color background: "#111111"
    property color urgent: "#e45b86"
    property color contrastInk: "#f2f2f2"
    property color customFillColor: "#361524"
    property bool customFillEnabled: false
    property bool v2ShellMode: false
    property bool foregroundAnimationEnabled: false
    function widgetHasFill(_settings) { return customFillEnabled }
    function widgetContentColor(_settings, fallback) {
      return customFillEnabled ? contrastInk : fallback
    }
    function registerClickTarget(_target) {}
    function unregisterClickTarget(_target) {}
    function showTooltip(_target, _text) {}
    function hideTooltip(_target) {}
    property var visualTokens: ({
      shellStyle: "shinigami",
      slotHeight: 28,
      pillHeight: 24,
      pillRadius: 12,
      pillPaddingX: 9,
      pill: "#282828",
      pillBorder: "#555555",
      pillBorderWidth: 1,
      pillShadow: "#000000",
      shadowEnabled: false,
      compactGap: 5,
      labelSize: 12,
      ink: fakeBar.foreground,
      seal: fakeBar.urgent,
      v2Shell: fakeBar.v2ShellMode,
      widgetHasFill: fakeBar.widgetHasFill,
      widgetContentColor: fakeBar.widgetContentColor
    })
  }

  Window {
    id: previewWindow
    visible: true
    width: 260
    height: 100
    color: fakeBar.background


    Ai.BarWidget {
      id: widget
      anchors.centerIn: parent
      width: implicitWidth
      height: implicitHeight
      bar: fakeBar
      settings: ({})
      aiServiceOverride: aiServiceFixture
    }
  }

  Timer {
    interval: 80
    repeat: true
    running: true
    onTriggered: {
      const sources = root.marks().map(mark => String(mark.resolvedSource))
      if (root.phase === 0) {
        if (sources.length !== 2 || sources.some(source => source === "")) return
        const bundled = String(widget.markCandidates[0] || "")
        const darkFallback = String(widget.markCandidates[1] || "")
        if (widget.providerId !== "copilot"
            || !bundled.endsWith("/ai/assets/copilot-white.svg")
            || sources.some(source => source !== bundled)
            || !darkFallback.endsWith("/copilot.svg"))
          return root.fail("Copilot must resolve its bundled white mark first and retain the hosted dark fallback")
        const fallback = root.descendants(widget).filter(item =>
          "text" in item && item.text === "smart_toy")
        console.log("COPILOT_DARK_STATE providerId=" + widget.providerId
          + " usage=" + widget.usagePercent + " stepped=" + widget.steppedPercent
          + " fallbackCount=" + fallback.length + " fallbackVisible="
          + fallback.map(item => item.visible).join("|"))
        if (widget.providerId !== "copilot" || widget.usagePercent !== 65
            || widget.steppedPercent !== 65 || fallback.length !== 2
            || fallback.some(item => item.visible))
          return root.fail("Copilot provider/icon fallback state differs from fixture")
        console.log("COPILOT_DARK source=" + sources.join("|")
          + " candidates=" + widget.markCandidates.join("|")
          + " baseTint=" + widget.baseIconColor + "/" + widget.baseIconOpacity
          + " usageTint=" + widget.usageIconColor
          + " usagePercent=" + widget.steppedPercent + " fillActive="
          + widget.customFillActive + " geometry=" + widget.providerGlyphWidth
          + "x" + widget.providerGlyphHeight)
        const iconItem = root.providerIconItem()
        const iconPosition = iconItem.mapToItem(previewWindow.contentItem, 0, 0)
        console.log("COPILOT_DARK_ICON_GEOMETRY " + iconPosition.x + ","
          + iconPosition.y + " " + iconItem.width + "x" + iconItem.height
          + " visible=" + iconItem.visible)
        root.capture("copilot-dark.png")
        root.capture("copilot-dark-icon.png", iconItem)

        root.phase = 1
        fakeBar.background = "#ffffff"
        fakeBar.foreground = "#171717"
        fakeBar.barForeground = fakeBar.foreground
        previewWindow.color = fakeBar.background
        return
      }
      if (root.phase === 1) {
        if (sources.length !== 2 || sources.some(source => source === "")) return
        const bundled = String(widget.markCandidates[0] || "")
        const lightFallback = String(widget.markCandidates[1] || "")
        if (!bundled.endsWith("/ai/assets/copilot-white.svg")
            || sources.some(source => source !== bundled)
            || !lightFallback.endsWith("/copilot-light.svg"))
          return root.fail("Copilot light-surface candidates lost the bundled-first order or hosted fallback")
        console.log("COPILOT_LIGHT source=" + sources.join("|")
          + " baseTint=" + widget.baseIconColor + "/" + widget.baseIconOpacity
          + " usageTint=" + widget.usageIconColor)
        root.capture("copilot-light.png")
        root.capture("copilot-light-icon.png", root.providerIconItem())
        root.phase = 2
        fakeBar.customFillEnabled = true
        fakeBar.contrastInk = "#f2f2f2"
        return
      }
      if (root.phase === 2) {
        if (!widget.customFillActive || sources.length !== 2
            || sources.some(source => source !== String(widget.markCandidates[0]))
            || !Qt.colorEqual(widget.baseIconColor,
              widget.usageIconColor))
          return root.fail("custom-fill Copilot layers lost contrast/tint parity")
        console.log("COPILOT_CUSTOM_FILL source=" + sources.join("|")
          + " baseTint=" + widget.baseIconColor + "/" + widget.baseIconOpacity
          + " usageTint=" + widget.usageIconColor)
        root.capture("copilot-custom-fill.png")
        root.capture("copilot-custom-fill-icon.png", root.providerIconItem())
        root.phase = 3
        root.providerRecord = {
          providerId: "codex", providerName: "OpenAI Codex", ready: true
        }
        return
      }
      if (root.phase === 3) {
        if (widget.providerId !== "codex") return
        if (sources.length !== 2 || sources.some(source => source === "")) return
        const codexAsset = String(widget.markCandidates[0] || "")
        if (!codexAsset.endsWith("/ai/assets/codex.svg")
            || sources.some(source => source !== codexAsset)
            || widget.markCandidates.some(candidate =>
              String(candidate).endsWith("/copilot-white.svg")))
          return root.fail("Copilot artwork leaked into the Codex provider")
        console.log("COPILOT_OTHER_PROVIDER codex=" + sources.join("|"))
        root.phase = 4
        return
      }
      if (root.phase === 4) {
        console.log("ai Copilot source/tint smoke passed captures="
          + root.captures + " captureFailures=" + root.captureFailures)
        stop()
        Qt.quit()
      }
    }
  }
}
