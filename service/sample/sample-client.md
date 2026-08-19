# Codebase Hardening Assessment

**Prepared for:** fixture
**Repository:** `fixture/shipped-fast`
**Branch / revision:** `local` @ `unpinned`
**Assessment date:** 2026-08-19
**Classification:** Confidential — diff. Not a penetration test.

---

## 1. Executive summary

Automated 20-point launch-hygiene review of `fixture/shipped-fast`. Stack: Node, Next.js App Router, has API routes.
18 checks have proposed findings (32 in-scope).
2 checks returned none found. 1 related item(s) sit outside a strict miss.
This is not a certification that the codebase is secure.

---

## 2. Scope and method

Fixed 20-point checklist, static review of the snapshot. Hosted vendor infrastructure, live credentials, and load tests are out of scope.

---

## 3. Risk-ranked findings

### High

- **Check 2** `.env:1` — Possible committed secret or hardcoded credential.  
  Recommended: Move to env; rotate if the value is real.
- **Check 2** `.env:2` — Possible committed secret or hardcoded credential.  
  Recommended: Move to env; rotate if the value is real.
- **Check 12** `utils/format.ts:5` — Money-like field stored or typed as a float.  
  Recommended: Store integer cents.
- **Check 12** `prisma/schema.prisma:8` — Money-like field stored or typed as a float.  
  Recommended: Store integer cents.
- **Check 16** `app/api/items/route.ts:1` — Handler reads body/query without a schema parse.  
  Recommended: Validate with zod (or similar) before use.
- **Check 17** `app/api/items/route.ts:1` — API route has no auth/session check in-file.  
  Recommended: Require a session or signed token before side effects.
- **Check 17** `app/api/users/route.ts:1` — API route has no auth/session check in-file.  
  Recommended: Require a session or signed token before side effects.
- **Check 17** `app/page.tsx:1` — Page mints or passes a third-party access token with no session gate.  
  Recommended: If public, gate the mint. If private, keep the URL closed.

### Medium

- **Check 6** `app/api/items/route.ts:12` — Empty catch swallows errors.  
  Recommended: Log, toast, or rethrow.
- **Check 7** `components/Start.tsx:2` — Network call without loading/error state.  
  Recommended: Add pending UI and an error path.
- **Check 7** `app/api/items/route.ts:14` — Network call without loading state.  
  Recommended: Add pending UI and an error path.
- **Check 9** `app/api/items/route.ts:1` — Synchronous I/O `readFileSync` on a request path.  
  Recommended: Use async I/O.
- **Check 9** `app/api/items/route.ts:13` — Synchronous I/O `readFileSync` on a request path.  
  Recommended: Use async I/O.
- **Check 10** `app/api/items/route.ts:1` — Collection-style handler with no limit/cursor/page.  
  Recommended: Add cursor or page+limit.
- **Check 10** `app/api/users/route.ts:1` — Collection-style handler with no limit/cursor/page.  
  Recommended: Add cursor or page+limit.
- **Check 14** `lib/db.ts:7` — External call with no retry/backoff nearby.  
  Recommended: Retry transient 5xx/network with backoff; do not retry 4xx.
- **Check 14** `components/Start.tsx:2` — External call with no retry/backoff nearby.  
  Recommended: Retry transient 5xx/network with backoff; do not retry 4xx.
- **Check 14** `app/page.tsx:1` — External call with no retry/backoff nearby.  
  Recommended: Retry transient 5xx/network with backoff; do not retry 4xx.
- **Check 14** `app/api/items/route.ts:14` — External call with no retry/backoff nearby.  
  Recommended: Retry transient 5xx/network with backoff; do not retry 4xx.
- **Check 18** `prisma/schema.prisma:1` — Schema defines tables/models but no indexes.  
  Recommended: Index columns used in WHERE/JOIN.
- **Check 19** `app/api/users/route.ts:5` — Await inside a loop next to a query — possible N+1.  
  Recommended: Batch or include the relation in the parent query.

### Low

- **Check 1** `utils/format.ts:1` — `formatMoney` also defined in utils/format.ts  
  Recommended: Keep one implementation and import it.
- **Check 5** `components/UnusedWidget.tsx:1` — `UnusedWidget` does not appear imported elsewhere.  
  Recommended: Delete or wire it up.
- **Check 5** `components/Start.tsx:1` — `Start` does not appear imported elsewhere.  
  Recommended: Delete or wire it up.
- **Check 5** `app/api/items/route.ts:14` — Empty `.then` / `.finally`.  
  Recommended: Remove the empty handler.
- **Check 5** `app/api/items/route.ts:14` — Empty `.then` / `.finally`.  
  Recommended: Remove the empty handler.
- **Check 8** `app/api/items/route.ts:2` — Datastore query in a route handler.  
  Recommended: Move to a repository / query module.
- **Check 8** `app/api/users/route.ts:1` — Datastore query in a route handler.  
  Recommended: Move to a repository / query module.
- **Check 11** `app/api/items/route.ts:15` — Response key sets differ: [('data', 'echo', 'ok'), ('error',)]  
  Recommended: Normalize on `{ data }` / `{ error }`.
- **Check 13** `app/billing/page.tsx:6` — Timestamp assigned a non-ISO string literal.  
  Recommended: Persist ISO-8601 (or a real datetime type).
- **Check 15** `lib/legacy.ts:1` — Comment claims deprecation/unused; confirm or delete the code.  
  Recommended: Update or remove the comment and the dead path.
- **Check 20** `lib/stripe.ts:4` — `new Stripe` constructed in ['app/billing/page.tsx', 'lib/stripe.ts']  
  Recommended: Initialize once and inject.
- **Check 20** `lib/db.ts:7` — `fetchAccessToken(` constructed in ['app/page.tsx', 'lib/db.ts']  
  Recommended: Initialize once and inject.

---

## 4. Full 20-point checklist

See the companion technical report for file:line evidence on every check, including none-found.

## 5. Scorecard

| # | Check | Status | Count |
|---|---|---|---|
| 1 | Duplicate utility functions | proposed | 1 |
| 2 | Secrets committed in config files | proposed | 2 |
| 3 | Functions over 400 lines | none-found | 0 |
| 4 | Components over 200 lines | none-found | 0 |
| 5 | Dead code | proposed | 4 |
| 6 | Silent or empty catch blocks | proposed | 1 |
| 7 | API calls in the UI missing loading/error states | proposed | 2 |
| 8 | Database queries written directly in route handlers | proposed | 2 |
| 9 | Synchronous I/O in request handlers | proposed | 2 |
| 10 | List endpoints with no pagination | proposed | 2 |
| 11 | Inconsistent API response shapes | proposed | 1 |
| 12 | Floats used for money instead of integer cents | proposed | 2 |
| 13 | Dates stored as plain strings instead of ISO 8601 | proposed | 1 |
| 14 | External calls with no retry/backoff | proposed | 4 |
| 15 | Stale comments that no longer match the code | proposed | 1 |
| 16 | Unvalidated user input | proposed | 1 |
| 17 | API routes missing auth checks | proposed | 2 |
| 18 | Missing indexes on frequently queried columns | proposed | 1 |
| 19 | N+1 queries | proposed | 1 |
| 20 | Third-party SDKs initialized in more than one place | proposed | 2 |

**Totals:** 0 fixed · 18 proposed · 2 none-found.

## 6. Residual risk

Decide public vs private audience before treating reliability fixes as launch-ready. Cadence stays off until you ask.
