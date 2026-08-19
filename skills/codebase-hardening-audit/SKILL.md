---
name: Codebase Hardening Audit
description: Audit a GitHub repository against the fixed 20-point hardening checklist in order, list every finding with file and line, apply or propose approved fixes, and finish with a summary table. Use when the user asks to harden, audit, or checklist a codebase, or to run Launch bot Audit.
metadata:
  version: "1.1.0"
  workflow: workflows/hardening-audit.yaml
---

# Codebase Hardening Audit

Follow the full SOP at `docs/SOP-codebase-hardening-audit.md` (v1.1). This skill is the executable short form.

Given a repository and branch, work through the fixed 20-point checklist **in order**. Never omit a check. Report `none found` rather than skipping. Do not label a check N/A.

## Resolve variables first

```bash
python3 scripts/resolve_variables.py --file examples/<overlay>.yaml
# or
python3 scripts/resolve_variables.py --set target_repo=owner/repo --set branch=main
```

Required variables: `target_repo`, `branch`, `delivery_mode`. See `workflows/hardening-audit.yaml`.

## Before you start

1. Confirm (or reuse saved / resolved) target: `owner/repo` and branch. If asked to suggest, recommend and wait.
2. Confirm delivery mode: open PRs **or** hand a diff/report. Default: **diff/report only** unless the user later approves PRs *for this run*.
3. Size gate: do not first-run a monorepo ≫ `size_gate_mb`. Prefer a small app with UI + server surface.
4. Ask before any sweeping change that touches many files.
5. Do not commit, push, open PRs, or communicate externally without explicit approval.

## Clone (persistent baseline)

Do **not** keep the only copy in `/tmp`. Snapshot under `baselines/` (or `/workspace/repos/_baselines/` in Gamut) and never edit that tree. Work in `work/` (or `/workspace/repos/$OWNER-$REPO`).

```bash
python3 scripts/snapshot_repo.py --file examples/<overlay>.yaml
```

Manual tarball (Gamut proxy):

```bash
curl -fsSL -L \
  -H "Authorization: Bearer $PROXY_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -H "User-Agent: launch-bot-audit" \
  "$PROXY_BASE_URL/$GITHUB_ACCOUNT_ID/api.github.com/repos/$OWNER/$REPO/tarball/$BRANCH" \
  -o "$BASE/repo.tar.gz"
```

Default GitHub account id comes from the `github_account_id` variable.

## Checklist (fixed order)

For each check: search the tree, list every finding as `path:line`, then **apply** a small isolated fix **or propose** it clearly. Ask first if the fix would touch many files.

1. Duplicate utility functions
2. Secrets committed in config files
3. Functions over 400 lines
4. Components over 200 lines
5. Dead code
6. Silent or empty catch blocks
7. API calls in the UI missing loading/error states
8. Database queries written directly in route handlers
9. Synchronous I/O in request handlers
10. List endpoints with no pagination
11. Inconsistent API response shapes
12. Floats used for money instead of integer cents
13. Dates stored as plain strings instead of ISO 8601
14. External calls with no retry/backoff
15. Stale comments that no longer match the code
16. Unvalidated user input
17. API routes missing auth checks
18. Missing indexes on frequently queried columns
19. N+1 queries
20. Third-party SDKs initialized in more than one place

Recipes and “what is not a hit” live in `docs/SOP-codebase-hardening-audit.md` §6.

## Report format

- One section per check, numbered 1–20.
- Findings: file, line, brief evidence, then `Fix applied:` or `Proposed:`.
- If nothing matches: `none found`.
- End with a summary table: check | status (`fixed` / `proposed` / `none-found`) | count.
- Do not enable a cadence unless the user asks after reviewing the supervised result.

Use `templates/technical-report.md` and `templates/client-report.md`.

## Client report (when `client_report: true` or asked)

Same 20-check evidence. Do not invent findings. Required sections are in the SOP §7.2.

## Apply vs propose

- After the dry run, present options (private / public+auth / small slice) and **wait**.
- Apply only the approved slice (`apply_slice`), only in the working copy.
- Diff against the persistent baseline; write a patch under `artifacts/`.
- Flip **both** technical and client scorecards from `proposed` to `fixed`.
- Never push or open a PR unless `open_pr: true` **and** the user approved this run.
- Related findings (e.g. page-level token mint when there is no `app/api`) are documented but not counted as that check.

## Close-out

Update Project Notes, bookmarks, and deliver artifacts. Cadence stays off unless the user asks after seeing a result.
