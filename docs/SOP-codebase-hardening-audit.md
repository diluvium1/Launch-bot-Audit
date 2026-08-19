# SOP — Codebase Hardening Audit

**Document type:** Standard operating procedure  
**Owner:** Codebase Hardening Auditor  
**Version:** 1.1 (revised after first supervised engagement)  
**Effective:** 2026-08-19  
**Status:** Active — cadence not enabled

This is the procedure we actually ran, rewritten so the next engagement does not rediscover the same gaps. Version 1.0 was the skill checklist. Version 1.1 adds the ~30% that only showed up in practice: a size gate, a persistent baseline snapshot, a finding taxonomy, per-check search recipes, a report QA pass, a remediation state machine, and a close-out.

---

## 0. Purpose and non-goals

**Purpose.** Given a GitHub repository and branch, execute a fixed 20-point hardening checklist in order, list every finding with file and line, apply or propose approved fixes, and finish with a scorecard. Never omit a check. Report `none found` rather than skipping.

**Non-goals.** This is not a penetration test, a Hume/cloud review, a compliance certification, or a license to commit, push, open PRs, or enable a cadence. Do not invent audience, auth policy, or “the codebase is secure.”

---

## 1. Engagement lifecycle

```
Connect GitHub
    → Confirm target + delivery mode
    → Size gate
    → Snapshot baseline (persistent)
    → Inventory
    → 20 checks in order
    → Technical report (supervised dry run)
    → [optional] Client report
    → Present options; wait
    → [optional] Apply approved slice locally
    → Refresh reports + patch
    → Close-out (no cadence unless asked)
```

Do not jump from inventory to edits. Do not enable a schedule after a dry run.

---

## 2. Preconditions

Complete every item before touching code.

| # | Gate | How |
|---|---|---|
| P1 | GitHub connected | SuperAgent account `github`. Assigned id: `4533c328-cf88-433c-8d2a-47dafb9b656e`. `CONNECTED_ACCOUNTS` may be `{}` even when the account is assigned — still call the proxy. |
| P2 | Identity known | `GET /user` via proxy. Record login in Project Notes. |
| P3 | Target named | `owner/repo` + branch. If the user says “suggest one,” list original (non-fork) repos with size, languages, and a one-line recommendation. Wait for confirmation. |
| P4 | Delivery mode | **Default: report + local diff only.** Commit / push / PR only if the user says so *for this run*. A prior “yes” does not carry. |
| P5 | Size gate | Reject or split a first-run target if `size` ≫ 5 MB of source *or* a monorepo like CopilotKit (~800 MB). Prefer a starter/app with UI + server surface so the 20 checks are testable. Config-only repos are valid but expect many `none found`. |
| P6 | Preferences saved | Write target, delivery, and “ask before sweeping changes” into `CLAUDE.md` Project Notes *before* the audit, not after. |

If P3 or P4 is missing, stop and ask. Do not pick a private repo silently.

---

## 3. Baseline snapshot (do this before any edit)

The first run lost `/tmp/repo.tar.gz` before the option-3 diff. **Do not keep the only baseline in `/tmp`.**

```bash
ACCOUNT=4533c328-cf88-433c-8d2a-47dafb9b656e
OWNER=...
REPO=...
BRANCH=...
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
BASE=/workspace/repos/_baselines/${OWNER}-${REPO}-${BRANCH}-${STAMP}
WORK=/workspace/repos/${OWNER}-${REPO}

mkdir -p "$BASE" "$WORK" /workspace/artifacts
curl -fsSL -L \
  -H "Authorization: Bearer $PROXY_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -H "User-Agent: hardening-auditor" \
  "$PROXY_BASE_URL/$ACCOUNT/api.github.com/repos/$OWNER/$REPO/tarball/$BRANCH" \
  -o "$BASE/repo.tar.gz"

# record the commit from the tarball root folder name
tar -tzf "$BASE/repo.tar.gz" | head -1 | tee "$BASE/root-prefix.txt"
tar -xzf "$BASE/repo.tar.gz" -C "$WORK" --strip-components=1
# keep an unpacked pristine copy for diffs
mkdir -p "$BASE/tree"
tar -xzf "$BASE/repo.tar.gz" -C "$BASE/tree" --strip-components=1
echo "$OWNER/$REPO@$BRANCH" > "$BASE/ref.txt"
```

On proxy **502**, retry 3 times with 1.5s / 3s / 4.5s backoff. Prefer `/users/{login}/repos` if `/user/repos` 502s.

**Never edit `$BASE/tree`.** All edits go in `$WORK`. Diff:

```bash
diff -ruN --exclude=pnpm-lock.yaml --exclude=node_modules \
  "$BASE/tree" "$WORK" \
  > /workspace/artifacts/${REPO}-hardening.patch || true
```

---

## 4. Inventory (before check 1)

Do not start the checklist blind.

1. File list excluding lockfiles and binaries.
2. Line counts on `*.{ts,tsx,js,jsx,py,go,rb,php}`.
3. Detect stack: Next/Express/Rails/Django/etc., presence of `app/api`, `route.ts`, `middleware`, ORM, `.env*`.
4. Note **what cannot exist** (no DB → checks 8, 10, 11, 18, 19 will likely be `none found`). Still run those checks.

Write the revision SHA and stack one-liner at the top of the technical report *now*, so the report cannot ship without a commit pin.

---

## 5. Finding taxonomy

Every hit is exactly one of:

| Label | Meaning |
|---|---|
| **in-scope miss** | The check’s condition is true. Counts in the scorecard. |
| **related** | Same neighborhood, different check (example: unauthenticated page-level token mint is not “API route missing auth” if there is no `app/api`). Document it; do **not** count it as that check. |
| **none found** | Searched; condition absent. Includes “this layer does not exist.” |
| **N/A** | Do **not** use. The prompt forbids skipping. Absence of a layer is `none found`. |

Severity (client report only; not a substitute for the 20-check order):

| Sev | Use when |
|---|---|
| High | Exploitable or billable if deployed as-is (credential mint, secrets in git, unauthenticated mutating routes) |
| Medium | User-visible reliability or missing control that fails under load/blips |
| Low | Maintainability, unused code, comments |
| Info | Clean checks, or display-only dates/floats that look like the check but are not |

---

## 6. The 20 checks — order, recipe, apply rule

Run **in this order**. For each: search → list `path:line` → classify → propose or apply.

**Apply rule.** Dry run: propose only. After the user picks a slice: apply only that slice, only in `$WORK`, only if it is not a sweeping multi-file rewrite. Auth, public-vs-private, and anything touching many files wait for a second explicit yes.

### 1. Duplicate utility functions
Search same-named exports (`cn`, `formatDate`, `clamp`, `fetchJson`) and near-duplicate bodies. Complementary maps (colors vs labels) are **not** duplicates.

### 2. Secrets committed in config files
Scan `.env*`, `*.yml`, `*.json`, `*.pem` for `AKIA`, `sk-`, `-----BEGIN`, non-empty `*_SECRET=` / `*_API_KEY=`. Empty placeholders in `.env.example` plus a real `.gitignore` → `none found`.

### 3. Functions over 400 lines
Measure function bodies, not files. Record the largest function even when under the limit (proves the check ran).

### 4. Components over 200 lines
UI files (`*.tsx`/`*.jsx`/`*.vue`). Same: record the largest.

### 5. Dead code
Unused exports, unused deps in `package.json` vs import graph, empty `.then`/`.finally`, logos never imported. Do not flag `devDependencies` used only by the bundler without checking CSS/`@import`.

### 6. Silent or empty catch blocks
`catch {}`, `catch (e) {}`, `catch { console.log }`. A toast or rethrow is **not** silent. Empty `.then` belongs in check 5, not here.

### 7. UI API calls missing loading/error states
Client `fetch`/`axios`/`connect()`. Need: pending UI **and** error UI. Server Components need `loading.tsx` / equivalent if they await network.

### 8. Database queries in route handlers
`prisma`/`drizzle`/`sql`/`knex` inside `route.ts`, pages/api, or framework handlers. None of those files → `none found` after the search.

### 9. Synchronous I/O in request handlers
`*Sync` fs, blocking `execSync` on the request path.

### 10. List endpoints with no pagination
Collection GETs without `limit`/`cursor`/`page`.

### 11. Inconsistent API response shapes
Compare `{ data }` vs raw arrays vs `{ error }` across handlers.

### 12. Floats used for money
`price`/`amount`/`balance` as `number`/`float`/`decimal` in JS. Emotion scores and percentages are **not** money.

### 13. Dates stored as plain strings instead of ISO 8601
Persistence (schema, JSON stores, columns). Display `toLocaleTimeString` on an SDK `Date` is **not** storage.

### 14. External calls with no retry/backoff
`fetchAccessToken`, `fetch`, SDK `connect`. One-shot + user Retry is a partial fix; say so in the report. Do not retry missing-env / 4xx auth errors.

### 15. Stale comments
Comment claims a behavior the next 15 lines do not do. Generated `next-env.d.ts` comments are not stale.

### 16. Unvalidated user input
Forms, query, body, route params hitting server or SQL without a schema (`zod` etc.). Env-sourced tokens are not user input.

### 17. API routes missing auth checks
`app/api/**`, `pages/api/**`, `route.ts`. If those do not exist → `none found`. Page-level secret capability (token broker) is **related**, not a miss. Put it in the client report as High if the URL could be public.

### 18. Missing indexes
Schema/migrations: columns used in `where`/`join` without an index.

### 19. N+1 queries
Loop over rows then query per row. In-memory `.map` over an SDK array is not N+1.

### 20. SDKs initialized in more than one place
`new Stripe`, `createClient`, `VoiceProvider`, `fetchAccessToken` wrappers. One construction site → `none found`. Record the site.

---

## 7. Reports

Always write the **technical** report. Write the **client** report only when asked. Same evidence; no new findings in the client wrap.

### 7.1 Technical — required shape

Path: `/workspace/artifacts/hardening-audit-<repo>.md`

- Header: repo, branch, **commit SHA**, date, mode, stack
- Sections 1–20 in order
- Each finding: `path:line`, evidence, then `Fix applied:` or `Proposed:`
- Empty section: `none found` plus one sentence that proves the search
- Scorecard: check | `fixed` / `proposed` / `none-found` | count
- Totals line
- “No cadence” unless the user already asked

### 7.2 Client — required shape

Path: `/workspace/artifacts/<Name>-Hardening-Assessment-Client-Report.md`

1. Cover (client, repo, SHA, classification)
2. Executive summary (4–6 sentences, posture, residual risk)
3. Scope and method (in / out)
4. Risk-ranked findings (H/M/L/Info) with business impact
5. Full 20-point checklist (still no skips)
6. Remediation roadmap (S/M/L or Applied/Open)
7. Residual risk and **open decisions**, not a fake “you are secure”

Tone: consulting, specific, no hype.

### 7.3 Report QA (new in 1.1 — do this before deliver)

- [ ] All 20 headings present
- [ ] SHA in the header matches the tarball prefix
- [ ] Every `proposed`/`fixed` row has at least one `path:line`
- [ ] Related items are not counted as in-scope misses
- [ ] Scorecard totals = sum of counts
- [ ] After a remediation slice, technical + client scorecards both flip to `fixed` (do not leave the client report saying “proposed”)
- [ ] Bookmark + `deliver_file` the artifacts the human needs

---

## 8. After the dry run — options, then stop

Present three options. **Wait.**

1. **Private demo** — leave auth; do not deploy the URL openly.
2. **Public product** — authorize token/session gating (separate yes; often many files).
3. **Apply the small slice** — dead code, loading/error, retry/backoff only. Still no PR.

Do not apply option 3 while drafting the report. Do not combine 2 and 3 without being asked.

---

## 9. Applying an approved slice

1. Confirm the slice in one sentence (“option 3 only: L-1, M-1, M-2, M-3”).
2. Edit `$WORK` only.
3. Diff against `$BASE/tree`, write `/workspace/artifacts/<repo>-<slice>-hardening.patch`.
4. Update **both** reports: status → `fixed`, roadmap → Applied locally, totals line.
5. Note follow-up chores (e.g. `pnpm install` after dropping packages — we do not rewrite lockfiles unless asked).
6. Deliver the patch. **Do not** `git commit`, `git push`, or `gh pr create`.

If the baseline tarball is missing, re-fetch the **same SHA** (not a moving `main`) into `$BASE` before diffing.

---

## 10. Failure playbook

| Symptom | Action |
|---|---|
| Proxy 502 on `/user/repos` | Retry; fall back to `/users/{login}/repos` (public) then retry private list |
| `CONNECTED_ACCOUNTS={}` | Still use the assigned account id from the system prompt |
| Tarball gone from `/tmp` | Re-fetch to `/workspace/repos/_baselines/...`; never depend on `/tmp` again |
| Repo is a giant monorepo | Stop. Propose a package/subdir or a smaller first target |
| Check would be a product decision (auth audience) | Propose; do not implement |
| User says “suggest one” | Recommend with rationale; wait |
| Sweeping change (rename money types, add auth) | Ask. One file + `package.json` + one new `loading.tsx` is not sweeping; adding NextAuth is |

---

## 11. Close-out

- [ ] Technical report on disk
- [ ] Client report on disk if requested
- [ ] Patch on disk if anything was applied
- [ ] Bookmarks updated
- [ ] `CLAUDE.md` Project Notes: target, SHA, what was applied, cadence = off
- [ ] Skill still matches this SOP
- [ ] User told: residual risk, open decision, no PR, no cadence

---

## 12. Worked example (this engagement)

| Field | Value |
|---|---|
| Target | `diluvium1/empathic-voice-interface-starter@main` `13b8f922…` |
| Why this repo | Small TS starter; CopilotKit too large; Hermes/hyperagent config-only |
| Dry run | 17 none-found, 3 proposed (dead code, loading/error, retry), 1 related High (page-level token mint) |
| Client wrap | Same evidence, H/M/L framing |
| User choice | Option 3 |
| Applied | Remove unused logo + 3 deps; `app/loading.tsx`; Start Call connecting/Retry; token retry 200/400/800 ms |
| Not applied | H-1 auth |
| Lesson | Persist the tarball; flip both scorecards after apply; empty `.then` is check 5 not 6; page token mint is related to 17 not a miss |

---

## 13. Revision log (1.0 → 1.1, ~30% added)

| Added in 1.1 | Why |
|---|---|
| Size gate (P5) | First-run almost pointed at an 800 MB monorepo |
| Persistent `$BASE` snapshot | `/tmp/repo.tar.gz` vanished before the option-3 diff |
| Finding taxonomy + severity rubric | Stopped check-17 from being over-counted |
| Per-check search recipes + “what is not a hit” | Prevents false positives (emotion floats, display dates) |
| Report QA checklist | Client report was left on “proposed” until we caught it |
| Options state machine + apply steps | Option 3 is a slice, not a license to add auth |
| Failure playbook | 502s, empty `CONNECTED_ACCOUNTS`, missing tarball |
| Close-out + worked example | Next run can copy the path without rereading chat |
| Explicit N/A ban | Prompt requires `none found`, never skip |

What 1.1 still is not: automated scanners, a scheduled cadence, or a PR bot.

---

## 14. Records

| Artifact | Path |
|---|---|
| This SOP | `docs/SOP-codebase-hardening-audit.md` |
| Skill | `skills/codebase-hardening-audit/SKILL.md` |
| Standing agent | `agent/CLAUDE.md` |
| Workflow + variables | `workflows/hardening-audit.yaml` |
| Variable schema | `schema/workflow-variables.schema.json` |
| First-run overlay | `examples/diluvium1.evi-starter.yaml` |
