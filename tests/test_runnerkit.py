import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from PIL import Image, ImageSequence

from runnerkit.archive import from_directory, from_zip, pack, preview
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
