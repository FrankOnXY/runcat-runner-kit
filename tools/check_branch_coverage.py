"""Check branch coverage separately from coverage.py's combined score."""

import json
import sys

MIN_PERCENT = 80


def main() -> None:
    totals = json.load(sys.stdin)["totals"]
    covered = totals["covered_branches"]
    branches = totals["num_branches"]
    if branches <= 0:
        raise SystemExit("No branches measured. Enable branch coverage before running the tests.")
    print(f"Runner Kit branches: {covered}/{branches} ({100 * covered / branches:.2f}%)")
    if 100 * covered < MIN_PERCENT * branches:
        raise SystemExit(f"Branch coverage must be at least {MIN_PERCENT}%.")


if __name__ == "__main__":
    main()
