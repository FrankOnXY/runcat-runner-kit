"""Exercise release staging and source archives without installing release tools."""

from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from runnerkit.release import verify_release
from tools.build_release import main, normalize_sdist


class ReleaseArchiveTests(unittest.TestCase):
    def test_identical_payloads_ignore_order_clock_and_host_details(self):
        epoch = 1700000000
        with TemporaryDirectory() as scratch:
            first, second = (Path(scratch) / name for name in ("one.tar.gz", "two.tar.gz"))
            paths = ["kit/", "kit/README.md", "kit/command"]
            for index, path in enumerate((first, second)):
                with tarfile.open(path, "w:gz") as bundle:
                    for name in (paths if index == 0 else reversed(paths)):
                        member = tarfile.TarInfo(name)
                        member.uid = member.gid = index + 1
                        member.uname = member.gname = f"builder-{index}"
                        member.mtime = epoch + index + 0.25
                        if name.endswith("/"):
                            member.type = tarfile.DIRTYPE
                            bundle.addfile(member)
                        else:
                            member.mode = 0o755 if name.endswith("command") else 0o644
                            payload = name.encode()
                            member.size = len(payload)
                            bundle.addfile(member, BytesIO(payload))
                normalize_sdist(path, epoch)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(int.from_bytes(first.read_bytes()[4:8], "little"), epoch)
            with tarfile.open(first) as normalized:
                self.assertTrue(normalized.getmember("kit").isdir())
                self.assertEqual(normalized.getmember("kit/command").mode, 0o755)
                self.assertEqual(normalized.getmember("kit/README.md").mode, 0o644)
                for member in normalized.getmembers():
                    self.assertEqual(member.mtime, epoch)
                    self.assertEqual((member.uid, member.gid, member.uname, member.gname), (0, 0, "", ""))
                    if member.isfile():
                        with normalized.extractfile(member) as stream:
                            self.assertEqual(stream.read(), member.name.encode())

    def test_unexpected_entry_leaves_source_archive_untouched(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "kit.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                member = tarfile.TarInfo("kit/link")
                member.type = tarfile.SYMTYPE
                member.linkname = "README.md"
                archive.addfile(member)
            original = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "Unexpected sdist entry"):
                normalize_sdist(path, 1700000000)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(path.parent.iterdir()), [path])


class ReleaseStagingTests(unittest.TestCase):
    def test_invalid_commit_is_rejected_before_any_build_or_output(self):
        with TemporaryDirectory() as scratch, patch("tools.build_release.build_library") as build:
            output = Path(scratch) / "dist"
            for commit in ("a" * 39, "f" * 41, "g" * 40, "A" * 40, "a" * 40 + "\n", "--help"):
                with self.subTest(commit=commit), redirect_stderr(StringIO()) as errors:
                    with self.assertRaises(SystemExit) as stopped:
                        main(["--", str(output), commit])
                    self.assertEqual(stopped.exception.code, 2)
                    self.assertIn("Git commit SHA", errors.getvalue())
                    self.assertFalse(output.exists())
            build.assert_not_called()

    def test_invalid_timestamp_or_existing_destination_stops_before_build(self):
        with TemporaryDirectory() as scratch, patch("tools.build_release.build_library") as build:
            output = Path(scratch) / "dist"
            for timestamp in ("", "-1", "12.5", "4294967296"):
                with self.subTest(timestamp=timestamp), redirect_stderr(StringIO()) as errors:
                    with patch.dict("os.environ", SOURCE_DATE_EPOCH=timestamp), self.assertRaises(SystemExit):
                        main([str(output), "a" * 40])
                    self.assertIn("SOURCE_DATE_EPOCH", errors.getvalue())
                    self.assertFalse(output.exists())
            output.mkdir()
            with patch.dict("os.environ", SOURCE_DATE_EPOCH="1700000000"), redirect_stderr(StringIO()) as errors:
                with self.assertRaises(SystemExit):
                    main([str(output), "a" * 40])
                self.assertIn("new release output directory", errors.getvalue())
            self.assertEqual(list(output.iterdir()), [])
            build.assert_not_called()

    def test_caller_arguments_are_used_only_for_inventory_and_copy(self):
        commit = "ab" * 20
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "--draft files"

            def stage_sample(stage, epoch):
                self.assertNotEqual(stage, output)
                self.assertEqual(epoch, 1700000000)
                library = stage / "library"
                library.mkdir()
                (library / "sample.zip").write_bytes(b"sample")
                return library

            with (
                patch.dict("os.environ", SOURCE_DATE_EPOCH="1700000000"),
                patch("tools.build_release.build_library", side_effect=stage_sample) as build,
                patch("tools.build_release.version", return_value="0.7.0"),
                patch("tools.build_release.subprocess.run") as process,
                redirect_stdout(StringIO()),
            ):
                main([str(output), commit])
            build.assert_called_once()
            process.assert_not_called()
            self.assertFalse(build.call_args.args[0].exists())
            verified = verify_release(output, version="0.7.0", commit=commit)
            self.assertEqual([item["name"] for item in verified["assets"]], ["sample.zip"])
