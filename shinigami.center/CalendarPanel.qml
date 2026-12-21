pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import qs.Ui as Ui
import "CalendarModel.js" as CalendarModel
import "../shinigami.state/lib/presentation" as Presentation

ShinigamiPanel {
  id: panel

  required property var ownerWidget
  required property var clockService
  property int monthOffset: 0
  property int selectedDay: 0
  readonly property date displayDate: clockService ? clockService.date : new Date()
  readonly property var calendarCells: CalendarModel.cells(displayDate, monthOffset)
  readonly property string monthName: CalendarModel.monthName(displayDate, monthOffset)
  readonly property string calendarYear: CalendarModel.year(displayDate, monthOffset)
  readonly property int renderedDayCount: dayRepeater.count
  readonly property date displayedMonth: CalendarModel.monthDate(displayDate, monthOffset)
  readonly property string monthStart: CalendarModel.dayKey(displayedMonth)
  readonly property string agendaDay: CalendarModel.dayKey(
    new Date(displayedMonth.getFullYear(), displayedMonth.getMonth(),
      selectedDay || displayDate.getDate()))
  readonly property var agendaEvents: loadedMonth === monthStart
    ? CalendarModel.eventsOn(events, agendaDay) : []
  property var events: []
  property string loadedMonth: ""
  property string agendaMessage: ""
  readonly property var stateService: bar && bar.shell
    && typeof bar.shell.serviceFor === "function"
    ? bar.shell.serviceFor("shinigami.state") : null
  readonly property color deepInk: stateService
    && typeof stateService.paletteColor === "function"
    ? stateService.paletteColor("color07") : controlForeground

  owner: ownerWidget
  open: ownerWidget.opened
  focusTarget: keyCatcher
  centerOnBar: true
  padding: 12
  contentWidth: fittedContentWidth(280)
  contentHeight: fittedContentHeight(content.implicitHeight)

  function previousMonth() {
    monthOffset--
  }
  function nextMonth() {
    monthOffset++
  }
  function resetToToday() {
    monthOffset = 0
    selectedDay = 0
  }

  function shellQuote(value) {
    return "'" + String(value || "").replace(/'/g, "'\\''") + "'"
  }

  function connectGoogleCalendar() {
    if (!bar || typeof bar.run !== "function") return false
    const dataHome = Quickshell.env("XDG_DATA_HOME")
      || Quickshell.env("HOME") + "/.local/share"
    const binDir = dataHome + "/io.github.guiestrela.omarchy-google-calendar-clock/bin"
    const executable = binDir + "/caldir"
    const invocation = "if [[ -x " + shellQuote(executable) + " ]]; then "
      + "PATH=" + shellQuote(binDir) + ":$PATH " + shellQuote(executable)
      + " connect google --hosted=false; else echo "
      + shellQuote("Caldir is missing. Re-run the Shinigami install command.")
      + "; read -r -p 'Press Enter to close this terminal…' _; fi"
    // Omarchy's launcher executes a program plus argv; it does not evaluate
    // shell syntax itself. Hand the guarded command to an explicit shell.
    bar.run("omarchy-launch-terminal bash -lc " + shellQuote(invocation))
    ownerWidget.close()
    return true
  }

  function refreshAgenda() {
    if (!open || agendaProcess.running) return
    agendaMessage = ""
    const dataHome = Quickshell.env("XDG_DATA_HOME") || Quickshell.env("HOME") + "/.local/share"
    const executable = dataHome + "/io.github.guiestrela.omarchy-google-calendar-clock/bin/caldir"
    const monthEnd = CalendarModel.dayKey(new Date(displayedMonth.getFullYear(),
      displayedMonth.getMonth() + 1, 0))
    agendaProcess.requestedMonth = monthStart
    agendaProcess.exec(["bash", "-c",
      'set -o pipefail; if [[ ! -x "$1" ]]; then shift; set -- caldir "$@"; fi; timeout 5s "$@" | head -c 1048577',
      "calendar-agenda", executable, "--json", "events", "--from", monthStart, "--to", monthEnd])
  }

  Component.onCompleted: {
    resetToToday()
    refreshAgenda()
  }
  onMonthStartChanged: if (open) refreshAgenda()
  onOpenChanged: if (open) refreshAgenda()

  property Process agendaReader: Process {
    id: agendaProcess
    property string requestedMonth: ""
    stdout: StdioCollector { id: agendaOutput; waitForEnd: true }
    onExited: function(code) {
      if (requestedMonth !== panel.monthStart) {
        Qt.callLater(panel.refreshAgenda)
        return
      }
      let result = null
      if (code === 0 && agendaOutput.text.length <= 1048576) {
        try { result = JSON.parse(agendaOutput.text) } catch (error) {}
      }
      panel.loadedMonth = requestedMonth
      panel.events = Array.isArray(result) ? result.filter(function(event) {
        return event && typeof event.start === "string" && typeof event.title === "string"
      }) : []
      panel.agendaMessage = Array.isArray(result) ? "" : "Calendar data is unavailable"
    }
  }

  Ui.PanelKeyCatcher {
    id: keyCatcher
    anchors.fill: parent
    onCloseRequested: ownerWidget.close()
    onMoveRequested: function(dx, _dy) {
      if (dx < 0) panel.previousMonth()
      else if (dx > 0) panel.nextMonth()
    }
    onTabRequested: function(direction) {
      panel.ownerWidget.switchPanel(direction)
    }

    Column {
      id: content
      width: parent.width
      spacing: 10

      Item {
        width: parent.width
        height: 24

        CalendarAction {
          anchors.left: parent.left
          anchors.verticalCenter: parent.verticalCenter
          iconText: "‹"
          tooltipText: "Previous month"
          onClicked: panel.previousMonth()
        }

        Presentation.PanelHeading {
          anchors.centerIn: parent
          reserveLayoutWidth: true
          layoutFont: Qt.font({family: font.family, pixelSize: 12,
            weight: Font.Medium, letterSpacing: 2})
          text: panel.monthName + "  " + panel.calendarYear
          color: monthMouse.containsMouse && panel.monthOffset !== 0
            ? panel.controlAccent : panel.controlForeground
          font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family

          MouseArea {
            id: monthMouse
            anchors.fill: parent
            anchors.margins: -6
            hoverEnabled: true
            enabled: panel.monthOffset !== 0
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: panel.resetToToday()
          }
        }

        CalendarAction {
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          iconText: "›"
          tooltipText: "Next month"
          onClicked: panel.nextMonth()
        }
      }

      Rectangle {
        width: parent.width
        height: 1
        color: panel.dividerColor
      }

      Row {
        width: parent.width

        Repeater {
          model: ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]

          delegate: Item {
            required property string modelData
            required property int index
            width: content.width / 7
            height: 20

            Text {
              anchors.centerIn: parent
              text: modelData
              color: index >= 5 ? panel.controlAccent : panel.deepInk
              opacity: index >= 5 ? 0.85 : 0.7
              font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
              font.pixelSize: 10
              font.letterSpacing: 2
              renderType: Text.NativeRendering
            }
          }
        }
      }

      Grid {
        columns: 7
        rowSpacing: 2
        columnSpacing: 0
        width: parent.width

        Repeater {
          id: dayRepeater
          model: panel.calendarCells

          delegate: Item {
            id: dayCell
            required property var modelData
            required property int index
            readonly property bool hasDay: modelData.day > 0
            readonly property bool today: modelData.today === true
            readonly property bool selected: hasDay && !today
              && panel.monthOffset === 0 && panel.selectedDay === modelData.day
            readonly property string dateKey: hasDay ? CalendarModel.dayKey(new Date(
              panel.displayedMonth.getFullYear(), panel.displayedMonth.getMonth(), modelData.day)) : ""
            readonly property bool weekend: index % 7 >= 5
            width: content.width / 7
            height: 28

            Rectangle {
              anchors.centerIn: parent
              width: 24
              height: width
              radius: 12
              visible: dayCell.today
              color: panel.controlAccent
            }

            Rectangle {
              anchors.centerIn: parent
              width: 24
              height: width
              radius: 12
              visible: dayCell.selected
              color: "transparent"
              border.width: 1
              border.color: panel.controlAccent
            }

            Text {
              anchors.centerIn: parent
              text: dayCell.hasDay ? dayCell.modelData.day : ""
              color: dayCell.today
                ? panel.controlAccent.hsvValue < 0.5
                  ? panel.controlForeground : Commons.Color.background
                : dayCell.weekend ? panel.controlAccent : panel.controlForeground
              opacity: dayCell.hasDay ? 1 : 0.35
              font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
              font.pixelSize: 12
              font.weight: dayCell.today ? Font.Medium : Font.Light
              renderType: Text.NativeRendering
            }

            Rectangle {
              anchors.bottom: parent.bottom
              anchors.bottomMargin: 1
              anchors.horizontalCenter: parent.horizontalCenter
              width: 4
              height: width
              radius: width / 2
              color: dayCell.today ? panel.renderedSurfaceColor : panel.controlAccent
              visible: dayCell.hasDay && panel.loadedMonth === panel.monthStart
                && CalendarModel.eventsOn(panel.events, dayCell.dateKey).length > 0
            }

            MouseArea {
              anchors.fill: parent
              enabled: dayCell.hasDay
              cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
              onClicked: panel.selectedDay = dayCell.modelData.day
            }
          }
        }
      }

      Rectangle { width: parent.width; height: 1; color: panel.dividerColor }

      Item {
        width: parent.width
        height: 18

        Text {
          anchors.left: parent.left
          anchors.verticalCenter: parent.verticalCenter
          text: "AGENDA · " + panel.agendaDay
          color: panel.controlMutedHigh
          font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
          font.pixelSize: 9
          font.letterSpacing: 0.5
          renderType: Text.NativeRendering
        }

        CalendarAction {
          id: refreshAgendaAction
          anchors.right: parent.right
          iconText: agendaProcess.running ? "…" : ""
          iconName: agendaProcess.running ? "" : "refresh"
          tooltipText: "Refresh agenda"
          enabled: !agendaProcess.running
          onClicked: panel.refreshAgenda()
        }
      }

      Column {
        width: parent.width
        spacing: 4

        Repeater {
          model: panel.agendaEvents.slice(0, 4)
          delegate: Row {
            id: agendaRow
            required property var modelData
            width: parent.width
            height: 18
            spacing: 6

            Rectangle {
              anchors.verticalCenter: parent.verticalCenter
              width: 3
              height: 12
              radius: 2
              color: CalendarModel.calendarColor(agendaRow.modelData)
                || panel.controlAccent
            }

            Text {
              width: 46
              height: parent.height
              verticalAlignment: Text.AlignVCenter
              text: agendaRow.modelData.all_day ? "ALL DAY"
                : String(agendaRow.modelData.start || "").slice(11, 16)
              color: panel.controlAccent
              font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
              font.pixelSize: 8
            }

            Text {
              width: agendaRow.width - 88
              height: parent.height
              verticalAlignment: Text.AlignVCenter
              text: String(agendaRow.modelData.title || "Untitled event")
              textFormat: Text.PlainText
              elide: Text.ElideRight
              color: panel.controlForeground
              font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
              font.pixelSize: 9
            }
          }
        }

        Text {
          width: parent.width
          visible: panel.agendaEvents.length === 0
          text: agendaProcess.running ? "Loading agenda…"
            : panel.agendaMessage || "No events for this day"
          color: panel.controlMutedHigh
          font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
          font.pixelSize: 9
        }
      }

      Item {
        width: parent.width
        height: 22

        Rectangle {
          id: connectGoogleAction
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          width: 90
          height: 22
          radius: panel.controlRadius
          readonly property bool highlighted: connectGoogleMouse.containsMouse || activeFocus
          color: highlighted
            ? panel.controlHoverFillColor : "transparent"
          border.width: panel.controlBorderWidth
          border.color: highlighted ? panel.controlAccent : panel.controlBorderColor
          activeFocusOnTab: true

          Accessible.role: Accessible.Button
          Accessible.name: "Connect Google Calendar; opens direct Google OAuth setup in a terminal"
          Accessible.onPressAction: panel.connectGoogleCalendar()

          Keys.onReturnPressed: function(event) {
            panel.connectGoogleCalendar()
            event.accepted = true
          }
          Keys.onEnterPressed: function(event) {
            panel.connectGoogleCalendar()
            event.accepted = true
          }
          Keys.onSpacePressed: function(event) {
            panel.connectGoogleCalendar()
            event.accepted = true
          }

          Text {
            anchors.centerIn: parent
            text: "Connect Google"
            color: connectGoogleAction.highlighted
              ? panel.controlAccent : panel.controlForeground
            font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
            font.pixelSize: 9
            renderType: Text.NativeRendering
          }

          MouseArea {
            id: connectGoogleMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.connectGoogleCalendar()
          }

          Presentation.ShinigamiPillToolTip {
            panel: panel
            visible: panel.shellStyle !== "shinigami" && connectGoogleMouse.containsMouse
            text: "Connect Google Calendar (direct OAuth)"
          }
        }
      }
    }
  }

  component CalendarAction: Rectangle {
    id: action
    property string iconText: ""
    property string iconName: ""
    property string tooltipText: ""
    signal clicked()
    readonly property bool hovered: actionMouse.containsMouse
    width: 24
    height: 24
    radius: panel.controlRadius
    color: "transparent"

    Text {
      anchors.centerIn: parent
      visible: action.iconName === ""
      text: action.iconText
      color: action.hovered ? panel.controlAccent : panel.controlMuted
      font.family: panel.bar ? panel.bar.fontFamily : Commons.Style.font.family
      font.pixelSize: 16
      renderType: Text.NativeRendering
      Behavior on color { ColorAnimation { duration: 120 } }
    }

    Presentation.ControlCenterIconText {
      anchors.centerIn: parent
      visible: action.iconName !== ""
      text: action.iconName
      color: action.hovered ? panel.controlAccent : panel.controlMuted
      font.pixelSize: 16
      font.weight: Font.Medium
      horizontalAlignment: Text.AlignHCenter
      fill: 0
      Behavior on color { ColorAnimation { duration: 120 } }
    }

    MouseArea {
      id: actionMouse
      anchors.fill: parent
      hoverEnabled: true
      cursorShape: Qt.PointingHandCursor
      onClicked: action.clicked()
    }

    Presentation.ShinigamiPillToolTip {
      panel: panel
      visible: panel.shellStyle !== "shinigami"
        && action.tooltipText !== "" && actionMouse.containsMouse
      text: action.tooltipText
    }
  }
}
