# Update or remove Runner Kit

For 0.7.0 and later, [verify the signed release artifacts](signatures.md) before installation. The 0.6.0 verification example below covers an earlier version that predates signing.

The CLI, runner artwork and copies imported into RunCat Neo have separate
lifecycles. This example uses the
[0.6.0 release](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.6.0)
and a POSIX shell.

## Before upgrading

1. Record the working version with `python -m pip show runcat-runner-kit`.
   Keep its wheel or release URL, Python version and the command used to
   produce your last accepted runner.
2. Copy editable metadata, original frames, source artwork and any complete
   delivery folders outside the virtual environment. Keep the original ZIP
   and preview timing if the installed animation matters to you.
3. Read the [release notes](../CHANGELOG.md). Download the wheel,
   `RELEASE-MANIFEST.json` and `SHA256SUMS` from the same release into
   `downloads/`. Check the expected tag and commit on GitHub.

## Move from Python 3.10

Runner Kit 0.7.0 requires Python 3.11 or later and Pillow 13. Keep the old environment until you have verified your workflow. Install Python 3.11 or a later supported version, then use its interpreter to create a new environment alongside the existing one. The following commands assume you have already verified the downloaded wheel.

```sh
python3.11 -m venv .venv-0.7.0
. .venv-0.7.0/bin/activate
python -m pip install ./downloads/runcat_runner_kit-0.7.0-py3-none-any.whl
python -m pip check
runnerkit --version
runnerkit check examples/lens-monk-run.zip
```

Substitute your Python executable and a local runner ZIP as needed. Update automation to use the new environment after the checks pass. Existing runner ZIPs, metadata and delivery reports require no conversion.

## Verify and install

With a trusted Runner Kit 0.5.0 or later already installed, check the
individual wheel before installing it. The commit below is the full Git
commit for `v0.6.0`.

```sh
runnerkit verify-release downloads --version 0.6.0 \
  --commit 9adada7f0ddf7a2e6c2f6913d14e4aa8349541e9 \
  --asset runcat_runner_kit-0.6.0-py3-none-any.whl
```

For a first installation, compare the output of
`shasum -a 256 downloads/runcat_runner_kit-0.6.0-py3-none-any.whl` with the
matching line in the release checksum file. Stop on a mismatch.

This earlier 0.6.0 release supports Python 3.10 or later. From the repository root, run

```sh
python3 -m venv .venv-0.6.0
. .venv-0.6.0/bin/activate
python -m pip install ./downloads/runcat_runner_kit-0.6.0-py3-none-any.whl
runnerkit --version
runnerkit check examples/lens-monk-run.zip
runnerkit deliver examples/lens-monk-run.zip trial-delivery --duration 32
runnerkit check-delivery trial-delivery
```

For a wheel-only installation, substitute the downloaded example ZIP for
`examples/lens-monk-run.zip`. Choose a fresh delivery directory for each
attempt. Confirm the expected version, 24 example frames and a 768 ms cycle
in the report. Check a copy of your own project before switching automation.

## Recovery and removal

- **A previous installation works better.** Run `deactivate` and activate the
  previous environment, or reinstall its verified wheel in a separate clean
  environment. Keep the original artwork and use new output paths.
- **The editable folder is missing.** With a valid import ZIP, use
  `runnerkit extract lens-monk-run.zip lens-monk-run` to recover metadata
  and frames into a new matching directory. The import ZIP omits the APNG,
  original drawing files and editing history.
- **A delivery fails verification.** Preserve the failed copy. Transfer the
  entire folder again or rebuild it from a known source. Recheck it before use.
- **Remove the CLI.** Activate the intended environment, inspect the package
  location with `python -m pip show runcat-runner-kit`, then run
  `python -m pip uninstall runcat-runner-kit`. This leaves your output files
  and previously imported runners in place. Manage imported copies in RunCat
  Neo separately.
