# Runner Kit roadmap

This proposal starts from [0.6.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.6.0).
Priorities can change after feedback. The proposal carries no release date.

## In development — compare two revisions

A creator adjusting a stride can run `runnerkit analyze` twice today. Reading
two complete reports makes it easy to miss an extra transparent frame or a
change in dimensions. The [development command](compare.md) `runnerkit compare BEFORE AFTER`
summarizes the differences directly.

The first use case is review before packaging. A creator should be able to
compare an earlier ZIP with an edited directory without writing to either
source. Useful results include changes in frame count, dimensions, occupied
bounds, transparent frames and loop seam. A change in the seam metric alone
cannot decide which animation looks better.

### Before release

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

Feedback on single comparisons could inform batch review or a visual
comparison of changed frames. Preserve the existing import format and
the ability to work entirely on local files. Hosting, publishing and
automatic Gallery approval are outside the scope of this command.

Share an example pair you have permission to distribute in
[Issues](https://github.com/FrankOnXY/runcat-runner-kit/issues). See
[release notes](../CHANGELOG.md) for shipped features.
