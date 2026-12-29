import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from PIL import Image, ImageSequence

from runnerkit.analysis import measure
from runnerkit.archive import from_directory, from_frames, from_zip, pack, preview
from runnerkit.gallery import verify_preview
from runnerkit.metadata import LANGUAGES, RunnerError


class RunnerKitTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.runner = self.root / "test-runner"
        self.frames = self.runner / "frames"
        self.frames.mkdir(parents=True)
        (self.runner / "metadata.json").write_text(json.dumps({
            "author": "Test",
            "displayName": dict.fromkeys(LANGUAGES, "Test runner"),
            "type": "color",
            "tags": ["object"],
        }))
        for index in range(12):
            image = Image.new("RGBA", (24, 36), (index * 20, 10, 15, 255))
            image.save(self.frames / f"test-runner-frame-{index}.png")

    def test_round_trip_keeps_numeric_order_and_bytes(self):
        runner = from_directory(self.runner)
        output = self.root / "runner.zip"
        pack(runner, output)
        imported = from_zip(output)
        self.assertEqual(imported.names, [f"test-runner-frame-{i}.png" for i in range(12)])
        self.assertEqual(imported.frames, runner.frames)

    def test_round_trip_at_format_limits_keeps_holds_and_timing(self):
        source = self.root / "still.png"
        for count, width, duration in [(2, 10, 20), (30, 100, 1000)]:
            with self.subTest(count=count, width=width, duration=duration):
                Image.new("RGBA", (width, 36)).save(source)
                runner = from_frames("still", self.runner / "metadata.json", [source] * count)
                archive = self.root / f"still-{count}.zip"
                animation = self.root / f"still-{count}.png"
                pack(runner, archive)
                imported = from_zip(archive)
                self.assertEqual(imported.frames, runner.frames)
                self.assertEqual(len(imported.images), count)
                self.assertIsNone(measure(imported)["visible_bounds"])
                preview(imported, animation, duration)
                self.assertEqual(verify_preview(imported, animation), duration)

    def test_assembly_explains_missing_or_invalid_inputs(self):
        metadata = self.runner / "metadata.json"
        frame = self.frames / "test-runner-frame-0.png"
        missing = self.root / "missing"
        for path, frames, message in [
            (metadata, [frame], "between 2 and 30"),
            (metadata, [frame] * 31, "between 2 and 30"),
            (missing, [frame, frame], "regular metadata"),
            (metadata, [frame, missing], "regular PNG"),
        ]:
            with self.subTest(message=message, count=len(frames)), self.assertRaisesRegex(RunnerError, message):
                from_frames("example", path, frames)

    def test_directory_rejects_different_widths_and_invalid_frame_names(self):
        image = self.frames / "test-runner-frame-2.png"
        Image.new("RGBA", (25, 36)).save(image)
        with self.assertRaisesRegex(RunnerError, "same dimensions"):
            from_directory(self.runner)
        image.rename(self.frames / "frame-2.png")
        with self.assertRaisesRegex(RunnerError, "Invalid frame filename"):
            from_directory(self.runner)

    def test_directory_rejects_excess_frames_and_incomplete_layouts(self):
        for index in range(12, 31):
            (self.frames / f"test-runner-frame-{index}.png").touch()
        with self.assertRaisesRegex(RunnerError, "at most 30"):
            from_directory(self.runner)
        self.frames.rename(self.runner / "original-frames")
        with self.assertRaisesRegex(RunnerError, "regular frames"):
            from_directory(self.runner)
        self.frames.mkdir()
        with self.assertRaisesRegex(RunnerError, "between 2 and 30"):
            from_directory(self.runner)

    def test_import_requires_metadata_and_two_or_more_frames(self):
        archive = self.root / "runner.zip"
        with ZipFile(archive, "w") as output:
            output.writestr("frames/example-frame-0.png", (self.frames / "test-runner-frame-0.png").read_bytes())
        with self.assertRaisesRegex(RunnerError, "include metadata"):
            from_zip(archive)
        with ZipFile(archive, "a") as output:
            output.writestr("metadata.json", (self.runner / "metadata.json").read_bytes())
        with self.assertRaisesRegex(RunnerError, "2–30 frames"):
            from_zip(archive)

    def test_pack_refuses_overwrite(self):
        output = self.root / "already.zip"
        output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            pack(from_directory(self.runner), output)
        self.assertEqual(output.read_bytes(), b"existing")

    def test_wrong_height_and_frame_number_are_rejected(self):
        path = self.frames / "test-runner-frame-3.png"
        Image.new("RGBA", (24, 35)).save(path)
        with self.assertRaisesRegex(RunnerError, "36 px"):
            from_directory(self.runner)
        path.unlink()
        with self.assertRaisesRegex(RunnerError, "consecutive"):
            from_directory(self.runner)

    def test_zip_with_an_unexpected_file_is_rejected(self):
        output = self.root / "extra.zip"
        pack(from_directory(self.runner), output)
        with ZipFile(output, "a") as archive:
            archive.writestr("preview.png", b"unexpected")
        with self.assertRaisesRegex(RunnerError, "Unexpected ZIP entry"):
            from_zip(output)

    def test_preview_uses_equal_frame_durations(self):
        output = self.root / "preview.png"
        preview(from_directory(self.runner), output, 48)
        with Image.open(output) as image:
            self.assertEqual(image.n_frames, 12)
            self.assertEqual([frame.info["duration"] for frame in ImageSequence.Iterator(image)], [48] * 12)


    def test_preview_keeps_transparent_and_repeated_frames(self):
        transparent = Image.new("RGBA", (24, 36))
        transparent.save(self.frames / "test-runner-frame-1.png")
        transparent.save(self.frames / "test-runner-frame-2.png")
        runner = from_directory(self.runner)
        output = self.root / "preview.png"
        preview(runner, output, 48)
        with Image.open(output) as image:
            frames = [(frame.info["duration"], frame.tobytes()) for frame in ImageSequence.Iterator(image)]
        self.assertEqual(frames, [(48, frame.tobytes()) for frame in runner.images])


if __name__ == "__main__":
    unittest.main()
