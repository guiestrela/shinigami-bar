pragma ComponentBehavior: Bound

import QtQuick

Canvas {
  id: root

  required property real size
  required property color ink
  readonly property url source: Qt.resolvedUrl("assets/shinigami-shell-transparente.svg")

  width: size
  height: size
  renderTarget: Canvas.Image

  // Rasterize the SVG at its display size so fine lines survive at bar scale.
  function loadGlyph() {
    if (!available || size <= 0) return
    unloadImage(source)
    loadImage(source, Qt.size(size, size))
    requestPaint()
  }

  onInkChanged: requestPaint()
  onImageLoaded: requestPaint()
  onAvailableChanged: loadGlyph()
  onSizeChanged: loadGlyph()

  onPaint: {
    const ctx = getContext("2d")
    ctx.reset()
    ctx.clearRect(0, 0, width, height)
    if (!isImageLoaded(source)) return
    ctx.drawImage(source, 0, 0, width, height)
    // Reinforce partially covered pixels without widening the silhouette.
    if (size <= 22) ctx.drawImage(source, 0, 0, width, height)
    ctx.globalCompositeOperation = "source-in"
    ctx.fillStyle = ink
    ctx.fillRect(0, 0, width, height)
  }
}
