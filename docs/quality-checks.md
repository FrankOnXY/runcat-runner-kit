# Runner Kit quality checks

## Run the checks locally

Start in the repository root with a clean Python 3.12 virtual environment. Run the following commands in a POSIX shell.

```sh
python -m pip install .
python -m pip install --only-binary :all: ruff==0.17.8 coverage==7.18.1
python -m ruff check runnerkit tests tools
python -X dev -W error -m coverage run -m unittest discover -s tests -v
python -m coverage report --show-missing
python -m coverage json -o - | python tools/check_branch_coverage.py
python -m coverage xml
```

For a quick test without coverage, run `python -X dev -W error -m unittest discover -s tests -v`. The tests create temporary files and use local fixtures. They do not require a running copy of RunCat Neo.

## Static analysis and warnings

The [Ruff workflow](../.github/workflows/analysis.yml) runs on pushes to feature branches. [CI](../.github/workflows/ci.yml) calls it for pull requests and pushes to `main`. The [rule selection](../pyproject.toml) checks the Python package, tests and tools for issues such as undefined names, incorrect iteration, obsolete constructs and risky use of subprocesses or deserialization. The `S` group enables Ruff's Bandit-derived security checks.

Ruff enforces the [Python conventions](../CONTRIBUTING.md#coding-conventions) for four-space indentation, class and function naming, argument and local variable names and selected whitespace rules. Only explicitly listed preview rules are enabled. When updating Ruff, check the indentation rules against the pinned version before changing CI.

Resolve diagnostics before merging. If a rule flags intentional behavior, explain the decision next to a rule-specific suppression. For example, the tutorial renderer invokes a local CLI and FFmpeg using explicit argument lists without a shell. The `RUF100` rule flags stale suppressions. Report potential security issues through the [private reporting process](../SECURITY.md).

## Runtime checks and coverage

CI runs the tests with CPython development mode, assertions enabled and warnings treated as errors. The tests exercise ZIP and APNG round trips at the frame count, size and timing limits, gallery validation, metadata, delivery verification, batch diagnostics and release inventories. The macOS job runs [ImageIO checks](../tools/check_native_frames.swift) with Swift warnings treated as errors.

The Linux Python 3.12 job measures the `runnerkit` package, including modules the tests do not import. Both thresholds must pass.

- At least 80% combined coverage of statements and branches, checked by coverage.py.
- At least 80% of branches taken, checked separately using [the raw branch counts](../tools/check_branch_coverage.py). A run with zero measured branches fails.

The report lists uncovered lines and branch destinations. Inspect those paths when changing input handling or adding new commands. The measurements exclude tests, build tools, third-party libraries and the native RunCat Neo application. Use the [sample quality guide](runner-quality.md) when testing the runner in the app.

## Release verification

CI builds the wheel and release library only after static analysis, the test matrix and macOS frame checks succeed. The [release workflow](../.github/workflows/release.yml) requires a successful push run on `main` for the tagged commit. It rechecks the artifact inventory before publication. The coverage upload to Codecov is optional. The local coverage checks in CI remain mandatory.

## Installed comparison check

The wheel job exercises a round trip and a renamed sample outside the checkout. It checks the JSON schema version, the count of 24 unchanged frames and the exit status for an intentional difference. See [comparison examples](compare.md). Run `python tools/check_docs.py` to check local documentation links.

## Repeat a release build

Use a clean checkout at the commit you want to verify. In a fresh CPython 3.12 virtual environment on Linux or macOS, install the [release tools](../tools/build-requirements.txt) and the local project. The following commands write to a new temporary directory and leave existing release files alone.

```sh
set -eu
python -m pip install --require-hashes --only-binary :all: -r tools/build.lock
python -m pip install --no-build-isolation --no-deps .
commit="$(git rev-parse HEAD)"
export SOURCE_DATE_EPOCH="$(git log -1 --format=%ct)"
work="$(mktemp -d)"
for run in a b
do
    python tools/build_release.py "$work/library-$run" "$commit"
    python tools/build_site.py "$work/site-$run"
done
diff -rq "$work/library-a" "$work/library-b"
diff -rq "$work/site-a" "$work/site-b"
python -m runnerkit.cli verify-release "$work/library-a" --commit "$commit"
```

The [release builder](../tools/build_release.py) sets the wheel timestamps through `SOURCE_DATE_EPOCH`. It normalizes source archive order, ownership, permissions and tar and gzip timestamps while keeping file contents and executable bits intact. Twine checks both packages. The generated collection includes the sample ZIPs, preview, measurements and inventory. The tutorial video and captions are copied from the selected commit.

Each `diff` should print nothing and exit successfully. CI runs both comparisons before publishing the build artifact. Compare repeated builds on the same system with the same interpreter and tools. Different image codecs, compression libraries or platforms can change bytes. To reproduce an earlier release, use that revision's workflow and dependencies.
