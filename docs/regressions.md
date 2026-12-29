# Regression test review

**2026-12-30 · 22 of 22 reviewed fixes have regression tests (100%)**. The review covers the
six months from 2026-06-30 through 2026-12-30. The first commit was on
2026-12-27. This exceeds the 50% threshold for
[OpenSSF Silver](https://www.bestpractices.dev/en/criteria/1#regression_tests_added50).

## Method

Review the 114 non-merge commits and seven merge summaries through
[3ff13aa](https://github.com/FrankOnXY/runcat-runner-kit/commit/3ff13aa),
including corrections within feature work and PR review. Count distinct
user-visible corrections in the shipped package, including edge cases in
validation, diagnostics and recovery. Count separate inputs or outputs
individually when one can regress independently of the other. A named
automated test must exercise the corrected behavior. Tests added later count,
including the companion edge-case tests in this change. Dates refer to the
fix commits. This is a measure of fixes with tests, distinct from line coverage.

## Fixes dated 2026-12-27

The following test modules are in [tests](../tests/).
**Edges** means [test_regression_edges.py](../tests/test_regression_edges.py).
It simulates decoder failures and unusual ZIP directory entries at library
boundaries. The cleanup tests interrupt writes to temporary files and check
the resulting filesystem. Symlink tests can skip on hosts without symlink support.

| Commit | Corrected behavior | Module and test |
| --- | --- | --- |
| `e2d3584` | Preserve repeated and transparent frames at their original duration | test_runnerkit · `test_preview_keeps_transparent_and_repeated_frames` |
| `75ba61a` | Accept an explicit empty frames directory marker in an import ZIP | test_gallery · `test_import_accepts_a_single_explicit_frames_directory` |
| `e950fcd` | Reject duplicate metadata keys | test_cli_workflows · `test_duplicate_localized_name_is_rejected` |
| `45200b4` | Reject an animated PNG with one frame as a static source | test_cli_workflows · `test_single_frame_apng_is_not_a_static_png` |
| `45200b4` | Check the complete PNG signature before decoding | Edges · `test_png_signature_before_decode` |
| `6415e47` | Reject a symbolic link for the metadata file | test_cli_workflows · `test_directory_rejects_metadata_symlink_where_supported` |
| `6415e47` | Reject a symbolic link for the frames directory | Edges · `test_frames_symlink_rejected` |
| `fba90d0` | Detect a ZIP entry whose decoded name differs from the original | Edges · `test_invalid_zip_name` |
| `fba90d0` | Reject a ZIP member marked as a nonregular file | Edges · `test_nonregular_zip_member` |
| `1cdc41c` | Translate a compression decoder failure into a runner diagnostic | Edges · `test_zip_decoder_error` |
| `1cdc41c` | Require a regular file for a ZIP input | Edges · `test_zip_requires_file` |
| `ee13cd2` | Report excessive metadata nesting | Edges · `test_nested_metadata` |
| `ee13cd2` | Report excessive release inventory nesting | Edges · `test_nested_release_manifest` |
| `21de96c` | Remove a partial ZIP and permit retry | test_creator_workflow · `test_failed_output_cleanup_keeps_target_retryable` |
| `21de96c` | Remove a partial APNG after a write failure | Edges · `test_preview_write_cleanup` |
| `f578bf4` | Clean up interrupted extraction | Edges · `test_interrupted_extraction_cleanup` |
| `568973b` | Roll back a partially written pair of release sidecars | Edges · `test_partial_sidecar_rollback` |
| `f71eb6f` | Refuse a directory supplied as a Gallery manifest | Edges · `test_gallery_manifest_must_be_file` |
| `b655758` | Report excessive Gallery manifest nesting | Edges · `test_nested_gallery_manifest` |
| `6c418a6` | Diagnose invalid header dimensions before creating output | test_creator_workflow · `test_invalid_frame_dims_fail_before_creating_the_output_folder` |
| `a511744` | Apply the release asset count limit during generation | Edges · `test_release_asset_count_limit` |
| `a511744` | Preserve missing-file diagnostic priority when sidecars also disagree | Edges · `test_missing_asset_before_sidecar_disagreement` |

## Scope and follow-up

No additional package fixes were identified in the reviewed 2026-12-29
and 2026-12-30 commits. The review excludes new commands, performance-only
changes to scan and read order, example artwork, documentation and CI-only
changes. In particular, the tutorial line break (`1806dce`), macOS host
change (`59d2ee3`), binary coverage installation policy (`c4b3a7b`, PR #7)
and YAML quoting repair (`3380810`, PR #8) have no product regression credit.
Including all four as uncovered would yield 22 of 26 (84.6%).

1. At the next review, inspect `git log --format="%h %cs %s"`, diffs and PR
   feedback for the latest six calendar months. Identify behavior changes
   even in commits without a fix prefix.
2. Add one row per correction, record its date and test name or gap, and remove
   expired rows. Verify that a named test still exercises the original failure.
3. From the project root run `python -m unittest discover -s tests -v` in the
   [development environment](../CONTRIBUTING.md). Review skipped tests on a
   supported platform. Recompute the fraction, or record that no fixes occurred
   when the denominator is zero.
