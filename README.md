<img src="docs/media/icon.png" width="80" height="80" alt="RunCat Runner Kit icon">

# RunCat Runner Kit

[![CI](https://github.com/FrankOnXY/runcat-runner-kit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/FrankOnXY/runcat-runner-kit/actions/workflows/ci.yml)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/19007/badge)](https://www.bestpractices.dev/en/projects/19007/passing)
[![Latest release](https://img.shields.io/github/v/release/FrankOnXY/runcat-runner-kit)](https://github.com/FrankOnXY/runcat-runner-kit/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://www.python.org/)
[![MIT license](https://img.shields.io/github/license/FrankOnXY/runcat-runner-kit)](LICENSE)

[Project site](https://frankonxy.github.io/runcat-runner-kit/en.html) · [简体中文](README.zh-CN.md) · [Releases](https://github.com/FrankOnXY/runcat-runner-kit/releases) · [Issue tracker](https://github.com/FrankOnXY/runcat-runner-kit/issues)

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Release notes](CHANGELOG.md) · [Quality checks](docs/quality-checks.md)

[Architecture](docs/architecture.md) · [Security evidence](docs/assurance.md) · [Upgrade guide](docs/upgrade.md) · [Maintenance](docs/maintenance.md) · [Roadmap](docs/roadmap.md)

[Governance](GOVERNANCE.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Verify release signatures](docs/signatures.md)

RunCat Runner Kit is an independent command-line utility for preparing custom runners for RunCat Neo. It validates runner metadata and animation frames, creates an importable ZIP, and renders a looping APNG preview. It can also unpack an existing runner for editing, preflight a Gallery submission and verify a complete release download. All commands process files locally.

## Install

Runner Kit 0.7.0 requires Python 3.11 or later. The installer adds Pillow 13. If you use Python 3.10, [create a new environment](docs/upgrade.md#move-from-python-310) before upgrading. Download the wheel from the [latest GitHub release](https://github.com/FrankOnXY/runcat-runner-kit/releases/latest), then install it in a virtual environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install ./runcat_runner_kit-0.7.0-py3-none-any.whl
runnerkit --help
```

To install from a source checkout, run `python -m pip install .` at the repository root. The CLI runs wherever its Python dependencies are supported. RunCat Neo is required to import the resulting ZIP on macOS.

## Quick start

The commands below use the included [Lens Monk Run example](examples/lens-monk-run.zip).

```sh
runnerkit check examples/lens-monk-run.zip
runnerkit preview examples/lens-monk-run.zip preview.png --duration 32
runnerkit extract examples/lens-monk-run.zip lens-monk-run
runnerkit pack lens-monk-run lens-monk-run.zip
```

<img src="docs/media/lens-monk-preview.png" width="152" height="144" alt="Animated Lens Monk Run preview with 24 frames">

The example ZIP has been imported using the native RunCat Neo 1.3.0 importer. In RunCat Neo, open **Settings → Runner → Add Custom Runner → Import from ZIP** and select the archive.

Open the [39-second walkthrough](https://frankonxy.github.io/runcat-runner-kit/en.html#tutorial) or the [release library](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.7.0) for the import ZIP, Gallery bundle, artwork source, and checksums.

## Edit a loop offline

[Loop Studio](docs/studio.md) is available from the current checkout. Install with
`python -m pip install .` in a fresh environment. The published 0.7.0 wheel predates these commands.

```sh
runnerkit studio examples/lens-monk-run.zip studio.html --duration 32
```

Open `studio.html`, select a pose and choose **Start here**. Try 1.6× playback or add
a hold, then choose **Save recipe**. Move the downloaded JSON beside the HTML file.
From the same working directory, build and verify a new handoff.

```sh
runnerkit apply-loop examples/lens-monk-run.zip edited < lens-monk-run.loop.json
runnerkit check-delivery edited
```

## Compare revisions

This command requires Runner Kit 0.7.0 or later. If the release page still lists an older version, follow the [checkout instructions](CONTRIBUTING.md#set-up-a-checkout) in a fresh environment. Compare the quick-start output with the original sample.

```sh
runnerkit compare examples/lens-monk-run.zip lens-monk-run.zip --fail-on-change
```

A round trip should exit with 0. A change to the slug, metadata or decoded frames returns 3 with this flag. Use the [JSON report](docs/compare.md) to locate the affected frames.

**Available from a checkout.** Install the current source to try the [offline frame viewer](docs/compare.md#review-frames-offline). Append `--html review.html` to save a side-by-side timeline with pixel differences, playback and loop holds. Choose a new file outside both input directories. The published 0.7.0 wheel supports text and JSON only.

## Commands

| Command | Input | Result |
| --- | --- | --- |
| `runnerkit check SOURCE [--preview FILE] [--json]` | Runner directory or ZIP | Reports the runner name, frame count, dimensions, and rendering type. Add `--preview` to verify matching pixels and a constant frame duration. Use --json for a versioned report. Invalid input returns exit code 1. |
| `runnerkit pack DIRECTORY OUTPUT.zip` | Runner directory | Writes an import ZIP containing metadata and ordered frames. |
| `runnerkit gallery SOURCE DIRECTORY` | Runner directory or ZIP | Writes a Gallery submission folder with frames, metadata, and APNG. |
| `runnerkit preview SOURCE OUTPUT.png` | Runner directory or ZIP | Writes a looping APNG. `--duration` accepts 20–1000 ms per frame and defaults to 48 ms. |
| `runnerkit extract SOURCE.zip DIRECTORY` | Import ZIP | Recreates an editable directory, retaining metadata and frame bytes. |
| `runnerkit gallery-check DIRECTORY [--manifest FILE] [--json]` | Gallery submission directory | Checks layout, APNG frame order and timing, and optional manifest membership. |
| `runnerkit verify-release DIRECTORY [--version VERSION] [--commit SHA]` | Complete download folder | Verifies the file inventory, byte counts and SHA-256 digests. |

Output paths must be new files or directories. Preview generation preserves duplicate and fully transparent frames so their playback timing remains intact.

## Creator workflows

Create an editable runner from ordered PNGs using init-metadata and assemble. The template
uses the supplied title in every locale, so review the localized display names before submission.

    runnerkit init-metadata metadata.json --title Scout --author Creator --tag human
    runnerkit assemble scout --metadata metadata.json --frames pose-a.png pose-b.png
    runnerkit analyze scout
    runnerkit rename scout scout-original
    runnerkit batch-check scout scout-original --unique-slugs --format table

Analyze can verify an APNG and report its timing. Batch validation can also check Gallery
folders with --gallery. To verify a single downloaded archive, put it in a folder alongside
RELEASE-MANIFEST.json and SHA256SUMS and pass --asset with the archive name.

## Runner format

```text
my-runner/
├── metadata.json
└── frames/
    ├── my-runner-frame-0.png
    ├── my-runner-frame-1.png
    └── ...
```

- Use a lowercase, hyphen-separated runner directory name and consecutive frame numbers beginning at zero.
- Supply 2–30 non-interlaced PNG frames. The frames must share the same dimensions and be exactly 36 pixels high and 10–100 pixels wide.
- In `metadata.json`, include an author, the ten localized display names, a `color` or `monochrome` rendering type, and a list of supported Gallery tags.
- The import ZIP stores `metadata.json` and its `frames/` entries at the archive root. The APNG preview remains a separate file.

For a Gallery submission, follow the [Runner Gallery contribution guide](https://github.com/runcat-dev/RunnerGallery/blob/main/CONTRIBUTING.md) and run the upstream validator.

## Development and releases

Run `python -m unittest discover -s tests -v` after installing the package. GitHub Actions tests Python 3.11, 3.12 and 3.14 on Ubuntu and Python 3.12 on Windows. It decodes the sample with macOS ImageIO and exercises the installed wheel. A version tag publishes the verified artifacts from successful main-branch CI for the tagged commit.

See the [0.4 iteration record](docs/iterations-v0.4.md), [runner quality checks](docs/runner-quality.md) and [maintainer guide](docs/maintainer-guide.md).

Bug reports are most useful with the command, Python version, exact error, and a minimal example you can share. The project is available under the [MIT License](LICENSE).

## Deliver a runner

Generate the import ZIP, Gallery submission and verified frame report in one folder. After transferring the folder, run the check against the received copy.

    runnerkit deliver examples/lens-monk-run.zip delivery --duration 32
    runnerkit check-delivery delivery
