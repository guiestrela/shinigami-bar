import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKGROUND = ROOT / "shinigami.wallpaper-manager/Background.qml"


def normalize(text):
    return re.sub(r"\s+", " ", text)


class WallpaperPlaybackGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = BACKGROUND.read_text()
        cls.source = normalize(cls.raw)
        # One entry per declaration, before whitespace normalization so the
        # match cannot run across the rest of the document.
        cls.load_lines = [
            line.strip() for line in cls.raw.splitlines()
            if line.strip().startswith("loadMedia:")
        ]

    def test_incoming_slot_stays_loaded_for_the_whole_reveal(self):
        """The incoming renderer must not be torn down when it becomes ready.

        f821e5e gated ``loadMedia`` on ``visible || preparing``. ``preparing``
        goes false at the same moment the image decodes, while ``visible``
        still waits for the reveal to arm, so the decoder was destroyed and
        the clip restarted from zero (and the reveal could miss its arming
        window). The load condition must be the slot's role plus the reveal
        window, never the decoder's readiness.
        """
        self.assertEqual(len(self.load_lines), 3, self.load_lines)
        self.assertEqual(len(self.load_lines), 3, self.load_lines)
        self.assertIn("panel.visible", self.source)
        self.assertIn("frameALayer.visible || (root.frontSlot !== 0 && incomingInFlight)", self.source)
        self.assertIn("frameBLayer.visible || (root.frontSlot !== 1 && incomingInFlight)", self.source)

    def test_load_media_does_not_depend_on_decoder_readiness(self):
        for line in self.load_lines:
            for token in ("!frameA.ready", "!frameB.ready", "revealArmed", "preparing"):
                self.assertNotIn(token, line, line)

    def test_reveal_window_is_independent_of_ready_and_armed(self):
        match = re.search(
            r"readonly property bool incomingInFlight: ([^/\n]+)", self.source)
        self.assertIsNotNone(match, "incomingInFlight declaration missing")
        expression = match.group(1)
        self.assertIn('incPath !== ""', expression)
        self.assertIn("revealProgress < 1", expression)
        self.assertNotIn("ready", expression)
        self.assertNotIn("revealArmed", expression)

    def test_front_slot_keeps_its_decoder_while_visible(self):
        """The active layer is always loaded; the gate must not release it."""
        front = re.search(
            r"loadMedia: !root\.suspended && panel\.visible && "
            r"\(frameALayer\.visible \|\| \(root\.frontSlot !== 0 && incomingInFlight\)\)",
            self.source)
        self.assertIsNotNone(front, "slot A loadMedia expression changed")
        back = re.search(
            r"loadMedia: !root\.suspended && panel\.visible && "
            r"\(frameBLayer\.visible \|\| \(root\.frontSlot !== 1 && incomingInFlight\)\)",
            self.source)
        self.assertIsNotNone(back, "slot B loadMedia expression changed")

    def test_reveal_mask_still_only_lives_during_a_reveal(self):
        """The overhead win from f821e5e that is not under test stays in place."""
        self.assertIn(
            "layer.enabled: panel.incPath !== \"\" && root.revealProgress < 1",
            self.source,
        )

    def test_preparing_survives_for_playback_startup(self):
        """``preparing`` still exists; only the load gate stopped using it."""
        self.assertIn(
            "preparing: !root.suspended && root.frontSlot !== 0 && panel.incPath !== \"\" && !frameA.ready",
            self.source,
        )
        self.assertIn(
            "preparing: !root.suspended && root.frontSlot !== 1 && panel.incPath !== \"\" && !frameB.ready",
            self.source,
        )

    def test_owe_owns_video_only_after_silent_copy_is_ready(self):
        renderer = (ROOT / "shinigami.wallpaper-manager/WallpaperRenderer.qml").read_text()
        self.assertIn("!root.delegatedVideo", renderer)
        self.assertIn("root.wallpaperReady()", renderer)
        self.assertIn("oweVideoDelegatedPath === root.renderPathFor(panel.dispPath)", self.source)
        self.assertIn("-an", (ROOT / "shinigami.wallpaper-manager/prepare-owe-video.py").read_text())

    def test_video_is_not_published_until_owe_availability_is_known(self):
        sync = self.source[
            self.source.index("function syncCurrentLink(picks)"):
            self.source.index("function finishOweVideoPreparation")
        ]
        pending = sync.index("if (isVideoPath(primary) && !oweAvailable)")
        publish = sync.index("pendingCurrentLinkSnapshotPath = primary")
        self.assertLess(pending, publish)
        self.assertIn("oweVideoPendingSource = primary", sync)


if __name__ == "__main__":
    unittest.main()
