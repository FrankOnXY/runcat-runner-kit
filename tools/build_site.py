"""Assemble and verify the project's static documentation site."""

from html.parser import HTMLParser
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import sys
from urllib.parse import unquote, urlsplit

from PIL import Image

from inspect_runner import quality_report
from runnerkit.analysis import measure
from runnerkit.archive import from_zip
from runnerkit.gallery import verify_preview

ROOT = Path(__file__).resolve().parents[1]


class AssetReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ("href", "src", "poster") or not value:
                continue
            url = urlsplit(value)
            if not url.scheme and not url.netloc and url.path:
                self.paths.append(unquote(url.path))


def main(output: Path) -> None:
    shutil.copytree(ROOT / "site", output, dirs_exist_ok=True)
    assets = output / "assets"
    shutil.copyfile(ROOT / "docs/media/icon.png", assets / "icon.png")
    runner = from_zip(ROOT / "examples/lens-monk-run.zip")
    if len(runner.images) != 24:
        raise SystemExit("The public preview requires the 24-frame sample.")
    width, height = runner.images[0].size
    atlas = Image.new("RGBA", (width * len(runner.images), height))
    for index, frame in enumerate(runner.images):
        atlas.paste(frame, (index * width, 0))
    atlas.save(assets / "atlas.png")
    runner.images[0].save(assets / "first.png")

    duration = verify_preview(runner, ROOT / "docs/media/lens-monk-preview.png")
    metrics = quality_report(runner, duration)
    measurements = measure(runner)
    measurements["timing"] = {"frame_ms": duration, "cycle_ms": duration * len(runner.names)}
    (assets / "frame-analysis.json").write_text(json.dumps(measurements, indent=2) + "\n", encoding="utf-8")
    (assets / "runner-evidence.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    package_version = version("runcat-runner-kit")
    for page in output.glob("*.html"):
        refs = AssetReferences()
        rendered = page.read_text(encoding="utf-8").replace("{{release_version}}", package_version)
        for name in ("distinct_frames", "frame_ms", "cycle_ms", "localized_names"):
            rendered = rendered.replace("{{" + name + "}}", str(metrics[name]))
        page.write_text(rendered, encoding="utf-8")
        refs.feed(rendered)
        for path in refs.paths:
            if not (output / path).exists():
                raise SystemExit(f"{page.name} refers to missing {path}")
    print(f"Verified static pages and local links in {output}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
