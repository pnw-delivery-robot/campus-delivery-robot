---
name: status
description: Summarize the campus delivery robot's log/ folder into a short progress report for the team or for advisor updates (Dr. Ni, Dr. Kim, Dr. Yang). Use when someone asks "where are we", "what's the status", or needs an update to send.
---

# Status report

1. Read `log/STATUS.md`, `log/BLOCKERS.md`, `log/state.yaml` and the files in `log/entries/` (up to and including 30 Dec 2026: `log/LOG.md`) since
   the date asked about (default: the last 7 days).
2. Write, in this order and under 250 words:
   - **Headline:** one sentence on overall progress.
   - **Done since <date>:** bullets, each with its evidence link.
   - **In progress:** who and which issue.
   - **Blocked / needs a decision:** from BLOCKERS.md, with the owner.
   - **Next:** the 3 most valuable next tasks from STATUS.md.
3. For an advisor update, keep simulation results labelled "simulation only" and do not present
   them as robot performance (the research proposal's rule).

Do not invent progress: anything not in log/ or linked evidence is not done.

## How to verify

Every "done" bullet has an evidence path that exists in the repo or a link that opens.
