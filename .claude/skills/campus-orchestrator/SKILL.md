---
name: campus-orchestrator
description: Run the PNW Hammond campus model as an orchestrator - one session that plans a round, hands the work to agents in their own scratch folders, folds their results into the user's project, proves it with every check and Unity test, logs it and gets it onto GitHub. Covers every stage (sources, Blender, generator, Unity layers, private interiors, Unity scene and tests), which evidence may be used and how (floor plans, aerial photo, lidar, OpenStreetMap, Google Maps and Street View), what the human must do, and what goes to which repository. Use when someone says "orchestrate", "run the next round", "re-create the campus", "swarm", "take over the campus work" or "put it all on the cloud".
---

# Campus orchestrator

One session is the orchestrator. It reads the state, decides the round, writes the briefs, starts the agents,
checks what they hand back, integrates, verifies and logs. It does not do an agent's job, and it never trusts an
agent's report without looking at the result (a number in a file, a picture, a test result).

It runs **on the Mac that has Unity** (the user's machine): Unity, the Purdue sign-in and the Street View browser
are there and nowhere else. A cloud session can do the Python-only parts of the public repo (stages 2 and 3 and their
checks) but no Unity test, no Purdue data and no browser work.

The private half (Purdue floor plans, room data, interiors) has its own guide:
`../campus-private/ORCHESTRATOR.md` (team members only). Read it before any private stage.

## 1. Start of every session

1. Read `CLAUDE.md` (the rules), `log/STATUS.md`, `log/BLOCKERS.md`, the newest ~10 entries of `log/LOG.md`, and
   `log/DECISIONS.md` D-019 to D-027. Do not redo what the log says is done.
2. Look at the machine (read only):

   ```bash
   cd "<repos>/campus-delivery-robot"; git status --short | wc -l; git branch --show-current; git log --oneline -3
   cd ../campus-private; git status --short | wc -l; git branch --show-current
   pgrep -fl "Unity.app/Contents/MacOS/Unity -projectpath"     # the user's Unity open? (batch runs need it closed)
   which unity blender; ls /Applications | grep -i -E "unity|blender"
   ```

   Uncommitted work in either repo is the user's or an earlier round's: never reset, stash or overwrite it.
3. Write the round's plan as a task list; say what runs in parallel.

## 2. The stages

| # | Stage | Reads -> writes | Command | Time |
|---|---|---|---|---|
| 0 | Sources | by hand / agents: `worlds_src/` (campus YAML, `street_view/` notes, `assets/`), `params/cart.yaml` (Adrian approves kinematics and mass; never change its values in a campus round) | - | - |
| 1 | Blender looks | `tools/blender/` -> `worlds_src/assets/` (facades, tree crowns), committed | `blender -b -P tools/blender/make_facades.py` / `make_trees.py`, then `tests/campus_looks_check.py` | 75 s a facade |
| 2 | Generator | `worlds_src/` -> `build/campus/` (git-ignored) | run by stage 3 (`tools/gen_campus.py`) | - |
| 3 | Unity layers | `build/campus/` -> `unity/com.pnw.campus-sim/Campus/` (GLBs git-ignored, manifests) | `python tools/unity_look/build_all.py [--out DIR --work DIR]` | 3.5 min |
| 4 | Interiors (private) | `campus-private/` + stage 3's `Campus/` -> `campus_interiors.glb` + manifest, copied into `Campus/` (git-ignored there) | see the private guide | 2.5 + 1.2 min |
| 5 | Unity scene | `Campus/` -> `unity/CampusSim` scene | `unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll`, then `.Report` (errors and warnings empty) | 1 min |
| 6 | Unity tests | the project | `unity test unity/CampusSim --mode EditMode`, `--mode PlayMode --filter CartCampusTests` / `CartDriveTests` / the timing tests | 1 min each |
| 7 | Bridge | `unity_bridge/` | `python -m pytest unity_bridge/tests` with Python 3.10.12 | 10 s |

Blender is not installed on the user's Mac (23 Dec 2026). The committed assets are current, so stage 1 only matters
for a new texture or crown; installing it is the user's call.

Stage 7's Python: `uv venv -p 3.10.12 <dir>`, then `pip install "setuptools<70" numpy pytest`,
`pip install --no-build-isolation mlagents-envs==1.1.0`, `pip install grpcio==1.62.3 protobuf==3.20.3`.

Which check after which change is in `CLAUDE.md` section 6. The minimum after any campus change: `build_all.py`
(every layer check inside it), `tests/campus_looks_check.py`, `tests/campus_buildings_check.py`,
`tests/unity_export_check.py`, `tests/campus_walk_lines_check.py`, `tests/campus_ground_look_check.py`.

## 3. Evidence: what to re-create the campus from, and how

Positions and heights come from measurements; imagery says what a thing is.

| Source | Gives | Rule |
|---|---|---|
| 2023 aerial photo, 15 cm, CC0 (`tools/campus_tiles.py`, `campus_walk_fit.py`, `campus_photo_profile.py`) | where every edge, walk and outline is | read widths and edges with the tools, never by eye |
| 2018 lidar (`campus_edge_step.py`, `lidar_measurements.json`) | heights, curb steps | nothing built after 2018 is in it |
| OpenStreetMap extract | walk lines, names | corrected against the photo (`path_corrections`) |
| Purdue floor plans (private, D-026, D-027) | outlines, storeys, outer doors and windows in public; everything inside only in `campus-private` | public wording only: "outlines and outer doors and windows were checked against Purdue's facilities floor plans (Purdue sign-in)" |
| Google Maps and Street View (`street-view-survey` skill) | counts and kinds: how many doors, glass or solid, a canopy, a railing, a ramp | look, don't take: no screenshot kept, no texture, no geometry, no measurement; record the capture month; never describe people or plates |
| Public pnw.edu pages | names, storeys, opening years, floor areas | never bypass its human check |

Never: Google 3D tiles or photos as a texture or geometry; `api.concept3d.com`; third-party CAD; a guess written
down as a fact. Every guess is a row in `worlds_src/street_view/*_guesses.yaml` (or the private equivalent) with
what would settle it.

## 4. A round

1. **Find.** In parallel, each read-only on its own copy: a walk-through (cameras every few metres along every
   walk, door and corridor, a contact sheet and a findings table: what, where, how bad, which view), an audit of
   the model against the data (counts, storeys, areas, capacities), a Street View pass over the open guesses.
2. **Decide.** Sort the findings into fixes with disjoint file sets. Anything only the team can decide goes to
   `log/BLOCKERS.md` and a `needs-human` issue, not into a guess (CLAUDE.md rule 5).
3. **Fix.** One agent per file set (two writers never share files), each with its own `--out`/`--work` folders and
   Unity copy under the scratch folder. Each runs the checks for what it changed and adds a `log/LOG.md` entry.
4. **Integrate** (the orchestrator, after every fixer is done): stages 3 to 7 into the user's project in one go:
   quit Unity (with the user's OK) -> `build_all.py` -> interiors against the new `Campus/` and their check ->
   repo checks and bridge tests in parallel -> BuildAll and Report -> EditMode on the project with CartCampusTests
   and CartDriveTests in two copies, in parallel -> the timing tests alone (they measure frame time) -> reopen
   Unity with `nohup unity open unity/CampusSim &`. Stop at the first failure and say where.
5. **Log.** A `log/LOG.md` entry (newest on top), `log/STATUS.md`, `log/state.yaml`; every result labelled
   "simulation only".
6. **Ship** (only when the user says so): section 7.

## 5. Agents

- **Model, set every time:** opus for modelling, Unity and the portal; sonnet for bounded research and audits;
  haiku for lookups. **Never Fable** as a subagent.
- **Brief like a peer:** the goal, the files, what is already ruled out, the checks to run, the scratch folders
  to use, what not to touch, and "report in under N words: what changed, the numbers, the output folder".
- **Scratch only:** an agent never runs Unity on the user's `unity/CampusSim` and never writes into its
  `Campus/`. A Unity copy: `cp -Rc unity <scratch>/<name>/`, delete `CampusSim/Temp`, copy the agent's layers into
  the copy's `com.pnw.campus-sim/Campus/`.
- **Parallel, not overloaded:** at most three Unity processes and about eight Python jobs at once; long runs under
  `caffeinate -i`. A Mac that sleeps stops the agents: check what they wrote before starting them again.
- **Verify the hand-back:** read the numbers yourself (test XML, check logs, the picture). An agent that was
  stopped mid-run left its work unreviewed: look at its diff and its last runs before using it.
- **Privacy in every brief:** no people's names, emails, phone numbers or IDs; nothing from inside a building in
  the public repo.

## 6. Unity

- Unity 6000.3.30f1, URP, ML-Agents; CLI `unity` (the `unity-campus` skill). Never install, activate a licence,
  sign in, run `unity bug` or `console clear`.
- Batch runs need the Editor closed on that project. Quitting the user's Editor needs their OK each time. If it
  hangs (an "Importing assets" window after a crashed import worker), a plain terminate of the Editor's process
  is the quit; say so.
- Known PlayMode failures (do not "fix" them by weakening the test): `Lip_SlowCasterStall_ReproducesGazebo` and
  `BrakeTip_TipsBeyondHandLimit` (CLAUDE.md section 6).

## 7. Getting it onto the cloud

"The cloud" is the team's two GitHub repositories. Everything that matters is source; the built campus is rebuilt
from it, so GLBs, `build/` and Unity's `Library/` are never uploaded.

| What | Where | How |
|---|---|---|
| tools, tests, `worlds_src/`, docs, logs, skills, exterior facts | `pnw-delivery-robot/campus-delivery-robot` (**public**) | branch `feat/...`, commit, push, pull request, one human review, CI green |
| floor-plan data, room data, interiors code, research on rooms, walk-through findings | `pnw-delivery-robot/campus-private` (**private**) | the same, its own branch and PR |
| interior screenshots, Unity copies, venvs, agent scratch | the Mac only | never uploaded |
| secrets, Purdue plan pictures, Google imagery, anything naming a person | nowhere | rule 3 of CLAUDE.md, D-026 |

Before pushing: `git status` in both repos, a scan of the diff for names, emails, phone numbers, keys and tokens,
and `git check-ignore` on every GLB. Commit and push only when the user says so, never on `main`, never a force-push
or a rebase of a shared branch. Commits end with the Co-Authored-By line the session gives; PR bodies with the
Claude Code line.

## 8. What only the human does

Purdue sign-in (and signing in again after a timeout), any licence, terms or consent screen, installing software,
quitting their Unity, approving downloads, deciding a part, a budget line or a design trade, and saying "commit",
"push" or "merge".

## 9. State on 25 Dec 2026 (update this section every round)

- Done: landmarks layer (128 doors, none shut), ground with per-building ground colliders, buildings, props, life
  data; private interiors round 5 (Purdue room kinds, drawn furniture, capacities, stairs, lifts, restrooms,
  entrances). All checks pass; EditMode 123/0/1; CartCampusTests 3/3; CartDriveTests 2/4 (known).
- 23 Dec later, in the cloud (Python only): floating pieces off Griffin and Peregrine and a check for them, Peregrine's
  stair bays, raised ground out of six drives, the halls' interiors (private).
- 23 Dec evening: that round run in Unity on a separate copy (all known results); three faults it showed are fixed, with
  Gyte's low blocks, Porter's canopy walls, the garage's towers and Nelson's joints. The private interiors have two ray
  checks (seen from outside, sky from inside) that see what Unity draws: run them first, they also find walls of the public
  layers that face the wrong way.
- 24 and 25 Dec, rounds 1 to 5 from the cloud, each run in Unity on a separate copy (all known results): streets and kerbs on the
  2023 photo, 638 paint marks, door-to-door path check, Indiana's rules check. Passing checks is not enough: after every round
  someone who built none of it compares photo and model, and a fault the checks missed gets a check. Reports:
  `docs/reports/2026-12-25-paths/`, `docs/reports/2026-12-25-streets-and-rules/`.
- Open: 12 outer doors on the plans with no outside door yet (each with a reason in the log); Street View items not
  settled (Powers link doors, some Griffin and Peregrine doors, Potter's strips and canopy, Gyte's link); no Unity
  test yet for the cart under a roof, at a drop or at furniture (no LiDAR in Unity); Blender not installed.
