# Runner Kit 0.4 acceptance criteria

- A runner ZIP can be unpacked for editing and repacked without losing the metadata or any frame bytes. The original 24-frame example remains importable with RunCat Neo 1.3.0 on macOS.
- The CLI reports runner details in a versioned JSON format. Input errors produce a useful message on standard error and a nonzero exit status.
- A submission check verifies the folder layout, matching APNG pixels and uniform timing. The upstream Gallery validator remains the final check for a Gallery pull request.
- Linux checks cover supported Python versions. Windows exercises file handling and the CLI. macOS ImageIO checks decoding of all example frames and their preview.
- A release publishes the artifacts built and tested by the successful main-branch CI run for the tagged commit. A manifest records the version, commit, byte counts and SHA-256 digests.
- The bilingual website explains which files to download, how to verify them and where visitors can find current Gallery status.
