"""Common resources and output policy for offline runner pages."""

from base64 import b64encode
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

from .metadata import RunnerError


def png_url(image: Image.Image, width: int) -> str:
    # Start fresh to discard source text, profiles and other PNG ancillary data.
    clean = Image.new("RGBA", (width, image.height))
    clean.paste(image)
    data = BytesIO()
    clean.save(data, format="PNG")
    return "data:image/png;base64," + b64encode(data.getvalue()).decode("ascii")


def digest(source: str) -> str:
    return b64encode(sha256(source.encode()).digest()).decode("ascii")


def outside_sources(output: Path, inputs: tuple[Path, ...]) -> None:
    """Keep a new file or directory outside all existing source folders."""
    try:
        parent = output.parent.resolve(strict=True)
        for path in inputs:
            if path.is_dir() and any(path.samefile(p) for p in (parent, *parent.parents)):
                location = "both runner directories" if len(inputs) > 1 else "the input directory"
                raise RunnerError(f"Choose an output path outside {location}.")
    except RuntimeError as error:
        raise RunnerError("Cannot resolve the output path.") from error
