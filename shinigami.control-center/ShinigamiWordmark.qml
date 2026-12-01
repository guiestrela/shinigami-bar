pragma ComponentBehavior: Bound

import QtQuick

Canvas {
  id: root

  property color tint: "white"
  readonly property url source: Qt.resolvedUrl("assets/shinigami-wordmark.png")
  readonly property int status: imageReady ? Image.Ready : Image.Loading
  property bool imageReady: false

  // Composite the original alpha mask without requiring a GPU shader.
  onAvailableChanged: {
    if (!available) return
    if (isImageLoaded(source)) requestPaint()
    else loadImage(source)
  }
  onImageLoaded: {
    imageReady = isImageLoaded(source)
    requestPaint()
  }
  onTintChanged: requestPaint()
  onWidthChanged: requestPaint()
  onHeightChanged: requestPaint()
  onPaint: {
    const ctx = getContext("2d")
    ctx.reset()
    if (!imageReady || width <= 0 || height <= 0) return
    const h = Math.min(height, width / 3)
    const w = h * 3
    ctx.drawImage(source, (width - w) / 2, (height - h) / 2, w, h)
    ctx.globalCompositeOperation = "source-in"
    ctx.fillStyle = tint
    ctx.fillRect(0, 0, width, height)
  }
}
