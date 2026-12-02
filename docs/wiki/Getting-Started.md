# Getting started

The sim runs in a conda environment from RoboStack (ROS 2 Jazzy + Gazebo Harmonic).
**Verified: Linux x86_64.** macOS and Windows use the same file but nobody has run them yet; if you do,
post what happened in an issue labelled `dev-env` (the `dev-env-doctor` skill helps).

## All systems

```bash
git clone https://github.com/pnw-delivery-robot/campus-delivery-robot.git
cd campus-delivery-robot
# install micromamba: https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html
micromamba create -f environment.yml
micromamba activate cart-sim
export COLCON_LOG_PATH=build/colcon_log      # our log/ folder is the project log
colcon build && source install/setup.bash
bash tests/ros_smoke.sh                      # should end with all OK
```

## Linux (Ubuntu 24.04, CachyOS, …)
Works as above. Add `gui:=true` to `ros2 launch cart_bringup sim.launch.py` for the Gazebo window.

## macOS (Apple silicon)
Not run on a Mac yet. The environment solves for osx-arm64 (checked 2026-12-02: same versions as Linux,
needs macOS 14 or newer). No Docker needed. In zsh, with Anaconda or Miniconda already installed:

```zsh
mkdir -p ~/Desktop/repos && cd ~/Desktop/repos
git clone https://github.com/pnw-delivery-robot/campus-delivery-robot.git && cd campus-delivery-robot
git checkout feat/components-and-street-survey     # until PRs #15 and #17 are merged
conda env create -f environment.yml                # 10-20 min, about 880 MB
conda activate cart-sim
export COLCON_LOG_PATH=build/colcon_log
colcon build && source install/setup.zsh           # zsh: setup.zsh, not setup.bash
ros2 launch cart_bringup campus.launch.py gui:=true follow_route:=false
```

Then, in a second terminal (`conda activate cart-sim`, `cd` to the repo, `source install/setup.zsh`):
`python tools/wasd_teleop.py` and drive with W A S D. The launch file starts Gazebo's simulation and its
window as two processes on macOS, because Gazebo cannot run both in one there.
If the window does not open, run headless and watch with Foxglove (below). Post what happened in an issue.

## Windows
Use **WSL2 with Ubuntu 24.04** and follow the Linux steps (WSLg shows the Gazebo window). Native win-64
RoboStack exists but is not verified.

## Watch the sim from any browser
`ros2 launch foxglove_bridge foxglove_bridge_launch.xml` → open Foxglove, connect to `ws://localhost:8765`.

## CAD tools (only if you work on the CAD)
`uv tool install cad && cad telemetry off && cad server start`, then see [[CAD Workflow]].

## Claude Code
The repo ships skills in `.claude/skills/`; open the repo folder in Claude Code and they load. Start every
session with "read the log".
