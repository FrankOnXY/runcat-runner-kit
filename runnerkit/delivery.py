"""Assemble and verify a complete runner handoff."""

from pathlib import Path

from .archive import Runner, from_zip, new_directory, pack
from .gallery import check_submission, export_gallery
from .metadata import RunnerError


def write_delivery(runner: Runner, output: Path, duration: int) -> None:
    """Write an import ZIP and Gallery-ready files to a new delivery folder."""
    with new_directory(output):
        pack(runner, output / f"{runner.slug}.zip")
        gallery = output / "gallery" / "runners"
        gallery.mkdir(parents=True)
        export_gallery(runner, gallery / runner.slug, duration)
        verify_pair(output / f"{runner.slug}.zip", gallery)


def verify_pair(archive: Path, gallery: Path) -> tuple[Runner, int]:
    imported = from_zip(archive)
    if archive.name != f"{imported.slug}.zip":
        raise RunnerError(f"Expected import ZIP name {imported.slug}.zip.")
    if gallery.is_symlink() or not gallery.is_dir():
        raise RunnerError("Expected a Gallery runners/ directory.")
    submitted, timing = check_submission(gallery / imported.slug)
    if imported.metadata_bytes != submitted.metadata_bytes or imported.frames != submitted.frames:
        raise RunnerError("The Gallery submission and import ZIP contain different runner data.")
    return imported, timing
