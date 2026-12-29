"""Create and inspect the ZIP format consumed by RunCat Neo."""

from contextlib import contextmanager
from dataclasses import dataclass, replace
from itertools import islice
from pathlib import Path
from shutil import rmtree
from stat import S_IFMT, S_IFREG
from struct import pack as struct_pack
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo
from zlib import compress, crc32, error as ZlibError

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
    frames_dir = path / "frames"
    metadata = path / "metadata.json"
    if frames_dir.is_symlink() or not frames_dir.is_dir():
        raise RunnerError("Expected a regular frames/ directory.")
    if metadata.is_symlink() or not metadata.is_file():
        raise RunnerError("Expected a regular metadata.json file.")
    paths = list(islice(frames_dir.iterdir(), 31))
    if len(paths) > 30:
        raise RunnerError("A runner accepts at most 30 PNG frames.")
    for frame in paths:
        frame_key(frame.name)
        if frame.is_symlink() or not frame.is_file():
            raise RunnerError(f"Expected a regular PNG: {frame.name}")
    frames = {frame.name: _bounded_read(frame) for frame in paths}
    return _runner(slug, _bounded_read(metadata), frames)


def from_frames(slug: str, metadata: Path, frames: list[Path]) -> Runner:
    """Create a runner from ordered PNG inputs and existing Gallery metadata."""
    check_slug(slug)
    if not 2 <= len(frames) <= 30:
        raise RunnerError("Pass between 2 and 30 ordered PNG files.")
    if not metadata.is_file():
        raise RunnerError("Expected a regular metadata JSON file.")
    result = {}
    for index, frame in enumerate(frames):
        if not frame.is_file():
            raise RunnerError(f"Expected a regular PNG file: {frame}")
        result[f"{slug}-frame-{index}.png"] = _bounded_read(frame)
    return _runner(slug, _bounded_read(metadata), result)


def from_zip(path: Path) -> Runner:
    if not path.is_file():
        raise RunnerError("Expected a regular runner ZIP file.")
    if path.stat().st_size > ARCHIVE_LIMIT:
        raise RunnerError("Runner ZIP exceeds 16 MiB.")
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if any(entry.orig_filename != entry.filename for entry in entries):
                raise RunnerError("Runner ZIP contains an invalid entry name.")
            names = [entry.filename for entry in entries]
            if len(set(names)) != len(names) or "metadata.json" not in names:
                raise RunnerError("ZIP entries must be unique and include metadata.json.")
            members = [entry for entry in entries if not (entry.filename == "frames/" and entry.file_size == 0)]
            if not 3 <= len(members) <= 31:
                raise RunnerError("ZIP must contain metadata.json and 2–30 frames.")
            frames = {}
            slugs = set()
            for item in members:
                name = item.filename
                if item.create_system == 3 and S_IFMT(item.external_attr >> 16) not in (0, S_IFREG):
                    raise RunnerError(f"Expected a regular ZIP entry: {name}")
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
    except (BadZipFile, RuntimeError, NotImplementedError, ZlibError) as error:
        raise RunnerError("The file is not a valid runner ZIP.") from error


def rename_runner(runner: Runner, slug: str) -> Runner:
    check_slug(slug)
    names = [f"{slug}-frame-{index}.png" for index in range(len(runner.names))]
    frames = {new: runner.frames[old] for new, old in zip(names, runner.names, strict=True)}
    return replace(runner, slug=slug, names=names, frames=frames)


@contextmanager
def new_output(output: Path):
    """Write exclusively and clean up an incomplete file on failure."""
    stream = output.open("xb")
    try:
        with stream:
            yield stream
    except BaseException:
        try:
            output.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def pack(runner: Runner, output: Path) -> None:
    entries = {"metadata.json": runner.metadata_bytes}
    entries.update((f"frames/{name}", runner.frames[name]) for name in runner.names)
    with new_output(output) as stream, ZipFile(stream, "w", allowZip64=False) as archive:
        for name, contents in entries.items():
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, contents)


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct_pack(">I", len(data)) + kind + data + struct_pack(">I", crc32(kind + data))


def preview(runner: Runner, output: Path, duration: int) -> None:
    if not 20 <= duration <= 1000:
        raise RunnerError("Preview frame duration must be 20–1000 ms.")
    width, height = runner.images[0].size
    row_size = width * 4  # One byte per RGBA channel.
    with new_output(output) as stream:
        stream.write(b"\x89PNG\r\n\x1a\n")
        stream.write(_png_chunk(b"IHDR", struct_pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        stream.write(_png_chunk(b"acTL", struct_pack(">II", len(runner.images), 0)))
        sequence = 0
        for index, image in enumerate(runner.images):
            # Encode complete source frames so that even transparent holds retain their timing.
            control = struct_pack(">IIIIIHHBB", sequence, width, height, 0, 0, duration, 1000, 0, 0)
            stream.write(_png_chunk(b"fcTL", control))
            sequence += 1
            pixels = image.tobytes()
            rows = (b"\0" + pixels[start:start + row_size] for start in range(0, len(pixels), row_size))
            compressed = compress(b"".join(rows))
            if index == 0:
                stream.write(_png_chunk(b"IDAT", compressed))
            else:
                stream.write(_png_chunk(b"fdAT", struct_pack(">I", sequence) + compressed))
                sequence += 1
        stream.write(_png_chunk(b"IEND", b""))



@contextmanager
def new_directory(output: Path):
    """Reserve a new directory and remove it if writing fails."""
    output.mkdir()
    try:
        yield output
    except BaseException:
        rmtree(output, ignore_errors=True)
        raise


def write_directory(runner: Runner, output: Path, *, duration: int | None = None) -> None:
    """Write a new editable folder from validated, in-memory runner data."""
    if output.name != runner.slug:
        raise RunnerError(f"Name the output directory {runner.slug}.")
    with new_directory(output):
        frames = output / "frames"
        frames.mkdir()
        (output / "metadata.json").write_bytes(runner.metadata_bytes)
        for name in runner.names:
            (frames / name).write_bytes(runner.frames[name])
        if duration is not None:
            preview(runner, output / "preview.png", duration)
