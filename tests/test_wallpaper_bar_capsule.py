from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WallpaperBarCapsuleTest(unittest.TestCase):
    def test_v2_bar_glyph_uses_configured_content_tone(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        self.assertIn("readonly property color barWidgetForeground:", wallpaper)
        self.assertIn('panelTokens.v2Shell === true', wallpaper)
        self.assertIn(
            'panelTokens.widgetContentColor(settings, panelAccent)', wallpaper
        )
        button = wallpaper[wallpaper.index('objectName: "wallpaper-bar-button"'):]
        button = button[:button.index("// No tooltipText:")]
        self.assertIn("foreground: root.barWidgetForeground", button)
        self.assertIn("activeColor: root.barWidgetForeground", button)

    def test_wallpaper_timers_are_called_through_their_lexical_ids(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()

        # QML ids are lexical identifiers, not object properties on `root`.
        # Qualifying the refreshTimer id with root raises at runtime and leaves
        # the panel unable to refresh after display toggles or an incomplete scan.
        self.assertIn("if (saved) refreshTimer.restart()", wallpaper)
        self.assertIn("if (!root.poolLoaded) refreshTimer.restart()", wallpaper)
        self.assertNotIn("root.refreshTimer", wallpaper)

    def test_display_status_distinguishes_scanning_from_empty_pool(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        service = (ROOT / "shinigami.wallpaper-manager/Background.qml").read_text()

        status_line = wallpaper[wallpaper.index("readonly property string statusLine:"):]
        status_line = status_line[:status_line.index("  // ------------------------------------------------------------- persistence")]
        status_handler = wallpaper[wallpaper.index("function finishStatusRequest()"):]
        status_handler = status_handler[:status_handler.index("  // No -q here")]
        status_api = service[service.index("function status(): string"):]
        status_api = status_api[:status_api.index("\n    }", status_api.index("return JSON.stringify")) + 6]

        # A rescan clears the pool before its asynchronous find completes. The
        # user-facing count must remain a scanning state, not report an empty
        # folder, and must refresh until the service marks the pool loaded.
        self.assertIn("poolLoaded: root.poolLoaded", status_api)
        self.assertIn('if (!poolLoaded) return "Scanning…"', status_line)
        self.assertIn("root.poolLoaded = data.poolLoaded === true", status_handler)
        self.assertIn("if (!root.poolLoaded) refreshTimer.restart()", status_handler)

    def test_delayed_status_callbacks_ignore_a_destroyed_widget(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        callback = wallpaper[wallpaper.index("onExited: Qt.callLater(function() {"):]
        callback = callback[:callback.index("    })", callback.index("onExited:")) + 6]

        # Closing the panel can destroy its root before the process-exit
        # callback runs. Both deferred paths must tolerate the cleared QML id.
        self.assertIn("if (root) root.finishStatusRequest()", callback)
        self.assertIn("if (root) root.refreshStatus(quiet)", wallpaper)

    def test_repeated_display_mode_toggles_coalesce_config_writes(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        setter = wallpaper[wallpaper.index("function setPerDisplayConfig(enabled)"):]
        setter = setter[:setter.index("  Timer {\n    id: perDisplayConfigSave")]
        self.assertIn("id: perDisplayConfigSave", wallpaper)
        timer_start = wallpaper.index("id: perDisplayConfigSave")
        timer = wallpaper[timer_start:]

        # Rapid input should only update local pending state. One delayed write
        # after the final click avoids repeatedly reconfiguring the whole bar
        # and restarting wallpaper scans while the user is still toggling.
        self.assertIn("perDisplayConfigSave.restart()", setter)
        self.assertIn("pendingPerDisplayConfigValue = enabled === true", setter)
        self.assertIn("pendingPerDisplayConfigSourceKey = editingKey", setter)
        self.assertNotIn("persist(", setter)
        self.assertIn("interval: 180", timer)
        self.assertIn("onTriggered:", timer)
        self.assertIn("root.persist(updates)", timer)

    def test_single_picker_bounds_image_decoding_and_serializes_video_posters(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()
        start = wallpaper.index("GridView {\n              id: picker")
        end = wallpaper.index(
            '\n          Text {\n            visible: root.current.mode === "single"', start)
        picker = wallpaper[start:end]

        self.assertIn("cacheBuffer: 0", picker)
        self.assertIn("asynchronous: true", picker)
        self.assertIn("sourceSize: Qt.size(Math.max(1, Math.ceil(width * 2)), 0)", picker)
        self.assertIn("WallpaperRenderer {", wallpaper)
        self.assertNotIn("WallpaperRenderer {", picker)
        self.assertIn('"nice", "-n", "15", "/usr/bin/python3"', wallpaper)
        self.assertIn("pickerPosterProc.running || root.pickerPosterQueue.length === 0", wallpaper)
        self.assertIn("root.startPickerPoster()", wallpaper)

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

    def test_folder_dialog_accepts_local_url_and_preserves_save_errors(self):
        wallpaper = (ROOT / "shinigami.wallpaper-manager/BarWidget.qml").read_text()

        accept = wallpaper[wallpaper.index("function acceptFolderUrl(url)"):]
        accept = accept[:accept.index("  Dialogs.FolderDialog {")]
        self.assertIn("url.toLocalFile()", accept)
        self.assertIn('raw.startsWith("file://")', accept)
        self.assertIn('raw.startsWith("file:/")', accept)
        self.assertIn('root.persistDisplay("folder", picked)', accept)

        dialog = wallpaper[wallpaper.index("Dialogs.FolderDialog {"):]
        dialog = dialog[:dialog.index("  // Quickshell.execDetached")]
        self.assertIn('root.settingsError = ""', dialog)
        self.assertIn('root.settingsError === ""', dialog)
        self.assertNotIn('"Could not save the selected local folder."', dialog)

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
