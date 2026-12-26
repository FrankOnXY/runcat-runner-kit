"""Prepare and verify assets for submission to the Runner Gallery."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .archive import Runner, preview
from .metadata import RunnerError


def export_gallery(runner: Runner, output: Path, duration: int) -> None:
    if output.name != runner.slug:
        raise RunnerError(f"Name the Gallery directory {runner.slug}.")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Gallery output already exists: {output}")

    with TemporaryDirectory(prefix=".runnerkit-", dir=output.parent) as temp:
        stage = Path(temp) / runner.slug
        frames = stage / "frames"
        frames.mkdir(parents=True)
        (stage / "metadata.json").write_bytes(runner.metadata_bytes)
        for name in runner.names:
            (frames / name).write_bytes(runner.frames[name])
        preview(runner, stage / "preview.png", duration)
        stage.rename(output)
