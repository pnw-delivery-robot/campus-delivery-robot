# The simulator in Unity

Unity 6 with ML-Agents is the project's simulator of record (D-022, 10 Dec 2026; started by D-018). Every new
simulation result comes from here. The Gazebo simulator is finalized at the tag `gazebo-final` and kept as
history; its results say nothing about Unity until reproduced here. How it is built: D-019, D-020. The campus and
the cart are generated from `worlds_src/`, the campus generator and `params/cart.yaml`: change those and rebuild,
never the scene by hand.

**Run in Unity since 10 Dec 2026** on Jih's Mac, through the Unity CLI: the package compiles, `CampusBatch.BuildAll`
and `Report` run clean (`docs/reports/2026-12-10-unity-first-run/`). **Play mode runs since 17 Dec:** people walk, doors
open, the cart drives the route, stops at curbs and climbs the ramps; two cart tests still fail, on lips and on tipping
([python-bridge.md](python-bridge.md#the-cart-in-play-mode-tests)). Newest results: the top entries of `log/LOG.md`.
The Python link has no run in the log yet. Simulation only.

## What is where

| Path | What it is | Read |
| --- | --- | --- |
| `tools/unity_export.py` | turns the campus generator's output into `campus.glb`, `campus_manifest.json` and `cart.json` at 1:1 (git-ignored build outputs, about 70 s) | [campus-import.md](campus-import.md) |
| `tests/unity_export_check.py` | checks the export without Unity: anchors, axes, each building's outline, height and 0.30 m shell, empty insides, curbs, route (CI job `unity-export`) | [the export report](../reports/2026-12-09-unity-export/README.md) |
| `unity/com.pnw.campus-sim/` | the Unity package: menus **PNW > Build Campus Scene**, **PNW > Campus Report**, **PNW > Add Cart To Scene**, **PNW > Add Walk-Around Camera**, **PNW > Set Up URP**; the look layers, doors, walking people and lawn drag; the cart's ML-Agents agent, camera and side channel; EditMode tests | [campus-import.md](campus-import.md), [life.md](life.md), [python-bridge.md](python-bridge.md) |
| `unity/CampusSim/` | a minimal Unity project (Unity 6000.3.30f1) that uses the package; Unity fills in the rest on first open | [campus-import.md](campus-import.md) |
| `unity_bridge/` | the Python side: `CampusEnv` (frames in, drive commands out) and `run_vision` (any vision model drives the cart); tests run without Unity (CI job `unity-bridge`) | [python-bridge.md](python-bridge.md) |
| `research/` | where the campus data could come from, how to simulate the two LiDARs and rebuild the campus from the cart's sensors, which third-party Unity skills were vetted | the three files |
| `.claude/skills/` | Unity's official skills come with the Unity plugin; vendored here: `scenario-unity-*`, `unity-navmesh`, `unity-csharp-scripting`, `unity-physics`, `unity-physics-queries` (`VENDORED.md`) | |

## First run on a Mac (in this order)

1. **Licence first.** Unity Personal may not cover a university lab project (`research/lidar-and-reconstruction.md`
   section 1.7, `log/BLOCKERS.md`). Ask Dr. Ni which licence his lab uses for IndustryNav.
2. Unity Hub: read and accept the terms, sign in, install **Unity 6000.3.30f1** (or the Unity CLI:
   `curl -fsSL https://unity.com/install.sh | bash`, then `unity auth login` and an Editor install).
3. From the repo root, in the conda env: `python tools/unity_export.py` (writes `unity/com.pnw.campus-sim/Campus/`),
   then the look layers with the generators in `tools/unity_look/` ([layers.md](layers.md)). Any layer left out
   is fine: the scene falls back to `campus.glb` for it.
4. Open `unity/CampusSim` (Hub: Projects > Add > Add project from disk; or `unity open unity/CampusSim`).
   Let it import. Then **PNW > Set Up URP** once: it makes the URP assets, switches Graphics and every Quality
   level to them, reloads the scripts and reimports the campus GLBs ([life.md](life.md#pnw--set-up-urp)). Wait for
   its second message ("reimported ... campus GLB(s)").
5. **PNW > Build Campus Scene** (11 steps; read steps 6, 7 and 10 in the Console: layers, doors, the two
   NavMeshes), then **PNW > Campus Report**: the anchors line must say "1:1, X east, Z north", and the layer lines
   say which layers are in the scene.
6. Run the EditMode tests (Window > General > Test Runner, or
   `unity command test run --mode editor --project-path unity/CampusSim`). `CampusLayerSceneTests` cases for a
   layer that is not in `Campus/` show as Ignored, not failed.
7. **PNW > Add Cart To Scene** (now with lawn drag and a NavMesh obstacle), then **PNW > Add Walk-Around Camera**,
   save the scene. Press Play, click in the Game view, walk with W A S D and the mouse (Shift runs, F flies, C
   hands the keys to the cart): people walk the paths and doors open as you come near ([life.md](life.md)).
   Write down what looked wrong.
8. Python 3.10.12: `uv venv --python 3.10.12 .venv-unity && uv pip install --python .venv-unity/bin/python "./unity_bridge[test]"`,
   then `python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower --steps 300 --save-frames /tmp/frames`
   and press Play within 120 s. The cart should move and frames should appear.
   An agent can do steps 4 to 7 without the menus:
   `unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll` (twice on a fresh
   project: exit 2 means URP was just switched on), then `...CampusBatch.Screenshot -outDir /tmp/campus-shots` and
   `...CampusBatch.Report` ([life.md](life.md#driving-it-from-the-cli)).
9. Commit the `.meta` files, `ProjectSettings/` (including `NavMeshAreas.asset`, which now holds the "PNW Cart"
   agent type, and `GraphicsSettings.asset` / `QualitySettings.asset` from the URP switch) and `Assets/Settings/`
   Unity generated, in one pull request, with a log entry that says what passed and what did not.

## Not built yet

The 2D and 3D LiDARs (plan: our own sensor on `RaycastCommand`, `research/lidar-and-reconstruction.md` Part 1),
a depth camera and minimap like IndustryNav's, curb lips, the safety monitor, indoor scenes inside the hollow
buildings, and Unity tests for drops, furniture and the covered walkway (`CLAUDE.md` section 6 names the Gazebo
test at `gazebo-final` that was the last evidence for each). Lips, braking, curbs, the lawn and the route drive have
PlayMode tests since 18 Dec; two of them fail on what Unity's cart model cannot do
([python-bridge.md](python-bridge.md#the-cart-in-play-mode-tests)). Lawn drag, walking people, traffic and
doors run in Play mode ([life.md](life.md)).
