"""Shared pixel geometry for comparison reports."""

from PIL import Image, ImageChops


def canvas(image: Image.Image, width: int) -> Image.Image:
    if image.width == width:
        return image
    padded = Image.new("RGBA", (width, image.height))
    padded.paste(image)
    return padded


def change_masks(before: Image.Image, after: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Return nonzero channel differences for all edits and alpha edits respectively."""
    # The runner format fixes height at 36. Extend narrower frames on the right.
    width = max(before.width, after.width)
    delta = ImageChops.difference(canvas(before, width), canvas(after, width))
    red, green, blue, alpha = delta.split()
    # RGBA.getbbox() defaults to the alpha band and misses RGB-only edits.
    mask = ImageChops.lighter(ImageChops.lighter(red, green), ImageChops.lighter(blue, alpha))
    return mask, alpha
