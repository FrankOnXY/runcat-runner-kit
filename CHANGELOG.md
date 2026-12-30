# RunCat Runner Kit release notes

For installation and current command syntax, see the [README](README.md).
To update the CLI, install the desired wheel in a compatible Python environment.
For RunCat Neo, use the runner import ZIP. The Gallery archive contains extra
files for submission.

## Unreleased

- Edit an existing loop offline with `runnerkit studio`. Save a recipe and use
  `runnerkit apply-loop` to build a verified delivery from the original PNGs.
- Detect more local links inside nested Markdown and across title line breaks.

- Save an offline, aligned frame review with `runnerkit compare --html review.html`.
  Inspect pixel differences, loop holds and metadata alongside the existing text or JSON output.
- Improve local Markdown checks for escaped labels, code spans and block boundaries.

## [0.7.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.7.0) · Compare runner revisions

The CLI now requires Python 3.11 or later and Pillow 13. Python 3.10 users
should [create a fresh virtual environment](docs/upgrade.md#move-from-python-310)
before installing this version. The RunCat Neo import ZIP works without Python.

[Compare two runner revisions](docs/compare.md) from directories or ZIP files. The report distinguishes metadata edits and frame changes from differences in PNG encoding. Use `--fail-on-change` for automated comparisons. Existing runners and delivery reports need no migration.

The source and release files for this version have [signature verification instructions](docs/signatures.md). Review the [upgrade guide](docs/upgrade.md) before changing your installation.

## [0.6.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.6.0) · Share a verified runner

`runnerkit deliver` creates the import ZIP, Gallery directory and a report from
one source. It checks that both outputs contain matching metadata and frame
bytes and records dimensions and timing. The recipient can run
`runnerkit check-delivery` to compare the transferred files with the report.

Choose a new output directory and transfer it as a unit. If you only need an
import ZIP, the existing `pack` command still works.

## [0.5.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.5.0) · Build from artwork and review a batch

- Start with `init-metadata` and `assemble` to build an editable runner from an
  ordered list of PNGs. `rename` changes the slug while preserving frame bytes.
- Use `analyze` to inspect frame counts, occupied bounds and changes across the
  loop seam. `batch-check` reports results per input and can flag duplicate slugs.
- Verify individual downloads with `verify-release --asset`. Keep
  `RELEASE-MANIFEST.json` and `SHA256SUMS` beside the selected files.
  Omitting `--asset` still checks the full release.

Review all ten localized names before submission. The metadata template starts
each one with the same title.

## [0.4.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.4.0) · Check submissions and downloads

- Restore editable files from an import ZIP with `extract`. Use
  `gallery-check` to validate the submission layout, preview and optional
  manifest membership. Both `check` and `gallery-check` offer JSON reports.
- Check a complete release against file sizes and SHA-256 digests with
  `verify-release`.

Validation now rejects duplicate metadata keys and animated source PNGs.
Keep each pose in a separate still PNG and use APNG for the preview. Choose
a new destination when extracting files.

## [0.3.1](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.3.1) · Correct the tutorial command

The walkthrough now shows a shell continuation character when the preview
command wraps before `--duration`. Download links point to the patch release.
The CLI and 24-frame example are unchanged from 0.3.0, so existing runners
need no rebuild.

## [0.3.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.3.0) · Prepare a Gallery submission

- Generate a submission directory with `gallery`. Check an APNG against its
  source frames and verify constant timing with `check --preview`.
- Use the new project site and walkthrough to choose among the import ZIP,
  Gallery bundle and artwork source. The release includes checksums.

Lens Monk Run now has 24 frames, up from 16. To reproduce the example preview,
pass `--duration 32`. The default remains 48 milliseconds per frame.

## [0.2.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.2.0) · Try a complete example

The release adds a 16-frame Lens Monk Run ZIP, an animated preview and
English and Simplified Chinese guides. The build workflow tests the installed
wheel. CLI behavior is unchanged. Source builds now require setuptools 77 or
later, while the Python minimum remains 3.10.

## [0.1.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.1.0) · Validate, package and preview

The initial CLI checks metadata and PNG frames in runner directories or ZIPs,
packages a directory for RunCat Neo and renders a looping APNG. Start with
`runnerkit check` to review dimensions and frame count before packaging.
