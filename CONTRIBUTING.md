# Contributing to RunCat Runner Kit

See [project governance](GOVERNANCE.md) for decisions and responsibilities. Follow our [code of conduct](CODE_OF_CONDUCT.md) in project discussions.

## Start with the right channel

- Download a [release](https://github.com/FrankOnXY/runcat-runner-kit/releases) or follow the [installation guide](README.md#install).
- Search [GitHub Issues](https://github.com/FrankOnXY/runcat-runner-kit/issues) before opening a report. Include the command, Python and Pillow versions, operating system, expected result and actual diagnostic. Use a small runner you have the right to share.
- For a feature request, describe a task you cannot complete today, the outcome you want and any compatibility constraints. Discuss large changes in an issue before starting work.
- Send potential vulnerabilities through the [private reporting process](SECURITY.md). Leave private data, credentials and unpublished security details out of issues, tests and logs.

## Set up a checkout

Use Python 3.11 or later in an isolated environment. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install . coverage==7.18.1 ruff==0.17.8
python -m unittest discover -s tests -v
python tools/build_site.py dist/site
```

For release builds, use a separate Python 3.12 environment. Install the [locked build tools](tools/build.lock) with `python -m pip install --require-hashes --only-binary :all: -r tools/build.lock`. See [dependency review](docs/maintenance.md#dependency-review) before updating the build requirements. For staged installation, pip supports `python -m pip install --root "$DESTDIR" --ignore-installed --no-deps .` in a dedicated build environment. Select the target virtual environment for normal installation.

Try the bundled sample with `runnerkit check examples/lens-monk-run.zip`. Use temporary directories in tests. Keep expected frame order, timing, metadata and generated file names explicit. Changes to the CLI should cover both the output and the exit status.

## Coding conventions

Follow [PEP 8](https://peps.python.org/pep-0008/) for naming and indentation. Use four spaces, snake_case functions and CapWords classes. Keep filesystem work in the archive and delivery layers. Keep presentation and process exit codes in the CLI. Use `pathlib.Path` and explicit text encodings. Target Python 3.11 syntax.

Run `python -m ruff check runnerkit tests tools`. The [Ruff configuration](pyproject.toml) selects import, syntax, warning, bugbear, security and modernization checks. Reviewers check naming, API boundaries and useful diagnostics separately.

Use [EditorConfig](.editorconfig) for file defaults. Run `python3 tools/check_docs.py` to check local documentation links.

## Tests for changes

Every major feature must include automated tests in the same pull request. Cover the normal workflow and a meaningful failure or boundary case. For example, a delivery test can verify a transferred runner and reject a mismatched report. See [the delivery tests](tests/test_creator_workflow.py). For a bug fix, add a regression test when practical and explain what failed before the fix.

## Submit a pull request

1. Fork the repository, create a focused branch from the latest `main` and keep unrelated formatting out of the diff.
2. Follow the coding conventions above. Run the [quality checks](docs/quality-checks.md) and fix warnings. A necessary exception must be narrow and include its reason next to the code.
3. Update the English and Chinese user guides where behavior changes. Record user-visible changes, compatibility and upgrade steps in [the release notes](CHANGELOG.md).
4. Open a pull request against `main`. Describe what changed, link the relevant issue and list the tests you ran. Include a small example for changes to user-visible output. Address review feedback and wait for the automated checks to pass.

Contributions must be compatible with the [MIT license](LICENSE). Submit only material you are entitled to contribute.

## Release checklist

Before publishing, verify that static analysis, tests, coverage and packaging pass on the proposed release revision. Review diagnostic exceptions, check the artifacts against the version tag and verify the download instructions. Include any public advisory identifiers for security fixes in the release notes.
