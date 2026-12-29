pragma ComponentBehavior: Bound

import QtQuick
import Quickshell.Io

Item {
  id: root
  visible: false

  property bool active: false
  property bool refreshing: false
  property bool hasSnapshot: false
  property bool fetchFailed: false
  property var limits: []
  property string accountProvider: ""
  property double fetchedAtMs: 0
  property int revision: 0
  property string pendingOutput: ""
  property var commandOverride: []

  function parseUsageDocument(raw) {
    let document
    try {
      document = JSON.parse(String(raw || ""))
    } catch (_error) {
      return null
    }
    if (!document || !Array.isArray(document.windows)) return null
    const parsedLimits = []
    for (let index = 0; index < document.windows.length && index < 6; index++) {
      const window = document.windows[index]
      if (!window || typeof window !== "object") continue
      if (typeof window.used_percent !== "number"
          || typeof window.label !== "string") continue
      const percent = Number(window.used_percent)
      const label = window.label.trim().slice(0, 512)
      if (!label || !isFinite(percent) || percent < 0 || percent > 100) continue
      parsedLimits.push({
        label: label,
        percent: percent / 100,
        resetsAt: String(window.resets_at || "").slice(0, 512)
      })
    }
    const fetchedAtMs = Date.parse(String(document.fetched_at || ""))
    return {
      limits: parsedLimits,
      accountProvider: typeof document.provider === "string"
        ? document.provider.slice(0, 128) : "",
      fetchedAtMs: isFinite(fetchedAtMs) ? fetchedAtMs : 0
    }
  }

  function applyUsageDocument(raw, exitCode) {
    const document = Number(exitCode) === 0 ? parseUsageDocument(raw) : null
    if (!document) {
      fetchFailed = true
      revision++
      return false
    }
    limits = document.limits
    accountProvider = document.accountProvider
    fetchedAtMs = document.fetchedAtMs
    hasSnapshot = true
    fetchFailed = false
    revision++
    return true
  }

  function refresh(_force) {
    if (!active || usageProcess.running) return false
    pendingOutput = ""
    refreshing = true
    usageProcess.running = true
    return true
  }

  function clearSnapshot() {
    limits = []
    accountProvider = ""
    fetchedAtMs = 0
    hasSnapshot = false
    fetchFailed = false
    revision++
  }

  function finishProcess(exitCode) {
    refreshing = false
    if (!active) {
      pendingOutput = ""
      return
    }
    if (!applyUsageDocument(pendingOutput, exitCode))
      console.warn("Shinigami AI Hermes account limits fetch failed")
    pendingOutput = ""
  }

  Process {
    id: usageProcess
    command: Array.isArray(root.commandOverride)
      && root.commandOverride.length > 0
      ? root.commandOverride : ["hermes", "usage", "--json"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: root.pendingOutput = String(text || "")
    }
    onExited: function(exitCode, _exitStatus) {
      root.finishProcess(exitCode)
    }
  }

  Timer {
    interval: 5 * 60 * 1000
    running: root.active
    repeat: true
    triggeredOnStart: true
    onTriggered: root.refresh(false)
  }

  onActiveChanged: {
    if (active) return
    if (usageProcess.running) usageProcess.running = false
    refreshing = false
    pendingOutput = ""
    clearSnapshot()
  }
}
