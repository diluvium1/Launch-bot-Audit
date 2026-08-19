#!/usr/bin/env python3
"""Run the 20-point engine against a working tree. Shared by skill, service, SaaS."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.report import write_reports  # noqa: E402
from engine.scan import scan_tree  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, help="Path to the working copy")
    parser.add_argument("--target", default="local")
    parser.add_argument("--branch", default="local")
    parser.add_argument("--pin-sha", default="")
    parser.add_argument("--out", default="artifacts")
    parser.add_argument("--prefix", default="hardening-audit")
    parser.add_argument("--client-report", action="store_true")
    parser.add_argument("--client-name", default="")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--allow", action="append", default=[], help="Only scan these path prefixes (repeatable)")
    parser.add_argument("--deny", action="append", default=[], help="Skip these path prefixes (repeatable)")
    parser.add_argument("--waivers", type=Path, help="JSON list of {check, path, line?} to suppress")
    args = parser.parse_args()

    work = Path(args.work)
    if not work.exists():
        print(f"missing work tree: {work}", file=sys.stderr)
        return 2

    waivers = []
    if args.waivers:
        waivers = json.loads(args.waivers.read_text())
    result = scan_tree(
        work,
        target=args.target,
        branch=args.branch,
        pin_sha=args.pin_sha,
        allow=args.allow or None,
        deny=args.deny or None,
        waivers=waivers or None,
    )
    paths = write_reports(
        result,
        Path(args.out),
        args.prefix,
        client_report=args.client_report,
        client_name=args.client_name,
        mode="diff",
    )
    totals = result.totals()
    print(json.dumps({"totals": totals, "reports": {k: str(v) for k, v in paths.items()}}, indent=2))
    if args.json:
        payload = {
            "scorecard": result.scorecard(),
            "related": [f.to_dict() for f in result.related],
            "findings": [f.to_dict() for c in result.checks for f in c.findings],
        }
        Path(args.out).mkdir(parents=True, exist_ok=True)
        (Path(args.out) / f"{args.prefix}.json").write_text(json.dumps(payload, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
