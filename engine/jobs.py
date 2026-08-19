"""Local intake jobs for the $790 Launch Audit. Not multi-tenant billing."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate(payload: dict[str, Any]) -> list[str]:
    errors = []
    email = (payload.get("email") or "").strip()
    repo = (payload.get("target_repo") or "").strip()
    branch = (payload.get("branch") or "").strip()
    if not EMAIL.match(email):
        errors.append("valid email required")
    if not REPO.match(repo):
        errors.append("target_repo must be owner/name")
    if not branch:
        errors.append("branch required")
    mode = payload.get("delivery_mode") or "diff"
    if mode not in {"diff", "pr"}:
        errors.append("delivery_mode must be diff or pr")
    aud = payload.get("audience") or "private"
    if aud not in {"private", "public"}:
        errors.append("audience must be private or public")
    return errors


def save(path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = str(payload.get("target_repo") or "repo").replace("/", "-")
    job_id = f"LA-{stamp}-{slug}"
    row = {
        "id": job_id,
        "ts": datetime.now(timezone.utc).isoformat(),
        "sku": "launch-audit",
        "amount_usd": 790,
        "status": "intake",
        **payload,
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    return row
