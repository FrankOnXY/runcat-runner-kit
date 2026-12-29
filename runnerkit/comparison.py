"""Compare validated runner data in playback order without rewriting either input."""

from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from PIL import Image, ImageChops

from .analysis import alpha_summary
from .archive import Runner
from .batch import load_runner
from .metadata import RunnerError


def _load(path: Path, side: str) -> Runner:
    try:
        return load_runner(path)
    except (OSError, RunnerError) as error:
        raise RunnerError(f"{side} input {path}: {error}") from error


def _description(runner: Runner) -> dict:
    width, height = runner.images[0].size
    return {
        "slug": runner.slug,
        "width": width,
        "height": height,
        "frame_count": len(runner.images),
        **alpha_summary([image.getchannel("A") for image in runner.images]),
    }


def _fields(runner: Runner) -> dict:
    metadata = runner.metadata
    return {
        "slug": runner.slug,
        "author": metadata["author"],
        "type": metadata["type"],
        "tags": metadata["tags"],
        **{f"displayName.{key}": value for key, value in metadata["displayName"].items()},
    }


def _align(before: list[Image.Image], after: list[Image.Image]) -> Iterator[tuple[int | None, int | None, str]]:
    """Minimum edits, preferring exact matches and then substitution on ties."""
    # Compare integer IDs in the matrix. Equal decoded frames share one ID,
    # including repeated holds. Dictionary keys preserve exact byte equality.
    ids = {}

    def identity(image: Image.Image) -> int:
        return ids.setdefault((image.size, image.tobytes()), len(ids))

    left = [identity(image) for image in before]
    right = [identity(image) for image in after]
    n, m = len(left), len(right)
    # cost[i][j] is the edit distance between the two suffixes starting at i and j.
    cost = [[0] * (m + 1) for _ in range(n + 1)]
    cost[n] = list(range(m, -1, -1))
    for i in reversed(range(n)):
        cost[i][m] = n - i
        for j in reversed(range(m)):
            if left[i] == right[j]:
                cost[i][j] = cost[i + 1][j + 1]
            else:
                cost[i][j] = 1 + min(cost[i + 1][j + 1], cost[i + 1][j], cost[i][j + 1])

    i = j = 0
    while i < n or j < m:
        if i < n and j < m and cost[i][j] == cost[i + 1][j + 1] + (left[i] != right[j]):
            yield i, j, "unchanged" if left[i] == right[j] else "modified"
            i += 1
            j += 1
        elif i < n and cost[i][j] == cost[i + 1][j] + 1:
            yield i, None, "removed"
            i += 1
        else:
            yield None, j, "added"
            j += 1


def _canvas(image: Image.Image, width: int) -> Image.Image:
    if image.width == width:
        return image
    padded = Image.new("RGBA", (width, image.height))
    padded.paste(image)
    return padded


def _pixel_changes(before: Image.Image, after: Image.Image) -> dict:
    # The runner format fixes height at 36. Extend narrower frames on the right.
    width = max(before.width, after.width)
    delta = ImageChops.difference(_canvas(before, width), _canvas(after, width))
    red, green, blue, alpha = delta.split()
    # RGBA.getbbox() defaults to the alpha band and misses RGB-only edits.
    mask = ImageChops.lighter(ImageChops.lighter(red, green), ImageChops.lighter(blue, alpha))
    area = width * delta.height
    count = area - mask.histogram()[0]
    return {
        "changed_pixels": count,
        "changed_percent": round(100 * count / area, 2),
        "alpha_changed_pixels": area - alpha.histogram()[0],
        "bounds": list(box) if (box := mask.getbbox()) else None,
    }


def compare(before_path: Path, after_path: Path) -> dict:
    before = _load(before_path, "Before")
    after = _load(after_path, "After")
    old, new = _fields(before), _fields(after)
    metadata = {
        key: {"before": old[key], "after": new[key]}
        for key in sorted(old) if old[key] != new[key]
    }
    frames = []
    for i, j, status in _align(before.images, after.images):
        frame = {"before_index": i, "after_index": j, "status": status}
        if status == "modified":
            frame.update(_pixel_changes(before.images[i], after.images[j]))
        frames.append(frame)

    counts = Counter(frame["status"] for frame in frames)
    return {
        "schema_version": 1,
        "changed": bool(metadata or counts["added"] or counts["removed"] or counts["modified"]),
        "before": _description(before),
        "after": _description(after),
        "metadata_changes": metadata,
        "summary": {key: counts[key] for key in ("unchanged", "modified", "added", "removed")},
        "frames": frames,
    }


def comparison_text(report: dict) -> str:
    lines = []
    for side in ("before", "after"):
        info = report[side]
        lines.append(f"{side.title()}: {info['slug']} ({info['width']}x{info['height']}, {info['frame_count']} frames)")
    if not report["changed"]:
        return "\n".join([*lines, "No changes to runner metadata or decoded frames."])
    for key, values in report["metadata_changes"].items():
        lines.append(f"{key}: {values['before']!r} -> {values['after']!r}")
    old, new = report["before"], report["after"]
    for key, label in (("visible_bounds", "Visible bounds"), ("transparent_frames", "Transparent frames")):
        if old[key] != new[key]:
            lines.append(f"{label}: {old[key]} -> {new[key]}")
    seam = "loop_alpha_change_percent"
    if old[seam] != new[seam]:
        lines.append(f"Loop alpha change: {old[seam]:.2f}% -> {new[seam]:.2f}%")
    lines.append("Frames: " + ", ".join(f"{count} {key}" for key, count in report["summary"].items()))
    for frame in report["frames"]:
        i, j = frame["before_index"], frame["after_index"]
        if frame["status"] == "added":
            lines.append(f"Added frame {j}")
        elif frame["status"] == "removed":
            lines.append(f"Removed frame {i}")
        elif frame["status"] == "modified":
            region = f"bounds {frame['bounds']}" if frame["bounds"] else "canvas size only"
            unit = "pixel" if frame["changed_pixels"] == 1 else "pixels"
            alpha_unit = "change" if frame["alpha_changed_pixels"] == 1 else "changes"
            lines.append(
                f"Frame {i} -> {j}: {frame['changed_pixels']} changed {unit} "
                f"({frame['changed_percent']:.2f}%), {frame['alpha_changed_pixels']} alpha {alpha_unit}, {region}"
            )
    return "\n".join(lines)
