# Workflow variables

`hardening-audit.yaml` is the source of truth. Every run must **validate → resolve → interpolate** before cloning.

## Variable catalog

| Name | Required | Default | Notes |
|---|---|---|---|
| `target_repo` | yes | — | `owner/name` |
| `branch` | yes | `main` | Branch or tag |
| `pin_sha` | no | `""` | Pin the snapshot to a commit |
| `delivery_mode` | yes | `diff` | `diff` or `pr` |
| `github_account_id` | no | assigned Gamut id | Proxy account |
| `client_name` | no | `""` | Cover sheet |
| `client_report` | no | `false` | Stakeholder wrap |
| `apply_slice` | no | `none` | `none` / `option3` / `custom` |
| `custom_slice` | no | `[]` | Finding ids when `custom` |
| `open_pr` | no | `false` | Also needs `delivery_mode=pr` + a yes |
| `size_gate_mb` | no | `5` | `0` disables |
| `retry_delays_ms` | no | `[200,400,800]` | Check 14 |
| `artifact_prefix` | no | `hardening-audit` | Filename prefix |
| `work_root` | no | `work` | Editable copy |
| `baseline_root` | no | `baselines` | Never edit |
| `include_lockfiles_in_diff` | no | `false` | |
| `cadence` | no | `off` | Stay off until reviewed |

## Precedence

1. Defaults in `workflows/hardening-audit.yaml`
2. Overlay file (`--file examples/....yaml`)
3. Environment `LBA_<UPPER_SNAKE>` (e.g. `LBA_TARGET_REPO`)
4. `--set key=value` or GitHub `workflow_dispatch` inputs

## Commands

```bash
python3 scripts/validate_variables.py
python3 scripts/validate_variables.py examples/diluvium1.evi-starter.yaml
python3 scripts/resolve_variables.py --file examples/diluvium1.evi-starter.yaml
python3 scripts/resolve_variables.py --set target_repo=acme/app --set client_report=true
```

Resolved JSON is written to `.lba/resolved.json` (gitignored). Steps read that file or the `LBA_*` env the resolver exports.

## GitHub Actions

`.github/workflows/hardening-audit.yml` exposes the same names as `workflow_dispatch` inputs, validates them, and runs a dry snapshot only when `dry_run` is true. It will **not** open a PR unless `delivery_mode=pr`, `open_pr=true`, *and* the actor confirms.
