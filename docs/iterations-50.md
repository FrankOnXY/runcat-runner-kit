# Runner Kit 0.5 iteration record

| Round | Change | Commit |
| --- | --- | --- |
| 1 | Recognize altered ZIP entry names and non-regular archive members | [fba90d0](https://github.com/FrankOnXY/runcat-runner-kit/commit/fba90d0) |
| 2 | Report invalid local ZIPs cleanly and handle decoder failures | [1cdc41c](https://github.com/FrankOnXY/runcat-runner-kit/commit/1cdc41c) |
| 3 | Return readable diagnostics for deeply nested JSON inputs | [ee13cd2](https://github.com/FrankOnXY/runcat-runner-kit/commit/ee13cd2) |
| 4 | Remove incomplete ZIP and APNG outputs after failed writes | [21de96c](https://github.com/FrankOnXY/runcat-runner-kit/commit/21de96c) |
| 5 | Clean partial runner directories after an interrupted extraction | [f578bf4](https://github.com/FrankOnXY/runcat-runner-kit/commit/f578bf4) |
| 6 | Roll back both release sidecars if generation fails partway | [568973b](https://github.com/FrankOnXY/runcat-runner-kit/commit/568973b) |
| 7 | Bound Gallery folder inspection and reject special manifest files | [f71eb6f](https://github.com/FrankOnXY/runcat-runner-kit/commit/f71eb6f) |
| 8 | Explain invalid Gallery manifests that exceed JSON nesting limits | [b655758](https://github.com/FrankOnXY/runcat-runner-kit/commit/b655758) |
| 9 | Validate frame dimensions before asking the PNG decoder to open the file | [6c418a6](https://github.com/FrankOnXY/runcat-runner-kit/commit/6c418a6) |
| 10 | Show the installed Runner Kit version from the CLI | [25b9525](https://github.com/FrankOnXY/runcat-runner-kit/commit/25b9525) |
| 11 | Build a runner from explicitly ordered PNG input files | [50e3d40](https://github.com/FrankOnXY/runcat-runner-kit/commit/50e3d40) |
| 12 | Assemble editable runners without manually renaming every frame | [b45dc3c](https://github.com/FrankOnXY/runcat-runner-kit/commit/b45dc3c) |
| 13 | Generate a validated starting template for the ten Gallery display names | [15c4376](https://github.com/FrankOnXY/runcat-runner-kit/commit/15c4376) |
| 14 | Create metadata from the CLI without overwriting an existing file | [21d1059](https://github.com/FrankOnXY/runcat-runner-kit/commit/21d1059) |
| 15 | Rename a runner without decoding or modifying its PNG bytes | [ea1e3ad](https://github.com/FrankOnXY/runcat-runner-kit/commit/ea1e3ad) |
| 16 | Expose byte-preserving slug changes through the normal CLI | [bbc3871](https://github.com/FrankOnXY/runcat-runner-kit/commit/bbc3871) |
| 17 | Measure distinct, empty and fully opaque frames for creator QA | [e53f02f](https://github.com/FrankOnXY/runcat-runner-kit/commit/e53f02f) |
| 18 | Measure the loop seam using per-pixel alpha change | [9adaf99](https://github.com/FrankOnXY/runcat-runner-kit/commit/9adaf99) |
| 19 | Expose machine-readable animation measurements through the CLI | [176ea51](https://github.com/FrankOnXY/runcat-runner-kit/commit/176ea51) |
| 20 | Report the occupied canvas bounds across the entire animation | [b4c2035](https://github.com/FrankOnXY/runcat-runner-kit/commit/b4c2035) |
| 21 | Collect successes and per-path errors while validating many runners | [75f8887](https://github.com/FrankOnXY/runcat-runner-kit/commit/75f8887) |
| 22 | Run batch validation from the CLI with a versioned JSON result | [7310e0f](https://github.com/FrankOnXY/runcat-runner-kit/commit/7310e0f) |
| 23 | Batch-check Gallery folders including their APNG timing and pixels | [4d10a47](https://github.com/FrankOnXY/runcat-runner-kit/commit/4d10a47) |
| 24 | Prevent duplicate slugs from slipping into a batch submission | [c20f243](https://github.com/FrankOnXY/runcat-runner-kit/commit/c20f243) |
| 25 | Show batch errors and successes together in a terminal summary | [7ccc79e](https://github.com/FrankOnXY/runcat-runner-kit/commit/7ccc79e) |
| 26 | Verify selected assets without requiring unrelated release downloads | [91a6824](https://github.com/FrankOnXY/runcat-runner-kit/commit/91a6824) |
| 27 | Allow repeatable asset names in the release verification command | [de1a21f](https://github.com/FrankOnXY/runcat-runner-kit/commit/de1a21f) |
| 28 | Check release inventory sidecars before reading large files | [515ed7a](https://github.com/FrankOnXY/runcat-runner-kit/commit/515ed7a) |
| 29 | Report the precise verified asset set for automation | [331650c](https://github.com/FrankOnXY/runcat-runner-kit/commit/331650c) |
| 30 | Bound release inventory generation and retain missing-file diagnostics | [a511744](https://github.com/FrankOnXY/runcat-runner-kit/commit/a511744) |
| 31 | Exercise the full metadata, frame assembly and packaging workflow | [e8329f4](https://github.com/FrankOnXY/runcat-runner-kit/commit/e8329f4) |
| 32 | Prove a renamed runner retains frame bytes, order and metadata | [09e8a60](https://github.com/FrankOnXY/runcat-runner-kit/commit/09e8a60) |
| 33 | Test batch error retention and optional duplicate slug enforcement | [aec05d3](https://github.com/FrankOnXY/runcat-runner-kit/commit/aec05d3) |
| 34 | Verify batch Gallery checking exercises preview files and timing | [3e029c2](https://github.com/FrankOnXY/runcat-runner-kit/commit/3e029c2) |
| 35 | Verify selected release assets and the strict default independently | [8f9f5b6](https://github.com/FrankOnXY/runcat-runner-kit/commit/8f9f5b6) |
| 36 | Prevent regression of the metadata template’s no-overwrite guarantee | [496d713](https://github.com/FrankOnXY/runcat-runner-kit/commit/496d713) |
| 37 | Prove a failed write leaves no partial ZIP and can be retried | [20f2f08](https://github.com/FrankOnXY/runcat-runner-kit/commit/20f2f08) |
| 38 | Keep the public sample’s frame count, bounds and seam reproducible | [7a04008](https://github.com/FrankOnXY/runcat-runner-kit/commit/7a04008) |
| 39 | Include measured preview timing only after matching every source frame | [7661929](https://github.com/FrankOnXY/runcat-runner-kit/commit/7661929) |
| 40 | Smoke-test creator commands through the installed wheel | [441f74c](https://github.com/FrankOnXY/runcat-runner-kit/commit/441f74c) |
| 41 | Reject wrong-sized downloads before streaming their contents | [3ea642b](https://github.com/FrankOnXY/runcat-runner-kit/commit/3ea642b) |
| 42 | Verify partial downloads without scanning unrelated files in the folder | [9acbe66](https://github.com/FrankOnXY/runcat-runner-kit/commit/9acbe66) |
| 43 | Identify the runner and schema version in animation analysis reports | [df4af5a](https://github.com/FrankOnXY/runcat-runner-kit/commit/df4af5a) |
| 44 | Regression-test dimension limits before creating an editable runner | [6da1874](https://github.com/FrankOnXY/runcat-runner-kit/commit/6da1874) |
| 45 | Publish reproducible frame measurements with the example on the website | [48989a5](https://github.com/FrankOnXY/runcat-runner-kit/commit/48989a5) |
| 46 | Show the creator workflow and verified frame analysis on both website pages | [cf4a977](https://github.com/FrankOnXY/runcat-runner-kit/commit/cf4a977) |
| 47 | Document creator, batch validation and partial-download commands in English | [783ba22](https://github.com/FrankOnXY/runcat-runner-kit/commit/783ba22) |
| 48 | Explain runner assembly and review in the Simplified Chinese guide | [b376139](https://github.com/FrankOnXY/runcat-runner-kit/commit/b376139) |
| 49 | Add batch and animation review steps to the release checklist | [604c272](https://github.com/FrankOnXY/runcat-runner-kit/commit/604c272) |
| 50 | Record the completed iteration history for release or review | |
