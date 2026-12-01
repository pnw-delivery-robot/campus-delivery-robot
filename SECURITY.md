# Security

- Report a leaked secret or a vulnerability privately to the team leads (Discord DM) or with GitHub's
  "Report a vulnerability" button on this repo. Don't open a public issue.
- A leaked secret is **rotated first**, cleaned from history second.
- Secrets never go in git. Real values live in the team Discord's private resources channel; the repo has
  `.env.example` files with dummy values.
- CI runs gitleaks on every PR; GitHub secret scanning and push protection are on for the org.
