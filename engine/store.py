"""Append-only finding store. One JSONL file per target slug."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.models import AuditResult


def record(result: AuditResult, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "target": result.target,
        "branch": result.branch,
        "pin_sha": result.pin_sha,
        "totals": result.totals(),
        "scorecard": result.scorecard(),
        "findings": [f.to_dict() for c in result.checks for f in c.findings],
        "related": [f.to_dict() for f in result.related],
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    return path


def history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows
