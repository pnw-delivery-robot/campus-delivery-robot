# Decisions

## D-001 · 2026-12-01 · Six-wheel rocker-bogie, all six driven
Chose: rocker-bogie, 6 × Pololu 37D 50:1, 150 mm wheels. Extra motor cost spread across teams.
Rejected: double wishbone (Adrian's proposal option B); 4 driven + 2 idlers (not enough thrust on ramps).
Why: online and commercial practice for sidewalk robots; no prior design work to lose.

## D-002 · 2026-12-01 · Differential modelled as a spring coupler on DART
Chose: `rocker_differential.py`, k = 3000 N·m/rad, c = 20.
Rejected: `<mimic>` on DART (refused by the engine), `<mimic>` on Bullet (stalls at bumps), no differential.
Why: see docs/spikes/2026-12-01-rocker-differential.md. Revisit when DART in gz-physics supports mimic.

## D-003 · 2026-12-01 · Stack
ROS 2 Jazzy + Gazebo Harmonic, Ubuntu 24.04 / JetPack 7.2. RF-DETR Nano detector (Apache-2.0).
Public repo, Apache-2.0, under a GitHub org.

## D-004 · 2026-12-01 · Secrets live in Discord, never in git
Private resources channel in the team Discord holds env files and webhooks. `.env.example` in git.

## D-005 · 2026-12-01 · Suspension stops at rocker ±10°, bogie ±15° (for now)
Chose: `rocker_limit_deg: 10`, `bogie_limit_deg: 15` in params, enforced in sim joint limits.
Rejected: ±25° / ±30° (the first guess): the CAD sweep (`cad/src/checks.py`) shows the inboard front and
rear motors entering the tray past these angles.
Why: sim limits must match a cart that can be built. Reopen when Adrian changes the tray, motor position or
arm lengths; a real rocker-bogie wants about ±20–25°.

## D-006 · 2026-12-01 · Team goals are GitHub issues, shown in a Discord channel; no bot
Chose: `goals/research_goals.yaml` seeds GitHub issues (labels, milestones) with a workflow; a `#goals`
Discord channel gets issue/PR activity through a GitHub webhook (Discord webhook URL + `/github`).
Rejected: the custom Discord goals bot (written and tested, then removed at Jih's request): one more
service to host, a token to protect, and a second place where goals live.
Why: one source of truth (GitHub), nothing to deploy, people still see updates in Discord.

## D-007 · 2026-12-01 · CAD toolchain: build123d via the text-to-cad `cad` CLI, plus vendored skills
Chose: `cad/src/*.py` in build123d, run with `cad` (earthtojake/text-to-cad, MIT); STEP for Onshape,
GLB meshes for Gazebo, renders and automatic checks. Vendored skill packs listed in
`.claude/skills/VENDORED.md` (MIT / Apache-2.0 only, no hooks). `cad` telemetry off.
Rejected: CadQuery directly (same kernel, fewer conveniences), Onshape as the source (not scriptable by
agents), flowful-ai skills (PolyForm licence), committing the third-party SolidWorks reference (licence,
and it has no part files).
Why: agents can edit and check the design in Claude Code; Adrian still gets STEP for Onshape.
