from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from runnerkit.archive import from_zip
from runnerkit.cli import main
from runnerkit.metadata import LANGUAGES, read_metadata

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/lens-monk-run.zip"
APNG = ROOT / "docs/media/lens-monk-preview.png"


class CreatorWorkflow(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory(prefix="runner creator ")
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)

    def invoke(self, *args, code=0):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main([str(value) for value in args])
        self.assertEqual(result, code, stderr.getvalue())
        return stdout.getvalue(), stderr.getvalue()

    def test_init_and_assemble_preserve_explicit_order(self):
        meta = self.folder / "meta.json"
        self.invoke("init-metadata", meta, "--title", "跑者", "--author", "Creator", "--tag", "human")
        self.assertEqual(set(read_metadata(meta.read_bytes())["displayName"]), LANGUAGES)
        source = from_zip(SAMPLE)
        first = self.folder / "z.png"
        second = self.folder / "a.png"
        first.write_bytes(source.frames[source.names[0]])
        second.write_bytes(source.frames[source.names[1]])
        editable = self.folder / "new-runner"
        self.invoke("assemble", editable, "--metadata", meta, "--frames", first, second)
        self.assertEqual((editable / "frames/new-runner-frame-0.png").read_bytes(), first.read_bytes())
        output = self.folder / "new.zip"
        self.invoke("pack", editable, output)
        self.assertEqual(from_zip(output).names, ["new-runner-frame-0.png", "new-runner-frame-1.png"])

    def test_rename_preserves_metadata_pixels_and_order(self):
        path = self.folder / "alternate-runner"
        self.invoke("rename", SAMPLE, path)
        zipped = self.folder / "alternate.zip"
        self.invoke("pack", path, zipped)
        observed = from_zip(zipped)
        before = from_zip(SAMPLE)
        self.assertEqual(observed.metadata_bytes, before.metadata_bytes)
        self.assertEqual([observed.frames[name] for name in observed.names],
                         [before.frames[name] for name in before.names])
        self.assertEqual(observed.slug, "alternate-runner")

    def test_batch_retains_results_after_invalid_input(self):
        bad_path = self.folder / "invalid.zip"
        bad_path.write_bytes(b"invalid")
        text, _ = self.invoke("batch-check", bad_path, SAMPLE, SAMPLE, "--unique-slugs", code=1)
        result = json.loads(text)
        self.assertEqual([row["ok"] for row in result["runners"]], [False, True, True])
        self.assertEqual(result["duplicate_slugs"], ["lens-monk-run"])
        self.invoke("batch-check", SAMPLE, SAMPLE, code=0)

    def test_gallery_batch_reports_preview_timing(self):
        output = self.folder / "lens-monk-run"
        self.invoke("gallery", SAMPLE, output, "--duration", 32)
        report = json.loads(self.invoke("batch-check", output, "--gallery")[0])
        self.assertEqual(report["runners"][0]["preview_frame_ms"], 32)
        (output / "preview.png").unlink()
        self.invoke("batch-check", output, "--gallery", code=1)

    def test_existing_metadata_is_preserved(self):
        target = self.folder / "meta.json"
        target.write_text("existing", encoding="utf-8")
        self.invoke("init-metadata", target, "--title", "Runner", "--author", "Creator", code=1)
        self.assertEqual(target.read_text(encoding="utf-8"), "existing")

    def test_failed_output_cleanup_keeps_target_retryable(self):
        from unittest.mock import patch

        from runnerkit.archive import pack

        file = self.folder / "failed.zip"
        with patch("runnerkit.archive.ZipFile.writestr", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                pack(from_zip(SAMPLE), file)
        self.assertFalse(file.exists())
        pack(from_zip(SAMPLE), file)
        self.assertEqual(from_zip(file).slug, "lens-monk-run")

    def test_analysis_reports_real_sample_bounds_and_seam(self):
        report = json.loads(self.invoke("analyze", SAMPLE, "--preview", APNG)[0])
        self.assertEqual(report["dimensions"], {"width": 36, "height": 36})
        self.assertEqual(report["distinct_frames"], 24)
        self.assertEqual(report["loop_alpha_change_percent"], 3.01)
        self.assertEqual(len(report["adjacent_alpha_change_percent"]), 23)
        self.assertEqual(report["visible_bounds"]["bottom"], 36)
        self.assertEqual(report["timing"], {"frame_ms": 32, "cycle_ms": 768})

    def test_invalid_frame_dims_fail_before_creating_the_output_folder(self):
        import struct

        meta = self.folder / "meta.json"
        self.invoke("init-metadata", meta, "--title", "Runner", "--author", "Creator")
        source = from_zip(SAMPLE)
        frame = self.folder / "bad.png"
        contents = bytearray(source.frames[source.names[0]])
        contents[16:20] = struct.pack(">I", 10000)
        frame.write_bytes(contents)
        output = self.folder / "new-runner"
        _, diagnostic = self.invoke("assemble", output, "--metadata", meta, "--frames", frame, frame, code=1)
        self.assertIn("exactly 36 px tall", diagnostic)
        self.assertFalse(output.exists())

    def test_delivery_report_and_files_match_after_transfer(self):
        from shutil import copytree

        delivery = self.folder / "delivery"
        text = self.invoke("deliver", SAMPLE, delivery, "--duration", 32)[0]
        self.assertEqual(json.loads(text)["cycle_ms"], 768)
        moved = self.folder / "handoff copy"
        copytree(delivery, moved)
        self.assertEqual(self.invoke("check-delivery", moved)[0], text)
        report = moved / "report.json"
        report.write_bytes(report.read_bytes().replace(b"768", b"769", 1))
        _, error = self.invoke("check-delivery", moved, code=1)
        self.assertIn("report does not match", error)

    def test_check_delivery_requires_a_single_identifiable_archive_and_report(self):
        delivery = self.folder / "delivery"
        self.invoke("check-delivery", delivery, code=1)
        self.invoke("deliver", SAMPLE, delivery)
        archive = delivery / "lens-monk-run.zip"
        extra = delivery / "duplicate.zip"
        extra.write_bytes(archive.read_bytes())
        self.assertIn("one regular import ZIP", self.invoke("check-delivery", delivery, code=1)[1])
        extra.unlink()
        archive.rename(extra)
        self.assertIn("Expected import ZIP name", self.invoke("check-delivery", delivery, code=1)[1])
        extra.rename(archive)
        (delivery / "report.json").unlink()
        self.assertIn("report is missing", self.invoke("check-delivery", delivery, code=1)[1])

    def test_delivery_detects_independently_edited_gallery_metadata(self):
        delivery = self.folder / "delivery"
        self.invoke("deliver", SAMPLE, delivery)
        metadata = delivery / "gallery/runners/lens-monk-run/metadata.json"
        fields = json.loads(metadata.read_bytes())
        fields["author"] = "Another creator"
        metadata.write_text(json.dumps(fields), encoding="utf-8")
        self.assertIn("different runner data", self.invoke("check-delivery", delivery, code=1)[1])

    def test_delivery_error_does_not_leave_partial_output(self):
        delivery = self.folder / "delivery"
        self.invoke("deliver", SAMPLE, delivery, "--duration", 19, code=1)
        self.assertFalse(delivery.exists())
        self.invoke("deliver", SAMPLE, delivery)
        archive = delivery / "lens-monk-run.zip"
        original = archive.read_bytes()
        self.invoke("deliver", SAMPLE, delivery, code=1)
        self.assertEqual(archive.read_bytes(), original)
