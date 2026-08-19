# Launch Audit — $790 (the live SKU)

**Not a pentest. Not SOC 2. Not a certification.** Cadence off. No pull request unless you ask.

| | |
|---|---|
| Price | **USD 790** |
| What | 20-point static launch-hygiene review of **one** repository |
| Cap | ≤ 40k LOC, one language family |
| Turnaround | 3 business days after payment **and** repo read access |
| Delivery | Technical scorecard + client report. Propose only |

Harden ($1,900) and Studio ($4,500) stay on the menu; they are not this launch.

## Book

1. Open `/buy` on the local (or hosted) shell, or fill the five fields below and send them with payment.
2. Pay the [invoice](invoice.md) **or** a Stripe Payment Link if `STRIPE_PAYMENT_LINK_AUDIT` is set.
3. Grant read access (`owner/repo` + branch, or a collaborator invite).

Intake fields:

1. `owner/repo` and branch  
2. Delivery: `diff` (default) or `pr`  
3. Audience: private demo vs public product (drives H-1)  
4. Path allowlist if monorepo  
5. Files we must not touch  

## Scope (print on the invoice)

- Static review of one snapshot. No live prod, no credential use, no load test.
- Checks that need a DB we do not have still run and report `none found`.
- Related findings (page-level token mint) are documented, not padded into check 17.
- We do not enable a weekly cadence without a reviewed dry run.

## Sample + trust

- Client sample (fixture, deliberately dirty): [sample/sample-client.md](sample/sample-client.md)
- Trust: [../docs/TRUST.md](../docs/TRUST.md)
- Outreach blurb: [outreach.md](outreach.md)

## Run after a booking

```bash
python3 scripts/run_audit.py --work work/OWNER-REPO --target OWNER/REPO --client-report --out artifacts
```

Send the two markdown reports. Wait for option 1 / 2 / 3.
