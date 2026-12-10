---
name: dev-env-doctor
description: Diagnose and fix a broken or new development setup for the campus delivery robot on macOS (Apple Silicon), Windows (WSL2) or CachyOS/Linux - the Unity simulator (Unity CLI and Editor, the Python env for build_all.py, Python 3.10.12 for the ML-Agents bridge), the conda env with ROS 2 Jazzy and colcon for the real cart's code, and cad. The Gazebo Harmonic parts are finalized at the tag gazebo-final and are history only. Use when setup fails, a command is missing, or someone sets up a new machine.
---

# Dev environment doctor

Run these in order; stop at the first failure and fix it.

## The simulator: Unity (D-022)

```bash
unity --version && unity preflight                # the Unity CLI; preflight says what is missing
cat unity/CampusSim/ProjectSettings/ProjectVersion.txt   # the Editor the project pins: 6000.3.30f1
python -c "import yaml, numpy, PIL, matplotlib, trimesh, pygltflib, scipy, shapely, cv2; print('build_all deps ok')"
python tools/unity_look/build_all.py              # the campus for Unity, every check
uv venv --python 3.10.12 .venv-unity && uv pip install --python .venv-unity/bin/python "./unity_bridge[test]"
.venv-unity/bin/python -m pytest unity_bridge/tests
unity test unity/CampusSim --mode EditMode        # exit 0 all pass, 8 a test failed, 6 no verdict: read the log
```

Installing the CLI and the Editor, sign-in and licence: the `unity-campus` skill, step 2. Sign-in and accepting
Unity's terms are the person's to do. Checked on Jih's Mac (Apple Silicon) on 10 Dec 2026; not yet on Windows or
Linux.

## The real cart's ROS 2 code, and CAD

```bash
uname -a; python3 --version
micromamba --version || conda --version          # conda route (RoboStack)
micromamba activate cart-sim                      # or: conda activate cart-sim
ros2 --help >/dev/null && echo ros2-ok
colcon --help >/dev/null && echo colcon-ok
export COLCON_LOG_PATH=build/colcon_log && colcon build && source install/setup.bash
python -m pytest cart_perception/test             # perception, curb detector, safety monitor logic
python tests/teleop_mux_check.py                  # the command mux, no simulator
cad --version && cad telemetry status             # expect 0.11.21 and "off"
```

Write the output to `docs/env-reports/<name>-<os>.txt` and commit it: that is how "works on all
three OSes" is proven.

## Per OS

| Machine | Route | Notes |
| --- | --- | --- |
| Linux x86_64 (CachyOS, lab, CI) | `micromamba create -f environment.yml` | ROS 2 env verified 2026-12-01 on Ubuntu 24.04. Unity not tried |
| Windows | WSL2 Ubuntu 24.04 for the ROS 2 env; Unity runs on Windows itself | neither tried |
| macOS Apple Silicon | Unity CLI and Editor; `conda env create -f environment.yml` (RoboStack ships osx-arm64) | Unity checked 10 Dec 2026 on Jih's Mac; the ROS 2 env partly run (installs, builds, teleop starts) |

## Known fixes

- `build_all.py` stops on a missing `scipy`, `shapely` or `pygltflib` in `cart-sim` → a separate venv with CI's
  list: `pip install pyyaml numpy pillow matplotlib trimesh pygltflib scipy shapely opencv-python-headless`.
- `mlagents-envs` will not install → it needs Python 3.10.1 to 3.10.12: `uv venv --python 3.10.12`.
- `CampusBatch.BuildAll` exits 2 on a fresh project → URP was just switched on: run it again.
- The Editor opens on an empty scene → `Editor/CampusSceneAutoOpen.cs` opens the campus scene when the Editor
  starts on an empty one; if not, open `Assets/Scenes/PnwHammondCampus.unity`.
- colcon wrote `log/latest*` into the project log → `export COLCON_LOG_PATH=build/colcon_log`.
- `cad` missing → `uv tool install cad==0.11.21`, then `cad telemetry off`.

## How to verify

`build_all.py`, the `unity_bridge` tests and the EditMode tests pass on a machine with Unity; `colcon build` and
the `cart_perception` tests pass in the conda env; the report file is committed.

## Gazebo (finalized, history)

At the tag `gazebo-final` this skill also checked Gazebo Harmonic: `gz sim --versions` (8.x), the `gz.sim8`
Python module, `parameter_bridge` libraries, and `bash tests/ros_smoke.sh` as the real test; its fixes (abseil
for `parameter_bridge`, `--headless-rendering`, `LIBGL_ALWAYS_SOFTWARE=1`, the mesh roll) are there. Nobody keeps
that setup working.
