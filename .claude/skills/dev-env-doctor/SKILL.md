---
name: dev-env-doctor
description: Diagnose and fix a broken or new development setup for the campus delivery robot on macOS (Apple Silicon), Windows (WSL2) or CachyOS/Linux - conda env, ROS 2 Jazzy, Gazebo Harmonic, colcon, cad. Use when setup fails, a command is missing, or someone sets up a new machine.
---

# Dev environment doctor

Run these in order; stop at the first failure and fix it.

```bash
uname -a; python3 --version
micromamba --version || conda --version          # conda route (RoboStack)
micromamba activate cart-sim                      # or: conda activate cart-sim
gz sim --versions                                 # expect 8.x (Harmonic)
ros2 --help >/dev/null && echo ros2-ok
python -c "import gz.sim8, gz.transport13; print('gz python ok')"
ldd $CONDA_PREFIX/lib/ros_gz_bridge/parameter_bridge | grep "not found"   # must print nothing (Linux)
colcon --help >/dev/null && echo colcon-ok
cad --version && cad telemetry status             # expect 0.11.21 and "off"
bash tests/ros_smoke.sh                           # the real test
```

Write the output to `docs/env-reports/<name>-<os>.txt` and commit it: that is how "works on all
three OSes" is proven.

## Per OS

| Machine | Route | Notes |
| --- | --- | --- |
| Linux x86_64 (CachyOS, lab, CI) | `micromamba create -f environment.yml` | verified 2026-12-01 on Ubuntu 24.04. GUI: native, GPU works |
| Windows | WSL2 Ubuntu 24.04, then the Linux route inside it | Gazebo GUI through WSLg; GPU rendering inside Docker Desktop is unreliable, so not the container |
| macOS Apple Silicon | `micromamba create -f environment.yml` (RoboStack ships osx-arm64), or Jih's Ubuntu VM | not yet verified; default to headless sim + Foxglove; Gazebo GUI on macOS is slow |

## Known fixes

- `parameter_bridge: error while loading shared libraries: libabsl_hash.so...` → abseil was upgraded
  by another install. `micromamba install -n cart-sim "libabseil=20260526" ros-jazzy-ros-gz-bridge`.
- colcon wrote `log/latest*` into the project log → `export COLCON_LOG_PATH=build/colcon_log`.
- Meshes lie on their side in Gazebo → the +90° roll in `gen_model.py`'s `mesh_visual` was removed.
- Nothing renders headless → use `--headless-rendering` (the launch file does) and check
  `LIBGL_ALWAYS_SOFTWARE=1` on machines without a GPU.
- `cad` missing → `uv tool install cad==0.11.21`, then `cad telemetry off`.

## How to verify

`bash tests/ros_smoke.sh` passes and the report file is committed.
