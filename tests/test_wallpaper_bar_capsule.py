from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WallpaperBarCapsuleTest(unittest.TestCase):
    def test_picker_scan_unicode_filter_keeps_mp4_rows(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        match = re.search(r'LC_ALL=C.UTF-8 grep -zavP "([^"]+)"', wallpaper)
        self.assertIsNotNone(match, "picker's PCRE path filter is missing")

        # scanCommand is a JavaScript string. Decode its escaped backslashes
        # before exercising the exact PCRE passed through to grep.
        pattern = match.group(1).replace("\\\\", "\\")
        self.assertEqual(pattern, r"[\x{80}-\x{9f}]")
        scan = re.search(r"var scanCommand = '(.*)'", wallpaper)
        self.assertIsNotNone(scan, "picker scan command is missing")
        command = scan.group(1).replace("\\\\", "\\")
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / "sample wallpaper.mp4"
            clip.write_bytes(b"test fixture")
            result = subprocess.run(
                ["bash", "-c", command, "wpm-picker", folder, "-maxdepth 32"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C.UTF-8"},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.decode().splitlines(), [str(clip)])

    def test_folder_browser_scans_and_previews_media_inside_selected_folder(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        match = re.search(r"var browserScanCommand = '(.*)'", wallpaper)
        self.assertIsNotNone(match, "folder browser scan command is missing")
        command = match.group(1).replace("\\\\", "\\")
        self.assertNotIn("Dialogs.FolderDialog", wallpaper)
        self.assertIn('"WALLPAPERS IN THIS FOLDER AND SUBFOLDERS"', wallpaper)
        browser = wallpaper[wallpaper.index('visible: root.folderBrowserOpen'):]
        browser = browser[:browser.index("// ═══════════════════════════════════════════════════════ displays")]
        self.assertIn("WallpaperRenderer {", browser)
        self.assertIn("loadMedia: root.folderBrowserOpen", browser)
        self.assertIn('root.persistDisplay("folder", folder)', wallpaper)
        normalizer = wallpaper[wallpaper.index("function normalizeBrowserPath(path)"):]
        normalizer = normalizer[:normalizer.index("function parentBrowserFolder")]
        self.assertIn('var value = String(path || "")', normalizer)
        self.assertNotIn(".trim()", normalizer)

        with tempfile.TemporaryDirectory() as folder:
            nested = Path(folder) / "nested clips"
            nested.mkdir()
            root_clip = Path(folder) / " root video .mp4"
            nested_clip = nested / "nested video.webm"
            root_clip.write_bytes(b"test fixture")
            nested_clip.write_bytes(b"test fixture")
            result = subprocess.run(
                ["bash", "-c", command, "wpm-folder-browser", folder, "-maxdepth 32"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C.UTF-8"},
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        rows = result.stdout.decode().splitlines()
        self.assertIn(f"D:{nested}", rows)
        self.assertIn(f"F:{root_clip}", rows)
        self.assertIn(f"F:{nested_clip}", rows)

    def test_unrelated_plugin_config_replacement_does_not_rescan_wallpapers(self):
        background = (ROOT / "shinigami.wallpaper-manager/Background.qml").read_text()

        # The host replaces shell.barConfig and nested objects on every write.
        # Rescans must follow the serialized wallpaper config, not object
        # identity, or edits in other plugins restart the folder scan.
        self.assertIn(
            "readonly property string displayConfigKey: JSON.stringify(displayConfig)",
            background,
        )
        self.assertIn(
            "onDisplayConfigKeyChanged: { pinnedPoolFresh = false; configReload.restart() }",
            background,
        )
        self.assertNotIn("onPerDisplayConfigChanged:", background)

    def test_wallpaper_bar_owns_one_v1_pill_like_its_neighbor_widgets(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        quick_access = (ROOT / "shinigami.quick-access/BarWidget.qml").read_text()
        network = (ROOT / "shinigami.network/BarWidget.qml").read_text()
        group_slot = (ROOT / "shinigami.bar/core/GroupSlot.qml").read_text()
        bar = (ROOT / "shinigami.bar/Bar.qml").read_text()

        # Standalone suite widgets opt out of the GroupSlot fallback, so the
        # wallpaper widget must provide exactly one surface of its own.
        self.assertIn('"shinigami.wallpaper-manager"', bar[
            bar.index("function isStandaloneSuiteWidget"):])
        self.assertIn("root.dynamicV1Group && !root.dynamicV1WidgetOwnsSurface",
                      group_slot)
        self.assertEqual(wallpaper.count("Presentation.PillSurface {"), 1)

        # Match the widget-owned V1 recipe used by Quick Access and Network.
        self.assertIn("Presentation.PillSurface {", quick_access)
        self.assertIn("Presentation.PillSurface {", network)
        self.assertLess(wallpaper.index("Presentation.PillSurface {"),
                        wallpaper.index("  BarIconButton {"))
        for required in (
            "tokenSource: root.panelTokens",
            "settings: root.settings",
            "v1AppearanceEnabled: true",
            "anchors.fill: parent",
            "root.panelTokens.pillHeight",
            "bar: root.bar",
        ):
            with self.subTest(binding=required):
                self.assertIn(required, wallpaper)
