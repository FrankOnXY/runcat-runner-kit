# Verify and publish a Runner Kit release

The release has three checkpoints.

1. Run the tests and build the site from a clean checkout. Verify the bundled runner with the published RunCat Neo version discussed in [the sample quality guide](runner-quality.md).
2. Merge the versioned changes and wait for the CI workflow to pass on the resulting main commit. Find its release-library artifact under Actions. Download it to an empty directory, then use the installed CLI to verify the manifest against the full Git commit and the package version.
3. Push the matching version tag at that same commit. The Release workflow selects the successful main-push run for that commit, checks the downloaded artifact inventory, and publishes to GitHub Releases. Verify the public download and website links after publication.

    runnerkit verify-release downloads --version 0.4.0 --commit FULL_GIT_COMMIT

Rerun the Release workflow after main CI passes if the tag arrived early. If the build artifact expired, rerun CI for that same commit to generate a fresh library. The workflow verifies the currently public files when it is rerun for an existing release.

The manifest and checksums verify the downloaded bytes against the inventory. Obtain the inventory from the project's GitHub Releases page and compare its commit with the release tag when checking provenance.

## Runner submissions

Export a new folder with the gallery command, then run gallery-check. When checking inside a Gallery checkout, pass the repository's runners/manifest.json with the manifest option to check that the runner is listed. For final submission verification, run the Gallery's own validator against the committed diff. Link to the upstream pull request for review and inclusion status.

## Bug reports

Include the Runner Kit version, Python version, operating system, exact command and error. For a RunCat Neo import issue, include the app version and a shareable runner or reproduction. Preserve your source frames and metadata when reporting a packaging problem.

For a release candidate, validate groups of Gallery submissions together with
batch-check --gallery --unique-slugs. Use analyze with the checked preview
to detect blank frames, edge clipping and an unexpectedly abrupt seam.
The analysis describes properties of the runner. Review the animation itself
at menu bar size before submitting it.
