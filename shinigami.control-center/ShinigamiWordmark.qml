pragma ComponentBehavior: Bound

import QtQuick

Item {
  id: root

  property color tint: "white"
  readonly property url source: Qt.resolvedUrl("assets/shinigami-wordmark.png")
  readonly property int status: image.status

  FlatTintedImage {
    id: image
    anchors.fill: parent
    source: root.source
    tint: root.tint
  }
}
