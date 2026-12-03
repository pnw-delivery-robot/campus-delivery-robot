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
**Partly run** (2026-12-02, Jih's Mac, Anaconda): the environment installs, `colcon build` works and the
keyboard teleop starts and publishes. Not reported yet: whether the Gazebo window opens, whether the simulated
sensors render and whether `bash tests/ros_smoke.sh` passes. Needs macOS 14 or newer. No Docker needed.
In zsh, with Anaconda or Miniconda already installed:

```zsh
mkdir -p ~/Desktop/repos && cd ~/Desktop/repos
git clone https://github.com/pnw-delivery-robot/campus-delivery-robot.git && cd campus-delivery-robot
conda env create -f environment.yml                # 10-20 min, about 880 MB
conda activate cart-sim
export COLCON_LOG_PATH=build/colcon_log
colcon build && source install/setup.zsh           # zsh: setup.zsh, not setup.bash
ros2 launch cart_bringup campus.launch.py gui:=true follow_route:=false
```

Then, in a **new** terminal window:

```zsh
cd ~/Desktop/repos/campus-delivery-robot
conda activate cart-sim && source install/setup.zsh
python tools/wasd_teleop.py                        # W A S D, Shift = faster, Space = stop, X = quit
```

The launch file starts Gazebo's simulation and its window as two processes on macOS, because Gazebo cannot
run both in one there.

- **`command not found: ament_zsh_to_array`** appears when `conda activate cart-sim` is run again in a
  terminal that already sourced `install/setup.zsh`. It is harmless (everything is still set up); a new
  terminal window avoids it.
- **The cart does not move.** The safety monitor does not let the cart drive without a fresh cloud from the
  simulated 3D LiDAR, and nobody has confirmed that Gazebo renders the sensors on macOS. Check with
  `ros2 topic hz /lidar3d/points` (should be about 5.5 Hz). If it is silent, `python tools/wasd_teleop.py --raw`
  drives the wheels directly, with nothing stopping the cart for obstacles.
- **The window does not open or is very slow.** Leave out `gui:=true` and watch with Foxglove (below).

Post what happened in an issue labelled `dev-env`, with the output of `bash tests/ros_smoke.sh`.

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
