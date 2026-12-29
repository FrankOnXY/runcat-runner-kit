"""Measure decoded runner frames without altering the input."""

from itertools import pairwise

from PIL import Image, ImageChops

from .archive import Runner


def _alpha_change(left: Image.Image, right: Image.Image) -> float:
    delta = ImageChops.difference(left, right).histogram()
    activity = sum(value * count for value, count in enumerate(delta))
    return round(activity * 100 / (255 * left.width * left.height), 2)


def alpha_summary(alphas: list[Image.Image]) -> dict:
    """Measure the occupied canvas and the last-to-first transition."""
    boxes = [alpha.getbbox() for alpha in alphas]
    bounds = [box for box in boxes if box is not None]
    visible = None
    if bounds:
        visible = {
            "left": min(box[0] for box in bounds),
            "top": min(box[1] for box in bounds),
            "right": max(box[2] for box in bounds),
            "bottom": max(box[3] for box in bounds),
        }
    return {
        "visible_bounds": visible,
        "loop_alpha_change_percent": _alpha_change(alphas[-1], alphas[0]),
        "transparent_frames": [index for index, box in enumerate(boxes) if box is None],
    }


def measure(runner: Runner) -> dict:
    images = runner.images
    alphas = [frame.getchannel("A") for frame in images]
    width, height = images[0].size
    summary = alpha_summary(alphas)
    return {
        "schema_version": 1,
        "slug": runner.slug,
        "frame_count": len(images),
        "dimensions": {"width": width, "height": height},
        "visible_bounds": summary["visible_bounds"],
        "loop_alpha_change_percent": summary["loop_alpha_change_percent"],
        "adjacent_alpha_change_percent": [_alpha_change(left, right) for left, right in pairwise(alphas)],
        "distinct_frames": len({frame.tobytes() for frame in images}),
        "transparent_frames": summary["transparent_frames"],
        "fully_opaque_frames": [
            index for index, alpha in enumerate(alphas) if alpha.getextrema() == (255, 255)
        ],
    }
