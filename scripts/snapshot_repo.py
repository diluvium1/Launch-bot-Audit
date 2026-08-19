#!/usr/bin/env python3
"""Snapshot a GitHub repo into a persistent baseline + working copy."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from lba_vars import ROOT, resolve


def http_get(url: str, dest: Path, headers: dict[str, str], retries: int = 3) -> None:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                dest.write_bytes(resp.read())
                return
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.5 * (i + 1))
    raise SystemExit(f"download failed: {last}")


def github_headers() -> dict[str, str]:
    token = os.environ.get("PROXY_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    return {
        "Authorization": f"Bearer {token}" if token else "",
        "Accept": "application/vnd.github+json",
        "User-Agent": "launch-bot-audit",
    }


def tarball_url(values: dict, ref: str) -> str:
    owner = values["target_owner"]
    repo = values["target_repo_name"]
    proxy = os.environ.get("PROXY_BASE_URL")
    account = values.get("github_account_id") or os.environ.get("GITHUB_ACCOUNT_ID", "")
    if proxy and account:
        return f"{proxy}/{account}/api.github.com/repos/{owner}/{repo}/tarball/{ref}"
    return f"https://api.github.com/repos/{owner}/{repo}/tarball/{ref}"


def extract(tar_path: Path, dest: Path) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tf:
        prefix = tf.getnames()[0].split("/")[0]
        tf.extractall(dest.parent / "_tmp_extract")
    extracted = dest.parent / "_tmp_extract" / prefix
    if dest.exists():
        shutil.rmtree(dest)
    shutil.move(str(extracted), dest)
    shutil.rmtree(dest.parent / "_tmp_extract", ignore_errors=True)
    return prefix


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--repo")
    parser.add_argument("--ref")
    args = parser.parse_args()

    sets = {}
    if args.repo:
        sets["target_repo"] = args.repo
    values = resolve(file=args.file, sets=sets)
    ref = args.ref or values.get("pin_sha") or values["branch"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    baseline = ROOT / values["baseline_root"] / f"{values['target_repo_slug']}-{ref}-{stamp}"
    work = ROOT / values["work_root"] / values["target_repo_slug"]
    baseline.mkdir(parents=True, exist_ok=True)
    work.parent.mkdir(parents=True, exist_ok=True)

    tar_path = baseline / "repo.tar.gz"
    url = tarball_url(values, ref)
    print(f"fetch {url}", file=sys.stderr)
    http_get(url, tar_path, github_headers())
    prefix = extract(tar_path, baseline / "tree")
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(baseline / "tree", work)
    (baseline / "root-prefix.txt").write_text(prefix + "\n")
    (baseline / "ref.txt").write_text(f"{values['target_repo']}@{ref}\n")
    print(baseline)
    print(work)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
