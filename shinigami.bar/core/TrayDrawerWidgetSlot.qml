pragma ComponentBehavior: Bound

import QtQuick

Item {
  id: root

  required property var bar
  required property var entry
  property string screenName: ""
  property real availableWidth: 0
  readonly property real slotHeight: slot.implicitHeight

  implicitWidth: availableWidth
  implicitHeight: Math.max(30, slotHeight)
  width: implicitWidth
  height: implicitHeight

  WidgetSlot {
    id: slot
    bar: root.bar
    entry: root.entry
    // Keep popouts aligned to the tray drawer's right edge while WidgetSlot
    // retains the entry's native tray coordinate for ownership and routing.
    region: "right"
    screenName: root.screenName
    availableWidth: root.availableWidth
    horizontalHostHeight: 30
    anchors.verticalCenter: parent.verticalCenter
  }
}
