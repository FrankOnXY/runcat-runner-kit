"""Prepare and verify assets for submission to the Runner Gallery."""

from io import BytesIO
import json
from pathlib import Path
from itertools import islice

from PIL import Image, UnidentifiedImageError

from .archive import Runner, from_directory, write_directory
from .metadata import RunnerError, check_slug, unique_json_object

MANIFEST_LIMIT = 4 * 1024
PREVIEW_LIMIT = 512 * 1024


def export_gallery(runner: Runner, output: Path, duration: int) -> None:
    write_directory(runner, output, duration=duration)


def verify_preview(runner: Runner, path: Path) -> int:
    """Require one evenly timed frame for each ordered runner image."""
    try:
        if path.is_symlink() or not path.is_file():
            raise RunnerError("Expected a regular preview.png file.")
        with path.open("rb") as stream:
            data = stream.read(PREVIEW_LIMIT + 1)
        if len(data) > PREVIEW_LIMIT:
            raise RunnerError("Preview exceeds 512 KiB.")
        with Image.open(BytesIO(data)) as animation:
            if (
                animation.format != "PNG"
                or animation.n_frames != len(runner.images)
                or animation.info.get("default_image")
                or animation.info.get("loop") != 0
                or animation.size != runner.images[0].size
            ):
                raise RunnerError("Preview must be a looping APNG with matching dimensions and frame count.")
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
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, EOFError, SyntaxError) as error:
        raise RunnerError(f"Could not decode preview: {path}") from error



def check_submission(path: Path, manifest: Path | None = None) -> tuple[Runner, int]:
    """Check one prepared Gallery directory and optional manifest membership."""
    if not path.is_dir() or path.is_symlink():
        raise RunnerError("Expected a Gallery submission directory.")
    if {item.name for item in islice(path.iterdir(), 4)} != {"metadata.json", "frames", "preview.png"}:
        raise RunnerError("Gallery directory must contain only metadata.json, frames/, and preview.png.")
    runner = from_directory(path)
    duration = verify_preview(runner, path / "preview.png")
    if manifest is not None:
        _check_manifest(manifest, runner.slug)
    return runner, duration


def _check_manifest(path: Path, slug: str) -> None:
    if not path.is_file():
        raise RunnerError("Expected a regular Gallery manifest file.")
    with path.open("rb") as stream:
        data = stream.read(MANIFEST_LIMIT + 1)
    if len(data) > MANIFEST_LIMIT:
        raise RunnerError("Gallery manifest exceeds 4 KiB.")
    try:
        manifest = json.loads(data.decode("utf-8"), object_pairs_hook=unique_json_object)
    except RecursionError as error:
        raise RunnerError("Gallery manifest is nested too deeply.") from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RunnerError("Gallery manifest must contain UTF-8 JSON.") from error
    if not isinstance(manifest, dict) or manifest.keys() != {"runners"}:
        raise RunnerError("Gallery manifest must contain only the runners list.")
    slugs = manifest["runners"]
    if not isinstance(slugs, list) or any(not isinstance(item, str) for item in slugs):
        raise RunnerError("Gallery manifest must contain a list of runner names.")
    for item in slugs:
        check_slug(item)
    if slugs != sorted(set(slugs)):
        raise RunnerError("Gallery manifest must be sorted and contain unique runner names.")
    if slug not in slugs:
        raise RunnerError(f"Gallery manifest is missing {slug}.")
