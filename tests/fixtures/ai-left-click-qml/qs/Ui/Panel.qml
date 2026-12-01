import QtQuick

Item {
  id: root
  property var bar: null
  property string moduleName: ""
  property bool manageIpc: true
  property url panelSource: ""
  property var settings: ({})
  property bool opened: false
  function open() { opened = true }
  function close() { opened = false }
  function toggle() { opened = !opened }
  function setting(name, fallback) {
    const value = settings ? settings[name] : undefined
    return value === undefined || value === null ? fallback : value
  }
  function switchPanel(_direction) { return false }
}
