#!/usr/bin/env python3
"""Resolve workflow variables and write .lba/resolved.json + optional dotenv."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lba_vars import export_env, resolve, write_resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, help="overlay yaml")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--export-env", action="store_true", help="print LBA_* assignments")
    args = parser.parse_args()

    sets = {}
    for item in args.set:
        if "=" not in item:
            raise SystemExit(f"--set expects KEY=VALUE, got {item!r}")
        k, _, v = item.partition("=")
        sets[k.strip()] = v

    values = resolve(file=args.file, sets=sets)
    path = write_resolved(values)
    print(json.dumps(values, indent=2))
    print(f"# wrote {path}", file=__import__("sys").stderr)
    if args.export_env:
        for k, v in export_env(values).items():
            print(f"export {k}={json.dumps(v)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
