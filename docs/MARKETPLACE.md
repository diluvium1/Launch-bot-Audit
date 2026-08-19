# Claude skill listing

**Name:** Launch bot Audit  
**Slug:** `codebase-hardening-audit`  
**Price:** Free (or $39 one-time if listed as a paid skill)  
**Category:** Ops / Code review

## One-liner

20-point launch-hygiene audit. Every check runs. Empty means `none found`, never skipped.

## What it does

1. Resolves workflow variables (`owner/repo`, branch, diff vs PR).
2. Snapshots the tree (or scans a local path).
3. Runs `engine/scan.py` — always 20 results.
4. Writes a technical scorecard and, if asked, a client report.
5. Stops. Option 3 (dead code / loading / retry) only after you say so.

## Install

Copy `skills/codebase-hardening-audit/` into the agent’s skill directory. Keep `engine/` and `scripts/run_audit.py` on `PYTHONPATH`.

```bash
python3 scripts/run_audit.py --work . --target owner/repo --client-report
```

## Do not promise

Autonomous production patches, CVE coverage equal to Snyk/Semgrep, or a weekly SaaS until cadence is a real job.

## Screenshot

Open `python3 saas/app.py 8787` and capture the fixture scorecard.
