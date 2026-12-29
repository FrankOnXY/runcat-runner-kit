"""Measure decoded runner frames without altering the input."""

from PIL import ImageChops

from .archive import Runner


def measure(runner: Runner) -> dict:
    images = runner.images
    alphas = [frame.getchannel("A") for frame in images]
    width, height = images[0].size
    transitions = []
    for left, right in zip(alphas, alphas[1:] + alphas[:1], strict=True):
        delta = ImageChops.difference(left, right).histogram()
        activity = sum(value * count for value, count in enumerate(delta))
        transitions.append(round(activity * 100 / (255 * width * height), 2))
    bounds = [box for alpha in alphas if (box := alpha.getbbox()) is not None]
    visible = None
    if bounds:
        visible = {
            "left": min(box[0] for box in bounds),
            "top": min(box[1] for box in bounds),
            "right": max(box[2] for box in bounds),
            "bottom": max(box[3] for box in bounds),
        }
    return {
        "schema_version": 1,
        "slug": runner.slug,
        "frame_count": len(images),
        "dimensions": {"width": width, "height": height},
        "visible_bounds": visible,
        "loop_alpha_change_percent": transitions[-1],
        "adjacent_alpha_change_percent": transitions[:-1],
        "distinct_frames": len({frame.tobytes() for frame in images}),
        "transparent_frames": [index for index, alpha in enumerate(alphas) if not alpha.getbbox()],
        "fully_opaque_frames": [
            index for index, alpha in enumerate(alphas) if alpha.getextrema() == (255, 255)
        ],
    }
