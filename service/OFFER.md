# Launch bot Audit — service offer

Sell this **now**. The skill is the top of funnel. The SaaS shell is the roadmap, not the SKU.

## Skus

| SKU | Price | What they get | Turnaround |
|---|---|---|---|
| Launch Audit | **$790** | 20-point technical report + client PDF. Propose only. 1 repo, ≤ 40k LOC, 1 language family. | 3 business days |
| Launch Harden | **$1,900** | Audit + approved option-3 patch (dead code, loading/error, retry). Diff first. PR only if they ask. | 5 business days |
| Studio | **$4,500** | Up to 3 repos or one package in a monorepo. Re-audit within 30 days. | 10 business days |

Not a pentest. Not a SOC 2. Not unlimited LOC.

## Intake (copy into Stripe / Typeform)

1. `owner/repo` and branch
2. Delivery: `diff` (default) or `pr`
3. Audience: private demo vs public product (drives H-1)
4. Languages / path allowlist if monorepo
5. Files we must not touch

## Runbook

```bash
python3 scripts/resolve_variables.py --file service/overlays/audit.yaml --set target_repo=OWNER/REPO
python3 scripts/snapshot_repo.py --file .lba/does-not-exist-use-set.yaml --repo OWNER/REPO
python3 scripts/run_audit.py --work work/OWNER-REPO --target OWNER/REPO --client-report --prefix artifacts/client-job
```

Or scan a local tree (no GitHub):

```bash
python3 scripts/run_audit.py --work fixtures/shipped-fast --target fixture/shipped-fast --client-report --prefix artifacts/sample
```

Send `artifacts/sample.md` + `artifacts/sample-client.md`. Wait for option 1 / 2 / 3.

## Scope limits (print on the invoice)

- Static review of one snapshot. No live prod, no credential use, no load test.
- Checks that need a DB we do not have still run and report `none found`.
- Related findings (page-level token mint) are documented, not padded into check 17.
- We do not enable a weekly cadence without a reviewed dry run.

## Sample

Redacted sample lives at `service/sample/` after you run the fixture command above.
