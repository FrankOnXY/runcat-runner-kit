"""Validate multiple runner inputs and retain every result."""

from collections import Counter
from pathlib import Path

from .archive import Runner, from_directory, from_zip
from .gallery import check_submission
from .metadata import RunnerError


def load_runner(source: Path) -> Runner:
    return from_directory(source) if source.is_dir() else from_zip(source)


def batch_report(sources: list[Path], *, gallery: bool = False) -> list[dict]:
    rows = []
    for source in sources:
        try:
            runner, duration = check_submission(source) if gallery else (load_runner(source), None)
            width, height = runner.images[0].size
            rows.append({
                "source": str(source), "ok": True, "slug": runner.slug,
                "frame_count": len(runner.names), "width": width, "height": height,
                "preview_frame_ms": duration,
            })
        except (OSError, RunnerError) as error:
            rows.append({"source": str(source), "ok": False, "error": str(error)})
    return rows

def duplicate_slugs(rows: list[dict]) -> list[str]:
    counts = Counter(row["slug"] for row in rows if row["ok"])
    return sorted(slug for slug, count in counts.items() if count > 1)

def print_summary(rows: list[dict], duplicates: list[str]) -> None:
    for row in rows:
        if row["ok"]:
            print(f"OK      {row['source']} · {row['slug']} · {row['frame_count']} frames")
        else:
            print(f"FAILED  {row['source']} · {row['error']}")
    if duplicates:
        print("Duplicate runner names: " + ", ".join(duplicates))
