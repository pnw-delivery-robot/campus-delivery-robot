# Rules for people and agents working in this repo

## 1. Read the log first, update it last

Before doing anything: read `log/STATUS.md`, `log/BLOCKERS.md`, the newest ~10 entries in `log/LOG.md`, and any
relevant `log/DECISIONS.md` items. Do not redo work the log says is done. Do not reopen a recorded decision
without writing down why.

Before finishing: add a `log/LOG.md` entry (newest on top), update `log/STATUS.md` and `log/state.yaml`, and add
any new blocker or decision, **in the same pull request as the work**. "Wrote the code" is `in progress`.
`working` or `verified` needs linked evidence: a test output, a plot, a screenshot.

Why: agents do not remember earlier sessions, and three people plus many agent runs touch this repo.

## 2. One source of truth

Geometry, masses, motor limits and sensor specs live in `params/cart.yaml`. Generated files
(`*/models/cart/model.sdf`, worlds) are never edited by hand: change the params or the generator.
Adrian approves changes to kinematics and mass.

## 3. Secrets and personal data

- Never commit `.env` files, API keys, tokens, Discord webhook URLs, Wi-Fi or LTE credentials. Use `.env.example`
  with dummy values.
- Real values live in the team Discord's private resources channel. Check there.
- No PUIDs, personal emails or phone numbers. The grant proposals contain PUIDs and stay out of the repo.
- No camera footage or rosbags of real people. Real campus data later must have faces and plates blurred (IRB).
- A leaked secret is rotated first, cleaned up second.
- Agents never print secret values in logs, log entries or PR text.

## 4. Simulation is not evidence of real performance

Label every sim result "simulation only". Gazebo cannot reproduce glare, rain or snow.

## 5. Stop when a human must decide

If a task needs a decision only the team can make (a part, a budget line, a design trade), stop and record it in
`log/BLOCKERS.md` (and open a `needs-human` issue once the repo is on GitHub) instead of guessing.

## 6. Working conventions

- Branches: `feat/...`, `fix/...`, `docs/...`, `spike/...`. Pull requests need one human review and passing tests.
- Run `bash tests/ros_smoke.sh` and `python tests/drive_test.py --lip 0.03` before claiming the sim works.
- The default physics engine is DART. The differential is a spring coupler because DART refuses mimic
  constraints (see `docs/spikes/2026-12-01-rocker-differential.md`).
