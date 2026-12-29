# Runner Kit maintenance and handoff

Use this checklist to reproduce a build, transfer responsibility or recover
from a release interruption. The [release guide](maintainer-guide.md) covers
the publication workflow and Gallery submissions in more detail.

## Reconstruct the working state

1. Start from a clean clone with tags. Compare the [published release](https://github.com/FrankOnXY/runcat-runner-kit/releases)
   with its full commit and the version in `pyproject.toml`. Record pending
   changes on `main` separately. The example baseline is `v0.6.0`.
2. Locate the successful [main CI run](https://github.com/FrankOnXY/runcat-runner-kit/actions/workflows/ci.yml)
   for that commit, the public downloads and the matching release inventory.
   Keep a copy of public assets, the checksums and the manifest together.
3. Confirm who can review, merge, publish and administer Pages. Have the
   repository owner grant missing access to individual accounts. Never pass
   private tokens or login credentials between maintainers.

## Test before changing a release

For an older tag, use the dependencies and workflow declared at that tag.
For new work, follow [contribution instructions](../CONTRIBUTING.md) and
[quality checks](quality-checks.md). Exercise the installed wheel in a fresh
environment. Run the [delivery example](upgrade.md) and inspect the import
ZIP, Gallery preview and report. Review the animation at menu bar size and
record the exact RunCat Neo and macOS versions for any native import claim.

Triage ordinary failures with the CLI command, environment and a shareable
fixture. Route sensitive reports through [private reporting](../SECURITY.md).
Keep unpublished artwork and contributor data out of public logs.

## Release and recovery decisions

| Situation | Next action |
| --- | --- |
| Candidate ready | Review version, changelog, guides and site links in the PR. After merge, verify the successful main-push artifact against the version and commit. Only an authorized publisher should tag that exact revision. |
| Tag arrived before CI finished | Wait for the matching successful main run, then rerun the [Release workflow](../.github/workflows/release.yml). |
| Build artifact expired | Rerun CI on the same commit and verify the resulting inventory. Record which run supplied the files. After CI succeeds, rerun Release for the same tag. |
| Public assets differ from the expected manifest | Stop promotion and preserve the evidence. Check tag, build and release history. If a correction is needed, publish a new version with an explanation. |
| Site links are stale | Check the [Pages run](../.github/workflows/pages.yml) independently. Verify the English and Chinese download links against the published assets. |

## Transfer or pause maintenance

Leave a dated note with the last verified version, full commit, CI and
release links, open decisions, any native tests still needed and the next
reproducible command. Keep private report details in the advisory channel.
Ask a successor to reproduce the sample delivery and verify downloaded files
under their own account. If publishing must pause, state that publicly and
identify the last verified download and known limitations.

## Dependency review

The [dependency review workflow](../.github/workflows/dependencies.yml) runs on pull requests, main updates and a weekly schedule. Audit the runtime requirement resolved from `pyproject.toml`, the resolved build dependencies in [the hashed lock file](../tools/build.lock) with pip-audit. Install updated versions in a clean virtual environment and repeat the two-build comparison. Read the workflow log on failure. Distinguish registry errors from an advisory. Check whether affected code is distributed, runs at build time or handles project inputs. Upgrade affected components and rerun the checks. If a report is inapplicable, retain the component, version, reasoning and review date with the issue or private advisory. Revisit that decision on a dependency change. Handle confidential findings through [SECURITY.md](../SECURITY.md).

Update [the direct build requirements](../tools/build-requirements.txt) and regenerate the lock file together. Use a trusted Python package index. Review the full diff, including platform-specific packages. The build and release workflows require hashes for all dependencies.

```sh
uv pip compile --generate-hashes --universal --python-version 3.12 --only-binary :all: --no-header --no-annotate -o tools/build.lock tools/build-requirements.txt
python -m pip install --require-hashes --only-binary :all: -r tools/build.lock
```

### Pillow advisory review, 2026-12-29

[Pillow advisory CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) affects integer division and modulo in `ImageMath`. Pillow 13.0.0 has no listed fix at this review. Runner Kit and its build tools use image decoding, encoding and pixel comparisons. They do not import this module or evaluate image math expressions. The audit allows only this advisory while the release pin is 13.0.0 and the Python source contains no reference to the affected module. Reassess the exception when updating Pillow, changing image operations or when an upstream fix becomes available. The workflow still reports the exception in its log.

## Handoff exercise

The [current roles](../GOVERNANCE.md) identify who can act. Before relying on a deputy, verify consent, repository access and a way to report an absence. Use separate accounts with no shared secrets. In a rehearsal the deputy should demonstrate issue creation and closure, review and merge a harmless change, produce the release artifacts, verify a signature and check access to the publication workflow. Record the date, scope and any remaining restrictions. Keep credentials out of this record. A runbook alone does not establish a successor.
