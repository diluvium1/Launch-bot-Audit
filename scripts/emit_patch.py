#!/usr/bin/env python3
"""Unified diff of work vs persistent baseline."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def latest_tree(baseline_root: Path) -> Path:
    trees = sorted(baseline_root.glob("*/tree"))
    if not trees:
        raise SystemExit(f"no baseline tree under {baseline_root}")
    return trees[-1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default="baselines")
    parser.add_argument("--work", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--include-lockfiles", action="store_true")
    args = parser.parse_args()

    baseline = Path(args.baseline)
    tree = latest_tree(baseline) if (baseline / "tree").exists() is False else baseline / "tree"
    if not tree.exists():
        tree = latest_tree(baseline)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["diff", "-ruN"]
    if not args.include_lockfiles:
        cmd += [
            "--exclude=pnpm-lock.yaml",
            "--exclude=package-lock.json",
            "--exclude=yarn.lock",
            "--exclude=node_modules",
        ]
    cmd += [str(tree), args.work]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out.write_text(proc.stdout)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
