from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Status = Literal["fixed", "proposed", "none-found"]
Severity = Literal["high", "medium", "low", "info"]
Kind = Literal["in-scope", "related"]

CHECKS: list[tuple[int, str]] = [
    (1, "Duplicate utility functions"),
    (2, "Secrets committed in config files"),
    (3, "Functions over 400 lines"),
    (4, "Components over 200 lines"),
    (5, "Dead code"),
    (6, "Silent or empty catch blocks"),
    (7, "API calls in the UI missing loading/error states"),
    (8, "Database queries written directly in route handlers"),
    (9, "Synchronous I/O in request handlers"),
    (10, "List endpoints with no pagination"),
    (11, "Inconsistent API response shapes"),
    (12, "Floats used for money instead of integer cents"),
    (13, "Dates stored as plain strings instead of ISO 8601"),
    (14, "External calls with no retry/backoff"),
    (15, "Stale comments that no longer match the code"),
    (16, "Unvalidated user input"),
    (17, "API routes missing auth checks"),
    (18, "Missing indexes on frequently queried columns"),
    (19, "N+1 queries"),
    (20, "Third-party SDKs initialized in more than one place"),
]


@dataclass
class Finding:
    check: int
    path: str
    line: int
    evidence: str
    proposed: str
    kind: Kind = "in-scope"
    severity: Severity = "medium"
    finding_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CheckResult:
    number: int
    name: str
    status: Status
    findings: list[Finding] = field(default_factory=list)
    note: str = ""

    @property
    def count(self) -> int:
        return sum(1 for f in self.findings if f.kind == "in-scope")


@dataclass
class AuditResult:
    target: str
    branch: str
    pin_sha: str
    stack: str
    checks: list[CheckResult]
    related: list[Finding] = field(default_factory=list)

    def scorecard(self) -> list[dict[str, Any]]:
        rows = []
        for c in self.checks:
            rows.append(
                {
                    "n": c.number,
                    "name": c.name,
                    "status": c.status,
                    "count": c.count,
                }
            )
        return rows

    def totals(self) -> dict[str, int]:
        return {
            "fixed": sum(1 for c in self.checks if c.status == "fixed"),
            "proposed": sum(1 for c in self.checks if c.status == "proposed"),
            "none_found": sum(1 for c in self.checks if c.status == "none-found"),
            "findings": sum(c.count for c in self.checks),
            "related": len(self.related),
        }
