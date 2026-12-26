# Runner quality and compatibility

Lens Monk Run is an original runner for RunCat Neo. The current release retains the character's shaved head, glasses, and orange robe. The revised loop is designed to show alternating footfalls and a responsive robe at menu bar size.

## Product references

- [Runner Gallery](https://runcat-dev.github.io/RunnerGallery/) makes the preview and the download readily available. The project site follows that task order and also provides the CLI and source.
- [Animated Image Maker](https://apps.apple.com/app/id1507246566), recommended by the Gallery, uses a fixed frame duration and preserves repeated frames. Runner Kit checks those properties and creates a deterministic import ZIP from the same source frames.
- [ImageMagick's command documentation](https://imagemagick.org/script/command-line-options.php) provides direct command examples. Runner Kit documents the shorter runner-specific workflow and its file formats.

## Acceptance checks

| Area | Check |
| --- | --- |
| Artwork | The silhouette remains recognizable at native size on light and dark menu bars. The design uses flat colors, a visible two-beat stride and independently moving cloth. |
| Gallery | Use 2–30 sequential non-interlaced PNGs, a common 36px-tall canvas, ten localized names, and an evenly timed APNG. Validate with the Gallery's upstream script. |
| Playback | The last-to-first transition should be comparable to adjacent transitions. Preview pixels must correspond to the ordered source frames. |
| Distribution | Produce an import ZIP, a Gallery submission archive, a reproducible artwork source bundle, a Python wheel, and SHA-256 checksums. |
| User documentation | Provide a project site, actual command output in a captioned tutorial, and links to versioned downloads. |

The Gallery's curators decide whether to include a submission. The [upstream PR](https://github.com/runcat-dev/RunnerGallery/pull/148) is the authoritative review record.
