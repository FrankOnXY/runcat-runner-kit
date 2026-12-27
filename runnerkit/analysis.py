"""Measure decoded runner frames without altering the input."""

from .archive import Runner


def measure(runner: Runner) -> dict:
    images = runner.images
    alphas = [frame.getchannel("A") for frame in images]
    return {
        "frame_count": len(images),
        "distinct_frames": len({frame.tobytes() for frame in images}),
        "transparent_frames": [index for index, alpha in enumerate(alphas) if not alpha.getbbox()],
        "fully_opaque_frames": [
            index for index, alpha in enumerate(alphas) if alpha.getextrema() == (255, 255)
        ],
    }
