#!/usr/bin/env python3
"""Print a short inventory of the working copy (stack signals + line counts)."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "baselines", ".lba"}
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rb", ".php", ".vue"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", default="work")
    args = parser.parse_args()
    root = Path(args.work)
    if not root.exists():
        print(f"missing work tree: {root}")
        return 2

    files = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        files.append(p)

    exts = Counter(p.suffix or p.name for p in files)
    code = [p for p in files if p.suffix in CODE_EXT]
    lines = 0
    for p in code:
        try:
            lines += sum(1 for _ in p.open(errors="ignore"))
        except OSError:
            pass

    signals = []
    names = {p.name for p in files}
    rel = {str(p.relative_to(root)) for p in files}
    if "package.json" in names:
        signals.append("node")
    if any(r.startswith("app/") for r in rel):
        signals.append("next-app-router?")
    if any("route.ts" in r or r.startswith("app/api") for r in rel):
        signals.append("has-api-routes")
    else:
        signals.append("no-api-routes")
    if any(n in names for n in ("schema.prisma", "drizzle.config.ts")):
        signals.append("has-orm")
    else:
        signals.append("no-orm")

    print(f"files={len(files)} code_files={len(code)} code_lines={lines}")
    print("exts", dict(exts.most_common(12)))
    print("signals", ", ".join(signals))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
