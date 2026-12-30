---
name: project-log
description: Start-of-session and end-of-session routine for the campus delivery robot repo's log/ folder (STATUS.md, entries/, DECISIONS.md, BLOCKERS.md, state.yaml). Use at the start of every task in this repo and before opening any pull request.
---

# Project log

Agents do not remember earlier sessions and three people plus many agent runs touch this repo.
`log/` is the shared memory. Git is the database; GitHub issues are the task tracker.

## Start of a session (before changing anything)

1. Read `log/STATUS.md` and `log/BLOCKERS.md` in full.
2. Read the newest ~10 entries: `ls -r log/entries/*.md | head -10 | xargs tail -n +1`. Entries up to 30 Dec 2026 are in `log/LOG.md`.
3. Read the `log/DECISIONS.md` entries that touch what you are about to change.
4. If the issue you are working on is already marked done, or a decision forbids your plan, stop
   and say so instead of redoing it. Reopening a decision needs a written reason.

## End of a session (in the same pull request as the work)

1. Add one entry as a **new file**, `log/entries/YYYY-MM-DD-HHMM-what.md` (`date -u +%F-%H%M`, then a few words in small letters; the time is UTC).
   Never write into `log/LOG.md`: two pull requests that write in the same place clash.

```
## YYYY-MM-DD HH:MM · <who: name or model> · branch <branch> · issue #<n>
Goal: <one line>
Did: <what changed, concretely>
Evidence: <paths or links: test output, renders, plots, rosbag path>
Changed files: <main ones>
Didn't finish / left for later: <honest list>
Problems found: <failures, hacks, shortcuts; write them down>
Next step: <one line>
```

2. Rewrite `log/STATUS.md` so it is true right now (under one page). States per deliverable:
   `not started` / `in progress` / `working` / `verified`. "Wrote the code" is `in progress`.
   `working` and `verified` need linked evidence.
3. Update `log/state.yaml` to match STATUS.md (same deliverable keys, snake_case states).
4. New decision → append to `log/DECISIONS.md` as `## D-NNN · date · title` with Chose / Rejected / Why.
5. Something only a human can decide → add a row to `log/BLOCKERS.md` and open an issue labelled
   `needs-human`. Do not guess.
6. Remove blockers that are resolved.

## Rules

- Never edit an old log entry. Correct it with a new entry.
- Be honest: failures and shortcuts go in the log. A log that reads like a press release is useless.
- No secrets, PUIDs, emails or footage of people in the log.

## How to verify

`python3 -c "import yaml; yaml.safe_load(open('log/state.yaml'))"` parses, every deliverable in
STATUS.md appears in state.yaml with the same state, and the newest file in `log/entries/` has today's date (UTC).
