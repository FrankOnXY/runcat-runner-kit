import contextlib
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from runnerkit.archive import from_directory, from_zip, preview
from runnerkit.cli import main
from runnerkit.gallery import export_gallery, verify_preview
from runnerkit.metadata import RunnerError
from tools.inspect_runner import quality_report


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/lens-monk-run.zip"


class GalleryTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.output = Path(scratch.name) / "lens-monk-run"
        self.runner = from_zip(SAMPLE)

    def test_gallery_round_trip_keeps_frames_metadata_and_timing(self):
        export_gallery(self.runner, self.output, 32)
        result = from_directory(self.output)
        self.assertEqual(result.frames, self.runner.frames)
        self.assertEqual(result.metadata, self.runner.metadata)
        self.assertEqual(verify_preview(result, self.output / "preview.png"), 32)

    def test_check_preview_runs_through_the_cli(self):
        with contextlib.redirect_stdout(StringIO()):
            self.assertEqual(main([
                "check", str(SAMPLE), "--preview", str(ROOT / "docs/media/lens-monk-preview.png")
            ]), 0)

    def test_preview_requires_an_animation_with_the_expected_frame_count(self):
        path = self.output.with_suffix(".png")
        with self.assertRaisesRegex(RunnerError, "regular preview"):
            verify_preview(self.runner, path)
        path.write_bytes(self.runner.frames[self.runner.names[0]])
        with self.assertRaisesRegex(RunnerError, "looping APNG"):
            verify_preview(self.runner, path)

    def test_preview_with_reversed_frames_is_rejected(self):
        path = self.output.with_suffix(".png")
        preview(replace(self.runner, images=self.runner.images[::-1]), path, 32)
        with self.assertRaisesRegex(RunnerError, "pixels differ at frame 0"):
            verify_preview(self.runner, path)

    def test_failed_gallery_export_leaves_no_output_and_preserves_existing(self):
        with self.assertRaisesRegex(RunnerError, "duration"):
            export_gallery(self.runner, self.output, 1)
        self.assertFalse(self.output.exists())
        self.output.mkdir()
        original = self.output / "notes.txt"
        original.write_text("keep")
        with self.assertRaises(FileExistsError):
            export_gallery(self.runner, self.output, 32)
        self.assertEqual(original.read_text(), "keep")

    def test_import_accepts_a_single_explicit_frames_directory(self):
        path = self.output.with_suffix(".zip")
        path.write_bytes(SAMPLE.read_bytes())
        with ZipFile(path, "a") as archive:
            archive.writestr("frames/", b"")
        self.assertEqual(from_zip(path).names, self.runner.names)

    def test_sample_loop_retains_transparency_and_continuity(self):
        report = quality_report(self.runner, 32)
        self.assertEqual(report["distinct_frames"], 24)
        self.assertEqual(report["cycle_ms"], 768)
        self.assertTrue(report["transparent_corners"])
        self.assertEqual(report["localized_names"], 10)
        self.assertLessEqual(report["loop_alpha_change_percent"], report["maximum_adjacent_alpha_change_percent"])
