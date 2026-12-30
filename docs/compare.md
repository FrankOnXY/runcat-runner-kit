# Compare two runners

Use `runnerkit compare BEFORE AFTER [--json] [--fail-on-change]` to review an edit or verify a conversion. Either input can be a runner ZIP or an editable runner directory. The command validates both inputs and leaves them untouched.

## Try it with the bundled runner

Run these commands from the repository root after [installing the CLI](../README.md#install) from the current checkout with `python -m pip install .`. Choose an empty working directory for the extracted runner.

```sh
mkdir -p work
runnerkit extract examples/lens-monk-run.zip work/lens-monk-run
runnerkit compare examples/lens-monk-run.zip work/lens-monk-run --fail-on-change
```

The first comparison should report no changes. Edit a frame in the extracted folder without changing its dimensions, then run

```sh
runnerkit compare examples/lens-monk-run.zip work/lens-monk-run
runnerkit compare examples/lens-monk-run.zip work/lens-monk-run --json > work/changes.json
```

For example, if you change the color of one opaque pixel at column 19, row 11 in frame 4, the text report includes this line.

```text
Frame 4 -> 4: 1 changed pixel (0.08%), 0 alpha changes, bounds [19, 11, 20, 12]
```

The left index refers to the original frame and the right index to the revision. Both start at zero, matching the number in the PNG filename. Bounds use the top-left origin. The right and bottom edges are exclusive.

## Review frames offline

Install the current checkout for this feature. The 0.7.0 wheel predates the HTML viewer.
Using the extracted runner above, create a new report outside both input folders.

```sh
runnerkit compare examples/lens-monk-run.zip work/lens-monk-run --html work/review.html
```

Open the file in a browser. It contains both sets of frames and the changed metadata.
Share it only when those drawings and values can be shared. The viewer works offline
and uses no external scripts or fonts. Without JavaScript the rows remain readable in order.

1. Start with the first changed row. The timeline numbers the aligned rows from one.
   The **Before** and **After** panels show the original zero-based frame numbers.
   **Gap** means an insertion or deletion. **Transparent** marks an existing blank frame.
2. Inspect the map. Teal marks any alpha change, including a simultaneous color edit.
   Pink marks RGB-only changes, even under fully transparent pixels. Gray provides context.
   A width-only edit can have zero changed pixels.
3. Use **Changes only**, click a row or step with the arrow keys. **Home** and **End**
   jump to the ends of the selected rows. **Play** loops through that selection at
   2–24 rows per second. Playback starts on request and pauses when you hide the tab.
   The rate controls review speed independently of RunCat Neo.
4. Switch the background or choose 1× to see one image pixel per CSS pixel. If the
   scaled frame is wider than a panel, pan all three panels together.
5. Select a hold to return to the full timeline at its first frame. Holds count adjacent
   frames with identical decoded RGBA bytes. A wrap arrow marks a run across the
   last-to-first boundary. A still sequence counts as one hold.

`--html` also works alongside `--json` and `--fail-on-change`. It leaves standard output
and the JSON schema unchanged. A valid difference writes the report before exit 3 when
that flag is set. Existing files, missing parent directories and invalid inputs return 1.

## What counts as a change?

- The comparison includes the runner slug, author, rendering type, ordered tag list and each localized display name. Renaming a ZIP file alone leaves its internal slug unchanged. Renaming an editable runner requires matching frame names, as produced by `runnerkit rename`.
- Frames follow numeric playback order. An exact match requires the same dimensions and decoded RGBA bytes. The comparison ignores PNG compression, ancillary text chunks, ZIP packaging, JSON whitespace and object key order. RGB changes under fully transparent pixels still count. Use `runnerkit check --preview` separately to check preview pixels and timing.
- Alignment minimizes the total number of additions, removals and replacements. Inserting a frame can leave later matches intact even when their indices shift. If edits have equal cost, the algorithm pairs the current frames first, then prefers removal over addition. Repeated holds and rearrangements can have multiple valid alignments. The report describes one deterministic alignment, without inferring which editing operation you performed.
- A modified frame reports the number of pixel positions where any channel changed. Multiple changed channels at the same position count once. Alpha changes are also counted separately. A wider revision uses the same top-left anchor, with transparent black padding on the right of the narrower frame. The percentage uses this larger canvas and rounds to two decimal places. A width change alone still counts as a modification.

## Read the loop measurements

The report shows changes to the occupied rectangle, the zero-based indices of fully transparent frames and the loop seam. Visible bounds enclose every nontransparent pixel across all frames. They are `null` for a fully transparent runner. The seam measures the mean absolute alpha change from the last frame to the first, as a percentage of the full alpha range. Each side uses its own canvas area. A larger canvas can lower that percentage even if the drawing is unchanged. Color-only edits can leave the seam score unchanged.

## JSON report version 1

The JSON report includes every aligned frame, including unchanged ones. The text report lists only the edits. The JSON contains no local paths or timestamps.

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1` |
| `changed` | Boolean for any metadata, canvas or frame sequence change |
| `before`, `after` | Each contains `slug`, `width`, `height`, `frame_count`, `visible_bounds`, `transparent_frames` and `loop_alpha_change_percent` |
| `metadata_changes` | Changed keys only, each with `before` and `after` values. Localized keys use names such as `displayName.zh-Hans`. |
| `summary` | Counts for `unchanged`, `modified`, `added` and `removed`, including zero counts |
| `frames` | Ordered rows with `status`, `before_index` and `after_index`. The missing index is `null` for an addition or removal. |
| Modified rows only | `changed_pixels`, `changed_percent`, `alpha_changed_pixels` and `bounds`. Bounds are `[left, top, right, bottom]` or `null` for a canvas-only change. |

## Use in automation

For a conversion that must preserve every frame, use both switches together.

```sh
runnerkit compare original.zip rebuilt.zip --json --fail-on-change > comparison.json
```

| Exit status | Meaning |
| --- | --- |
| 0 | Comparison succeeded. Without `--fail-on-change`, this includes valid differences. |
| 1 | An input failed validation or could not be read. The diagnostic identifies the input on standard error. No comparison report is written. |
| 2 | Invalid command line |
| 3 | The inputs differ and `--fail-on-change` was requested. The report is still written to standard output. |

The [comparison tests](../tests/test_compare.py) cover mixed input formats, re-encoded PNGs, renamed runners, localized edits, repeated frames, index shifts, canvas changes and invalid inputs.
