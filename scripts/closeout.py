#!/usr/bin/env python3
"""Print the close-out checklist. Cadence stays off unless explicitly enabled."""

CLOSEOUT = """
Close-out
- [ ] Technical report on disk
- [ ] Client report on disk if requested
- [ ] Patch on disk if anything was applied
- [ ] Variables snapshot in .lba/resolved.json
- [ ] Project Notes: target, SHA, apply_slice, cadence=off
- [ ] User told: residual risk, open decision, no PR unless asked
""".strip()


def main() -> int:
    print(CLOSEOUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
