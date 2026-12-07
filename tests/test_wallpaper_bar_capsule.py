from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WallpaperBarCapsuleTest(unittest.TestCase):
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
