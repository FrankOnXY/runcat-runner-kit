"""Measure the bundled runner's visibility and loop continuity."""

from itertools import pairwise
from pathlib import Path
import statistics
import sys

from PIL import ImageChops

from runnerkit.archive import Runner, from_directory
from runnerkit.gallery import verify_preview


def quality_report(runner: Runner, duration: int) -> dict:
    frames = runner.images
    alphas = [frame.getchannel("A") for frame in frames]
    width, height = frames[0].size

    def distance(a, b):
        histogram = ImageChops.difference(a, b).histogram()
        return sum(value * count for value, count in enumerate(histogram)) / (255 * width * height)

    intra = [distance(left, right) for left, right in pairwise(alphas)]
    loop = distance(alphas[-1], alphas[0])
    return {
        "frames": len(frames),
        "distinct_frames": len({frame.tobytes() for frame in frames}),
        "size": [width, height],
        "frame_ms": duration,
        "cycle_ms": duration * len(frames),
        "localized_names": len(runner.metadata["displayName"]),
        "transparent_corners": all(
            alpha.getpixel((x, y)) == 0
            for alpha in alphas for x in (0, width - 1) for y in (0, height - 1)
        ),
        "adjacent_alpha_change_median_percent": round(statistics.median(intra) * 100, 2),
        "loop_alpha_change_percent": round(loop * 100, 2),
        "maximum_adjacent_alpha_change_percent": round(max(intra) * 100, 2),
    }


if __name__ == "__main__":
    import json
    folder = Path(sys.argv[1])
    runner = from_directory(folder)
    report = quality_report(runner, verify_preview(runner, folder / "preview.png"))
    print(json.dumps(report, indent=2))
