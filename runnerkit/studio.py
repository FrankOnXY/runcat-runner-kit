"""Edit a loop offline, then apply a source-bound order to the original PNG bytes."""

from dataclasses import replace
from hashlib import sha256
from html import escape
from importlib.resources import files
import json
from pathlib import Path

from .archive import Runner, new_output
from .batch import load_runner
from .delivery import write_delivery
from .metadata import RunnerError, unique_json_object
from .offline import digest, outside_sources, png_url
from .pixels import change_masks

MAX_RECIPE = 4096


def source_id(runner: Runner) -> str:
    """Bind edits to exact source files independently of ZIP compression and paths."""
    key = sha256()
    for data in (runner.slug.encode(), runner.metadata_bytes, *(runner.frames[n] for n in runner.names)):
        key.update(len(data).to_bytes(8, "big"))
        key.update(data)
    return key.hexdigest()


def _read(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise RunnerError("Choose a regular loop recipe file.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_RECIPE + 1)
    if len(raw) > MAX_RECIPE:
        raise RunnerError("The loop recipe exceeds 4 KiB.")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json_object)
    except (RecursionError, ValueError) as error:
        raise RunnerError("Expected a UTF-8 JSON recipe with unique keys.") from error


def _plan(runner: Runner, recipe: Path | None, duration: int | None = None) -> dict:
    plan = {
        "schema_version": 1,
        "source_sha256": source_id(runner),
        "frame_ms": 48 if duration is None else duration,
        "order": list(range(len(runner.names))),
    }
    if recipe is not None:
        saved = _read(recipe)
        if (not isinstance(saved, dict) or saved.keys() != plan.keys()
                or type(saved["schema_version"]) is not int or saved["schema_version"] != 1):
            raise RunnerError("Expected a version 1 loop recipe with exactly four fields.")
        if saved["source_sha256"] != plan["source_sha256"]:
            raise RunnerError("Recipe source mismatch. Use the original runner with its original files.")
        plan = saved
    order = plan["order"]
    if not isinstance(order, list) or not 2 <= len(order) <= 30:
        raise RunnerError("A loop recipe needs 2–30 frames.")
    for i, index in enumerate(order):
        if type(index) is not int or not 0 <= index < len(runner.names):
            raise RunnerError(f"order[{i}] must be an integer from 0 to {len(runner.names) - 1}.")
    if type(plan["frame_ms"]) is not int or not 20 <= plan["frame_ms"] <= 1000:
        raise RunnerError("Preview frame duration must be a whole number from 20–1000 ms.")
    return plan


def apply_loop(source: Path, recipe: Path, output: Path) -> dict:
    runner = load_runner(source)
    plan = _plan(runner, recipe)
    outside_sources(output, (source,))
    names = [f"{runner.slug}-frame-{i}.png" for i in range(len(plan["order"]))]
    frames = {name: runner.frames[runner.names[i]] for name, i in zip(names, plan["order"], strict=True)}
    images = [runner.images[i] for i in plan["order"]]
    edited = replace(runner, names=names, frames=frames, images=images)
    return write_delivery(edited, output, plan["frame_ms"])


def _changes(runner: Runner) -> list[list[int]]:
    """Precompute exact changed pixel counts for every editable transition."""
    images = runner.images
    result = [[0] * len(images) for _ in images]
    for i, image in enumerate(images):
        for j in range(i):
            mask, _ = change_masks(image, images[j])
            result[i][j] = result[j][i] = image.width * image.height - mask.histogram()[0]
    return result


def write_studio(source: Path, output: Path, duration: int | None = None, recipe: Path | None = None) -> None:
    if output.suffix.lower() != ".html":
        raise RunnerError("Choose a new .html file for Loop Studio.")
    runner = load_runner(source)
    outside_sources(output, (source,))
    plan = _plan(runner, recipe, duration)
    page = _render(runner, plan)
    with new_output(output) as stream:
        stream.write(page.encode("utf-8"))


def _render(runner: Runner, plan: dict) -> str:
    css = files("runnerkit").joinpath("studio.css").read_text(encoding="utf-8")
    script = files("runnerkit").joinpath("studio.js").read_text(encoding="utf-8")
    slug = escape(runner.slug)
    width, height = runner.images[0].size
    # Only validated integers, a hex digest and fixed keys enter this attribute.
    state = escape(json.dumps({"plan": plan, "pixels": _changes(runner)}))
    bank = "".join(f'<img alt="Source {i}" src="{png_url(image, width)}">'
                   for i, image in enumerate(runner.images))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:;
style-src 'sha256-{digest(css)}'; script-src 'sha256-{digest(script)}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{slug} · Loop Studio</title><style>{css}</style></head>
<body><main>
<header><strong><span class="mark" aria-hidden="true">◩</span> Runner Kit</strong>
<span>Loop Studio</span><small>Offline</small></header>
<noscript>Enable JavaScript in this local file to edit the sequence.</noscript>
<div id="bank" hidden data-state="{state}">{bank}</div>
<div class="heading"><div><h1 id="slug">{slug}</h1>
<span class="sub">{width} × {height} px &nbsp; / &nbsp; {len(runner.images)} source frames</span></div>
<div class="tools"><button id="undo" disabled>Undo</button><button id="redo" disabled>Redo</button>
<button id="reset">Reset</button><button id="save" class="primary" disabled>Save recipe ↓</button></div></div>
<div class="layout">
<section class="monitor" aria-label="Loop preview">
<div class="stage"><div class="stamp">PREVIEW</div><span id="counter"></span>
<img id="hero" alt="Selected pose" hidden></div>
<div class="bars {runner.metadata['type']}"><div>Light <img alt="" id="light" hidden></div>
<div>Dark <img alt="" id="dark" hidden></div></div>
<div class="transport">
<div class="tools"><button id="back" aria-label="Previous frame">←</button>
<button id="play" disabled>Play</button><button id="next" aria-label="Next frame">→</button></div>
<label>Speed <select id="speed"><option value="0.5">0.5×</option><option value="1" selected>1×</option>
<option value="1.2">1.2×</option><option value="1.6">1.6×</option><option value="2">2×</option></select></label>
</div></section>
<section class="settings"><h2>Loop timing</h2>
<label class="time">Frame duration <span><input id="duration" type="number" min="20" max="1000"
step="1" required value="{plan['frame_ms']}"> ms</span></label>
<p id="timing"></p><h2>Transitions</h2>
<div class="stat">Last → first <strong id="seam"></strong></div>
<div class="stat">Identical pairs <strong id="holds"></strong></div>
<button id="jump">Inspect largest change</button>
<p id="readout"></p></section>
</div>
<section class="sequence"><div class="row"><h2>Sequence</h2><span class="sub" id="length"></span></div>
<div class="tools edit">
<button id="left">Move left</button><button id="right">Move right</button>
<button id="repeat">Hold +1</button><button id="remove">Remove</button>
<button id="first">Start here</button><button id="reverse">Reverse</button>
<button id="bounce">Ping-pong</button></div>
<div id="track" role="group" aria-label="Sequence positions"></div>
<div class="row"><span id="message" role="status"></span><span class="sub">← / → Step · Space Play</span></div>
</section>
<details><summary>Source frames · click a pose to add it after the selection</summary>
<div id="pool"></div></details>
<footer><strong>Build your edit</strong>
<p>Save the recipe beside the original ZIP. Run this command there with your filenames.
The output directory must be new. Speed affects playback here only.</p>
<code>runnerkit apply-loop original.zip {slug}.loop.json edited</code>
<p>The recipe stores frame order and preview timing. The HTML contains the artwork.
No changes are saved automatically.</p></footer>
</main><script>{script}</script></body></html>"""
