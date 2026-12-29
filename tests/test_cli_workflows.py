from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from runnerkit.archive import from_directory, from_zip, preview
from runnerkit.cli import main
from runnerkit.frames import decode_png
from runnerkit.metadata import RunnerError, read_metadata

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/lens-monk-run.zip"


class CliWorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="runner with spaces-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "lens-monk-run"

    def cli(self, *arguments, status=0):
        report, errors = StringIO(), StringIO()
        with redirect_stdout(report), redirect_stderr(errors):
            code = main([str(argument) for argument in arguments])
        self.assertEqual(code, status, errors.getvalue())
        return report.getvalue(), errors.getvalue()

    def test_structured_report_matches_source_and_preview(self):
        text, errors = self.cli(
            "check", SAMPLE, "--json", "--preview", ROOT / "docs/media/lens-monk-preview.png"
        )
        report = json.loads(text)
        self.assertEqual(errors, "")
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["slug"], "lens-monk-run")
        self.assertEqual(report["frame_count"], 24)
        self.assertEqual((report["width"], report["height"]), (36, 36))
        self.assertEqual(report["preview"], {"frame_ms": 32, "cycle_ms": 768})
        self.assertIsNone(json.loads(self.cli("check", SAMPLE, "--json")[0])["preview"])

    def test_extract_and_pack_preserve_content_and_existing_directory(self):
        self.cli("extract", SAMPLE, self.output)
        rebuilt = self.root / "runner demo.zip"
        self.cli("pack", self.output, rebuilt)
        expected, observed = from_zip(SAMPLE), from_zip(rebuilt)
        self.assertEqual(observed.metadata_bytes, expected.metadata_bytes)
        self.assertEqual(observed.frames, expected.frames)
        note = self.output / "author-notes.txt"
        note.write_text("keep", encoding="utf-8")
        self.cli("extract", SAMPLE, self.output, status=1)
        self.assertEqual(note.read_text(encoding="utf-8"), "keep")

    def test_batch_table_keeps_errors_and_names_duplicate_inputs(self):
        missing = self.root / "missing.zip"
        table, _ = self.cli("batch-check", SAMPLE, missing, SAMPLE, "--format", "table", status=1)
        rows = table.splitlines()
        self.assertEqual(len(rows), 4)
        self.assertTrue(rows[0].startswith("OK"))
        self.assertIn("24 frames", rows[0])
        self.assertTrue(rows[1].startswith("FAILED"))
        self.assertIn(str(missing), rows[1])
        self.assertEqual(rows[0], rows[2])
        self.assertEqual(rows[3], "Duplicate runner names: lens-monk-run")
        single, _ = self.cli("batch-check", SAMPLE, "--format", "table")
        self.assertEqual(single.splitlines(), rows[:1])

    def test_pack_and_extract_reject_reversed_inputs(self):
        _, error = self.cli("pack", SAMPLE, self.output, status=1)
        self.assertIn("pass the Gallery runner directory", error)
        _, error = self.cli("extract", self.root, self.output, status=1)
        self.assertIn("pass an import ZIP", error)
        self.assertFalse(self.output.exists())

    def test_preview_command_creates_the_timing_used_by_check(self):
        output = self.root / "new-preview.png"
        self.cli("preview", SAMPLE, output, "--duration", 45)
        report, _ = self.cli("check", SAMPLE, "--preview", output, "--json")
        self.assertEqual(json.loads(report)["preview"], {"frame_ms": 45, "cycle_ms": 1080})
        untimed, _ = self.cli("analyze", SAMPLE)
        self.assertNotIn("timing", json.loads(untimed))

    def test_bad_zip_creates_no_output(self):
        bad = self.root / "incomplete.zip"
        bad.write_bytes(b"not a zip")
        self.cli("extract", bad, self.output, status=1)
        self.assertFalse(self.output.exists())

    def test_gallery_preflight_checks_manifest_and_layout(self):
        self.cli("gallery", SAMPLE, self.output, "--duration", 32)
        manifest = self.root / "manifest.json"
        manifest.write_text('{"runners":["lens-monk-run","test-runner"]}', encoding="utf-8")
        report, _ = self.cli("gallery-check", self.output, "--manifest", manifest, "--json")
        self.assertEqual(json.loads(report)["preview"]["cycle_ms"], 768)
        manifest.write_text('{"runners":["test-runner"]}', encoding="utf-8")
        report, errors = self.cli("gallery-check", self.output, "--manifest", manifest, "--json", status=1)
        self.assertEqual(report, "")
        self.assertIn("missing lens-monk-run", errors)
        manifest.write_text('{"runners":["test-runner","lens-monk-run"]}', encoding="utf-8")
        self.assertIn("must be sorted", self.cli("gallery-check", self.output, "--manifest", manifest, status=1)[1])
        (self.output / "notes.txt").touch()
        self.assertIn("must contain only", self.cli("gallery-check", self.output, status=1)[1])

    def test_duplicate_localized_name_is_rejected(self):
        raw = from_zip(SAMPLE).metadata_bytes.replace(b'"en":', b'"en": "Other", "en":', 1)
        with self.assertRaisesRegex(RunnerError, "Duplicate JSON key: en"):
            read_metadata(raw)

    def test_single_frame_apng_is_not_a_static_png(self):
        runner = from_zip(SAMPLE)
        file = self.root / "single.apng"
        preview(replace(runner, images=runner.images[:1]), file, 32)
        with self.assertRaisesRegex(RunnerError, "static PNG"):
            decode_png(file.read_bytes(), "example-frame-0.png")

    def test_directory_rejects_metadata_symlink_where_supported(self):
        self.cli("extract", SAMPLE, self.output)
        metadata = self.output / "metadata.json"
        alternate = self.root / "actual.json"
        metadata.rename(alternate)
        try:
            metadata.symlink_to(alternate)
        except OSError as error:
            self.skipTest(f"Symbolic links unavailable: {error}")
        with self.assertRaisesRegex(RunnerError, "regular metadata.json"):
            from_directory(self.output)
