"""Create and verify the manifest for a CI-built release library."""

import argparse
from importlib.metadata import version
from pathlib import Path

from runnerkit.release import verify_release, write_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("commit", help="Full Git commit SHA used to build the artifacts.")
    args = parser.parse_args()
    package_version = version("runcat-runner-kit")
    write_manifest(args.directory, package_version, args.commit)
    verified = verify_release(args.directory, version=package_version, commit=args.commit)
    print(f"Verified {len(verified['assets'])} assets for v{package_version}.")


if __name__ == "__main__":
    main()
