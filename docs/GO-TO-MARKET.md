# Go to market — three surfaces, one engine

Do **not** wait to finish a multi-tenant SaaS before selling. Launch all three as surfaces on `engine/`.

```
            ┌─────────────────────────┐
            │  engine/scan.py         │
            │  20 checks, always      │
            └───────────┬─────────────┘
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
   Claude skill    Done-for-you     Local SaaS
   $0–39           $790 / $1,900    $49 / $199
   top of funnel   revenue now      wait for cadence
```

## What “launch” means this week

| Surface | Ship | Do not claim |
|---|---|---|
| Skill | `skills/` + engine CLI | “Autonomous agent that patches prod” |
| Service | `service/OFFER.md` + fixture sample report | Pentest / SOC 2 |
| SaaS | `saas/app.py` dashboard on the fixture | GitHub App, billing, multi-tenant |

## Price (hold)

- Skill: free or $39 one-time
- Service: $790 audit / $1,900 harden / $4,500 studio
- SaaS (later): $49 / $199 / custom — only after weekly cadence is a real job

## Shipped in this pack (beyond the three surfaces)

- Path `--allow` / `--deny` (monorepo slice)
- `--waivers` JSON (suppress a `check` + `path` + optional `line`)
- Append-only finding store (`engine/store.py`, used by the SaaS shell)
- Trust page: `docs/TRUST.md` and `/trust`
- Marketplace copy: `docs/MARKETPLACE.md`

## Still missing for a billed SaaS SKU

GitHub App, org install, Stripe, hosted multi-tenant, scheduled weekly jobs. Not a launch blocker for the $790 service.
