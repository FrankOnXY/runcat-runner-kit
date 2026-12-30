"""Create versioned release inputs for the bundled Lens Monk Run sample."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from draw_lens_monk import FRAME_MS, SLUG, main as draw_runner
from inspect_runner import quality_report
from runnerkit.archive import from_directory, pack
from runnerkit.gallery import verify_preview

ROOT = Path(__file__).resolve().parents[1]


def archive_files(output: Path, entries) -> None:
    with ZipFile(output, "x") as archive:
        for name, data in sorted(entries):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    with TemporaryDirectory() as scratch:
        stage = Path(scratch)
        draw_runner(stage)
        folder = stage / SLUG
        runner = from_directory(folder)
        duration = verify_preview(runner, folder / "preview.png")
        if duration != FRAME_MS:
            raise ValueError(f"Expected {FRAME_MS} ms per preview frame, got {duration} ms.")
        pack(runner, output / "lens-monk-run.zip")
        (output / "lens-monk-preview.png").write_bytes((folder / "preview.png").read_bytes())
        archive_files(
            output / "lens-monk-gallery.zip",
            [
                (f"runners/{file.relative_to(stage).as_posix()}", file.read_bytes())
                for file in folder.rglob("*") if file.is_file()
            ],
        )
        source_files = ("tools/draw_lens_monk.py", "tools/inspect_runner.py", "tools/build_runner.py",
                        "README.md", "LICENSE", "pyproject.toml", "runnerkit/review.css", "runnerkit/review.js",
                        "runnerkit/studio.css", "runnerkit/studio.js")
        archive_files(
            output / "lens-monk-artwork-source.zip",
            [(name, (ROOT / name).read_bytes()) for name in source_files]
            + [(file.relative_to(ROOT).as_posix(), file.read_bytes())
               for file in (ROOT / "runnerkit").glob("*.py")],
        )
        report = quality_report(runner, duration)
        (output / "lens-monk-quality.json").write_text(json.dumps(report, indent=2) + "\n")
    sums = [f"{sha256(file.read_bytes()).hexdigest()}  {file.name}" for file in sorted(output.iterdir())]
    (output / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
