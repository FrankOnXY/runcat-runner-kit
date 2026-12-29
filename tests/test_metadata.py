"""Exercise creator metadata and Gallery manifest requirements."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from runnerkit.archive import from_zip
from runnerkit.gallery import check_submission, export_gallery
from runnerkit.metadata import RunnerError, check_slug, metadata_template, read_metadata

SAMPLE = Path(__file__).resolve().parents[1] / "examples/lens-monk-run.zip"


class MetadataTests(unittest.TestCase):
    def test_template_accepts_tag_pairs_and_preserves_translations(self):
        for tags in (["animal", "dog"], ["object", "mechanism"]):
            with self.subTest(tags=tags):
                fields = read_metadata(metadata_template("跑者", "Artist", "color", tags))
                self.assertEqual(fields["displayName"]["zh-Hans"], "跑者")
                self.assertEqual(fields["tags"], tags)

    def test_metadata_rejects_incomplete_fields_and_mistyped_tags(self):
        baseline = json.loads(metadata_template("Runner", "Artist", "color", []))
        for changes, diagnostic in [
            ({"extra": True}, "must have"),
            ({"author": "  "}, "author name"),
            ({"displayName": {"en": "Runner"}}, "every Gallery language"),
            ({"type": "animated"}, "color or monochrome"),
            ({"tags": "animal"}, "published tags"),
            ({"tags": ["animal", "animal"]}, "Duplicate tags"),
            ({"tags": ["mechanism"]}, "requires object"),
            ({"tags": ["dog"]}, "requires animal"),
        ]:
            with self.subTest(changes=changes), self.assertRaisesRegex(RunnerError, diagnostic):
                read_metadata(json.dumps({**baseline, **changes}).encode())

    def test_metadata_requires_a_utf8_json_object(self):
        for data, diagnostic in [(b"[]", "object"), (b"{", "UTF-8 JSON"), (b"\xff", "UTF-8 JSON")]:
            with self.subTest(data=data), self.assertRaisesRegex(RunnerError, diagnostic):
                read_metadata(data)

    def test_invalid_slugs(self):
        for name in ("", "A", "a b", "a--b", "a-"):
            with self.subTest(name=name), self.assertRaisesRegex(RunnerError, "lowercase"):
                check_slug(name)

    def test_gallery_manifest_requires_a_list_of_names(self):
        with TemporaryDirectory() as scratch:
            folder = Path(scratch) / "lens-monk-run"
            manifest = Path(scratch) / "manifest.json"
            export_gallery(from_zip(SAMPLE), folder, 32)
            with self.assertRaisesRegex(RunnerError, "regular Gallery manifest"):
                check_submission(folder, manifest)
            for data, diagnostic in [
                (b" " * 4097, "4 KiB"),
                (b"{", "UTF-8 JSON"),
                (b"{}", "only the runners list"),
                (b'{"runners":[123]}', "list of runner names"),
            ]:
                with self.subTest(diagnostic=diagnostic), self.assertRaisesRegex(RunnerError, diagnostic):
                    manifest.write_bytes(data)
                    check_submission(folder, manifest)
