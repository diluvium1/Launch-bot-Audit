#!/usr/bin/env python3
"""Sanity-check a technical report has 20 numbered sections and a scorecard."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HEADING = re.compile(r"^#{2,3}\s+(\d+)\.\s+", re.M)
STATUS = re.compile(r"\|\s*(\d+)\s*\|[^|]+\|\s*(fixed|proposed|none-found)\s*\|", re.I)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    path = Path(args.report)
    if not path.exists():
        print(f"missing report {path}", file=sys.stderr)
        return 2
    text = path.read_text()
    nums = {int(n) for n in HEADING.findall(text)}
    missing = [i for i in range(1, 21) if i not in nums]
    if missing:
        print(f"missing checklist headings: {missing}", file=sys.stderr)
        return 1
    rows = STATUS.findall(text)
    print(f"headings=20 scorecard_rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
