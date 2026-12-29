"""Exercise source archive normalization without installing release tools."""

from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from tools.build_release import normalize_sdist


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
