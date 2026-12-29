# How Runner Kit processes a runner

This guide follows the [0.6.0 CLI](https://github.com/FrankOnXY/runcat-runner-kit/tree/v0.6.0).
A runner is a local collection of metadata and ordered PNG frames. Commands
share a validated in-memory representation so that a directory and a ZIP can
be checked with the same rules.

```text
directory · ZIP · ordered PNGs + metadata
                 │
          archive.py ───► metadata.py + frames.py
                 │         JSON rules    PNG decoding
                 ▼
               Runner
                 ├──► analysis.py ───► frame measurements
                 ├──► archive.py ────► ZIP / APNG / editable directory
                 └──► gallery.py ────► submission directory + preview
                             │
                  delivery.py checks both representations
                             ▼
                      ZIP + gallery/ + report.json
```

## Input and command boundaries

- [cli.py](../runnerkit/cli.py) parses commands, formats diagnostics and
  prints reports. [batch.py](../runnerkit/batch.py) loads individual sources,
  keeps per-path results and can detect duplicate slugs.
- [archive.py](../runnerkit/archive.py) reads bounded entries and retains
  original metadata and frame bytes alongside decoded values. This lets a
  delivery check compare exact bytes while preview verification compares
  the rendered frames.
- [metadata.py](../runnerkit/metadata.py) checks slugs and localized metadata.
  [frames.py](../runnerkit/frames.py) checks frame names, order, PNG structure
  and dimensions. Pillow decodes images for pixel checks and analysis.
- [analysis.py](../runnerkit/analysis.py) measures visible bounds, distinct
  frames and alpha changes. The last-to-first transition measures the loop
  seam. A color change with identical opacity can leave that metric unchanged.

## Two kinds of verification

**A creator delivery.** [delivery.py](../runnerkit/delivery.py) writes an
import ZIP and a [Gallery submission](../runnerkit/gallery.py) into a new
directory, reads both back and checks the preview. It records relative paths,
timing and measurements in `report.json`. `check-delivery` repeats the checks
and compares the regenerated report with the received bytes.

**A software release.** [release.py](../runnerkit/release.py) checks downloaded
assets against `RELEASE-MANIFEST.json` and `SHA256SUMS`. It can also require
an expected version and commit. This operates on release files independently
of runner validation. See [distribution and trust](security-design.md).

## Runtime dependencies

The CLI uses Python 3.10 or later and Pillow. The interpreter supplies ZIP,
JSON, path handling and SHA-256 support. The Swift ImageIO check, website
builder and tutorial production tools run separately from the CLI. RunCat Neo
imports the ZIP on macOS. Gallery submission and review take place upstream.

## Changes after 0.6.0

[Comparison](../runnerkit/comparison.py) loads two validated runners independently. It aligns decoded frames in playback order, then produces one report for the CLI to render as text or JSON. A comparison does not write archives. See [compare two runners](compare.md) for the report schema.
