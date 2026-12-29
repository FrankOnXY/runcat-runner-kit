"""Regression checks for diagnostics and retryable interrupted writes."""

from contextlib import contextmanager
from pathlib import Path
from stat import S_IFDIR
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile
import zlib

from runnerkit.archive import from_directory, from_zip, preview, write_directory
from runnerkit.frames import decode_png
from runnerkit.gallery import check_submission, export_gallery, verify_preview
from runnerkit.metadata import RunnerError, read_metadata
from runnerkit.release import CHECKSUMS, MANIFEST, verify_release, write_manifest

SAMPLE = Path(__file__).resolve().parents[1] / "examples/lens-monk-run.zip"
VERSION = "0.6.0"
COMMIT = "a" * 40


class RegressionEdges(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    # Simulate the JSON decoder reaching its platform-specific recursion limit.
    def test_nested_metadata(self):
        with patch("runnerkit.metadata.json.loads", side_effect=RecursionError):
            with self.assertRaisesRegex(RunnerError, "metadata.json is nested too deeply"):
                read_metadata(b"{}")

    def test_nested_release_manifest(self):
        (self.root / MANIFEST).write_bytes(b"{}")
        with patch("runnerkit.release.json.loads", side_effect=RecursionError):
            with self.assertRaisesRegex(RunnerError, "Release manifest is nested too deeply"):
                verify_release(self.root)

    def test_nested_gallery_manifest(self):
        runner = from_zip(SAMPLE)
        gallery = self.root / runner.slug
        export_gallery(runner, gallery, 32)
        manifest = self.root / "manifest.json"
        manifest.write_bytes(b"{}")
        # Keep the preceding runner metadata decode independent of this failure.
        with patch("runnerkit.gallery.json") as parser:
            parser.loads.side_effect = RecursionError
            with self.assertRaisesRegex(RunnerError, "Gallery manifest is nested too deeply"):
                check_submission(gallery, manifest)

    def test_gallery_manifest_must_be_file(self):
        runner = from_zip(SAMPLE)
        gallery = self.root / runner.slug
        export_gallery(runner, gallery, 32)
        with self.assertRaisesRegex(RunnerError, "regular Gallery manifest file"):
            check_submission(gallery, self.root)

    def test_interrupted_extraction_cleanup(self):
        runner = from_zip(SAMPLE)
        output = self.root / runner.slug
        write = Path.write_bytes

        def interrupt(path, data):
            if path.name == runner.names[1]:
                self.assertTrue((path.parent / runner.names[0]).is_file())
                raise KeyboardInterrupt
            return write(path, data)

        with patch.object(Path, "write_bytes", interrupt), self.assertRaises(KeyboardInterrupt):
            write_directory(runner, output)
        self.assertFalse(output.exists())
        write_directory(runner, output)
        self.assertEqual(from_directory(output).frames, runner.frames)

    def test_partial_sidecar_rollback(self):
        asset = self.root / "sample.zip"
        asset.write_bytes(b"sample")
        open_file = Path.open

        @contextmanager
        def fail_second_write(path, mode):
            with open_file(path, mode) as stream:
                if path.name == CHECKSUMS and mode == "xb":
                    self.assertTrue((self.root / MANIFEST).is_file())
                    stream.write(b"partial")
                    yield Mock(write=Mock(side_effect=OSError("disk full")))
                else:
                    yield stream

        with patch.object(Path, "open", fail_second_write), self.assertRaisesRegex(OSError, "disk full"):
            write_manifest(self.root, VERSION, COMMIT)
        self.assertEqual(list(self.root.iterdir()), [asset])
        self.assertEqual(asset.read_bytes(), b"sample")
        report = write_manifest(self.root, VERSION, COMMIT)
        self.assertEqual(verify_release(self.root), report)

    def test_preview_write_cleanup(self):
        runner = from_zip(SAMPLE)
        output = self.root / "preview.png"
        with patch("runnerkit.archive.compress", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                preview(runner, output, 32)
        self.assertFalse(output.exists())
        preview(runner, output, 32)
        self.assertEqual(verify_preview(runner, output), 32)

    def test_release_asset_count_limit(self):
        for index in range(251):
            (self.root / f"sample-{index}.zip").touch()
        with self.assertRaisesRegex(RunnerError, "up to 250 assets"):
            write_manifest(self.root, VERSION, COMMIT)
        self.assertFalse((self.root / MANIFEST).exists())
        self.assertFalse((self.root / CHECKSUMS).exists())
        (self.root / "sample-250.zip").unlink()
        write_manifest(self.root, VERSION, COMMIT)
        self.assertEqual(len(verify_release(self.root)["assets"]), 250)

    def test_zip_decoder_error(self):
        with patch.object(ZipFile, "read", side_effect=zlib.error("decoder error")):
            with self.assertRaisesRegex(RunnerError, "not a valid runner ZIP"):
                from_zip(SAMPLE)

    def test_invalid_zip_name(self):
        with ZipFile(SAMPLE) as sample:
            entries = sample.infolist()
        entries[0].orig_filename = "different-name"
        with patch.object(ZipFile, "infolist", return_value=entries):
            with self.assertRaisesRegex(RunnerError, "invalid entry name"):
                from_zip(SAMPLE)

    def test_nonregular_zip_member(self):
        with ZipFile(SAMPLE) as sample:
            entries = sample.infolist()
        metadata = next(entry for entry in entries if entry.filename == "metadata.json")
        metadata.create_system = 3
        metadata.external_attr = S_IFDIR << 16
        with patch.object(ZipFile, "infolist", return_value=entries):
            with self.assertRaisesRegex(RunnerError, "regular ZIP entry: metadata.json"):
                from_zip(SAMPLE)

    def test_png_signature_before_decode(self):
        runner = from_zip(SAMPLE)
        name = runner.names[0]
        data = runner.frames[name]
        with patch("runnerkit.frames.Image.open") as decoder:
            with self.assertRaisesRegex(RunnerError, "must be a non-interlaced PNG"):
                decode_png(data[:7] + b"?" + data[8:], name)
            decoder.assert_not_called()

    def test_frames_symlink_rejected(self):
        runner = from_zip(SAMPLE)
        output = self.root / runner.slug
        write_directory(runner, output)
        frames = output / "frames"
        original = self.root / "original"
        frames.rename(original)
        try:
            frames.symlink_to(original, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Symbolic links unavailable: {error}")
        with self.assertRaisesRegex(RunnerError, "regular frames/ directory"):
            from_directory(output)

    def test_zip_requires_file(self):
        directory = self.root / "sample.zip"
        directory.mkdir()
        with self.assertRaisesRegex(RunnerError, "regular runner ZIP file"):
            from_zip(directory)

    def test_missing_asset_before_sidecar_disagreement(self):
        asset = self.root / "example.zip"
        asset.write_bytes(b"sample")
        write_manifest(self.root, VERSION, COMMIT)
        (self.root / CHECKSUMS).write_bytes(b"outdated")
        asset.unlink()
        with self.assertRaisesRegex(RunnerError, "Missing release files: example.zip"):
            verify_release(self.root)
        asset.write_bytes(b"sample")
        with self.assertRaisesRegex(RunnerError, "SHA256SUMS does not match"):
            verify_release(self.root)
