import QtQuick
import QtTest
import "../shinigami.ai" as Ai

TestCase {
  id: testCase
  name: "AiLeftClickRouting"
  when: windowShown
  visible: true

  property var fixtureObject: null

  Item {
    id: fixtureHost
    width: 320
    height: 80
  }

  Component {
    id: fixtureComponent
    Item {
      id: fixture
      width: 320
      height: 60
      property alias widget: aiWidget
      property alias service: fakeService
      property alias fakeBar: barStub

      QtObject {
        id: stateStub
        function groupEnabled(_group) { return true }
      }

      QtObject {
        id: shellStub
        property var bar: barStub
        function serviceFor(id) { return id === "shinigami.state" ? stateStub : null }
      }

      QtObject {
        id: barStub
        property string fontFamily: "monospace"
        property int barSize: 35
        property string position: "top"
        property bool vertical: false
        property bool foregroundAnimationEnabled: false
        property color foreground: "#eeeeee"
        property color barForeground: foreground
        property color background: "#111111"
        property color urgent: "#dd7788"
        property var shell: shellStub
        property var commands: []
        function run(command) {
          commands = commands.concat([String(command)])
          console.log("AI_LEFT_CLICK_RUN_CAPTURE", String(command))
        }
        function showTooltip(_target, _text) {}
        function hideTooltip(_target) {}
        function registerClickTarget(_target) {}
        function unregisterClickTarget(_target) {}
        function switchPanelFrom(_owner, _direction) { return false }
        function targetBelongsToWindow(_target, _window) { return true }
      }

      QtObject {
        id: fakeService
        property var providerRows: [
          ({ providerId: "claude", providerName: "Claude Code" }),
          ({ providerId: "codex", providerName: "Codex" }),
          ({ providerId: "grok", providerName: "Grok" }),
          ({ providerId: "kimi", providerName: "Kimi" }),
          ({ providerId: "cursor", providerName: "Cursor" }),
          ({ providerId: "grokbot", providerName: "Grok Bot" }),
          ({ providerId: "copilot", providerName: "GitHub Copilot" }),
          ({ providerId: "muse", providerName: "Muse" }),
          ({ providerId: "agy", providerName: "Antigravity" }),
          ({ providerId: "kimchi", providerName: "Kimchi" }),
          ({ providerId: "hermes", providerName: "Hermes" }),
          ({ providerId: "devin", providerName: "Devin" }),
          ({ providerId: "vibe", providerName: "Mistral Vibe" }),
          ({ providerId: "qwen", providerName: "Qwen Code" }),
          ({ providerId: "opencode", providerName: "OpenCode" }),
          ({ providerId: "zai", providerName: "Z.ai" }),
          ({ providerId: "ollama", providerName: "Ollama Cloud" }),
          ({ providerId: "minimax", providerName: "MiniMax" }),
          ({ providerId: "openrouter", providerName: "OpenRouter" }),
          ({ providerId: "deepseek", providerName: "DeepSeek" }),
          ({ providerId: "fireworks", providerName: "Fireworks" }),
          ({ providerId: "synthetic", providerName: "Synthetic" }),
          ({ providerId: "local", providerName: "Local models" }),
          ({ providerId: "untrusted; touch /tmp/ai-left-click-pwned", providerName: "Unknown" })
        ]
        property string selectedId: "claude"
        property var refreshCalls: []
        readonly property var providers: providerRows
        readonly property var selectedProvider: {
          for (let index = 0; index < providerRows.length; index++) {
            if (providerRows[index].providerId === selectedId)
              return providerRows[index]
          }
          return null
        }
        function usagePercent(provider) { return provider ? 42 : -1 }
        function tooltipText() { return "AI test fixture" }
        function rescanAgents() {}
        function refreshAll(force) {
          refreshCalls = refreshCalls.concat([force === true])
        }
        function cycleTool(direction) {
          const ids = providerRows.map(row => row.providerId)
          const current = ids.indexOf(selectedId)
          if (current < 0) return false
          const step = Number(direction) < 0 ? -1 : 1
          selectedId = ids[(current + step + ids.length) % ids.length]
          return true
        }
      }

      Ai.BarWidget {
        id: aiWidget
        anchors.centerIn: parent
        width: 280
        height: 35
        bar: barStub
        aiServiceOverride: fakeService
        panelSource: Qt.resolvedUrl("fixtures/AiTestPanel.qml")
      }
    }
  }

  function click(button) {
    const target = fixtureObject.widget.interactionTarget
    mouseClick(target, target.width / 2, target.height / 2,
      button, Qt.NoModifier, 1)
  }

  function wheel(delta) {
    const target = fixtureObject.widget.interactionTarget
    mouseWheel(target, target.width / 2, target.height / 2,
      0, delta, Qt.NoButton, Qt.NoModifier, 1)
  }

  function init() {
    fixtureObject = createTemporaryObject(fixtureComponent, fixtureHost)
    verify(fixtureObject !== null, "fixture should be created in the visual test host")
    wait(20)
    verify(fixtureObject.widget.visible, "widget must be visible for real pointer input")
    verify(fixtureObject.widget.interactionTarget.width > 0
      && fixtureObject.widget.interactionTarget.height > 0,
      "host button must expose a nonempty hit target")
  }

  function cleanup() {
    if (fixtureObject) fixtureObject.destroy()
    fixtureObject = null
  }

  function test_right_click_launches_literal_allowlisted_commands() {
    const expected = {
      claude: "omarchy-launch-terminal claude",
      codex: "omarchy-launch-terminal codex",
      grok: "omarchy-launch-terminal grok",
      kimi: "omarchy-launch-terminal kimi",
      cursor: "omarchy-launch-terminal cursor-agent",
      copilot: "omarchy-launch-terminal copilot",
      muse: "omarchy-launch-terminal muse",
      agy: "omarchy-launch-terminal agy",
      hermes: "omarchy-launch-terminal hermes",
      devin: "omarchy-launch-terminal devin",
      qwen: "omarchy-launch-terminal qwen",
      opencode: "omarchy-launch-terminal opencode"
    }
    for (const id of Object.keys(expected)) {
      fixtureObject.fakeBar.commands = []
      fixtureObject.service.selectedId = id
      click(Qt.RightButton)
      compare(fixtureObject.fakeBar.commands, [expected[id]], id)
      verify(!fixtureObject.widget.opened, id + " click should launch, not open panel")
    }
  }

  function test_middle_and_wheel_cycle_then_right_launches_current_selection() {
    fixtureObject.service.selectedId = "claude"
    click(Qt.MiddleButton)
    compare(fixtureObject.service.selectedId, "codex")
    click(Qt.RightButton)
    compare(fixtureObject.fakeBar.commands, ["omarchy-launch-terminal codex"])

    fixtureObject.fakeBar.commands = []
    wheel(-120)
    compare(fixtureObject.service.selectedId, "grok")
    click(Qt.RightButton)
    compare(fixtureObject.fakeBar.commands, ["omarchy-launch-terminal grok"])
  }

  function test_left_click_opens_usage_panel_without_refreshing() {
    click(Qt.LeftButton)
    tryCompare(fixtureObject.widget, "opened", true)
    tryCompare(fixtureObject.widget, "panelLoaded", true)
    compare(fixtureObject.fakeBar.commands, [])
    compare(fixtureObject.service.refreshCalls, [])

    click(Qt.LeftButton)
    tryCompare(fixtureObject.widget, "opened", false)
    tryCompare(fixtureObject.widget, "panelLoaded", false)
    compare(fixtureObject.fakeBar.commands, [])
    compare(fixtureObject.service.refreshCalls, [])
  }

  function test_unsupported_malicious_and_missing_provider_fall_back_to_panel() {
    for (const id of ["grokbot", "untrusted; touch /tmp/ai-left-click-pwned", ""]) {
      fixtureObject.service.selectedId = id
      fixtureObject.fakeBar.commands = []
      click(Qt.RightButton)
      tryCompare(fixtureObject.widget, "opened", true)
      tryCompare(fixtureObject.widget, "panelLoaded", true)
      compare(fixtureObject.fakeBar.commands, [])
      fixtureObject.widget.close()
    }
  }
}
