#!/usr/bin/env python3
"""Verify real PillSurface token loss and teardown in an owned offscreen shell."""
from pathlib import Path
import tempfile

from lib.isolated_files import read_regular
from lib.isolated_process import run_bounded

ROOT = Path(__file__).resolve().parents[1]
MARKER = b"pill surface nullable-token lifecycle passed"
QML = b'''import QtQuick
import Quickshell
import "presentation" as Presentation
ShellRoot {
  id: root
  property int phase: 0
  QtObject {
    id: tokenValues
    property string shellStyle: "shinigami"
    property real pillRadius: 12
    property color pill: "#112233"
    property color pillBorder: "#445566"
    property real pillBorderWidth: 2
    property bool shadowEnabled: false
  }
  Loader {
    id: instance
    active: true
    sourceComponent: Component {
      Presentation.PillSurface {
        bar: null
        tokenSource: tokenValues
        width: 40; height: 20
      }
    }
  }
  Timer {
    interval: 20; repeat: true; running: true
    onTriggered: {
      if (root.phase === 0) {
        if (!instance.item) return
        const rects = instance.item.children.filter(function(child) {
          return "radius" in child && "border" in child
        })
        if (rects.length !== 1 || rects[0].radius !== 12
            || rects[0].border.width !== 2
            || String(rects[0].border.color) !== "#445566") {
          console.error("pill valid-token geometry changed"); Qt.exit(1); return
        }
        instance.item.tokenSource = null
        root.phase = 1
      } else if (root.phase === 1) {
        const rects = instance.item.children.filter(function(child) {
          return "radius" in child && "border" in child
        })
        if (rects.length !== 1 || rects[0].radius !== 0
            || rects[0].border.width !== 0
            || String(rects[0].border.color) !== "#00000000") {
          console.error("pill null-token fallback failed"); Qt.exit(1); return
        }
        instance.active = false
        root.phase = 2
      } else if (root.phase === 2) {
        if (instance.item !== null) return
        console.log("pill surface nullable-token lifecycle passed")
        Qt.exit(0)
        stop()
      }
    }
  }
}
'''


def run_case(source: bytes, *, mutant: str = "") -> None:
    with tempfile.TemporaryDirectory(prefix="shinigami-pill-", dir="/tmp") as directory:
        root = Path(directory)
        (root / "presentation").mkdir()
        (root / "runtime").mkdir(mode=0o700)
        (root / "shell.qml").write_bytes(QML)
        (root / "presentation/PillSurface.qml").write_bytes(source)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(root),
               "XDG_RUNTIME_DIR": str(root / "runtime"), "LANG": "C.UTF-8",
               "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software",
               "QT_QPA_PLATFORMTHEME": "", "QT_FORCE_STDERR_LOGGING": "1"}
        result = run_bounded(["/usr/bin/quickshell", "-p", str(root)],
                             env=env, cwd=root, timeout=8, maximum=65536)
        output = result.stdout + result.stderr
        print(output.decode(errors="replace"), flush=True)
        if mutant:
            if b"TypeError" not in output or mutant.encode() not in output:
                raise RuntimeError("unguarded token mutation escaped detection")
            print("pill surface null-token mutation detected: " + mutant, flush=True)
        elif result.returncode != 0 or MARKER not in output or b"TypeError" in output or b"ERROR" in output:
            raise RuntimeError("pill surface positive fixture failed")


def main() -> None:
    source = read_regular(ROOT / "shinigami.state/lib/presentation/PillSurface.qml", 65536)
    controls = (
        (b"radius: root.tokens ? root.tokens.pillRadius : 0", b"radius: root.tokens.pillRadius", "pillRadius"),
        (b'border.color: root.tokens ? root.tokens.pillBorder : "transparent"', b"border.color: root.tokens.pillBorder", "pillBorder"),
        (b"border.width: root.tokens ? root.tokens.pillBorderWidth : 0", b"border.width: root.tokens.pillBorderWidth", "pillBorderWidth"),
    )
    run_case(source)
    for old, new, name in controls:
        if source.count(old) != 1:
            raise RuntimeError("pill token guard mutation anchor changed: " + name)
        run_case(source.replace(old, new), mutant=name)
    run_case(source)


if __name__ == "__main__":
    main()
