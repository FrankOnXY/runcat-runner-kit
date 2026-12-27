"""Measure decoded runner frames without altering the input."""

from PIL import ImageChops

from .archive import Runner


def measure(runner: Runner) -> dict:
    images = runner.images
    alphas = [frame.getchannel("A") for frame in images]
    width, height = images[0].size
    transitions = []
    for left, right in zip(alphas, alphas[1:] + alphas[:1]):
        delta = ImageChops.difference(left, right).histogram()
        activity = sum(value * count for value, count in enumerate(delta))
        transitions.append(round(activity * 100 / (255 * width * height), 2))
    return {
        "frame_count": len(images),
        "dimensions": {"width": width, "height": height},
        "loop_alpha_change_percent": transitions[-1],
        "adjacent_alpha_change_percent": transitions[:-1],
        "distinct_frames": len({frame.tobytes() for frame in images}),
        "transparent_frames": [index for index, alpha in enumerate(alphas) if not alpha.getbbox()],
        "fully_opaque_frames": [
            index for index, alpha in enumerate(alphas) if alpha.getextrema() == (255, 255)
        ],
    }
