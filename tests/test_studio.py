"""Loop editing and verified handoffs from CLI inputs."""

from base64 import b64encode
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from html import unescape
from io import BytesIO, StringIO, TextIOWrapper
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from runnerkit.archive import from_zip, write_directory
from runnerkit.cli import main
from runnerkit.delivery import check_delivery
from runnerkit.studio import _changes, source_id


SAMPLE = Path(__file__).resolve().parents[1] / "examples/lens-monk-run.zip"


class LoopStudioTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory(prefix="loop studio ")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.runner = from_zip(SAMPLE)
        self.page = self.root / "studio.html"
        self.output = self.root / "result"
        self.source = self.root / self.runner.slug
        write_directory(self.runner, self.source)
        self.plan = {
            "schema_version": 1, "source_sha256": source_id(self.runner), "frame_ms": 40,
            "order": [7, 8, 8, 3, 7],
        }
        self.recipe = json.dumps(self.plan).encode()

    def invoke(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with (
            TextIOWrapper(BytesIO(self.recipe)) as stream, patch("sys.stdin", stream),
            redirect_stdout(out), redirect_stderr(err),
        ):
            actual = main(list(map(str, args)))
        self.assertEqual(actual, status, err.getvalue())
        if status:
            self.assertFalse(out.getvalue())
            return err.getvalue()
        self.assertFalse(err.getvalue())
        return out.getvalue()

    def load_state(self):
        html = self.page.read_text(encoding="utf-8")
        data, = re.findall('data-state="([^"]+)"', html)
        return json.loads(unescape(data))

    def test_default_editor_binds_to_the_source_without_embedding_paths(self):
        self.invoke("studio", SAMPLE, self.page)
        html = self.page.read_text(encoding="utf-8")
        state = self.load_state()
        self.assertEqual(state["plan"]["order"], list(range(24)))
        self.assertEqual(state["plan"]["frame_ms"], 48)
        self.assertEqual(html.count("data:image/png;base64,"), 24)
        self.assertNotIn(str(SAMPLE), html)
        self.assertNotIn('src="http', html)
        self.assertIn("default-src 'none'", html)
        for tag in ("style", "script"):
            code, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
            value = b64encode(sha256(code.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{value}'", html)
        other = self.root / "other.html"
        self.invoke("studio", self.source, other)
        self.assertEqual(self.page.read_bytes(), other.read_bytes())

    def test_transition_matrix_is_symmetric_and_includes_invisible_rgb(self):
        left, right = self.runner.images[:2]
        right.paste(left)
        left.putpixel((1, 2), (0, 0, 0, 0))
        right.putpixel((1, 2), (1, 0, 0, 0))
        matrix = _changes(self.runner)
        self.assertEqual(matrix[0][1], 1)
        for i, row in enumerate(matrix):
            self.assertEqual(row[i], 0)
            self.assertEqual(row, [col[i] for col in matrix])

    def test_resume_and_render_preserve_source_pngs_timing_and_metadata(self):
        self.invoke("studio", self.source, self.page, "--resume")
        self.assertEqual(self.load_state()["plan"], self.plan)
        before = SAMPLE.read_bytes()
        text = self.invoke("apply-loop", SAMPLE, self.output)
        report = check_delivery(self.output)
        self.assertEqual(json.loads(text), report)
        self.assertEqual(report["cycle_ms"], 200)
        self.assertEqual(report["frame_ms"], 40)
        self.assertEqual(report["frames"]["distinct_frames"], 3)
        self.assertEqual(text, self.invoke("check-delivery", self.output))
        self.assertEqual(SAMPLE.read_bytes(), before)
        rebuilt = from_zip(self.output / report["import_zip"])
        self.assertEqual(rebuilt.metadata_bytes, self.runner.metadata_bytes)
        for name, old in zip(rebuilt.names, self.plan["order"], strict=True):
            self.assertEqual(rebuilt.frames[name], self.runner.frames[self.runner.names[old]])
        other = self.root / "repeat"
        self.invoke("apply-loop", self.source, other)
        for path in self.output.rglob("*"):
            if path.is_file():
                self.assertEqual(path.read_bytes(), (other / path.relative_to(self.output)).read_bytes())

    def test_refuse_changed_png_or_metadata_even_if_source_count_is_unchanged(self):
        first = self.source / "frames" / self.runner.names[0]
        first.write_bytes(self.runner.frames[self.runner.names[1]])
        self.assertIn("mismatch", self.invoke("apply-loop", self.source, self.output, status=1))
        first.write_bytes(self.runner.frames[self.runner.names[0]])
        (self.source / "metadata.json").write_bytes(self.runner.metadata_bytes + b" ")
        self.assertIn("mismatch", self.invoke("studio", self.source, self.page, "--resume", status=1))
        self.assertFalse(self.output.exists())
        self.assertFalse(self.page.exists())

    def test_strict_recipe_validation_precedes_output(self):
        changes = [{"order": value} for value in (None, [1], [0] * 31, [0, -1], [0, 24], [True, 0], [0.0, 1])]
        changes += [{"frame_ms": value} for value in (19, 1001, True, 20.0, "90")]
        changes += [{"schema_version": True}, {"schema_version": 2}, {"extra": 1}]
        samples = [json.dumps({**self.plan, **change}).encode() for change in changes]
        samples += [b"[]", b"{}", b" " * 4097, b'{"a":0,"a":0}', b"\xff", b"[" * 2000]
        for sample in samples:
            with self.subTest(sample=sample[:140]):
                self.recipe = sample
                self.invoke("apply-loop", SAMPLE, self.output, status=1)
                self.assertFalse(self.output.exists())
        self.assertFalse(self.output.exists())

    def test_recipe_cannot_choose_a_file_or_redirect_output(self):
        self.recipe = json.dumps({**self.plan, "path": "unrequested.png"}).encode()
        for command in (("studio", SAMPLE, self.page, "--resume"), ("apply-loop", SAMPLE, self.output)):
            self.assertIn("exactly four fields", self.invoke(*command, status=1))
        self.assertFalse(self.output.exists())
        self.assertFalse(self.page.exists())

    def test_interactive_use_explains_input_redirection(self):
        err = StringIO()
        with patch("sys.stdin", None), redirect_stderr(err):
            code = main(["apply-loop", str(SAMPLE), str(self.output)])
        self.assertEqual(code, 1)
        self.assertIn("standard input", err.getvalue())
        self.assertFalse(self.output.exists())

    def test_limits_and_no_overwrite(self):
        with patch.object(Path, "resolve", side_effect=RuntimeError("recursive link")):
            self.assertIn("Cannot resolve", self.invoke("studio", SAMPLE, self.page, status=1))
        self.assertFalse(self.page.exists())
        self.invoke("studio", SAMPLE, self.page, "--duration", "20")
        self.assertEqual(self.load_state()["plan"]["frame_ms"], 20)
        original = self.page.read_bytes()
        self.invoke("studio", SAMPLE, self.page, status=1)
        self.assertEqual(self.page.read_bytes(), original)
        self.invoke("studio", SAMPLE, self.root / "bad.txt", status=1)
        self.invoke("studio", SAMPLE, self.root / "bad.html", "--duration", "0", status=1)
        self.invoke("studio", self.source, self.source / "inside.html", status=1)
        self.invoke("apply-loop", self.source, self.source / "inside", status=1)
        self.assertFalse((self.source / "inside").exists())
        self.recipe = json.dumps({**self.plan, "order": [1] * 30, "frame_ms": 1000}).encode()
        self.invoke("apply-loop", SAMPLE, self.output)
        self.invoke("apply-loop", SAMPLE, self.output, status=1)
        self.assertEqual(check_delivery(self.output)["cycle_ms"], 30000)
