pragma ComponentBehavior: Bound

import QtQuick

Canvas {
  id: root

  property color tint: "white"
  readonly property url source: Qt.resolvedUrl("assets/shinigami-wordmark.png")
  readonly property url maskSource: Qt.resolvedUrl("assets/shinigami-wordmark-mask.png")
  readonly property int status: imageReady ? Image.Ready : Image.Loading
  property bool imageReady: false

  // Use a Lanczos-filtered alpha mask at bar size instead of downsampling
  // the full-resolution artwork in the scene graph.
  onAvailableChanged: {
    if (!available) return
    if (!isImageLoaded(maskSource)) loadImage(maskSource)
    // A cached load need not emit imageLoaded for this instance.
    syncImage()
  }
  onImageLoaded: syncImage()
  function syncImage() {
    imageReady = isImageLoaded(maskSource)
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
    ctx.drawImage(maskSource, (width - w) / 2, (height - h) / 2, w, h)
    ctx.globalCompositeOperation = "source-in"
    ctx.fillStyle = tint
    ctx.fillRect(0, 0, width, height)
  }
}
