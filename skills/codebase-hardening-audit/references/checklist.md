# 20-point checklist (fixed order)

Never omit a check. Report `none found`. Do not use N/A.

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

See `docs/SOP-codebase-hardening-audit.md` §6 for search recipes and non-hits.
