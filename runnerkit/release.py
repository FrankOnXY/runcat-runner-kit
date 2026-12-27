"""Build and verify the inventory of a versioned release."""

from hashlib import sha256
import json
from pathlib import Path
import re

from .metadata import RunnerError, unique_json_object

MANIFEST = "RELEASE-MANIFEST.json"
CHECKSUMS = "SHA256SUMS"
SIDECARS = {MANIFEST, CHECKSUMS}
MAX_MANIFEST_BYTES = 64 * 1024
ASSET_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def _matches(pattern: re.Pattern, value: object) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _validate_header(version: object, commit: object) -> None:
    if not _matches(VERSION, version):
        raise RunnerError("Release version must use major.minor.patch.")
    if not _matches(COMMIT, commit):
        raise RunnerError("Release commit must be a full Git commit SHA.")


def _check_filename(name: object) -> None:
    if not _matches(ASSET_NAME, name) or name in SIDECARS or name.endswith("."):
        raise RunnerError(f"Invalid release asset name: {name!r}")


def _asset(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise RunnerError(f"Expected a regular release asset: {path.name}")
    digest = sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(256 * 1024):
            size += len(chunk)
            digest.update(chunk)
    return {"name": path.name, "size": size, "sha256": digest.hexdigest()}


def _checksum_bytes(assets: list[dict], manifest: bytes) -> bytes:
    lines = [f"{asset['sha256']}  {asset['name']}\n" for asset in assets]
    lines.append(f"{sha256(manifest).hexdigest()}  {MANIFEST}\n")
    return "".join(lines).encode("ascii")


def write_manifest(directory: Path, version: str, commit: str) -> dict:
    """Record the files ready to publish in a fresh output directory."""
    _validate_header(version, commit)
    paths = sorted(directory.iterdir(), key=lambda path: path.name)
    if len(paths) > 250:
        raise RunnerError("A release library supports up to 250 assets.")
    if not paths:
        raise RunnerError("Release directory is empty.")
    for path in paths:
        _check_filename(path.name)
    assets = [_asset(path) for path in paths]
    manifest = {"schema_version": 1, "version": version, "commit": commit, "assets": assets}
    raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("ascii")
    if len(raw) > MAX_MANIFEST_BYTES:
        raise RunnerError("Release manifest exceeds 64 KiB.")
    manifest_path = directory / MANIFEST
    checksums_path = directory / CHECKSUMS
    created = []
    try:
        for path, payload in ((manifest_path, raw), (checksums_path, _checksum_bytes(assets, raw))):
            with path.open("xb") as output:
                created.append(path)
                output.write(payload)
    except BaseException:
        for path in reversed(created):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return manifest


def _read_sidecar(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise RunnerError(f"Missing or invalid release file: {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(MAX_MANIFEST_BYTES + 1)
    if len(raw) > MAX_MANIFEST_BYTES:
        raise RunnerError(f"{path.name} exceeds 64 KiB.")
    return raw


def _load_manifest(raw: bytes) -> dict:
    try:
        manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json_object)
    except RecursionError as error:
        raise RunnerError("Release manifest is nested too deeply.") from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RunnerError("Release manifest must contain UTF-8 JSON.") from error
    if (
        not isinstance(manifest, dict)
        or manifest.keys() != {"schema_version", "version", "commit", "assets"}
        or type(manifest["schema_version"]) is not int
        or manifest["schema_version"] != 1
    ):
        raise RunnerError("Unsupported release manifest schema.")
    _validate_header(manifest["version"], manifest["commit"])
    assets = manifest["assets"]
    if not isinstance(assets, list) or not assets:
        raise RunnerError("Release manifest must list its assets.")
    names = []
    for asset in assets:
        if not isinstance(asset, dict) or asset.keys() != {"name", "size", "sha256"}:
            raise RunnerError("Release asset requires name, size, and sha256.")
        _check_filename(asset["name"])
        if type(asset["size"]) is not int or asset["size"] < 0 or not _matches(DIGEST, asset["sha256"]):
            raise RunnerError(f"Invalid size or digest for {asset['name']}.")
        names.append(asset["name"])
    if names != sorted(set(names)):
        raise RunnerError("Release assets must be sorted and unique.")
    return manifest


def verify_release(
    directory: Path, *, version: str | None = None, commit: str | None = None,
    names: set[str] | None = None,
) -> dict:
    """Verify the entire library by default, or explicitly named assets."""
    raw = _read_sidecar(directory / MANIFEST)
    manifest = _load_manifest(raw)
    if version is not None and manifest["version"] != version:
        raise RunnerError(f"Expected version {version}, found {manifest['version']}.")
    if commit is not None and manifest["commit"] != commit:
        raise RunnerError(f"Expected commit {commit}, found {manifest['commit']}.")
    assets = manifest["assets"]
    manifest_names = {asset["name"] for asset in assets}
    if names and (unknown := names - manifest_names):
        raise RunnerError("Unknown release assets: " + ", ".join(sorted(unknown)))
    checked_names = names or manifest_names
    expected_names = checked_names | SIDECARS
    if names is None:
        actual_names = {path.name for path in directory.iterdir()}
        missing = expected_names - actual_names
        unexpected = actual_names - expected_names
    else:
        missing = {name for name in expected_names if not (directory / name).exists()}
        unexpected = set()
    if missing:
        raise RunnerError("Missing release files: " + ", ".join(sorted(missing)))
    if unexpected:
        raise RunnerError("Unexpected release files: " + ", ".join(sorted(unexpected)))
    if _read_sidecar(directory / CHECKSUMS) != _checksum_bytes(assets, raw):
        raise RunnerError("SHA256SUMS does not match the release manifest.")
    for asset in assets:
        if asset["name"] not in checked_names:
            continue
        path = directory / asset["name"]
        if path.is_symlink() or not path.is_file():
            raise RunnerError(f"Expected a regular release asset: {path.name}")
        if path.stat().st_size != asset["size"] or _asset(path) != asset:
            raise RunnerError(f"Size or SHA-256 mismatch: {path.name}")
    return manifest
