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
| Build artifact expired | Rerun CI on the same commit and verify the resulting inventory. Record which run supplied the files. |
| Public assets differ from the expected manifest | Stop promotion and preserve the evidence. Check tag, build and release history. If a correction is needed, publish a new version with an explanation. |
| Site links are stale | Check the [Pages run](../.github/workflows/pages.yml) independently. Verify the English and Chinese download links against the published assets. |

## Transfer or pause maintenance

Leave a dated note with the last verified version, full commit, CI and
release links, open decisions, any native tests still needed and the next
reproducible command. Keep private report details in the advisory channel.
Ask a successor to reproduce the sample delivery and verify downloaded files
under their own account. If publishing must pause, state that publicly and
identify the last verified download and known limitations.
