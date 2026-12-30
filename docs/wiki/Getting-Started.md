# Getting started

Two parts. The simulator is **Unity 6 with ML-Agents** (D-022, 10 Dec 2026). The real cart's software is ROS 2
Jazzy, in a conda environment from RoboStack. The Gazebo simulator is finalized at the tag `gazebo-final` and kept
as history (last section).

For both, first get the code:

```bash
git clone https://github.com/pnw-delivery-robot/campus-delivery-robot.git
cd campus-delivery-robot
```

## The simulator: Unity

**Checked on Jih's Mac (Apple silicon), 10 Dec 2026**, through the Unity CLI with no menu clicking. Windows and
Linux PCs with a desktop follow the same steps; nobody has tried them yet. Full steps: `docs/unity/README.md` and
the `unity-campus` skill (an agent can do all of it). No Unity? Do the first three commands of step 3 and stop after
`build_all.py`: the campus checks need no Unity.

1. Licence and sign-in are yours to do: Unity Personal for now (issue #45); which licence the lab may use is a
   question for Dr. Ni (`log/BLOCKERS.md`).
2. The Unity CLI and Unity 6000.3.30f1 (`unity-campus` skill, step 2).
3. From the repo root. The environment stands outside the repo, because one check reads every new file in the repo:
   ```bash
   python3 -m venv ~/campus-venv && source ~/campus-venv/bin/activate      # Windows, not tried yet: py -m venv $HOME\campus-venv; & $HOME\campus-venv\Scripts\Activate.ps1
   pip install pyyaml numpy pillow matplotlib trimesh pygltflib scipy shapely opencv-python-headless "laspy[lazrs]"
   python tools/unity_look/build_all.py    # about 10 minutes; every check must pass
   unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll   # if it exits 2, run it again
   unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report
   unity test unity/CampusSim --mode EditMode
   ```
4. Open `unity/CampusSim`, press Play, click in the Game view and walk with W A S D (`docs/unity/README.md`,
   First run, step 7). Write down what looks wrong.
5. The Python bridge needs Python 3.10.12: `docs/unity/python-bridge.md`.

## The real cart's ROS 2 code

**Verified: Linux x86_64.** macOS and Windows use the same file but have not been fully run; if you do, post what
happened in an issue labelled `dev-env` (the `dev-env-doctor` skill helps).

```bash
# install micromamba: https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html
micromamba create -f environment.yml
micromamba activate cart-sim
export COLCON_LOG_PATH=build/colcon_log      # our log/ folder is the project log
colcon build && source install/setup.bash
python -m pytest cart_perception/test        # perception, curb detector, safety monitor logic
python tests/teleop_mux_check.py             # gamepad over keyboard over autonomy, no simulator
```

### macOS (Apple silicon)
**Partly run** (2026-12-02, Jih's Mac, Anaconda): the environment installs, `colcon build` works and the
keyboard teleop starts and publishes. Needs macOS 14 or newer. No Docker needed. In zsh, with Anaconda or
Miniconda already installed: `conda env create -f environment.yml` (10-20 min, about 880 MB), `conda activate
cart-sim`, then `source install/setup.zsh` (not `setup.bash`) after `colcon build`.

- **`command not found: ament_zsh_to_array`** appears when `conda activate cart-sim` is run again in a
  terminal that already sourced `install/setup.zsh`. It is harmless (everything is still set up); a new
  terminal window avoids it.

### Windows
Use **WSL2 with Ubuntu 24.04** and follow the Linux steps. Native win-64 RoboStack exists but is not verified.

## The Gazebo simulator (finalized, history)

`git checkout gazebo-final` and read that version of this page. It launched with
`ros2 launch cart_bringup sim.launch.py` (`gui:=true` for the window) or `campus.launch.py`, was checked with
`bash tests/ros_smoke.sh`, and could be watched in Foxglove (`ros2 launch foxglove_bridge
foxglove_bridge_launch.xml`, then `ws://localhost:8765`). Whether its window and sensors worked on macOS was never
reported. Nobody keeps it passing.

## CAD tools (only if you work on the CAD)
`uv tool install cad && cad telemetry off && cad server start`, then see [[CAD Workflow]].

## Claude Code
The repo ships skills in `.claude/skills/`; open the repo folder in Claude Code and they load. Start every
session with "read the log".
