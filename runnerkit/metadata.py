"""The Runner Gallery metadata contract."""

import json
import re

LANGUAGES = frozenset(("en", "de", "es", "fr", "ja", "ko", "ru", "vi", "zh-Hans", "zh-Hant"))
TAGS = frozenset(("animal", "dog", "human", "fantasy", "object", "mechanism", "fitness"))
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class RunnerError(ValueError):
    """The runner input cannot be safely packaged."""


def check_slug(value: str) -> str:
    if not SLUG.fullmatch(value):
        raise RunnerError("Use a lowercase runner name such as lens-monk-run.")
    return value


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise RunnerError(f"Duplicate JSON key: {key}")
        fields[key] = value
    return fields


def read_metadata(data: bytes) -> dict:
    try:
        metadata = json.loads(data.decode("utf-8"), object_pairs_hook=unique_json_object)
    except RecursionError as error:
        raise RunnerError("metadata.json is nested too deeply.") from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RunnerError("metadata.json must contain UTF-8 JSON.") from error
    if not isinstance(metadata, dict):
        raise RunnerError("metadata.json must contain an object.")
    if metadata.keys() != {"author", "displayName", "type", "tags"}:
        raise RunnerError("metadata.json must have author, displayName, type, and tags.")
    if not _text(metadata["author"]):
        raise RunnerError("An author name is required.")
    names = metadata["displayName"]
    if not isinstance(names, dict) or names.keys() != LANGUAGES or not all(map(_text, names.values())):
        raise RunnerError("Provide a name for every Gallery language: " + ", ".join(sorted(LANGUAGES)))
    if metadata["type"] not in ("color", "monochrome"):
        raise RunnerError("Runner type must be color or monochrome.")
    tags = metadata["tags"]
    if not isinstance(tags, list) or any(not isinstance(tag, str) or tag not in TAGS for tag in tags):
        raise RunnerError("Use only the Gallery's published tags.")
    tag_set = set(tags)
    if len(tags) != len(tag_set):
        raise RunnerError("Duplicate tags are not allowed.")
    for specific, base in (("dog", "animal"), ("mechanism", "object")):
        if specific in tag_set and base not in tag_set:
            raise RunnerError(f"The {specific} tag also requires {base}.")
    return metadata


def metadata_template(title: str, author: str, kind: str, tags: list[str]) -> bytes:
    """Return editable Gallery metadata with a shared starting title."""
    fields = {
        "author": author,
        "displayName": dict.fromkeys(sorted(LANGUAGES), title),
        "type": kind,
        "tags": tags,
    }
    payload = (json.dumps(fields, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    read_metadata(payload)
    return payload
