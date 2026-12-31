# Contributing

Welcome. This repo is the cart's single source of truth: params, CAD, simulation and ROS 2 packages.

1. **Read the log first**: `log/STATUS.md`, `log/BLOCKERS.md`, newest files in `log/entries/` (older ones: `log/LOG.md`).
2. **Pick an issue** (or open one with a template). Research goals are issues labelled `research-goal`.
3. **Branch**: `feat/...`, `fix/...`, `docs/...`, `spike/...` from `main`.
4. **Make the change**, with evidence: a test, a render, a plot.
5. **Update `log/`** in the same PR: a new file in `log/entries/` (CI checks this).
6. **Open a PR**; one human review and green CI to merge. Jih decides on the cart's shape and weight for now.

**Trying a new tool or idea?** Copy the [one-page template](docs/ideas/TEMPLATE.md), write the pass line before you run it, and
record the result even if it fails. Why: [the goal](docs/GOAL.md).

Setup per OS, the CAD and sim workflows, and who does what are in the [wiki](../../wiki).
Agents (Claude Code) follow the same rules: see `CLAUDE.md` and `.claude/skills/`.

Never commit `.env` files, keys, tokens, webhook URLs, PUIDs, emails, or camera footage of real people.
