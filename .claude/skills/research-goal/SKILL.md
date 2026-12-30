---
name: research-goal
description: How to work a team research goal (GitHub issues labelled research-goal, e.g. RG-A3 wheel axle support, RG-D1 wheel choice) - find sources, write findings, post evidence and close it. Use when a person or agent picks up a research goal.
---

# Working a research goal

Research goals turn open design questions into findings the team can act on. They live as GitHub
issues labelled `research-goal`, seeded from `goals/research_goals.yaml`. Discussion and updates
also appear in the Discord goals channel through the GitHub webhook.

1. **Assign yourself** on the issue and move it to "In progress" on the project board.
2. **Read the issue's Why / Find / Done when.** Done-when is the contract; do not stop early.
3. **Primary sources first**: manufacturer datasheets and manuals, standards, papers, official
   docs. Reseller pages and forums only as leads. Record every source with its link.
4. **Write findings** as a comment on the issue, in this shape:
   - Answer (one or two sentences).
   - Table of options with numbers and sources (part numbers, prices with date, specs).
   - Recommendation and the trade-off.
   - What is still unknown.
5. **Evidence**: photos, sketches, quotes, screenshots of datasheet tables, attached to the issue.
6. **If it changes the design**: open a PR updating `params/cart.yaml` or the docs, and add a
   decision to `log/DECISIONS.md` (project-log skill). A mechanical number no longer waits for approval (D-031):
   mark it provisional and say why.
7. **Close** only when Done-when is met. If it cannot be, write why and label `needs-human`.

Agents may do the desk research for a goal; a human signs off on any purchase or design decision.

## How to verify

The issue has a findings comment with sources, the done-when item is visibly satisfied, and any
resulting change is linked.
