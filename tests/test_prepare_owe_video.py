import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = ROOT / "shinigami.wallpaper-manager/prepare-owe-video.py"
SPEC = importlib.util.spec_from_file_location("prepare_owe_video", HELPER_PATH)
HELPER = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(HELPER)


class PrepareOweVideoTest(unittest.TestCase):
    def test_stream_copies_video_without_audio_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "wallpaper.webm"
            source.write_bytes(b"source video and audio")
            cache = root / "cache"

            def fake_ffmpeg(command, **_kwargs):
                Path(command[-1]).write_bytes(b"silent remux")
                return mock.Mock(returncode=0, stderr=b"")

            with mock.patch.object(HELPER.subprocess, "run", side_effect=fake_ffmpeg) as run:
                output = HELPER.prepare(str(source), str(cache))

            self.assertEqual(source.read_bytes(), b"source video and audio")
            self.assertEqual(output.read_bytes(), b"silent remux")
            self.assertEqual(output.suffix, ".webm")
            self.assertIn("-c:v", run.call_args.args[0])
            self.assertIn("copy", run.call_args.args[0])
            self.assertIn("-an", run.call_args.args[0])
            self.assertFalse(any(path.name.startswith(".") and path.name != output.name
                                 for path in cache.iterdir()))
            self.assertEqual(os.stat(cache).st_mode & 0o777, 0o700)

    def test_reuses_complete_cache_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "wallpaper.mp4"
            source.write_bytes(b"video")
            cache = root / "cache"
            cache.mkdir()

            def fake_ffmpeg(command, **_kwargs):
                Path(command[-1]).write_bytes(b"ready")
                return mock.Mock(returncode=0, stderr=b"")

            with mock.patch.object(HELPER.subprocess, "run", side_effect=fake_ffmpeg) as run:
                first = HELPER.prepare(str(source), str(cache))
                second = HELPER.prepare(str(source), str(cache))

            self.assertEqual(first, second)
            run.assert_called_once()

    def test_failed_transcode_does_not_publish_partial_cache_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "wallpaper.mp4"
            source.write_bytes(b"video")
            cache = root / "cache"

            def failed_ffmpeg(command, **_kwargs):
                Path(command[-1]).write_bytes(b"partial")
                return mock.Mock(returncode=1, stderr=b"decode failed")

            with mock.patch.object(HELPER.subprocess, "run", side_effect=failed_ffmpeg):
                with self.assertRaisesRegex(RuntimeError, "decode failed"):
                    HELPER.prepare(str(source), str(cache))

            self.assertEqual(list(cache.iterdir()), [])
            self.assertEqual(source.read_bytes(), b"video")


if __name__ == "__main__":
    unittest.main()
