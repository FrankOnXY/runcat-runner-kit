"""Creator-facing comparison behavior for validated ZIPs and directories."""

from base64 import b64decode, b64encode
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from runnerkit.archive import from_directory, pack
from runnerkit.cli import main
from runnerkit.comparison import compare
from runnerkit.metadata import metadata_template
from runnerkit.review import _holds

SAMPLE = Path(__file__).resolve().parents[1] / "examples/lens-monk-run.zip"


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory(prefix="runner comparison ")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def folder(self, side, sequence=(1, 2, 3), slug="demo", width=10):
        folder = self.root / side / slug
        frames = folder / "frames"
        frames.mkdir(parents=True)
        metadata = metadata_template("Test", "Creator", "color", ["object"])
        (folder / "metadata.json").write_bytes(metadata)
        for index, value in enumerate(sequence):
            image = Image.new("RGBA", (width, 36), (value, 0, 0, 255))
            image.save(frames / f"{slug}-frame-{index}.png")
        return folder

    def invoke(self, *arguments, status=0):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["compare", *map(str, arguments)])
        self.assertEqual(code, status, stderr.getvalue())
        if status == 1:
            self.assertEqual(stdout.getvalue(), "")
            return stderr.getvalue()
        self.assertEqual(stderr.getvalue(), "")
        return stdout.getvalue()

    def test_reencoded_zip_and_reformatted_metadata_are_equivalent(self):
        before = self.folder("before")
        after = self.folder("after")
        path = after / "frames/demo-frame-0.png"
        info = PngInfo()
        info.add_text("Comment", "Encoded by a different tool")
        with Image.open(path) as raw:
            image = raw.copy()
        image.save(path, compress_level=0, pnginfo=info)
        self.assertNotEqual(path.read_bytes(), (before / "frames/demo-frame-0.png").read_bytes())
        metadata = after / "metadata.json"
        metadata.write_text(json.dumps(json.loads(metadata.read_bytes())), encoding="utf-8")
        archive = self.root / "other-name.zip"
        pack(from_directory(after), archive)
        original = archive.read_bytes()
        output = self.invoke(before, archive, "--json", "--fail-on-change")
        self.assertEqual(output, self.invoke(archive, before, "--json"))
        report = json.loads(output)
        self.assertEqual(report["schema_version"], 1)
        self.assertFalse(report["changed"])
        self.assertEqual(report["metadata_changes"], {})
        self.assertEqual(report["summary"], {"unchanged": 3, "modified": 0, "added": 0, "removed": 0})
        self.assertEqual(archive.read_bytes(), original)
        self.assertIn("No changes", self.invoke(before, archive))

    def test_slug_author_tags_and_individual_translations_are_reported(self):
        before = self.folder("before")
        after = self.folder("after", slug="new-demo")
        path = after / "metadata.json"
        fields = json.loads(path.read_bytes())
        fields.update(author="New author", tags=["human"], type="monochrome")
        fields["displayName"]["zh-Hans"] = "测试"
        path.write_text(json.dumps(fields), encoding="utf-8")
        report = json.loads(self.invoke(before, after, "--json", "--fail-on-change", status=3))
        self.assertTrue(report["changed"])
        self.assertEqual(report["summary"]["unchanged"], 3)
        self.assertEqual(set(report["metadata_changes"]), {"author", "slug", "tags", "type", "displayName.zh-Hans"})
        self.assertEqual(report["metadata_changes"]["displayName.zh-Hans"], {"before": "Test", "after": "测试"})
        self.assertEqual(report["metadata_changes"]["slug"], {"before": "demo", "after": "new-demo"})
        self.assertIn("displayName.zh-Hans", self.invoke(before, after))

    def test_middle_insert_and_delete_preserve_the_remaining_matches(self):
        before = self.folder("before")
        after = self.folder("after", (1, 8, 2, 3))
        report = compare(before, after)
        self.assertEqual(report["summary"], {"unchanged": 3, "modified": 0, "added": 1, "removed": 0})
        self.assertEqual(report["frames"][1], {"before_index": None, "after_index": 1, "status": "added"})
        self.assertEqual(report["frames"][2], {"before_index": 1, "after_index": 2, "status": "unchanged"})
        self.assertIn("Added frame 1", self.invoke(before, after))
        reverse = compare(after, before)
        self.assertEqual(reverse["frames"][1], {"before_index": 1, "after_index": None, "status": "removed"})
        self.assertIn("Removed frame 1", self.invoke(after, before, "--fail-on-change", status=3))

    def test_repeated_hold_matches_the_earliest_frame(self):
        before = self.folder("before", (5, 5))
        after = self.folder("after", (5,) * 30)
        report = compare(before, after)
        self.assertEqual(report["frames"][1]["status"], "unchanged")
        self.assertEqual(report["summary"]["added"], 28)
        self.assertEqual(compare(after, before)["summary"]["removed"], 28)

    def test_rgb_and_alpha_edits_count_each_pixel_once(self):
        before = self.folder("before")
        after = self.folder("after")
        image = Image.new("RGBA", (10, 36), (2, 0, 0, 255))
        image.putpixel((0, 2), (200, 10, 0, 255))
        image.putpixel((9, 35), (2, 0, 0, 128))
        image.save(after / "frames/demo-frame-1.png")
        report = json.loads(self.invoke(before, after, "--json", "--fail-on-change", status=3))
        self.assertEqual(report["frames"][1], {
            "before_index": 1, "after_index": 1, "status": "modified",
            "changed_pixels": 2, "changed_percent": 0.56, "alpha_changed_pixels": 1,
            "bounds": [0, 2, 10, 36],
        })
        self.assertIn("Frame 1 -> 1: 2 changed pixels", self.invoke(before, after))

    def test_rgb_only_edits_are_detected_under_identical_alpha(self):
        before = self.folder("before")
        after = self.folder("after", (1, 2, 4))
        row = compare(before, after)["frames"][2]
        self.assertEqual(row["alpha_changed_pixels"], 0)
        self.assertEqual(row["changed_pixels"], 360)
        self.assertEqual(row["changed_percent"], 100.0)
        self.assertEqual(row["bounds"], [0, 0, 10, 36])

    def test_larger_canvas_reports_added_region_and_transparent_padding(self):
        before = self.folder("before")
        after = self.folder("after", width=20)
        image = Image.new("RGBA", (20, 36))
        image.paste((1, 0, 0, 255), (0, 0, 10, 36))
        image.save(after / "frames/demo-frame-0.png")
        report = compare(before, after)
        self.assertEqual([report["before"]["width"], report["after"]["width"]], [10, 20])
        self.assertEqual(report["summary"]["modified"], 3)
        self.assertEqual(report["frames"][0]["changed_pixels"], 0)
        self.assertIsNone(report["frames"][0]["bounds"])
        self.assertEqual(report["frames"][1]["changed_percent"], 50.0)
        self.assertEqual(report["frames"][1]["bounds"], [10, 0, 20, 36])
        self.assertIn("canvas size only", self.invoke(after, before))

    def test_visibility_and_loop_summary_track_transparent_holds(self):
        before = self.folder("before", (1, 1))
        after = self.folder("after", (1, 1))
        blank = Image.new("RGBA", (10, 36))
        for index in range(2):
            blank.save(before / f"frames/demo-frame-{index}.png")
        blank.save(after / "frames/demo-frame-1.png")
        report = compare(before, after)
        self.assertIsNone(report["before"]["visible_bounds"])
        self.assertEqual(report["before"]["transparent_frames"], [0, 1])
        self.assertEqual(report["after"]["transparent_frames"], [1])
        self.assertEqual(report["after"]["visible_bounds"], {"left": 0, "top": 0, "right": 10, "bottom": 36})
        self.assertEqual(report["after"]["loop_alpha_change_percent"], 100.0)
        text = self.invoke(before, after)
        self.assertIn("Loop alpha change: 0.00% -> 100.00%", text)
        self.assertIn("Transparent frames: [0, 1] -> [1]", text)

    def test_hidden_rgb_is_still_part_of_the_decoded_pixels(self):
        before = self.folder("before")
        after = self.folder("after")
        for folder, red in [(before, 0), (after, 1)]:
            image = Image.new("RGBA", (10, 36))
            image.putpixel((3, 4), (red, 0, 0, 0))
            image.save(folder / "frames/demo-frame-0.png")
        row = compare(before, after)["frames"][0]
        self.assertEqual(row["changed_pixels"], 1)
        self.assertEqual(row["alpha_changed_pixels"], 0)
        self.assertEqual(row["bounds"], [3, 4, 4, 5])
        self.assertIn("1 changed pixel (0.28%), 0 alpha changes", self.invoke(before, after))

    def test_unchanged_frames_skip_pixel_statistics(self):
        with patch("runnerkit.comparison._pixel_changes") as stats:
            compare(SAMPLE, SAMPLE)
        stats.assert_not_called()

    def test_frame_order_is_numeric_and_affects_comparison(self):
        sequence = list(range(12))
        before = self.folder("before", sequence)
        sequence[9], sequence[10] = sequence[10], sequence[9]
        after = self.folder("after", sequence)
        report = compare(before, after)
        self.assertEqual(report["summary"]["modified"], 2)
        edited = [frame["before_index"] for frame in report["frames"] if frame["status"] == "modified"]
        self.assertEqual(edited, [9, 10])

    def test_bad_input_identifies_side_and_writes_no_partial_json(self):
        invalid = self.root / "broken.zip"
        invalid.write_bytes(b"invalid")
        self.assertIn("Before input", self.invoke(invalid, SAMPLE, "--json", status=1))
        self.assertIn("After input", self.invoke(SAMPLE, invalid, "--json", "--fail-on-change", status=1))

    def test_valid_sample_is_stable_across_repeated_runs(self):
        first = self.invoke(SAMPLE, SAMPLE, "--json", "--fail-on-change")
        self.assertEqual(first, self.invoke(SAMPLE, SAMPLE, "--json", "--fail-on-change"))
        self.assertEqual(json.loads(first)["summary"]["unchanged"], 24)

    def test_html_matches_json_alignment_and_exit_code(self):
        before = self.folder("before")
        after = self.folder("after", (1, 8, 2, 3))
        output = self.root / "review.html"
        result = self.invoke(before, after, "--json", "--fail-on-change", "--html", output, status=3)
        self.assertEqual(result, self.invoke(before, after, "--json"))
        html = output.read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), html)
        self.assertIn('id="row-1" data-status="added"', html)
        self.assertIn("Before <span>Gap</span>", html)
        self.assertIn("After <span>#1</span>", html)
        self.assertEqual(html.count("<article "), 4)
        reverse = self.root / "reverse.html"
        self.assertEqual(self.invoke(after, before, "--html", reverse), self.invoke(after, before))
        self.assertIn("After <span>Gap</span>", reverse.read_text(encoding="utf-8"))

    def test_html_is_deterministic_offline_and_uses_pinned_assets(self):
        first = self.root / "a.html"
        second = self.root / "b.html"
        for path in (first, second):
            self.invoke(SAMPLE, SAMPLE, "--fail-on-change", "--html", path)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        html = first.read_text(encoding="utf-8")
        self.assertEqual(html.count("data:image/png;base64,"), 48)
        self.assertIn("default-src 'none'", html)
        for element in ("script", "style"):
            code, = re.findall(f"<{element}>(.*?)</{element}>", html, re.S)
            digest = b64encode(sha256(code.encode()).digest()).decode()
            self.assertIn(f"{element}-src 'sha256-{digest}'", html)
        self.assertNotIn('src="http', html)
        self.assertIn("Metadata unchanged", html)

    def test_html_metadata_is_text_and_png_ancillary_data_is_discarded(self):
        before, after = self.folder("before"), self.folder("after")
        meta = after / "metadata.json"
        data = json.loads(meta.read_bytes())
        data["author"] = "</script><img src=x> & 乙"
        meta.write_text(json.dumps(data), encoding="utf-8")
        info = PngInfo()
        info.add_text("Comment", "Irrelevant private comment")
        Image.new("RGBA", (10, 36), (1, 0, 0, 255)).save(after / "frames/demo-frame-0.png", pnginfo=info)
        output = self.root / "test.html"
        self.invoke(before, after, "--html", output, "--fail-on-change", status=3)
        html = output.read_text(encoding="utf-8")
        self.assertIn("&lt;/script&gt;&lt;img src=x&gt; &amp; 乙", html)
        self.assertEqual(html.count("</script>"), 1)
        self.assertEqual(html.count("Identical pixels"), 3)
        for payload in re.findall('data:image/png;base64,([^"]+)', html):
            self.assertNotIn(b"private comment", b64decode(payload))

    def test_difference_map_marks_invisible_rgb_and_prioritizes_alpha(self):
        before, after = self.folder("before"), self.folder("after")
        blank = Image.new("RGBA", (10, 36))
        blank.save(before / "frames/demo-frame-0.png")
        blank.putpixel((0, 0), (1, 0, 0, 0))
        blank.putpixel((3, 4), (4, 0, 0, 1))
        blank.save(after / "frames/demo-frame-0.png")
        output = self.root / "changes.html"
        self.invoke(before, after, "--html", output)
        html = output.read_text(encoding="utf-8")
        self.assertIn("#0 · Transparent", html)
        self.assertIn("2 px changed · 1 RGB only · 1 alpha · Bounds [0, 0, 4, 5]", html)
        overlay = re.findall('data:image/png;base64,([^"]+)', html)[2]
        with Image.open(BytesIO(b64decode(overlay))) as image:
            self.assertEqual(image.getpixel((0, 0)), (217, 51, 113, 255))
            self.assertEqual(image.getpixel((3, 4)), (0, 135, 121, 255))
            self.assertEqual(image.getpixel((5, 5))[3], 0)

    def test_different_width_uses_transparent_padding_without_stretching(self):
        before, after = self.folder("before"), self.folder("after", width=13)
        wide = Image.new("RGBA", (13, 36))
        wide.paste(Image.new("RGBA", (10, 36), (1, 0, 0, 255)))
        wide.save(after / "frames/demo-frame-0.png")
        output = self.root / "review.html"
        self.invoke(before, after, "--html", output)
        html = output.read_text(encoding="utf-8")
        self.assertIn("Canvas width only", html)
        payload = re.findall('data:image/png;base64,([^"]+)', html)[0]
        with Image.open(BytesIO(b64decode(payload))) as image:
            self.assertEqual(image.size, (13, 36))
            self.assertEqual(image.getpixel((9, 0))[3], 255)
            self.assertEqual(image.getpixel((10, 0))[3], 0)

    def test_loop_holds_keep_their_original_indices_across_seams_and_gaps(self):
        before = self.folder("before", (1, 1, 2, 3, 3, 1))
        after = self.folder("after", (4, 4, 4))
        self.assertEqual(_holds(from_directory(before).images), [(3, 2), (5, 3)])
        self.assertEqual(_holds(from_directory(after).images), [(0, 3)])
        output = self.root / "holds.html"
        self.invoke(before, after, "--html", output)
        html = output.read_text(encoding="utf-8")
        self.assertIn('#5 ↻ #1 · 3 frames', html)
        self.assertIn('Entire loop · 3 frames', html)
        self.assertIn('href="#row-3">#3–4 · 2 frames', html)

    def test_invalid_or_existing_output_cannot_change_inputs(self):
        before, after = self.folder("before"), self.folder("after")
        existing = self.root / "old.html"
        existing.write_bytes(b"keep")
        for path in (existing, before / "inside.html", after / "frames/inside.html",
                     self.root / "missing/report.html", self.root / "bad.txt"):
            with self.subTest(path=path):
                self.invoke(before, after, "--html", path, "--json", status=1)
                if path != existing:
                    self.assertFalse(path.exists())
        self.assertEqual(existing.read_bytes(), b"keep")
        output = self.root / "partial.html"
        self.invoke(before, self.root / "missing.zip", "--html", output, status=1)
        self.assertFalse(output.exists())

    def test_report_cannot_follow_a_directory_alias_into_an_input(self):
        before = self.folder("before")
        alias = self.root / "alias"
        try:
            alias.symlink_to(before / "frames", target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Directory links unavailable on this host: {error}")
        error = self.invoke(before, SAMPLE, "--html", alias / "inside.html", status=1)
        self.assertIn("outside both", error)
        self.assertFalse((before / "frames/inside.html").exists())
