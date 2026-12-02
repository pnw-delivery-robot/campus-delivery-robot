#!/usr/bin/env bash
# Headless ROS 2 smoke test: launch the sim, run tests/ros_drive_check.py, shut down.
# Usage (ROS env sourced, workspace built and sourced):  bash tests/ros_smoke.sh
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-/tmp/ros_smoke}; mkdir -p "$OUT"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-42} GZ_PARTITION=smoke$$
setsid ros2 launch cart_bringup sim.launch.py > "$OUT/launch.log" 2>&1 &
LAUNCH=$!
# stop only what this script started (its own process group): other simulations may be running on the machine
cleanup(){ kill -INT -- -$LAUNCH 2>/dev/null; sleep 3; kill -KILL -- -$LAUNCH 2>/dev/null; true; }
trap cleanup EXIT
sleep "${SMOKE_WAIT:-15}"   # CI runners start Gazebo slower
python3 "$HERE/ros_drive_check.py"
