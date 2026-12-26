"""Prepare and verify assets for submission to the Runner Gallery."""

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .archive import Runner, write_directory
from .metadata import RunnerError


def export_gallery(runner: Runner, output: Path, duration: int) -> None:
    write_directory(runner, output, duration=duration)


def verify_preview(runner: Runner, path: Path) -> int:
    """Require one evenly timed frame for each ordered runner image."""
    try:
        with Image.open(path) as animation:
            if (
                animation.format != "PNG"
                or animation.n_frames != len(runner.images)
                or animation.info.get("default_image")
                or animation.size != runner.images[0].size
            ):
                raise RunnerError("Preview must be an APNG with matching dimensions and frame count.")
            durations = set()
            for index, expected in enumerate(runner.images):
                animation.seek(index)
                if animation.convert("RGBA").tobytes() != expected.tobytes():
                    raise RunnerError(f"Preview pixels differ at frame {index}.")
                durations.add(animation.info.get("duration"))
            if len(durations) != 1 or None in durations:
                raise RunnerError("Preview frames must use one common duration.")
            duration = durations.pop()
            if not 20 <= duration <= 1000 or duration != int(duration):
                raise RunnerError("Preview frame duration must be a whole number from 20–1000 ms.")
            return int(duration)
    except (UnidentifiedImageError, OSError, EOFError) as error:
        raise RunnerError(f"Could not decode preview: {path}") from error
