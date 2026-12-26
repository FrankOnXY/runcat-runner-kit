# RunCat Runner Kit

Validate a runner before uploading it to the RunCat Neo Runner Gallery, or share a
runner directly as an importable ZIP. The tool runs on your own files.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
runnerkit check ./runners/lens-monk-run
runnerkit pack ./runners/lens-monk-run lens-monk-run.zip
runnerkit check lens-monk-run.zip
runnerkit preview lens-monk-run.zip preview.png --duration 48
```

A runner directory is named after its lowercase slug and contains
`metadata.json` and `frames/<slug>-frame-0.png`, followed by consecutive
numbers. Use 2–30 PNG frames of the same size, 36 pixels tall and 10–100 pixels
wide. The metadata requires an author, all ten localized names, the rendering
type, and any Gallery tags. An import ZIP holds only metadata and the frames.

The preview command creates a looping PNG and keeps the configured duration
for every frame. Before submitting to the Gallery, run its official validator
and add the runner's slug to its sorted manifest.

In RunCat Neo 1.2.0 or later, select **Settings → Runner → Add Custom Runner → Import from ZIP**.

## Development

```sh
python -m unittest discover -s tests -v
```

See the [Runner Gallery contribution guide](https://github.com/runcat-dev/RunnerGallery/blob/main/CONTRIBUTING.md)
and [RunCat Neo 1.2.0](https://github.com/runcat-dev/RunCatNeo/releases/tag/1.2.0)
for the upstream format and import UI.
