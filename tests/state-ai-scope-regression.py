#!/usr/bin/env python3
"""Regression: the AI provider switcher writes only aiTool.

The fixture is a full shell.json with a wallpaper bar entry, a wallpaper state
group, presentation fields and unknown top-level plugin fields. The QML test
performs the real StateService.setWidgetSetting("G7", "shinigami.ai",
"aiTool", target) through the state service; this runner diffs the complete
file before/after and asserts the only change is that one key.

Cases:
  positive   original service, AI write accepted, exactly one diff
  negative   service mutated to also change presentation, write refused and no diff
  guard-off  original service with EXPECT_REJECT=1, must not report a refusal
  precedence fixture with a conflicting bar.layout shinigami.state entry is
              refused without touching the bar entry
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.isolated_files import read_regular
from lib.isolated_process import run_bounded
from lib.owned_cgroup import OwnedCgroup
from lib.source_snapshot import materialize

ROOT = Path(__file__).resolve().parents[1]
CONFIG_JS = ROOT / "shinigami.state" / "ShinigamiConfig.js"
QML = ROOT / "tests" / "state-ai-scope-smoke.qml"

NODE_FIXTURE = r"""
const fs = require("fs"), vm = require("vm");
const raw = fs.readFileSync(process.env.CONFIG_JS, "utf8").replace(/^\.pragma library\n/, "");
const ctx = {console, JSON, Math, Object, Array, String, Number, Boolean, RegExp, Error, isFinite, isNaN};
vm.createContext(ctx);
vm.runInContext(raw, ctx);
const Config = ctx;
const base = Config.defaultConfig();
const widgets = JSON.parse(JSON.stringify(base.widgets || {}));
widgets.G7 = {enabled: true, enabledV1: true, enabledV2: true, "shinigami.ai": {aiTool: process.env.AI_TOOL || "codex"}};
widgets.G4 = {compact: true, "example.widget": {number: 42}};
widgets["G:shinigami.wallpaper-manager"] = {
  displayConfig: {all: {folder: "/tmp/walls", recursive: true, mode: "shuffle", pinned: "", scaling: "zoom"}},
  folder: "/old", perDisplayConfig: true
};
const state = Config.normalize(Object.assign({}, base, {
  widgets: widgets,
  presentation: {accent: "color02", shellStyle: "notch", v2ShellStyle: "notch", v1Border: true, v2Border: false, radius: "small"}
}));
const display = {all: {folder: "/tmp/walls", recursive: true, mode: "shuffle", pinned: "", scaling: "zoom"}};
const shell = {
  version: 1,
  bar: {layout: {left: [], center: [], right: [{id: "shinigami.wallpaper-manager", displayConfig: display, folder: "/old", perDisplayConfig: true, intervalSec: 0}]}},
  plugins: [
    {id: "shinigami.state", shinigamiStateSchemaVersion: 1, shinigami: state,
      foreign: {deep: [false, 0, "Malmö"]}, deepFuture: {a: {b: [1, 2, 3]}}},
    {id: "other.plugin", opaque: {value: 42}}
  ]
};
if (process.env.BAR_STATE === "1") {
  shell.bar.layout.left.push({id: "shinigami.state", shinigami: {widgets: {}}});
}
console.log(JSON.stringify(shell));
"""


def make_shell(**env):
    child = dict(os.environ)
    child["CONFIG_JS"] = str(CONFIG_JS)
    child.update(env)
    raw = subprocess.check_output(["node", "-e", NODE_FIXTURE], env=child, text=True)
    return json.loads(raw)


def diff_paths(left, right, prefix="", out=None):
    if out is None:
        out = []
    if json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True):
        return out
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right)):
            diff_paths(left.get(key, "<missing>"), right.get(key, "<missing>"),
                       prefix + "/" + str(key), out)
        return out
    if isinstance(left, list) and isinstance(right, list):
        for index in range(max(len(left), len(right))):
            diff_paths(left[index] if index < len(left) else "<missing>",
                       right[index] if index < len(right) else "<missing>",
                       prefix + "[" + str(index) + "]", out)
        return out
    out.append((prefix, left, right))
    return out


def sources(service=None):
    result = {
        "shell.qml": (read_regular(QML, 65536), False),
        "cgroup_exec.py": (read_regular(ROOT / "tests/lib/cgroup_exec.py", 65536), False),
    }
    for name in ("StateStorage.qml", "StateStorageModel.js", "ShinigamiConfig.js"):
        result["state/" + name] = (read_regular(ROOT / "shinigami.state" / name, 65536), False)
    service_path = ROOT / "shinigami.state/Service.qml"
    if service is not None:
        service_path = service
    result["state/Service.qml"] = (read_regular(service_path, 65536), False)
    for name in ("ThemePalette.qml", "ThemePaletteModel.js", "runtime/qmldir",
                 "runtime/Runtime.qml", "runtime/Provider.qml", "runtime/HostShell.qml",
                 "runtime/HostContract.qml"):
        result["state/" + name] = (read_regular(ROOT / "shinigami.state" / name, 65536), False)
    result["state/.shinigami-managed.json"] = (json.dumps({
        "suiteId": "hancore.shibumi", "suitePayloadDigest": "a" * 64}).encode(), False)
    result["Commons/qmldir"] = (b"singleton Color 1.0 Color.qml\n", False)
    result["Commons/Color.qml"] = (b'pragma Singleton\nimport QtQuick\nQtObject {\n'
        b'property color urgent: "red"; property color accent: "blue";\n'
        b'property color foreground: "white"; property color background: "black";\n'
        b'property color muted: "gray"\n}\n', False)
    return result


def run_case(shell, service=None, expect_reject=False, timeout=25):
    with tempfile.TemporaryDirectory(prefix="shinigami-ai-scope-", dir="/tmp") as temporary:
        base = Path(temporary)
        for name in ("home", "config/omarchy", "state-home", "cache", "data", "run",
                     "omarchy/config/omarchy"):
            (base / name).mkdir(parents=True, exist_ok=True)
        (base / "run").chmod(0o700)
        raw = json.dumps(shell)
        (base / "config/omarchy/shell.json").write_text(raw)
        (base / "omarchy/config/omarchy/shell.json").write_text(raw)
        materialize(sources(service), base)
        env = {
            "HOME": str(base / "home"), "XDG_CONFIG_HOME": str(base / "config"),
            "XDG_STATE_HOME": str(base / "state-home"), "XDG_CACHE_HOME": str(base / "cache"),
            "XDG_DATA_HOME": str(base / "data"), "XDG_DATA_DIRS": str(base / "data"),
            "XDG_RUNTIME_DIR": str(base / "run"), "OMARCHY_PATH": str(base / "omarchy"),
            "SHINIGAMI_TEST_SUITE_VERSION": (ROOT / "VERSION").read_text().strip(),
            "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "QT_QPA_PLATFORM": "offscreen",
            "QT_QUICK_BACKEND": "software", "QT_FORCE_STDERR_LOGGING": "1",
            "QML_DISABLE_DISK_CACHE": "1",
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=" + str(base / "absent-session"),
            "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=" + str(base / "absent-system"),
            "EXPECT_REJECT": "1" if expect_reject else "0",
        }
        with OwnedCgroup() as group:
            result = run_bounded(["/usr/bin/python3", str(base / "cgroup_exec.py"), str(group.procs),
                "/usr/bin/quickshell", "-p", str(base)], env=env, timeout=timeout,
                maximum=65536, pass_fds=(group.procs,))
        output = (result.stdout + result.stderr).decode(errors="replace")
        after = json.loads((base / "config/omarchy/shell.json").read_text())
        return result.returncode, output, after, shell


def unit_guard():
    script = r"""
const fs = require("fs"), vm = require("vm");
const raw = fs.readFileSync(process.env.MODEL_JS, "utf8").replace(/^\.pragma library\n/, "");
const ctx = {console, JSON, Math, Object, Array, String, Number, Boolean, RegExp, Error, isFinite, isNaN};
vm.createContext(ctx);
vm.runInContext(raw, ctx);
const M = ctx;
const cases = [
  [M.scopedChange({widgets: {}}, {widgets: {G7: {"shinigami.ai": {aiTool: "x"}}}}, "G7", "shinigami.ai"), true],
  [M.scopedChange({widgets: {G7: {other: {}}}}, {widgets: {G7: {other: {}, "shinigami.ai": {aiTool: "x"}}}}, "G7", "shinigami.ai"), true],
  [M.scopedChange({widgets: {G7: {other: {}}}}, {widgets: {G7: {other: {}, "shinigami.ai": {aiTool: "x"}, sibling: {}}}}, "G7", "shinigami.ai"), false],
  [M.scopedChange({widgets: {G7: {"shinigami.ai": {aiTool: "a"}}}}, {widgets: {G7: {"shinigami.ai": {aiTool: "x"}, sibling: {}}}}, "G7", "shinigami.ai"), false],
  [M.scopedChange({widgets: {G7: {"shinigami.ai": {aiTool: "a"}}}, presentation: {accent: "a"}},
    {widgets: {G7: {"shinigami.ai": {aiTool: "x"}}}, presentation: {accent: "b"}}, "G7", "shinigami.ai"), false]
];
const bad = cases.map((ok, index) => ({index, got: ok[0], want: ok[1]})).filter(item => item.got !== item.want);
if (bad.length) {
  console.error("scopedChange unit failures: " + JSON.stringify(bad));
  process.exit(1);
}
console.log("scopedChange unit passed");
"""
    child = dict(os.environ)
    child["MODEL_JS"] = str(ROOT / "shinigami.state" / "StateStorageModel.js")
    result = subprocess.run(["node", "-e", script], env=child, text=True,
        capture_output=True, timeout=20)
    output = (result.stdout or "") + (result.stderr or "")
    print(output)
    if result.returncode != 0:
        raise RuntimeError("scopedChange unit test failed: " + output[-4000:])


def assert_scope(before, after, expect_change):
    changes = diff_paths(before, after)
    if expect_change:
        if len(changes) != 1:
            raise AssertionError("expected exactly one change, got " + json.dumps(changes, indent=2))
        path, old, new = changes[0]
        if path != "/plugins[0]/shinigami/widgets/G7/shinigami.ai/aiTool":
            raise AssertionError("unexpected change path: " + path)
        if old != "codex" or new not in ("claude", "opencode") or old == new:
            raise AssertionError("unexpected aiTool values: " + repr((old, new)))
    else:
        if changes:
            raise AssertionError("write leaked changes: " + json.dumps(changes, indent=2))
        if json.dumps(before, sort_keys=True) != json.dumps(after, sort_keys=True):
            raise AssertionError("file content changed without an accepted write")


def main():
    unit_guard()
    original = make_shell()
    # Positive: the real state service accepts the AI write and moves only aiTool.
    code, output, after, _ = run_case(original)
    print(output)
    if code != 0 or "ai-scope: confirmed" not in output:
        raise RuntimeError("positive AI scope case failed: " + output[-4000:])
    positive_changes = diff_paths(original, after)
    print("POSITIVE_DIFF " + json.dumps(positive_changes))
    assert_scope(original, after, True)

    # Negative: a presentation mutation inside the widget setter must be
    # refused, leaving the complete file untouched.
    service = ROOT / "shinigami.state/Service.qml"
    raw_service = read_regular(service, 200000)
    anchor = ("      moduleSettings[name] = value\n"
              "      groupSettings[module] = moduleSettings\n"
              "      next.widgets[group] = groupSettings\n")
    if raw_service.count(anchor.encode()) != 1:
        raise RuntimeError("service anchor changed")
    mutated = (ROOT / "shinigami.state/Service.qml").with_name("Service.qml.ai-scope-mutated")
    mutated.write_bytes(raw_service.replace(
        anchor.encode(),
        anchor.encode() + b'      next.presentation = {accent: "color06"}\n'))
    try:
        code, output, after, _ = run_case(original, service=mutated, expect_reject=True)
        print(output)
        if code != 0 or "refused as expected" not in output:
            raise RuntimeError("out-of-scope mutation was not refused: " + output[-4000:])
        assert_scope(original, after, False)
    finally:
        mutated.unlink(missing_ok=True)

    # Control: without the mutation the same EXPECT_REJECT mode must not see a
    # refusal; the write succeeds and the test reports unexpected success.
    code, output, after, _ = run_case(original, expect_reject=True)
    print(output)
    if code == 0 or "unexpected success" not in output:
        raise RuntimeError("EXPECT_REJECT control did not prove the write can succeed")

    # Host precedence: a bar.layout entry with the state plugin id makes the
    # state storage refuse before writing, so the bar entry is not clobbered.
    precedence = make_shell(BAR_STATE="1")
    code, output, after, _ = run_case(precedence, expect_reject=True)
    print(output)
    if code != 0 or "refused as expected" not in output:
        raise RuntimeError("bar precedence case did not refuse: " + output[-4000:])
    assert_scope(precedence, after, False)

    print("AI provider scope regression passed")


if __name__ == "__main__":
    main()
