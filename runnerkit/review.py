"""Render a self-contained, read-only comparison from validated inputs."""

from base64 import b64encode
from hashlib import sha256
from html import escape
from importlib.resources import files
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageChops

from .archive import Runner, new_output
from .metadata import RunnerError
from .pixels import canvas, change_masks


def _png(image: Image.Image, width: int) -> str:
    # Start fresh to discard source text, profiles and other PNG ancillary data.
    clean = Image.new("RGBA", (width, image.height))
    clean.paste(image)
    data = BytesIO()
    clean.save(data, format="PNG")
    return "data:image/png;base64," + b64encode(data.getvalue()).decode("ascii")


def _overlay(left: Image.Image, right: Image.Image) -> Image.Image:
    mask, alpha = change_masks(left, right)
    context = ImageChops.lighter(*(canvas(im, mask.width).getchannel("A") for im in (left, right)))
    result = Image.new("RGBA", mask.size, "#8791a1")
    result.putalpha(context.point(lambda value: value * 0.42))
    binary = [0] + [255] * 255
    result.paste("#d93371", mask=mask.point(binary))
    result.paste("#008779", mask=alpha.point(binary))
    return result


def _holds(images: list[Image.Image]) -> list[tuple[int, int]]:
    """Find runs of identical decoded frames on a ring, counting the seam once."""
    frames = [im.tobytes() for im in images]
    starts = [i for i, data in enumerate(frames) if frames[i - 1] != data]
    if not starts:
        return [(0, len(frames))]
    ends = starts[1:] + [starts[0] + len(frames)]
    return [(i, j - i) for i, j in zip(starts, ends, strict=True) if j - i > 1]


def _loop(side: str, runner: Runner, report: dict) -> str:
    seam = report[side]["loop_alpha_change_percent"]
    rows = {row[f"{side}_index"]: i for i, row in enumerate(report["frames"])}
    links = []
    for start, length in _holds(runner.images):
        end = start + length - 1
        count = len(runner.images)
        label = f"#{start}–{end % count}"
        if length == count:
            label = "Entire loop"
        elif end >= count:
            label = f"#{start} ↻ #{end % count}"
        links.append(f'<a href="#row-{rows[start]}">{label} · {length} frames</a>')
    holds = " ".join(links) or "No holds"
    return f'<p><strong>{side.title()}</strong> · {seam:.2f}% seam Δα · {holds}</p>'


def _panel(title: str, caption: str, image: Image.Image | None, width: int) -> str:
    content = "No frame" if image is None else f'<img alt="{title} {caption}" src="{_png(image, width)}">'
    return (f'<figure><figcaption>{title} <span>{caption}</span></figcaption>'
            f'<div class="stage">{content}</div></figure>')


def _row(index: int, frame: dict, before: Runner, after: Runner, width: int) -> str:
    panels = []
    for side, runner in (("before", before), ("after", after)):
        number = frame[f"{side}_index"]
        image = runner.images[number] if number is not None else None
        caption = "Gap" if image is None else f"#{number}"
        if image is not None and not image.getchannel("A").getbbox():
            caption += " · Transparent"
        panels.append(_panel(side.title(), caption, image, width))

    status = frame["status"]
    detail = {"added": "New frame", "removed": "Removed frame", "unchanged": "Identical pixels"}
    if status in detail:
        summary = detail[status]
        message = "No difference" if status == "unchanged" else "No paired frame"
        panels.append(f'<figure><figcaption>Difference</figcaption><div class="stage">{message}</div></figure>')
    else:
        overlay = _overlay(before.images[frame["before_index"]], after.images[frame["after_index"]])
        panels.append(_panel("Difference", f'{frame["changed_percent"]:.2f}%', overlay, width))
        count = frame["changed_pixels"]
        alpha = frame["alpha_changed_pixels"]
        summary = (f"{count} px changed · {count - alpha} RGB only · {alpha} alpha · Bounds {frame['bounds']}"
                   if count else "Canvas width only · 0 px changed")
    return (f'<article id="row-{index}" data-status="{status}"><div class="panels">{"".join(panels)}</div>'
            f'<div class="note"><b>{status.title()}</b> {summary}</div></article>')


def _metadata(changes: dict) -> str:
    if not changes:
        return "<p>Metadata unchanged</p>"
    rows = []
    for key, pair in changes.items():
        # Keep whitespace, delimiters and line breaks in metadata unambiguous.
        cells = "".join(f"<td><bdi>{escape(json.dumps(pair[k], ensure_ascii=False))}</bdi></td>"
                        for k in ("before", "after"))
        rows.append(f'<tr><th scope="row">{escape(key)}</th>{cells}</tr>')
    return (f'<details open><summary>Metadata changes ({len(rows)})</summary>'
            '<table><thead><tr><th>Field</th><th>Before</th><th>After</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></details>')


def _digest(source: str) -> str:
    return b64encode(sha256(source.encode()).digest()).decode("ascii")


def _render(report: dict, before: Runner, after: Runner) -> str:
    css = files("runnerkit").joinpath("review.css").read_text(encoding="utf-8")
    script = files("runnerkit").joinpath("review.js").read_text(encoding="utf-8")
    width = max(report["before"]["width"], report["after"]["width"])
    stats = "".join(f'<li data-status="{name}"><b>{count}</b> {name}</li>'
                    for name, count in report["summary"].items())
    rows = "".join(_row(i, frame, before, after, width) for i, frame in enumerate(report["frames"]))
    name = escape(before.slug)
    if before.slug != after.slug:
        name += " → " + escape(after.slug)
    sizes = " &nbsp; → &nbsp; ".join(f'{info["frame_count"]} frames · {info["width"]} × {info["height"]} px'
                                    for info in (report["before"], report["after"]))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:;
style-src 'sha256-{_digest(css)}'; script-src 'sha256-{_digest(script)}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} · Frame review</title><style>{css}</style></head>
<body><main>
<header><strong>Runner Kit</strong> / Frame review <span>Offline</span></header>
<section class="heading"><div><h1>{name}</h1>{sizes}</div><ul>{stats}</ul></section>
<section class="viewer">
<div class="controls" hidden>
<div class="group"><button id="back" aria-label="Previous row">←</button>
<button id="play" aria-label="Play aligned rows">Play</button>
<button id="next" aria-label="Next row">→</button>
<select id="speed" aria-label="Review speed in rows per second">
<option>2 fps</option><option>4 fps</option><option selected>8 fps</option>
<option>16 fps</option><option>24 fps</option></select></div>
<span id="position" role="status"></span>
<div class="group"><select id="scale" aria-label="Image scale">
<option value="1">1×</option><option value="2">2×</option><option value="4" selected>4×</option>
<option value="6">6×</option></select>
<button id="tone" aria-pressed="false">Dark canvas</button></div></div>
<label class="pan" hidden>Pan across frames <input type="range" min="0" value="0" id="pan"></label>
{rows}
<div class="track" hidden><div class="line"><strong>Timeline</strong>
<label><input id="filter" type="checkbox"> Changes only</label></div>
<nav aria-label="Aligned rows"></nav></div>
</section>
<div class="legend"><span class="alpha">Alpha changed</span><span class="rgb">RGB only</span>
<span class="context">Unchanged ink</span></div>
<section class="detail"><h2>Loop holds</h2>
{_loop("before", before, report)}{_loop("after", after, report)}</section>
<section class="detail">{_metadata(report["metadata_changes"])}</section>
<footer>Frame indices start at zero. Bounds exclude the right and bottom edges.
Seam Δα measures the last-to-first alpha change. Select a hold to inspect its first frame.
Playback uses the review speed. Use ← / → to step, Home / End to jump.</footer>
</main><script>{script}</script></body></html>"""


def write_review(output: Path, inputs: tuple[Path, Path], report: dict, before: Runner, after: Runner) -> None:
    if output.suffix.lower() != ".html":
        raise RunnerError("Choose a new .html file for the comparison.")
    try:
        parent = output.parent.resolve(strict=True)
        for path in inputs:
            if path.is_dir() and any(path.samefile(p) for p in (parent, *parent.parents)):
                raise RunnerError("Choose a report path outside both runner directories.")
    except RuntimeError as error:
        raise RunnerError("Cannot resolve the report path.") from error
    data = _render(report, before, after).encode("utf-8", errors="backslashreplace")
    with new_output(output) as stream:
        stream.write(data)
