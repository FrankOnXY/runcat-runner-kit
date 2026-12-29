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

from runnerkit.release import COMMIT, verify_release, write_manifest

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


def build_library(stage: Path, epoch: int) -> Path:
    """Build in a fresh workspace. No caller-supplied arguments reach a process."""
    library = stage / "library"
    # Use this interpreter and fixed arguments, with no shell or user paths.
    subprocess.run(  # noqa: S603
        [sys.executable, "-m", "build", "--no-isolation", "--outdir", "library", ROOT],
        cwd=stage,
        check=True,
    )
    (sdist,) = library.glob("*.tar.gz")
    (wheel,) = library.glob("*.whl")
    installed = version("runcat-runner-kit")
    if not wheel.name.startswith(f"runcat_runner_kit-{installed}-"):
        raise SystemExit(f"Installed Runner Kit {installed} differs from {wheel.name}. Reinstall the checkout.")
    normalize_sdist(sdist, epoch)
    # Twine expands the two fixed patterns in this private staging directory.
    subprocess.run(
        [sys.executable, "-m", "twine", "check", "--strict", "library/*.whl", "library/*.tar.gz"],
        cwd=stage,
        check=True,
    )
    # The sample builder and its output directory are fixed project inputs.
    subprocess.run(  # noqa: S603
        [sys.executable, ROOT / "tools/build_runner.py", "samples"],
        cwd=stage,
        check=True,
    )
    for source in (stage / "samples").glob("lens-monk-*"):
        shutil.copyfile(source, library / source.name)
    for suffix in ("mp4", "zh.vtt", "en.vtt"):
        name = f"tutorial.{suffix}"
        shutil.copyfile(ROOT / "site/assets" / name, library / f"lens-monk-{name}")
    return library


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("commit", help="Full Git commit SHA recorded in the inventory.")
    args = parser.parse_args(argv)
    if not COMMIT.fullmatch(args.commit):
        parser.error("Expected a full 40-character lowercase Git commit SHA.")
    raw_epoch = os.environ.get("SOURCE_DATE_EPOCH", "")
    if not (raw_epoch.isascii() and raw_epoch.isdecimal() and len(raw_epoch) <= 10 and int(raw_epoch) < 2**32):
        parser.error("Set SOURCE_DATE_EPOCH to the Git commit timestamp in seconds.")
    if args.output.exists():
        parser.error("Choose a new release output directory.")
    with TemporaryDirectory() as scratch:
        library = build_library(Path(scratch), int(raw_epoch))
        installed = version("runcat-runner-kit")
        write_manifest(library, installed, args.commit)
        verified = verify_release(library, version=installed, commit=args.commit)
        shutil.copytree(library, args.output)
    print(f"Verified {len(verified['assets'])} assets for v{installed}.")


if __name__ == "__main__":
    main()
