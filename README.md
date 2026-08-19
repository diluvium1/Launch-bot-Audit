# Launch bot Audit

Agent, skill, and parameterized workflow that hardens a repo that shipped fast.

Given `owner/repo` and a branch, Launch bot Audit runs a **fixed 20-point checklist in order**, lists every finding with file and line, applies or proposes an approved slice, and finishes with a scorecard. Empty checks are `none found` — never omitted, never labeled N/A.

One **engine**, three surfaces:

| Surface | Path | Price now |
|---|---|---|
| Claude skill | `skills/` | free / $39 |
| Done-for-you service | `service/OFFER.md` | $790 / $1,900 / $4,500 |
| Local SaaS shell | `saas/app.py` | not billed until cadence is real |

## Layout

```
Launch-bot-Audit/
├── engine/                     # shared 20-check runner
├── fixtures/shipped-fast/      # known-hit tree
├── skills/                     # Claude skill (calls the engine)
├── service/                    # offer, overlays, sample reports
├── saas/                       # local dashboard on the same engine
├── agent/                      # standing agent
├── workflows/ + schema/        # parameterized variables
├── scripts/                    # validate / resolve / snapshot / run_audit
└── docs/                       # SOP + go-to-market
```

## Workflow variables (already wired)

Declare them in `workflows/hardening-audit.yaml`, override via:

| Channel | Example |
|---|---|
| CLI | `python scripts/resolve_variables.py --set target_repo=acme/app --set branch=main` |
| Env | `LBA_TARGET_REPO=acme/app LBA_BRANCH=main` |
| File | `examples/diluvium1.evi-starter.yaml` |
| GitHub Actions | `workflow_dispatch` inputs (same names) |

Required: `target_repo`, `branch`, `delivery_mode`.  
Optional with defaults: `github_account_id`, `client_report`, `apply_slice`, `open_pr`, `size_gate_mb`, `retry_delays_ms`, `artifact_prefix`, …

See [workflows/README.md](workflows/README.md) and [schema/workflow-variables.schema.json](schema/workflow-variables.schema.json).

## Quick start

```bash
pip install -r scripts/requirements.txt

# 1. Validate defaults + an example overlay
python3 scripts/validate_variables.py
python3 scripts/validate_variables.py examples/diluvium1.evi-starter.yaml

# 2. Resolve the effective run config (prints JSON)
python3 scripts/resolve_variables.py --file examples/diluvium1.evi-starter.yaml

# 3. Run the engine on the fixture (no GitHub needed)
python3 scripts/run_audit.py --work fixtures/shipped-fast --target fixture/shipped-fast --client-report --out artifacts

# 4. Local SaaS shell
python3 saas/app.py 8787   # http://127.0.0.1:8787
```

**Live SKU:** Launch Audit **$790**. Book at `/buy` (`python3 saas/app.py 8790`), pay the [invoice](service/invoice.md) (or set `STRIPE_PAYMENT_LINK_AUDIT`), send [outreach](service/outreach.md).

Import `agent/` as the agent template. Invoke the skill `codebase-hardening-audit`. Do **not** enable a cadence until a supervised dry run has been reviewed.

## Defaults from the first supervised run

- Delivery: local report + diff. No commit, push, or PR unless asked **for that run**.
- Ask before any sweeping multi-file change.
- Size gate: skip first-run monorepos ≫ 5 MB of source (override `size_gate_mb`).
- Cadence: off.

## Credits

Original checklist prompt: [@nate-stellar](https://github.com/nate-stellar) / [Bot Directory](https://botdirectory.ai/bots/codebase-hardening-auditor/). SOP v1.1 and the variable layer are from the 2026-08-19 supervised engagement.

## License

MIT. See [LICENSE](LICENSE).
