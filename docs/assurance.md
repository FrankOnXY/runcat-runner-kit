# Runner Kit security assurance case

## Scope and assumptions

The operator runs the CLI without elevated privileges, in a workspace they control. A downloaded ZIP, a contributor's metadata or a set of PNG files may be incorrect or intentionally misleading. Protect existing artwork, local paths and the integrity of the runner handed to another person. The operating system, Python, Pillow and the local installation are trusted. A compromised host, concurrent modification of a workspace by another account and the native RunCat Neo importer are outside this argument.

## Requirements, boundaries and evidence

| What must hold | How the implementation supports it | How to check |
| --- | --- | --- |
| An input archive cannot choose arbitrary output paths. | At the ZIP-to-memory boundary, [the reader](../runnerkit/archive.py) accepts a fixed layout, unique names, a single slug and regular file data. It reads members into memory. Output names come from validated frames. | [Format tests](../tests/test_runnerkit.py) cover unexpected members, mismatched names and numeric frame order. |
| A runner has bounded inputs before pixel comparison. | The archive limit is 16 MiB. Member sizes and types are checked before reads. [Frame decoding](../runnerkit/frames.py) checks dimensions before image conversion. Both sides of a [comparison](../runnerkit/comparison.py) use the same runner validation, with at most 30 frames per side. | [Runner tests](../tests/test_runnerkit.py) exercise layout and dimension limits. [Comparison tests](../tests/test_compare.py) include invalid input and different canvas sizes. |
| Creating an output must preserve the operator's existing work. | Exclusive creation and scoped cleanup separate the validated data from writes to disk. The comparison command reads both sources and emits its report to standard output. | [Creation tests](../tests/test_creator_workflow.py) cover existing metadata and cleanup after a failed write. The format tests check refusal to overwrite a ZIP. |
| Inconsistent artifacts must be detectable. | [Delivery verification](../runnerkit/delivery.py) checks the import and Gallery representations. [Release verification](../runnerkit/release.py) checks the expected manifest against the local files. | [Release tests](../tests/test_release.py) cover changed bytes, wrong revisions, missing files and duplicate inventory entries. |

## Limits and revalidation

The design concentrates validation at input boundaries, restricts writes to explicit commands and fails closed on unsupported formats. These choices address common path handling, accidental overwrite and unchecked input size errors. The limits do not constitute a hard process memory or CPU quota. A matching public checksum alone does not establish publisher identity. A valid comparison can still show unsuitable artwork. Review the loop and the right to distribute it separately.

Run `python -X dev -W error -m unittest discover -s tests -v` after installing the checkout. Revisit each row when the reader, delivery format or supported decoders change. See [design details](security-design.md), [quality checks](quality-checks.md) and [private reporting](../SECURITY.md). This document records the project's own reasoning and test evidence.
