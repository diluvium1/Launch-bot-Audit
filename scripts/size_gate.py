#!/usr/bin/env python3
"""Abort if the GitHub repo advertised size exceeds size_gate_mb."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

from lba_vars import resolve


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--repo")
    args = parser.parse_args()
    sets = {}
    if args.repo:
        sets["target_repo"] = args.repo
    values = resolve(file=args.file, sets=sets)
    gate = float(values.get("size_gate_mb") or 0)
    if gate <= 0:
        print("size gate disabled")
        return 0

    owner, repo = values["target_owner"], values["target_repo_name"]
    proxy = os.environ.get("PROXY_BASE_URL")
    account = values.get("github_account_id") or ""
    if proxy and account:
        url = f"{proxy}/{account}/api.github.com/repos/{owner}/{repo}"
    else:
        url = f"https://api.github.com/repos/{owner}/{repo}"
    token = os.environ.get("PROXY_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}" if token else "",
            "Accept": "application/vnd.github+json",
            "User-Agent": "launch-bot-audit",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        meta = json.loads(resp.read().decode())
    size_mb = meta.get("size", 0) / 1024.0
    print(f"{owner}/{repo} advertised size ≈ {size_mb:.1f} MB (gate {gate} MB)")
    if size_mb > gate:
        print("FAIL size gate — pick a smaller first-run target or raise size_gate_mb", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
