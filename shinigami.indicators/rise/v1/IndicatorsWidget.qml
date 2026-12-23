import QtQuick
import "../components" as Shared
import "../../shinigami.state/lib/presentation" as Presentation

Item {
    id: module
    required property var root
    readonly property bool vertical: root.barVertical
    implicitWidth: !root.modIndicators ? 0 : (vertical ? 28 : Math.max(24, indicators.implicitWidth + 12))
    implicitHeight: !root.modIndicators ? 0 : (vertical ? Math.max(28, indicators.implicitHeight) : 28)
    visible: root.modIndicators

    HoverHandler { id: reveal }

    Presentation.PillSurface {
        anchors.fill: parent
        bar: module.root.bar
        settings: module.root.settings
        v1AppearanceEnabled: true
    }

    Shared.IndicatorsWidget {
        id: indicators
        objectName: "indicators-active-group"
        width: indicators.implicitWidth
        height: indicators.implicitHeight
        anchors.centerIn: parent
        root: module.root
        coordinator: module.root.omarchyIndicators
        contentColor: module.root.seal
        vertical: module.vertical
        revealInactive: reveal.hovered
    }

    Text {
        objectName: "indicators-empty-marker"
        anchors.centerIn: parent
        text: String.fromCodePoint(0xF06E9)
        textFormat: Text.PlainText
        transformOrigin: Item.Center
        rotation: 0
        font.family: module.root.mono
        font.pixelSize: 13
        color: module.root.seal
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        visible: module.root.modIndicators && !indicators.hasActive && !indicators.revealed
    }
}
