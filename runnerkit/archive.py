"""Create and inspect the ZIP format consumed by RunCat Neo."""

from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from PIL import Image

from .frames import ENTRY_LIMIT, frame_key, inspect_frames
from .metadata import RunnerError, check_slug, read_metadata

ARCHIVE_LIMIT = 16 * 1024 * 1024


@dataclass
class Runner:
    slug: str
    metadata: dict
    metadata_bytes: bytes
    frames: dict[str, bytes]
    names: list[str]
    images: list[Image.Image]


def _runner(slug: str, metadata: bytes, frames: dict[str, bytes]) -> Runner:
    if len(metadata) > ENTRY_LIMIT:
        raise RunnerError("metadata.json exceeds 512 KiB.")
    decoded = read_metadata(metadata)
    names, images = inspect_frames(frames, slug)
    return Runner(slug, decoded, metadata, frames, names, images)


def _bounded_read(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(ENTRY_LIMIT + 1)
    if len(data) > ENTRY_LIMIT:
        raise RunnerError(f"{path.name} exceeds 512 KiB.")
    return data


def from_directory(path: Path) -> Runner:
    slug = check_slug(path.name)
    paths = list((path / "frames").iterdir())
    for frame in paths:
        frame_key(frame.name)
        if not frame.is_file() or frame.is_symlink():
            raise RunnerError(f"Expected a regular PNG: {frame.name}")
    if len(paths) > 30:
        raise RunnerError("A runner accepts at most 30 PNG frames.")
    frames = {frame.name: _bounded_read(frame) for frame in paths}
    return _runner(slug, _bounded_read(path / "metadata.json"), frames)


def from_zip(path: Path) -> Runner:
    if path.stat().st_size > ARCHIVE_LIMIT:
        raise RunnerError("Runner ZIP exceeds 16 MiB.")
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if not 3 <= len(entries) <= 31:
                raise RunnerError("ZIP must contain metadata.json and 2–30 frames.")
            names = [entry.filename for entry in entries]
            if len(set(names)) != len(names) or "metadata.json" not in names:
                raise RunnerError("ZIP entries must be unique and include metadata.json.")
            frames = {}
            slugs = set()
            for item in entries:
                name = item.filename
                if item.file_size > ENTRY_LIMIT or item.compress_type not in (ZIP_STORED, ZIP_DEFLATED) or item.flag_bits & 1:
                    raise RunnerError(f"Unsupported or oversized ZIP entry: {name}")
                if name == "metadata.json":
                    continue
                if not name.startswith("frames/") or name.count("/") != 1:
                    raise RunnerError(f"Unexpected ZIP entry: {name}")
                filename = name.removeprefix("frames/")
                slug, _ = frame_key(filename)
                slugs.add(slug)
                frames[filename] = archive.read(item)
            if len(slugs) != 1:
                raise RunnerError("ZIP frames must use a single runner name.")
            return _runner(slugs.pop(), archive.read("metadata.json"), frames)
    except (BadZipFile, RuntimeError, NotImplementedError) as error:
        raise RunnerError("The file is not a valid runner ZIP.") from error


def pack(runner: Runner, output: Path) -> None:
    entries = {"metadata.json": runner.metadata_bytes}
    entries.update((f"frames/{name}", runner.frames[name]) for name in runner.names)
    with ZipFile(output, "x", allowZip64=False) as archive:
        for name, contents in entries.items():
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, contents)


def preview(runner: Runner, output: Path, duration: int) -> None:
    if not 20 <= duration <= 1000:
        raise RunnerError("Preview frame duration must be 20–1000 ms.")
    with output.open("xb") as stream:
        runner.images[0].save(
            stream, format="PNG", save_all=True, append_images=runner.images[1:],
            duration=duration, loop=0, disposal=1, blend=0,
        )
