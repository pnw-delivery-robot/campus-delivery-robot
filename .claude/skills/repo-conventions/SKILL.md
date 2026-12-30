---
name: repo-conventions
description: Branch, commit, pull request and secrets rules for the pnw-delivery-robot GitHub repos, including what must never be committed and where secrets live (the team Discord). Use before committing, opening a PR, or adding any file that might hold credentials or personal data.
---

# Repo conventions

## Branches and commits

- Branch from `main`: `feat/<topic>`, `fix/<topic>`, `cad/<topic>`, `sim/<topic>`, `docs/<topic>`, `spike/<topic>`.
- Commit messages: imperative, under 72 characters for the first line, body says why.
  Reference the issue: `Add TF-Luna to sim (#12)`.
- Never push to `main` directly. GitHub does not stop you: `main` is not protected.

## Pull requests

- One topic per PR. Fill the template: what, why, evidence, log entry.
- Evidence is required: test output, CAD renders, sim pictures or plots. "It should work" is not done.
- The same PR updates `log/` (see the project-log skill). CI fails a PR that changes code without
  a new log entry (`log/entries/`).
- One human review before merge.

## Never commit

- `.env` files, API keys, tokens, passwords, Discord webhook URLs, Wi-Fi or LTE credentials.
  Commit `.env.example` with dummy values instead.
- PUIDs, personal emails, phone numbers. The grant proposals contain PUIDs: keep them out.
- Camera footage or rosbags of real people. Later real campus data must have faces and plates
  blurred (IRB requirement in the research proposal).
- Third-party CAD you do not have the right to publish (GrabCAD downloads, vendor models with
  restrictive terms). Link to them instead.
- Build output: `build/`, `install/`, `cad/STEP/`, `cad/tmp/`.

## Where secrets live

The team Discord's private resources channel holds real `.env` values, webhook URLs and keys.
CI secrets go in GitHub Actions secrets. A leaked secret is rotated first, cleaned up second.
Agents never print secret values in logs, log entries or PR text.

## Tools

- `cad` (text-to-cad) sends usage statistics by default. Every machine runs `cad telemetry off`
  once; CI sets `DO_NOT_TRACK=1`.

## How to verify

`git diff --cached --name-only` shows no `.env`, key, or data files; `git grep -nE "(ghp_|xox[bp]-|discord(app)?\.com/api/webhooks)"` finds nothing.
