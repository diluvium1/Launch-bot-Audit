#!/usr/bin/env python3
"""Validate workflow variables (defaults, overlays, or a resolved file)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lba_vars import RESOLVED_PATH, load_workflow, resolve, validate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("overlays", nargs="*", type=Path)
    parser.add_argument("--resolved", action="store_true", help="validate .lba/resolved.json")
    args = parser.parse_args()

    specs = (load_workflow().get("variables") or {})
    if args.resolved:
        if not RESOLVED_PATH.exists():
            print("missing .lba/resolved.json — run resolve_variables.py first", file=sys.stderr)
            return 2
        values = json.loads(RESOLVED_PATH.read_text())
        errors = validate({k: v for k, v in values.items() if k in specs}, specs)
        if errors:
            print("variable errors:")
            for e in errors:
                print(f"- {e}")
            return 1
        print(f"ok: {RESOLVED_PATH}")
        return 0

    if not args.overlays:
        specs = load_workflow().get("variables") or {}
        defaults = {k: v.get("default") for k, v in specs.items() if isinstance(v, dict) and "default" in v}
        errors = validate(defaults, {k: v for k, v in specs.items() if k in defaults})
        # Defaults are allowed to omit required-without-default keys (target_repo).
        errors = [e for e in errors if not e.startswith("missing required")]
        if errors:
            print("variable errors:")
            for e in errors:
                print(f"- {e}")
            return 1
        print("ok: workflow defaults")
        return 0

    failed = 0
    for path in args.overlays:
        try:
            resolve(file=path)
            print(f"ok: {path}")
        except SystemExit as exc:
            print(f"fail: {path}")
            print(exc)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
