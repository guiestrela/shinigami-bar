pragma Singleton
import QtQuick

QtObject {
  readonly property var font: ({
    family: "Sans Serif", body: 12, bodySmall: 11, caption: 10, subtitle: 13
  })
  readonly property var bar: ({ iconFont: 12, iconCanvas: 16, iconSize: 12,
    iconSlot: 16, sizeHorizontal: 35 })
  readonly property var easeOut: [0.25, 0.46, 0.45, 0.94]
  function space(value) { return Number(value) }
  function spaceReal(value) { return Number(value) }
  function duration(value) { return Number(value) }
}
