from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from engine.models import AuditResult, Finding


def _finding_block(items: list[Finding]) -> str:
    if not items:
        return "none found\n"
    lines = ["| File:line | Kind | Evidence | Proposed |", "|---|---|---|---|"]
    for f in items:
        loc = f"{f.path}:{f.line}"
        ev = f.evidence.replace("|", "\\|")
        pr = f.proposed.replace("|", "\\|")
        lines.append(f"| `{loc}` | {f.kind} | {ev} | {pr} |")
    return "\n".join(lines) + "\n"


def render_technical(result: AuditResult, *, date: str | None = None, mode: str = "diff") -> str:
    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    totals = result.totals()
    parts = [
        "# Hardening audit",
        "",
        f"- **Repo:** `{result.target}`",
        f"- **Branch:** `{result.branch}`",
        f"- **Revision:** `{result.pin_sha or 'unpinned'}`",
        f"- **Date:** {date}",
        f"- **Mode:** {mode}",
        f"- **Stack:** {result.stack}",
        "",
        "---",
        "",
    ]
    for c in result.checks:
        parts.append(f"## {c.number}. {c.name}")
        parts.append("")
        if c.findings:
            parts.append(_finding_block(c.findings))
        else:
            parts.append("none found")
            parts.append("")
            if c.note:
                parts.append(c.note)
                parts.append("")
        if c.note and c.findings:
            parts.append(c.note)
            parts.append("")
    if result.related:
        parts.append("## Related (not counted in the check they sit near)")
        parts.append("")
        parts.append(_finding_block(result.related))
    parts += [
        "---",
        "",
        "## Summary",
        "",
        "| # | Check | Status | Count |",
        "|---|---|---|---|",
    ]
    for row in result.scorecard():
        parts.append(f"| {row['n']} | {row['name']} | {row['status']} | {row['count']} |")
    parts += [
        "",
        f"**Totals:** {totals['fixed']} fixed · {totals['proposed']} proposed · "
        f"{totals['none_found']} none-found · {totals['findings']} in-scope findings · "
        f"{totals['related']} related.",
        "",
        "Cadence stays off unless you ask after reviewing this result.",
        "",
    ]
    return "\n".join(parts)


def render_client(result: AuditResult, *, client_name: str = "", date: str | None = None, mode: str = "diff") -> str:
    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    client_name = client_name or result.target.split("/")[0]
    highs, meds, lows = [], [], []
    for c in result.checks:
        for f in c.findings:
            if f.kind != "in-scope":
                continue
            bucket = highs if f.severity == "high" else meds if f.severity == "medium" else lows
            bucket.append((c.number, f))
    for f in result.related:
        if f.severity == "high":
            highs.append((f.check, f))

    def bullets(items: list[tuple[int, Finding]]) -> str:
        if not items:
            return "_None._\n"
        out = []
        for n, f in items:
            out.append(f"- **Check {n}** `{f.path}:{f.line}` — {f.evidence}  \n  Recommended: {f.proposed}")
        return "\n".join(out) + "\n"

    totals = result.totals()
    return f"""# Codebase Hardening Assessment

**Prepared for:** {client_name}
**Repository:** `{result.target}`
**Branch / revision:** `{result.branch}` @ `{result.pin_sha or 'unpinned'}`
**Assessment date:** {date}
**Classification:** Confidential — {mode}. Not a penetration test.

---

## 1. Executive summary

Automated 20-point launch-hygiene review of `{result.target}`. Stack: {result.stack}.
{totals['proposed']} checks have proposed findings ({totals['findings']} in-scope).
{totals['none_found']} checks returned none found. {totals['related']} related item(s) sit outside a strict miss.
This is not a certification that the codebase is secure.

---

## 2. Scope and method

Fixed 20-point checklist, static review of the snapshot. Hosted vendor infrastructure, live credentials, and load tests are out of scope.

---

## 3. Risk-ranked findings

### High

{bullets(highs)}
### Medium

{bullets(meds)}
### Low

{bullets(lows)}
---

## 4. Full 20-point checklist

See the companion technical report for file:line evidence on every check, including none-found.

## 5. Scorecard

| # | Check | Status | Count |
|---|---|---|---|
{chr(10).join(f"| {r['n']} | {r['name']} | {r['status']} | {r['count']} |" for r in result.scorecard())}

**Totals:** {totals['fixed']} fixed · {totals['proposed']} proposed · {totals['none_found']} none-found.

## 6. Residual risk

Decide public vs private audience before treating reliability fixes as launch-ready. Cadence stays off until you ask.
"""


def write_reports(result: AuditResult, out_dir: Path, prefix: str, **kwargs) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tech = out_dir / f"{prefix}.md"
    client = out_dir / f"{prefix}-client.md"
    tech.write_text(render_technical(result, **{k: kwargs[k] for k in ("date", "mode") if k in kwargs}))
    paths = {"technical": tech}
    if kwargs.get("client_report"):
        client.write_text(
            render_client(
                result,
                client_name=kwargs.get("client_name") or "",
                date=kwargs.get("date"),
                mode=kwargs.get("mode", "diff"),
            )
        )
        paths["client"] = client
    return paths
