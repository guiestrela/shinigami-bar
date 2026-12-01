pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import Quickshell
import "control" as Control

ShellRoot {
  id: root

  property int ticks: 0
  property string capturePath: ""
  property bool captureStarted: false
  property bool captureComplete: false

  function fail(message) {
    console.error("wordmark-preview-smoke:", message)
    Qt.exit(1)
  }

  function findObjectByName(item, expectedName) {
    if (!item) return null
    if (item.objectName === expectedName) return item
    const children = item.children || []
    for (let index = 0; index < children.length; index++) {
      const found = root.findObjectByName(children[index], expectedName)
      if (found) return found
    }
    return null
  }

  function descendants(item) {
    let result = []
    const children = item && item.children ? item.children : []
    for (let index = 0; index < children.length; index++) {
      result.push(children[index])
      result = result.concat(root.descendants(children[index]))
    }
    return result
  }

  function finish() {
    console.log("WORDMARK_PREVIEW_SMOKE_PASS")
    Qt.quit()
  }

  Window {
    id: previewWindow
    visible: true
    width: 184
    height: 42
    color: "#151515"

    Rectangle {
      anchors.fill: parent
      color: "#151515"
    }

    Control.WordmarkPreview {
      id: shinigamiPreview
      objectName: "logo-preview-shinigami"
      x: 19
      y: 12
      width: 54
      height: 18
      value: "shinigami"
      foreground: "#eeeeee"
      accent: Quickshell.env("SHINIGAMI_WORDMARK_ACCENT") || "#d93662"
      fontFamily: "monospace"
    }
  }

  Control.WordmarkPreview {
    id: archProbe
    visible: false
    value: "arch"
    width: 110
    height: 24
    foreground: "white"
    fontFamily: "monospace"
  }

  Control.WordmarkPreview {
    id: omacomProbe
    visible: false
    value: "omacom"
    width: 110
    height: 24
    foreground: "white"
    fontFamily: "monospace"
  }

  Control.WordmarkPreview {
    id: hyprlandProbe
    visible: false
    value: "hyprland"
    width: 110
    height: 24
    foreground: "white"
    fontFamily: "monospace"
  }

  Component {
    id: lateMark
    Control.WordmarkPreview { value: "shinigami"; accent: "#d93662"; width: 54; height: 18 }
  }
  property var secondMark: null

  Timer {
    interval: 50
    repeat: true
    running: true
    onTriggered: {
      root.ticks++
      const mark = root.findObjectByName(shinigamiPreview,
        "control-center-shinigami-wordmark")
      if (!mark)
        return root.fail("Control Center Shinigami preview image node is missing")
      const asset = String(mark.source || "")
      if (!shinigamiPreview.shinigamiWordmark
          || !asset.endsWith("/assets/shinigami-wordmark.png")
          || mark.visible !== true
          || mark.width !== 54 || mark.height !== 18
          || Math.abs(mark.width / mark.height - 3) > 0.001)
        return root.fail("Shinigami preview lost the supplied 3:1 art or exact 54x18 size")
      if (!archProbe.archWordmark || archProbe.shinigamiWordmark
          || !String(archProbe.imageSource).endsWith("/assets/bob2.png")
          || !String(omacomProbe.imageSource).endsWith("/assets/omacom-text.png")
          || !String(hyprlandProbe.imageSource).endsWith("/assets/bob3.png"))
        return root.fail("other wordmark preview selection/source changed")

      if (mark.status !== Image.Ready) {
        if (root.ticks < 60) return
        return root.fail("supplied Shinigami PNG did not decode in the actual QML preview")
      }
      if (!root.secondMark) {
        root.secondMark = lateMark.createObject(previewWindow.contentItem, { x: 111, y: 12 })
        root.ticks = 0
        return
      }
      if (root.ticks < 8) return
      const secondImage = root.findObjectByName(root.secondMark,
        "control-center-shinigami-wordmark")
      if (!secondImage || secondImage.status !== Image.Ready)
        return root.fail("late Shinigami preview never became ready with a cached mask")
      console.log("WORDMARK_PREVIEW_IMAGE_READY source=" + asset
        + " decoded=" + mark.status + " size=" + mark.width + "x" + mark.height
        + " aspect=" + (mark.width / mark.height))

      if (root.capturePath !== "" && !root.captureStarted) {
        root.captureStarted = true
        if (!previewWindow.contentItem.grabToImage(function(result) {
          if (result.saveToFile(root.capturePath))
            console.log("WORDMARK_PREVIEW_CAPTURE=" + root.capturePath)
          else
            console.log("WORDMARK_PREVIEW_CAPTURE_UNAVAILABLE=save-failed")
          root.captureComplete = true
        }, Qt.size(previewWindow.width, previewWindow.height))) {
          console.log("WORDMARK_PREVIEW_CAPTURE_UNAVAILABLE=grab-rejected")
          root.captureComplete = true
        }
        return
      }
      if (root.capturePath !== "" && !root.captureComplete) {
        if (root.ticks < 100) return
        console.log("WORDMARK_PREVIEW_CAPTURE_UNAVAILABLE=timed-out")
      }
      root.finish()
    }
  }

  Component.onCompleted:
    root.capturePath = Quickshell.env("SHINIGAMI_WORDMARK_CAPTURE")
}
