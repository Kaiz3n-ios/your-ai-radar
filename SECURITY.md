# Security Policy

## Reporting a vulnerability

Please report security issues privately rather than opening a public issue. The
preferred route is a private vulnerability report or a draft security advisory
from the repository's **Security** tab. That keeps exploit details out of public
view until a fix is available.

If private reporting is unavailable, open a normal issue titled with the prefix
`[security]` so it can be triaged separately from feature requests.

## Scope

This policy covers the code in this repository:

- `main.py` and `cloud_runner.py` — posting, dedupe, channel resolution, LLM integration
- `modules/` — database layer, content fetching, referral bot, style harvesting, channel resolution
- `cloudflare-worker/` — webhook, vault page, and cron dispatcher
- `.github/workflows/` — scheduled and manual workflow definitions

It also covers credential handling for `BOT_TOKEN`, `GITHUB_DISPATCH_TOKEN`,
`WEBHOOK_SECRET`, and any LLM provider keys.

## Out of scope

- Telegram's platform, Bot API behavior, or moderation decisions
- Third-party services (GitHub, Cloudflare, Groq, Google Gemini)
- Issues that require local filesystem access on a machine running the bot
- Dependency findings with no reachable path from this code

## Security practices in this codebase

- Secrets are read from environment variables. `.env` is gitignored; only
  `.env.example` is committed.
- In CI, credentials live in GitHub Actions secrets and Cloudflare secrets,
  never in the repository.
- The cloud runner masks the Telegram bot token in error output, because HTTP
  client errors can embed the full request URL.
- The Worker's cron dispatcher uses a fine-grained token limited to Actions
  read/write on this repository, stored as a Cloudflare secret rather than in
  `wrangler.toml`.
- Stored data is limited to public repository identifiers and referral counters;
  chat contents are not persisted.

## Disclosure

Reports are acknowledged as quickly as practical. Once a fix is on `main`, the
advisory can be published; credit is given unless the reporter prefers to remain
anonymous.
