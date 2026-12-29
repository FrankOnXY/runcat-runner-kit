from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from runnerkit.cli import main
from runnerkit.metadata import RunnerError
from runnerkit.release import CHECKSUMS, MANIFEST, verify_release, write_manifest

VERSION = "0.4.0"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        (self.directory / "sample.zip").write_bytes(b"sample")
        (self.directory / "runner.whl").write_bytes(b"wheel")
        self.manifest = write_manifest(self.directory, VERSION, COMMIT)

    def test_manifest_is_deterministic_across_directories(self):
        with TemporaryDirectory() as other:
            other = Path(other)
            for name in ("runner.whl", "sample.zip"):
                (other / name).write_bytes((self.directory / name).read_bytes())
            write_manifest(other, VERSION, COMMIT)
            for name in (MANIFEST, CHECKSUMS):
                self.assertEqual((other / name).read_bytes(), (self.directory / name).read_bytes())

    def test_cli_can_require_a_version_and_commit(self):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(["verify-release", str(self.directory), "--version", VERSION, "--commit", COMMIT])
        self.assertEqual(result, 0, stderr.getvalue())
        self.assertIn(f"Verified 2 assets for v{VERSION}", stdout.getvalue())

    def test_wrong_version_and_commit_fail(self):
        with self.assertRaisesRegex(RunnerError, "Expected version"):
            verify_release(self.directory, version="0.3.1")
        with self.assertRaisesRegex(RunnerError, "Expected commit"):
            verify_release(self.directory, commit="0" * 40)

    def test_same_size_changed_bytes_fail(self):
        (self.directory / "sample.zip").write_bytes(b"broken")
        with self.assertRaisesRegex(RunnerError, "SHA-256 mismatch: sample.zip"):
            verify_release(self.directory)

    def test_missing_and_unlisted_files_fail(self):
        extra = self.directory / "extra.json"
        extra.touch()
        with self.assertRaisesRegex(RunnerError, "Unexpected release files"):
            verify_release(self.directory)
        extra.unlink()
        (self.directory / "sample.zip").unlink()
        with self.assertRaisesRegex(RunnerError, "Missing release files: sample.zip"):
            verify_release(self.directory)

    def test_release_inputs_are_validated_before_writing_files(self):
        with TemporaryDirectory() as staging:
            directory = Path(staging)
            for version, commit, diagnostic in [
                ("1.0", COMMIT, "version"),
                (VERSION, "short", "commit"),
                (VERSION, COMMIT, "empty"),
            ]:
                with self.subTest(version=version, commit=commit):
                    with self.assertRaisesRegex(RunnerError, diagnostic):
                        write_manifest(directory, version, commit)
            self.assertEqual(list(directory.iterdir()), [])
            (directory / "nested").mkdir()
            with self.assertRaisesRegex(RunnerError, "regular release asset"):
                write_manifest(directory, VERSION, COMMIT)
            self.assertFalse((directory / MANIFEST).exists())

    def test_manifest_validates_schema_and_asset_records(self):
        assets = self.manifest["assets"]
        for changes, diagnostic in [
            ({"schema_version": True}, "schema"),
            ({"assets": []}, "list its assets"),
            ({"assets": [{"name": "runner.whl"}]}, "requires name"),
            ({"assets": [dict(assets[0], size=-1)]}, "Invalid size"),
            ({"assets": [dict(assets[0], sha256="invalid")]}, "digest"),
            ({"assets": list(reversed(assets))}, "sorted and unique"),
        ]:
            with self.subTest(changes=changes):
                contents = json.dumps({**self.manifest, **changes})
                (self.directory / MANIFEST).write_text(contents, encoding="utf-8")
                with self.assertRaisesRegex(RunnerError, diagnostic):
                    verify_release(self.directory)

    def test_manifest_rejects_paths_and_duplicates(self):
        with self.subTest("path"):
            manifest = json.loads((self.directory / MANIFEST).read_text(encoding="utf-8"))
            manifest["assets"][0]["name"] = "../outside"
            (self.directory / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(RunnerError, "Invalid release asset name"):
                verify_release(self.directory)
        with self.subTest("duplicate"):
            data = json.dumps(self.manifest).replace('"commit":', '"commit": null, "commit":', 1)
            (self.directory / MANIFEST).write_text(data, encoding="utf-8")
            with self.assertRaisesRegex(RunnerError, "Duplicate JSON key: commit"):
                verify_release(self.directory)

    def test_checksum_sidecar_covers_the_manifest(self):
        (self.directory / MANIFEST).write_bytes((self.directory / MANIFEST).read_bytes() + b"\n")
        with self.assertRaisesRegex(RunnerError, "SHA256SUMS"):
            verify_release(self.directory)

    def test_selected_asset_can_be_verified_without_downloading_the_rest(self):
        (self.directory / "runner.whl").unlink()
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(["verify-release", str(self.directory), "--asset", "sample.zip", "--json"])
        self.assertEqual(result, 0, stderr.getvalue())
        observed = json.loads(stdout.getvalue())
        self.assertEqual([item["name"] for item in observed["verified_assets"]], ["sample.zip"])
        with self.assertRaisesRegex(RunnerError, "Unknown release assets"):
            verify_release(self.directory, names={"absent"})
        with self.assertRaisesRegex(RunnerError, "Missing release files"):
            verify_release(self.directory)
