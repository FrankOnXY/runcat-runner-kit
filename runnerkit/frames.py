"""Decode and validate ordered transparent PNG runner frames."""

from io import BytesIO
import re

from PIL import Image, UnidentifiedImageError

from .metadata import RunnerError, check_slug

ENTRY_LIMIT = 512 * 1024
PNG_HEADER = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
FRAME = re.compile(r"(?P<slug>[a-z0-9-]+)-frame-(?P<index>0|[1-9][0-9]*)\.png")


def frame_key(name: str) -> tuple[str, int]:
    match = FRAME.fullmatch(name)
    if not match or len(match["index"]) > 2:
        raise RunnerError(f"Invalid frame filename: {name}")
    return check_slug(match["slug"]), int(match["index"])


def decode_png(data: bytes, name: str) -> Image.Image:
    if len(data) > ENTRY_LIMIT:
        raise RunnerError(f"{name} exceeds 512 KiB.")
    if len(data) < 29 or not data.startswith(PNG_HEADER) or data[28] != 0:
        raise RunnerError(f"{name} must be a non-interlaced PNG.")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    if not 10 <= width <= 100 or height != 36:
        raise RunnerError(f"{name} must be 10–100 px wide and exactly 36 px tall.")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != "PNG" or image.get_format_mimetype() == "image/apng":
                raise RunnerError(f"{name} must be a static PNG.")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            return image.convert("RGBA")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as error:
        raise RunnerError(f"Could not decode {name} as a PNG.") from error


def inspect_frames(frames: dict[str, bytes], slug: str) -> tuple[list[str], list[Image.Image]]:
    if not 2 <= len(frames) <= 30:
        raise RunnerError("A runner needs between 2 and 30 frames.")
    names = [f"{slug}-frame-{index}.png" for index in range(len(frames))]
    if set(frames) != set(names):
        raise RunnerError(f"Use consecutive names {slug}-frame-0.png through {names[-1]}.")
    images = [decode_png(frames[name], name) for name in names]
    if any(image.size != images[0].size for image in images):
        raise RunnerError("All frames must share the same dimensions.")
    return names, images
