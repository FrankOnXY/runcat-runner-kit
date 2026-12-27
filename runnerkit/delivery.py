"""Assemble and verify a complete runner handoff."""

import json
from pathlib import Path

from .analysis import measure

from .archive import Runner, from_zip, new_directory, pack
from .gallery import check_submission, export_gallery
from .metadata import RunnerError


def write_delivery(runner: Runner, output: Path, duration: int) -> dict:
    """Write an import ZIP and Gallery-ready files to a new delivery folder."""
    with new_directory(output):
        pack(runner, output / f"{runner.slug}.zip")
        gallery = output / "gallery" / "runners"
        gallery.mkdir(parents=True)
        export_gallery(runner, gallery / runner.slug, duration)
        imported, timing = verify_pair(output / f"{runner.slug}.zip", gallery)
        report = delivery_report(imported, timing)
        (output / "report.json").write_bytes(report_bytes(report))
        return report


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

def delivery_report(runner: Runner, duration: int) -> dict:
    slug = runner.slug
    return {
        "schema_version": 1,
        "slug": slug,
        "import_zip": f"{slug}.zip",
        "gallery_directory": f"gallery/runners/{slug}",
        "frame_ms": duration,
        "cycle_ms": duration * len(runner.names),
        "frames": measure(runner),
    }


def report_bytes(report: dict) -> bytes:
    return (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")


def check_delivery(root: Path) -> dict:
    """Recheck the actual handoff files after copying or transferring them."""
    if root.is_symlink() or not root.is_dir():
        raise RunnerError("Expected a delivery directory.")
    archives = list(root.glob("*.zip"))
    if len(archives) != 1 or archives[0].is_symlink():
        raise RunnerError("Expected one regular import ZIP in the delivery directory.")
    gallery_root = root / "gallery"
    if gallery_root.is_symlink():
        raise RunnerError("Expected a regular Gallery directory.")
    runner, timing = verify_pair(archives[0], gallery_root / "runners")
    report = delivery_report(runner, timing)
    expected = report_bytes(report)
    report_path = root / "report.json"
    if report_path.is_symlink() or not report_path.is_file() or report_path.stat().st_size != len(expected):
        raise RunnerError("The delivery report is missing or different from the verified runner.")
    if report_path.read_bytes() != expected:
        raise RunnerError("The delivery report does not match the verified runner.")
    return report
