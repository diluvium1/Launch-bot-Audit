---
name: Codebase Hardening Audit
description: Audit a GitHub repository against the fixed 20-point hardening checklist in order, list every finding with file and line, apply or propose approved fixes, and finish with a summary table. Use when the user asks to harden, audit, or checklist a codebase, or to run Launch bot Audit.
metadata:
  version: "1.2.0"
  workflow: workflows/hardening-audit.yaml
  engine: engine/scan.py
---

# Codebase Hardening Audit

Follow `docs/SOP-codebase-hardening-audit.md`. Run the **engine** before writing prose so every check exists even when empty.

## Run the engine (required)

```bash
# local tree
python3 scripts/run_audit.py --work <path> --target owner/repo --branch main --client-report --json

# after snapshot
python3 scripts/snapshot_repo.py --set target_repo=owner/repo --set branch=main
python3 scripts/run_audit.py --work work/owner-repo --target owner/repo --client-report
```

The engine always emits 20 sections. Related items (e.g. page-level token mint) are **not** counted as check 17.

Then write or refine the human report from `artifacts/*.md`. Do not invent findings the engine did not emit; you may add evidence the heuristics missed, labeled `human:`.

## Variables

Resolve first: `python3 scripts/resolve_variables.py --set target_repo=owner/repo --set branch=main`.

Required: `target_repo`, `branch`, `delivery_mode`. Default delivery is **diff**. No PR unless `delivery_mode=pr` and the user approved this run.

## Rules

- Never omit a check. Never N/A.
- Ask before sweeping multi-file changes.
- After the dry run, present private / public+auth / option-3 and **wait**.
- Cadence stays off until the user asks after seeing a result.
