"""Command-line interface for RunCat Neo runner assets."""

import argparse
import json
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import sys

from .analysis import measure
from .archive import Runner, from_frames, new_output, pack, preview, rename_runner, write_directory
from .batch import batch_report, duplicate_slugs, load_runner, print_summary
from .comparison import compare, comparison_text
from .delivery import check_delivery, report_bytes, write_delivery
from .gallery import check_submission, export_gallery, verify_preview
from .metadata import RunnerError, metadata_template
from .release import verify_release
from .studio import MAX_RECIPE, apply_loop, write_studio



def _print_report(runner: Runner, duration: int | None, structured: bool) -> None:
    width, height = runner.images[0].size
    if structured:
        print(json.dumps({
            "schema_version": 1,
            "slug": runner.slug,
            "display_names": runner.metadata["displayName"],
            "author": runner.metadata["author"],
            "type": runner.metadata["type"],
            "tags": runner.metadata["tags"],
            "width": width,
            "height": height,
            "frame_count": len(runner.names),
            "preview": None if duration is None else {
                "frame_ms": duration,
                "cycle_ms": duration * len(runner.names),
            },
        }, sort_keys=True))
        return
    if duration is not None:
        print(f"Preview matches all frames at {duration} ms per frame.")
    name = runner.metadata["displayName"]["en"]
    print(f"{name} · {len(runner.names)} frames · {width}×{height} · {runner.metadata['type']}")


def _recipe_input() -> bytes:
    if sys.stdin is None or sys.stdin.isatty():
        raise RunnerError("Provide the saved loop recipe on standard input, e.g. < edit.json.")
    return sys.stdin.buffer.read(MAX_RECIPE + 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    try:
        release_version = version("runcat-runner-kit")
    except PackageNotFoundError:
        release_version = "source checkout"
    parser.add_argument("--version", action="version", version=f"runnerkit {release_version}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="Check a Gallery runner directory or import ZIP.")
    check.add_argument("source", type=Path)
    check.add_argument("--json", action="store_true", help="Write a versioned JSON report.")
    check.add_argument("--preview", type=Path, help="Verify APNG timing and pixels against the runner.")

    analyze = commands.add_parser("analyze", help="Report frame statistics without editing the runner.")
    analyze.add_argument("source", type=Path)
    analyze.add_argument("--preview", type=Path, help="Add verified preview frame and loop durations.")

    studio = commands.add_parser("studio", help="Create a self-contained loop editor.")
    studio.add_argument("source", type=Path)
    studio.add_argument("output", type=Path, help="New HTML file for offline editing.")
    settings = studio.add_mutually_exclusive_group()
    settings.add_argument("--duration", type=int, help="Initial preview frame time in ms (default 48).")
    settings.add_argument("--resume", action="store_true", help="Resume a JSON recipe from standard input.")

    apply = commands.add_parser("apply-loop", help="Build a delivery from a JSON recipe on standard input.",
                                description="Read the saved JSON recipe from standard input, e.g. < edit.json.")
    apply.add_argument("source", type=Path)
    apply.add_argument("output", type=Path, help="New delivery directory.")

    comparison = commands.add_parser("compare", help="Compare runner metadata and decoded frames.")
    comparison.add_argument("before", type=Path, help="Original runner directory or ZIP.")
    comparison.add_argument("after", type=Path, help="Revised runner directory or ZIP.")
    comparison.add_argument("--html", type=Path, help="Save an offline review to a new HTML file.")
    comparison.add_argument("--json", action="store_true", help="Write a versioned JSON comparison.")
    comparison.add_argument("--fail-on-change", action="store_true", help="Exit with status 3 if the runners differ.")

    batch = commands.add_parser("batch-check", help="Validate every runner in a list of paths.")
    batch.add_argument("sources", nargs="+", type=Path)
    batch.add_argument("--format", choices=("json", "table"), default="json")
    batch.add_argument("--unique-slugs", action="store_true", help="Fail if more than one input uses the same slug.")
    batch.add_argument("--gallery", action="store_true", help="Also check each Gallery preview and its folder.")

    build = commands.add_parser("pack", help="Build an import ZIP from a Gallery runner directory.")
    build.add_argument("source", type=Path)
    build.add_argument("output", type=Path)

    extract = commands.add_parser("extract", help="Extract a validated ZIP into an editable directory.")
    extract.add_argument("source", type=Path)
    extract.add_argument("output", type=Path)

    assemble = commands.add_parser("assemble", help="Create an editable runner from ordered PNGs and metadata.")
    assemble.add_argument("output", type=Path, help="New directory named after the runner slug.")
    assemble.add_argument("--metadata", type=Path, required=True)
    assemble.add_argument("--frames", type=Path, nargs="+", required=True, help="Frame paths in playback order.")

    rename = commands.add_parser("rename", help="Write an editable copy using a new runner slug.")
    rename.add_argument("source", type=Path)
    rename.add_argument("output", type=Path, help="New directory named after the new slug.")

    animate = commands.add_parser("preview", help="Build a looping APNG from a runner.")
    animate.add_argument("source", type=Path)
    animate.add_argument("output", type=Path)
    animate.add_argument("--duration", type=int, default=48, help="Milliseconds per frame.")

    gallery = commands.add_parser("gallery", help="Prepare a Runner Gallery submission directory.")
    gallery.add_argument("source", type=Path)
    gallery.add_argument("output", type=Path)
    gallery.add_argument("--duration", type=int, default=48, help="Milliseconds per frame.")

    deliver = commands.add_parser("deliver", help="Produce one folder with an import ZIP, Gallery files, and a report.")
    deliver.add_argument("source", type=Path)
    deliver.add_argument("output", type=Path)
    deliver.add_argument("--duration", type=int, default=48, help="Milliseconds per frame.")

    check_handoff = commands.add_parser("check-delivery", help="Recheck a handed-off runner bundle.")
    check_handoff.add_argument("source", type=Path)

    submission = commands.add_parser("gallery-check", help="Check a prepared Gallery submission.")
    submission.add_argument("source", type=Path)
    submission.add_argument("--manifest", type=Path, help="Verify membership in the source Gallery manifest.")
    submission.add_argument("--json", action="store_true", help="Write a versioned JSON report.")

    release = commands.add_parser("verify-release", help="Verify a complete downloaded release library.")
    release.add_argument("directory", type=Path)
    release.add_argument("--json", action="store_true", help="Report the assets verified by this command.")
    release.add_argument("--asset", action="append", help="Verify these named assets against the manifest and checksums.")
    release.add_argument("--version", help="Require this package version.")
    release.add_argument("--commit", help="Require this full Git commit SHA.")

    metadata = commands.add_parser("init-metadata", help="Write editable Gallery metadata.")
    metadata.add_argument("output", type=Path)
    metadata.add_argument("--title", required=True)
    metadata.add_argument("--author", required=True)
    metadata.add_argument("--type", default="color", choices=("color", "monochrome"))
    metadata.add_argument("--tag", action="append", default=[])

    args = parser.parse_args(argv)
    duration = None
    try:
        if args.command == "studio":
            write_studio(args.source, args.output, args.duration, _recipe_input() if args.resume else None)
            print(f"Created {args.output}.")
            return 0
        if args.command == "apply-loop":
            report = apply_loop(args.source, _recipe_input(), args.output)
            print(report_bytes(report).decode("utf-8"), end="")
            return 0
        if args.command == "compare":
            result = compare(args.before, args.after, html=args.html)
            print(json.dumps(result, indent=2, sort_keys=True) if args.json else comparison_text(result))
            return 3 if args.fail_on_change and result["changed"] else 0
        if args.command == "batch-check":
            rows = batch_report(args.sources, gallery=args.gallery)
            duplicates = duplicate_slugs(rows)
            if args.format == "table":
                print_summary(rows, duplicates)
            else:
                print(json.dumps({"schema_version": 1, "runners": rows, "duplicate_slugs": duplicates}, indent=2))
            return int(any(not row["ok"] for row in rows) or bool(args.unique_slugs and duplicates))
        if args.command == "init-metadata":
            contents = metadata_template(args.title, args.author, args.type, args.tag)
            with new_output(args.output) as output:
                output.write(contents)
            print(f"Created {args.output}.")
            return 0
        if args.command == "assemble":
            runner = from_frames(args.output.name, args.metadata, args.frames)
            write_directory(runner, args.output)
            _print_report(runner, None, False)
            return 0
        if args.command == "verify-release":
            names = set(args.asset) if args.asset else None
            inventory = verify_release(args.directory, version=args.version, commit=args.commit, names=names)
            count = len(names) if names is not None else len(inventory["assets"])
            if args.json:
                print(json.dumps({
                    "schema_version": 1, "version": inventory["version"], "commit": inventory["commit"],
                    "verified_assets": [asset for asset in inventory["assets"] if names is None or asset["name"] in names],
                }, indent=2))
            else:
                print(f"Verified {count} assets for v{inventory['version']} ({inventory['commit']}).")
            return 0
        if args.command == "check-delivery":
            print(report_bytes(check_delivery(args.source)).decode("utf-8"), end="")
            return 0
        if args.command == "gallery-check":
            runner, duration = check_submission(args.source, args.manifest)
            _print_report(runner, duration, args.json)
            return 0
        if args.command == "pack" and not args.source.is_dir():
            raise RunnerError("For pack, pass the Gallery runner directory.")
        if args.command == "extract" and args.source.is_dir():
            raise RunnerError("For extract, pass an import ZIP.")
        runner = load_runner(args.source)
        if args.command == "deliver":
            report = write_delivery(runner, args.output, args.duration)
            print(report_bytes(report).decode("utf-8"), end="")
            return 0
        if args.command == "analyze":
            report = measure(runner)
            if args.preview:
                duration = verify_preview(runner, args.preview)
                report["timing"] = {"frame_ms": duration, "cycle_ms": duration * len(runner.names)}
            print(json.dumps(report, indent=2))
            return 0
        if args.command == "pack":
            pack(runner, args.output)
        elif args.command == "rename":
            runner = rename_runner(runner, args.output.name)
            write_directory(runner, args.output)
        elif args.command == "extract":
            write_directory(runner, args.output)
        elif args.command == "preview":
            preview(runner, args.output, args.duration)
        elif args.command == "gallery":
            export_gallery(runner, args.output, args.duration)
        elif args.command == "check" and args.preview:
            duration = verify_preview(runner, args.preview)
    except (RunnerError, OSError) as error:
        print(f"runnerkit: {error}", file=sys.stderr)
        return 1

    _print_report(runner, duration, getattr(args, "json", False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
