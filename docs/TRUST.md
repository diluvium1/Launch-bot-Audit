# Trust

Launch bot Audit is a **static launch-hygiene review**. It is not a penetration test, SOC 2, or a certification that a codebase is secure.

## What we look at

A snapshot of source you point us at (`owner/repo@sha` or a local tree). We do not log into production, use your live credentials, or train a public model on private trees in this pack.

## What we do not do

- Store customer source in the SaaS shell (it scans a path you pass; default is the public fixture).
- Open a pull request unless `delivery_mode=pr` **and** you approved that run.
- Call a finding “fixed in prod.” Fixed means the working copy or an agreed patch.

## Secrets

If check 2 fires, treat the value as live until you rotate it. Fixture `.env` values are fake and documented.

## Related vs miss

A page that mints a third-party token is **related** to check 17 when there is no `app/api`. We will not pad the scorecard to make the report look scarier.

## Data retention (service)

Reports we send you are yours. We keep the scorecard JSON for the re-audit window (30 days on Studio) unless you ask us to delete it.

## License

MIT pack. The original 20-point prompt is credited to [@nate-stellar](https://github.com/nate-stellar) / Bot Directory (MIT). We do not claim we invented the checklist.
