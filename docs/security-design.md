# Security design for RunCat Runner Kit

The CLI processes local metadata, images and archives. A valid runner may still contain third-party artwork or metadata. Validation does not establish authorship or grant distribution rights.

## File boundaries

- **Keep the parser small.** [Archive handling](../runnerkit/archive.py) accepts the Gallery layout. It reads metadata and frame bytes directly rather than extracting an arbitrary tree. Recheck every member, including its type, name, compression method and size. A valid first frame does not make later members safe.
- **Reject ambiguous data.** Validate names against the supported frame format, reject duplicate entries and keep the limits on the ZIP, individual entries and frame count. These checks address path traversal and resource exhaustion. [Metadata parsing](../runnerkit/metadata.py) and [frame checks](../runnerkit/frames.py) apply to directory and archive inputs.
- **Separate input from output.** Use a fresh output path and work without administrator rights. Keep temporary files scoped to one operation. Check that an error leaves a pre-existing file intact and produces an actionable diagnostic. The [delivery tests](../tests/test_creator_workflow.py) illustrate this contract.
- **Limit exposure.** There is no runner upload service or remote login. Treat locally supplied paths as belonging to the operator. Do not run the CLI with elevated privileges on a directory writable by unrelated users.

## Offline loop editing

Loop Studio passes a recipe through standard input to `apply-loop` or
`studio --resume`. The CLI reads at most 4097 bytes to reject input larger
than 4 KiB. The recipe accepts only a schema version, source digest,
frame interval and bounded array of source indices. It cannot select
a filesystem path. The operator supplies the original runner and a new
output location separately. Only share generated HTML when the source
artwork may be shared.

## Distribution and trust

Starting with 0.7.0, [verify each signature](signatures.md) against the expected repository, workflow, tag and commit before installing a release. The automated source snapshots on the release page are outside the set of signed project assets.

[Release verification](../runnerkit/release.py) uses Python's standard `hashlib.sha256` to compare artifact bytes with public digests. The check is reproducible with open-source tools. The format and verification procedure are public. A checksum detects inconsistent bytes but cannot authenticate a publisher if an attacker replaces both the download and the checksum.

Use the HTTPS [release page](https://github.com/FrankOnXY/runcat-runner-kit/releases) for the manifest, checksums and assets. Never trust a checksum retrieved over plain HTTP. Confirm the expected tag and commit separately. [Publication](../.github/workflows/release.yml) checks the tag version and a successful main-branch CI run for that commit. Only the publishing job needs release write access.

The CLI does not implement key agreement or authentication, store user passwords, or generate cryptographic keys or nonces. Its SHA-256 operation needs no secret key. Keep signing credentials and private samples out of the repository, test fixtures and logs.

Report concerns using the [security policy](../SECURITY.md).
