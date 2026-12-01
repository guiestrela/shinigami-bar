pragma Singleton
import QtQuick

QtObject {
  readonly property color background: "#111111"
  readonly property color foreground: "#eeeeee"
  readonly property color accent: "#d64a71"
  readonly property color muted: "#999999"
  readonly property var bar: ({ active: "#d64a71" })
}
