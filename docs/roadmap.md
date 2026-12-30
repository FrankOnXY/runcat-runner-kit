# Runner Kit roadmap

## January through December 2027

This twelve-month plan guides prioritization from December 2026. It may change in response to feedback and carries no delivery dates.

- **First six months.** Review comparison reports on long holds and frame insertions. Prioritize clearer diagnostics for invalid inputs and test upgrade paths with older delivery folders.
- **Following six months.** Evaluate a side-by-side visual diff and batch reports based on creator feedback. Keep the import format compatible and document any report schema changes.
- **Throughout the year.** Maintain offline creation and verification, test the supported Python versions and track changes in the Gallery format. We do not plan to host user artwork, automate Gallery approval or replace the native RunCat Neo importer.

## Review the 0.7.0 workflow

A creator adjusting a stride can run `runnerkit analyze` twice. Reading
two complete reports makes it easy to miss an extra transparent frame or a
change in dimensions. The [comparison command](compare.md) `runnerkit compare BEFORE AFTER`
summarizes the differences directly.

The first use case is review before packaging. A creator should be able to
compare an earlier ZIP with an edited directory without writing to either
source. Useful results include changes in frame count, dimensions, occupied
bounds, transparent frames and loop seam. A change in the seam metric alone
cannot decide which animation looks better.

### Review checklist

- How should the output distinguish a valid difference from invalid input?
  Test both cases in a shell script and document the exit status.
- How should a report describe missing bounds when every frame is transparent?
  Keep an absent value distinct from a measured zero.
- Which measurements are comparable across different canvas sizes? Label
  dimensions and units explicitly so a cropped runner is easy to recognize.

Test identical inputs, a reordered stride, a single changed pose and an
invalid second source. Verify that both sources remain byte-for-byte intact.
Review the actual loop at menu bar size as a separate visual check.

## Later directions

Feedback on the [offline frame viewer](compare.md#review-frames-offline)
could inform batch review and additional playback controls. Preserve the existing import format and
the ability to work entirely on local files. Hosting, publishing and
automatic Gallery approval are outside the scope of this command.

Share an example pair you have permission to distribute in
[Issues](https://github.com/FrankOnXY/runcat-runner-kit/issues). See
[release notes](../CHANGELOG.md) for shipped features.
