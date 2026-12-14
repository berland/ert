#!/usr/bin/env python3
"""Verify that the sharded ert tests are partitioned exactly once.

Collects the tests of every pytest-split group and checks that the groups are
disjoint and that their union equals the full, unsplit selection.
"""

import os
import subprocess
import sys


def collect(group: int, splits: int) -> list[str]:
    result = subprocess.run(
        [
            "just",
            "ert-sharded-tests",
            str(group),
            str(splits),
            "0",
            "--collect-only",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "ERT_PYTEST_ARGS": "-q"},
    )
    if result.returncode != 0:
        sys.exit(
            f"Collection of group {group}/{splits} failed:\n"
            f"{result.stdout}\n{result.stderr}"
        )
    return [line for line in result.stdout.splitlines() if "::" in line]


def main(splits: int) -> int:
    everything = collect(1, 1)
    problems: list[str] = []
    if not everything:
        problems.append("No tests were collected")
    seen: dict[str, int] = {}
    for group in range(1, splits + 1):
        group_tests = collect(group, splits)
        print(f"Group {group}/{splits}: {len(group_tests)} tests")
        for test in group_tests:
            if test in seen:
                problems.append(f"{test} is in groups {seen[test]} and {group}")
            seen[test] = group

    missing = set(everything) - set(seen)
    unexpected = set(seen) - set(everything)
    problems += [f"{test} is in no group" for test in sorted(missing)]
    problems += [f"{test} is only in a group" for test in sorted(unexpected)]
    if len(set(everything)) != len(everything):
        problems.append("The unsplit collection contains duplicate test ids")

    if problems:
        print("\n".join(problems))
        return 1
    print(f"All {len(everything)} tests are in exactly one of {splits} groups")
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
