pragma ComponentBehavior: Bound

import QtQuick

Item {
  id: root

  property string value: "shinigami"
  property color foreground: "white"
  property string fontFamily: "monospace"

  readonly property bool shinigamiWordmark: value === "shinigami"
  readonly property bool archWordmark: value === "arch"
  readonly property url imageSource: value === "shinigami"
    ? Qt.resolvedUrl("assets/shinigami-wordmark.png")
    : value === "hyprland"
      ? Qt.resolvedUrl("assets/bob3.png")
      : value === "omacom"
        ? Qt.resolvedUrl("assets/omacom-text.png")
        : Qt.resolvedUrl("assets/bob2.png")
  readonly property real imageAspect: value === "shinigami" ? 3
    : value === "hyprland" ? 948 / 154
      : value === "omacom" ? 550 / 112 : 656 / 192

  implicitWidth: 110
  implicitHeight: 24
  clip: true

  Item {
    visible: root.archWordmark
    anchors.centerIn: parent
    width: Math.min(parent.width, 100)
    height: 19

    Row {
      anchors.centerIn: parent
      height: 15
      spacing: 3

      Text {
        anchors.verticalCenter: parent.verticalCenter
        text: ""
        color: root.foreground
        renderType: Text.QtRendering
        font.family: root.fontFamily
        font.pixelSize: 13
      }

      FlatTintedImage {
        anchors.verticalCenter: parent.verticalCenter
        width: Math.round(height * 605 / 231)
        height: 11
        source: Qt.resolvedUrl("assets/arch-header-arch.png")
        tint: root.foreground
      }

      FlatTintedImage {
        anchors.verticalCenter: parent.verticalCenter
        width: Math.round(height * 549 / 230)
        height: 11
        source: Qt.resolvedUrl("assets/arch-header-linux.png")
        tint: root.foreground
      }
    }
  }

  Image {
    objectName: "control-center-shinigami-wordmark"
    visible: root.shinigamiWordmark
    anchors.centerIn: parent
    width: Math.round(Math.min(18, parent.height,
      parent.width / root.imageAspect) * root.imageAspect)
    height: width / root.imageAspect
    source: visible ? root.imageSource : ""
    fillMode: Image.PreserveAspectFit
    mipmap: true
    smooth: true
  }

  FlatTintedImage {
    visible: !root.shinigamiWordmark && !root.archWordmark
    anchors.centerIn: parent
    width: Math.min(parent.width, Math.round(height * root.imageAspect))
    height: root.value === "hyprland" ? 12
      : root.value === "omacom" ? 14 : 18
    source: root.imageSource
    tint: root.foreground
  }
}
