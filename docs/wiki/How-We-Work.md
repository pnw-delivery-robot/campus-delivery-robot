# How we work

## Issues are the to-do list
- Research goals (`research-goal`), tasks (`task`), bugs (`bug`). Use the templates.
- `needs-human`: a decision only a person can make. Agents stop and open one of these.
- The org Project board shows every repo's issues by status.

## Branches and pull requests
`feat/…`, `fix/…`, `docs/…`, `spike/…` from `main`. The rule for `main`: PR, one human review, green CI.
GitHub does not enforce it yet, so it is on us.

## The project log
`log/` in `campus-delivery-robot` is how people and agents know what's done. Read it before working;
update it in the same PR (CI checks). "Wrote the code" is *in progress*; *working* needs evidence.

## Discord `#goals` channel (GitHub updates, no bot)
Set up once by a Discord admin and a GitHub org owner:

1. Discord: Server Settings → Integrations → Webhooks → New Webhook → channel `#goals` → Copy Webhook URL.
2. GitHub: org **pnw-delivery-robot** → Settings → Webhooks → Add webhook.
   - Payload URL: the Discord URL with **`/github`** added at the end
   - Content type: `application/json`
   - Events: *Let me select*: Issues, Issue comments, Pull requests, Pull request reviews, Pushes, Releases
3. Save, then open a test issue and check `#goals`.

The webhook URL is a secret: it lives only in Discord's private resources channel, never in git, issues or chat.

## Secrets
Never in git. `.env.example` files have dummy values; real ones are in the Discord resources channel.
A leaked secret is rotated first, cleaned up second.
