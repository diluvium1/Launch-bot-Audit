# Hardening audit

- **Repo:** `fixture/shipped-fast`
- **Branch:** `local`
- **Revision:** `unpinned`
- **Date:** 2026-08-19
- **Mode:** diff
- **Stack:** Node, Next.js App Router, has API routes

---

## 1. Duplicate utility functions

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `utils/format.ts:1` | in-scope | `formatMoney` also defined in utils/format.ts | Keep one implementation and import it. |

Compared exported / top-level function names across files.

## 2. Secrets committed in config files

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `.env:1` | in-scope | Possible committed secret or hardcoded credential. | Move to env; rotate if the value is real. |
| `.env:2` | in-scope | Possible committed secret or hardcoded credential. | Move to env; rotate if the value is real. |

Scanned env and source for key-like literals. Placeholders ignored.

## 3. Functions over 400 lines

none found

Largest file ~16 lines (app/api/items/route.ts).

## 4. Components over 200 lines

none found

Measured .tsx/.jsx/.vue file length (component proxy).

## 5. Dead code

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `components/UnusedWidget.tsx:1` | in-scope | `UnusedWidget` does not appear imported elsewhere. | Delete or wire it up. |
| `components/Start.tsx:1` | in-scope | `Start` does not appear imported elsewhere. | Delete or wire it up. |
| `app/api/items/route.ts:14` | in-scope | Empty `.then` / `.finally`. | Remove the empty handler. |
| `app/api/items/route.ts:14` | in-scope | Empty `.then` / `.finally`. | Remove the empty handler. |

Empty promise handlers and default-exported components with no import.

## 6. Silent or empty catch blocks

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:12` | in-scope | Empty catch swallows errors. | Log, toast, or rethrow. |

Empty catch bodies. Toasts/rethrows are not hits.

## 7. API calls in the UI missing loading/error states

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `components/Start.tsx:2` | in-scope | Network call without loading/error state. | Add pending UI and an error path. |
| `app/api/items/route.ts:14` | in-scope | Network call without loading state. | Add pending UI and an error path. |

Client fetch/connect must have both loading and error signals.

## 8. Database queries written directly in route handlers

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:2` | in-scope | Datastore query in a route handler. | Move to a repository / query module. |
| `app/api/users/route.ts:1` | in-scope | Datastore query in a route handler. | Move to a repository / query module. |

Looked at route/api files for inline SQL/ORM.

## 9. Synchronous I/O in request handlers

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:1` | in-scope | Synchronous I/O `readFileSync` on a request path. | Use async I/O. |
| `app/api/items/route.ts:13` | in-scope | Synchronous I/O `readFileSync` on a request path. | Use async I/O. |

Sync fs/exec on route or page handlers.

## 10. List endpoints with no pagination

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:1` | in-scope | Collection-style handler with no limit/cursor/page. | Add cursor or page+limit. |
| `app/api/users/route.ts:1` | in-scope | Collection-style handler with no limit/cursor/page. | Add cursor or page+limit. |

API/route files that look like lists without pagination tokens.

## 11. Inconsistent API response shapes

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:15` | in-scope | Response key sets differ: [('data', 'echo', 'ok'), ('error',)] | Normalize on `{ data }` / `{ error }`. |

Compared JSON payloads in route handlers.

## 12. Floats used for money instead of integer cents

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `utils/format.ts:5` | in-scope | Money-like field stored or typed as a float. | Store integer cents. |
| `prisma/schema.prisma:8` | in-scope | Money-like field stored or typed as a float. | Store integer cents. |

Emotion scores are not money.

## 13. Dates stored as plain strings instead of ISO 8601

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/billing/page.tsx:6` | in-scope | Timestamp assigned a non-ISO string literal. | Persist ISO-8601 (or a real datetime type). |

Display formatting of Date objects is not storage.

## 14. External calls with no retry/backoff

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `lib/db.ts:7` | in-scope | External call with no retry/backoff nearby. | Retry transient 5xx/network with backoff; do not retry 4xx. |
| `components/Start.tsx:2` | in-scope | External call with no retry/backoff nearby. | Retry transient 5xx/network with backoff; do not retry 4xx. |
| `app/page.tsx:1` | in-scope | External call with no retry/backoff nearby. | Retry transient 5xx/network with backoff; do not retry 4xx. |
| `app/api/items/route.ts:14` | in-scope | External call with no retry/backoff nearby. | Retry transient 5xx/network with backoff; do not retry 4xx. |

User-facing Retry without automatic backoff is still a hit.

## 15. Stale comments that no longer match the code

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `lib/legacy.ts:1` | in-scope | Comment claims deprecation/unused; confirm or delete the code. | Update or remove the comment and the dead path. |

Only flags comments that claim the next code is dead/deprecated.

## 16. Unvalidated user input

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:1` | in-scope | Handler reads body/query without a schema parse. | Validate with zod (or similar) before use. |

Env-sourced tokens are not user input.

## 17. API routes missing auth checks

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/items/route.ts:1` | in-scope | API route has no auth/session check in-file. | Require a session or signed token before side effects. |
| `app/api/users/route.ts:1` | in-scope | API route has no auth/session check in-file. | Require a session or signed token before side effects. |

2 API/route file(s).

## 18. Missing indexes on frequently queried columns

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `prisma/schema.prisma:1` | in-scope | Schema defines tables/models but no indexes. | Index columns used in WHERE/JOIN. |

No schema files means none found.

## 19. N+1 queries

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/api/users/route.ts:5` | in-scope | Await inside a loop next to a query — possible N+1. | Batch or include the relation in the parent query. |

In-memory map over an SDK array is not N+1.

## 20. Third-party SDKs initialized in more than one place

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `lib/stripe.ts:4` | in-scope | `new Stripe` constructed in ['app/billing/page.tsx', 'lib/stripe.ts'] | Initialize once and inject. |
| `lib/db.ts:7` | in-scope | `fetchAccessToken(` constructed in ['app/page.tsx', 'lib/db.ts'] | Initialize once and inject. |

Recorded construction sites even when unique.

## Related (not counted in the check they sit near)

| File:line | Kind | Evidence | Proposed |
|---|---|---|---|
| `app/page.tsx:1` | related | Page mints or passes a third-party access token with no session gate. | If public, gate the mint. If private, keep the URL closed. |

---

## Summary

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

**Totals:** 0 fixed · 18 proposed · 2 none-found · 32 in-scope findings · 1 related.

Cadence stays off unless you ask after reviewing this result.
