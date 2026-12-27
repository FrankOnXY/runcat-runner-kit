"""Assemble and verify a complete runner handoff."""

from pathlib import Path

from .archive import Runner, new_directory, pack
from .gallery import export_gallery


def write_delivery(runner: Runner, output: Path, duration: int) -> None:
    """Write an import ZIP and Gallery-ready files to a new delivery folder."""
    with new_directory(output):
        pack(runner, output / f"{runner.slug}.zip")
        gallery = output / "gallery" / "runners"
        gallery.mkdir(parents=True)
        export_gallery(runner, gallery / runner.slug, duration)
