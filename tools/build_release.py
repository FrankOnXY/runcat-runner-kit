"""Build a release library using the commit time in SOURCE_DATE_EPOCH."""

import argparse
import gzip
from importlib.metadata import version
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def normalize_sdist(path: Path, epoch: int) -> None:
    """Keep the setuptools file contents, but remove machine and clock metadata."""
    with TemporaryDirectory(dir=path.parent) as scratch:
        normalized = Path(scratch) / path.name
        with tarfile.open(path, "r:gz") as original, normalized.open("xb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=epoch) as compressed:
                with tarfile.open(fileobj=compressed, mode="w") as archive:
                    for entry in sorted(original.getmembers(), key=lambda item: item.name):
                        if not (entry.isfile() or entry.isdir()):
                            raise ValueError(f"Unexpected sdist entry: {entry.name}")
                        entry.mtime = epoch
                        entry.uid = entry.gid = 0
                        entry.uname = entry.gname = ""
                        entry.pax_headers = {}
                        if entry.isdir():
                            entry.mode = 0o755
                            archive.addfile(entry)
                        else:
                            entry.mode = 0o755 if entry.mode & 0o111 else 0o644
                            with original.extractfile(entry) as data:
                                archive.addfile(entry, data)
        normalized.replace(path)


def run(*args: str | Path) -> None:
    # Fixed build commands use this interpreter, explicit arguments and no shell.
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)  # noqa: S603


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("commit", help="Full Git commit SHA recorded in the inventory.")
    args = parser.parse_args()
    if "SOURCE_DATE_EPOCH" not in os.environ:
        parser.error("Set SOURCE_DATE_EPOCH to the Git commit timestamp in seconds.")
    epoch = int(os.environ["SOURCE_DATE_EPOCH"])
    output = args.output.resolve()
    output.mkdir(parents=True)
    run("-m", "build", "--no-isolation", "--outdir", output)
    sdist, = output.glob("*.tar.gz")
    wheel, = output.glob("*.whl")
    installed = version("runcat-runner-kit")
    if not wheel.name.startswith(f"runcat_runner_kit-{installed}-"):
        raise SystemExit(f"Installed Runner Kit {installed} differs from {wheel.name}. Reinstall the checkout.")
    normalize_sdist(sdist, epoch)
    run("-m", "twine", "check", "--strict", wheel, sdist)
    with TemporaryDirectory() as scratch:
        samples = Path(scratch) / "samples"
        run("tools/build_runner.py", samples)
        for source in samples.glob("lens-monk-*"):
            shutil.copyfile(source, output / source.name)
    for suffix in ("mp4", "zh.vtt", "en.vtt"):
        name = f"tutorial.{suffix}"
        shutil.copyfile(ROOT / "site/assets" / name, output / f"lens-monk-{name}")
    run("tools/build_release_manifest.py", output, args.commit)


if __name__ == "__main__":
    main()
