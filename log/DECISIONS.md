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

## D-008 · 2026-12-01 · Repos: one core repo plus four small ones
Chose: `campus-delivery-robot` (params, CAD, sim, ROS 2 packages, log, wiki), `rerouting` (Andre),
`perception` (training/eval), `firmware` (Mechatronics/Electrical), `.github` (org profile, templates).
Rejected: splitting CAD and sim into separate repos (they share `params/cart.yaml`; splitting breaks the
single source of truth); one monorepo for everything (Jih asked for organized repos; heavy ML and
firmware toolchains don't belong in the sim workspace).
Why: each team gets its own space; the robot itself stays in one place.

## D-009 · 2026-12-01 · Domain randomization for testing, not GPU-parallel RL (for now)
Chose: randomized batches in Gazebo (`tools/dr_batch.py`, CPU-parallel) to find which flaws break the
design; synthetic perception data with randomized lighting/clutter later.
Rejected for now: Isaac Lab with thousands of parallel robots on a GPU. That trains learned controllers
(Disney's walking characters need one); our cart drives with classical control and Nav2.
Why: answers the design questions we have today. Reopen if we decide to learn a controller (e.g. curb
climbing or traction control) with Dr. Ni's GPUs.

## D-010 · 2026-12-02 · Campus ground: two flat levels as one collision mesh
Chose: car surfaces at road level (the ground plane), everything else 0.15 m higher, 1:12 ramps where a
walkway meets a car surface; the raised level, its curb faces, the ramps and nearby tree trunks are ONE
triangle mesh (`pnw_ground/meshes/collision.obj`, default FCL collision detector).
Rejected: a height map of the real relief (DART contacts wrong, see campus-sources.md); ~3,500 collision
boxes (correct, but 0.06x real time instead of 1.5x); the Bullet collision detector (the cart sinks 2.5 cm
into the ground plane and jitters by 1 cm on the mesh); raising walkways above the lawn (the lidar says they
are level, median difference 1 cm).
Why: curbs and ramps are what the cart and the ToF curb detector have to deal with; the 1 m of relief is not.
Cost: a mesh is a skin, so `tests/campus_curb_test.py` must pass after any change to the ground.

