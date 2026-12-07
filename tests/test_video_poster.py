import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = ROOT / "shinigami.wallpaper-manager/prepare-video-poster.py"
SPEC = importlib.util.spec_from_file_location("prepare_video_poster", HELPER_PATH)
HELPER = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(HELPER)


class PrepareVideoPosterTest(unittest.TestCase):
    def test_creates_atomic_cached_poster_without_modifying_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "wallpaper.mp4"
            source.write_bytes(b"source video")
            cache = root / "cache"

            def fake_ffmpeg(command, **_kwargs):
                Path(command[-1]).write_bytes(b"poster image")
                return mock.Mock(returncode=0, stderr=b"")

            with mock.patch.object(HELPER.subprocess, "run", side_effect=fake_ffmpeg) as run:
                output = HELPER.prepare(str(source), str(cache))

            self.assertEqual(source.read_bytes(), b"source video")
            self.assertEqual(output.read_bytes(), b"poster image")
            self.assertEqual(output.suffix, ".jpg")
            command = run.call_args.args[0]
            self.assertIn("-frames:v", command)
            self.assertIn("-an", command)
            self.assertEqual(os.stat(cache).st_mode & 0o777, 0o700)
            self.assertEqual([path for path in cache.iterdir()], [output])

    def test_reuses_complete_poster_cache_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "wallpaper.mp4"
            source.write_bytes(b"video")
            cache = root / "cache"

            def fake_ffmpeg(command, **_kwargs):
                Path(command[-1]).write_bytes(b"poster")
                return mock.Mock(returncode=0, stderr=b"")

            with mock.patch.object(HELPER.subprocess, "run", side_effect=fake_ffmpeg) as run:
                first = HELPER.prepare(str(source), str(cache))
                second = HELPER.prepare(str(source), str(cache))

            self.assertEqual(first, second)
            run.assert_called_once()

    def test_failed_extraction_does_not_publish_partial_poster(self):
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
