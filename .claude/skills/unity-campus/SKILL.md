---
name: unity-campus
description: Build, rebuild, run and check the PNW campus inside Unity on this machine through the Unity CLI, with no menu clicking - install the CLI and Editor, export the campus layers, open unity/CampusSim, run the CampusBatch steps, take screenshots, run the EditMode tests, connect the Python bridge, and fix what breaks. Use whenever someone says "put the campus in Unity", "build it in Unity", "open it in Unity", "run the Unity tests" or works on unity/ or unity_bridge/ on a machine that can run Unity.
---

# Build the campus inside Unity (agent runbook)

The campus, the Unity package and the Python bridge are in this repo (D-019, D-020; `docs/unity/README.md`,
`docs/unity/layers.md`, `docs/unity/life.md`). This skill is how an agent with a real shell on a Mac or a
Windows/Linux PC with a desktop puts them **into Unity** and proves it, through the Unity CLI. Unity's own terms
name the CLI as the interface for AI agents: drive Unity through `unity ...` commands, not by clicking the Editor.

Unity's official skills (`unity-cli`, `unity-pipeline`, `unity-package-management`, `initialize-ai-navigation`,
`fix-3d-physics-collisions`) come with the Unity CLI (`unity skill install`) or the Unity plugin for Claude
Code. Read `unity-cli` and `unity-pipeline` before step 3: they hold the exact flags. The vendored
`scenario-unity-*` skills in `.claude/skills/` are second opinions on lighting, world building and speed.

## Stop and ask the person (never do these for them)

- Signing in (`unity auth login` opens their browser), accepting any Unity terms or EULA, choosing a licence.
  Jih chose **Unity Personal for now** (issue #45, 9 Dec); the professor may change that.
- Anything that needs a password, a payment, or deleting their files.

## Steps

1. **Read the log** (`CLAUDE.md` rule 1): `log/STATUS.md`, `log/BLOCKERS.md`, newest files in `log/entries/` (then `log/LOG.md`).
2. **Unity CLI and Editor.** `unity --version`; if missing, install with Unity's script
   (`curl -fsSL https://unity.com/install.sh | bash` on macOS/Linux; read it first, it is Unity's own) and open a
   new shell. `unity preflight` says what is missing. Sign-in and licence: the person, then
   `unity license activate --personal --accept-eula` only after they say yes. Install the Editor the project
   pins (`unity/CampusSim/ProjectSettings/ProjectVersion.txt`, 6000.3.30f1) with `unity editors install`
   (flags in the `unity-cli` skill). Install the Pipeline package into the project: `unity pipeline install
   --project-path unity/CampusSim`.
3. **Export the campus.** From the repo root in the team's Python env:
   `python tools/unity_look/build_all.py` (runs the generator, the truth export and every layer, then every
   check; writes `unity/com.pnw.campus-sim/Campus/`). Every check must pass before Unity sees the files.
4. **Open and import.** `unity open unity/CampusSim --until-ready` (first import takes minutes; it resolves
   ML-Agents, glTFast, AI Navigation, URP from Unity's registry). Read compile errors with the `unity-pipeline`
   skill's compile/log commands; fix C# in `unity/com.pnw.campus-sim/`, never in `Library/`.
5. **Build the scene through the CLI**, one step at a time, each a static method in
   `unity/com.pnw.campus-sim/Editor/CampusBatch.cs`, run in the open Editor with the Pipeline's eval command,
   or headless with `-batchmode -quit -executeMethod Pnw.CampusSim.Editor.CampusBatch.<Step>`:
   `SetUpUrp` (then the campus GLBs reimport), `BuildCampusScene`, `AddCart`, `AddWalkAroundCamera`, or
   `BuildAll` for all of them. Each logs one line per step and exits non-zero in batch mode on any failure.
   Exact commands: `docs/unity/life.md`, "Driving it from the CLI".
6. **Prove it.** `CampusBatch.Report` writes a JSON (layers loaded, colliders by kind, doors with controllers,
   NavMesh area, anchor scale "1:1, X east, Z north"); `CampusBatch.Screenshot` writes the overview, the main
   walk at eye height, the Student Union's west side and close-ups (listed in `docs/unity/life.md`). **Look at every screenshot.** Pink means a shader
   the render pipeline lacks (run `SetUpUrp`, reimport); black means no light or a camera inside a wall.
   Then `unity test --mode editor --project-path unity/CampusSim` (exit 0 = all pass, 8 = a test failed,
   6 = no verdict: read the log).
7. **Play.** `unity command editor.playmode start`; the walk-around camera and people should move. For the
   Python link: `docs/unity/python-bridge.md` (Python 3.10.12 env, `python -m unity_bridge.run_vision
   --model unity_bridge.demo_models:walkway_follower --steps 300 --save-frames /tmp/frames`, start it, then
   enter Play mode within 120 s). Look at a saved frame.
8. **Commit what Unity generated** (`.meta` files of the package, `ProjectSettings/`, `Assets/Settings/` for URP,
   the scene if it is not ignored), never `Library/`, `Temp/`, `Logs/` or the git-ignored campus files. One pull
   request, with a log entry (`log/entries/`) that lists what passed and what did not, the screenshots in
   `docs/reports/<date>-unity-first-run/`, and `log/STATUS.md` and `log/state.yaml` updated. Simulation only.

## When something fails

- Package resolution fails: check the versions in `unity/com.pnw.campus-sim/package.json` and
  `unity/CampusSim/Packages/manifest.json` against what the registry offers (`unity-package-management`
  skill); change the version, never vendor a package.
- glTF import looks mirrored or rotated: `CampusBatch.Report`'s anchor line says so; the frame is in
  `docs/unity/layers.md`. Fix the importer side in `CampusSceneBuilder.cs`, never the exporter's numbers.
- The cart falls through the ground: `fix-3d-physics-collisions` skill; the ground's colliders are the truth
  layer's `Collision` group.
- A layer is wrong (looks, doors, props): change `tools/unity_look/<layer>.py`, rerun step 3, then
  `CampusBatch.BuildCampusScene`. Never edit the generated GLBs or the scene by hand.
