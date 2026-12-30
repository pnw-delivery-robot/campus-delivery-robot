#!/bin/bash
# Installs what the trip exam needs, away from everything else: ROS 2 Jazzy, Nav2 and the Python packages this repo lists. Linux x86-64.
#   bash exam/setup.sh
# Sources: conda-forge and RoboStack (environment.yml), PyPI for small_gicp. About 5 GB in $MAMBA_ROOT_PREFIX, ~/cart-exam-mamba if not set. No root needed.
set -euo pipefail
MICROMAMBA_FILE=micromamba-2.10.0-0.tar.bz2
MICROMAMBA_SHA256=9a97976244929bbae28fb1fae504e74a3e7e6d1932870e3a03321f01b7fbd07b
repo="$(cd "$(dirname "$0")/.." && pwd)"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/cart-exam-mamba}"
mamba="${MAMBA_EXE:-$(command -v micromamba || true)}"
if [ -z "$mamba" ]; then
    mamba="$MAMBA_ROOT_PREFIX/bin/micromamba"
    if [ ! -x "$mamba" ]; then           # from conda-forge itself: a plain tar file, held against the checksum below
        mkdir -p "$MAMBA_ROOT_PREFIX/bin"
        curl -fsSL -o "$MAMBA_ROOT_PREFIX/micromamba.tar.bz2" "https://conda.anaconda.org/conda-forge/linux-64/$MICROMAMBA_FILE"
        echo "$MICROMAMBA_SHA256  $MAMBA_ROOT_PREFIX/micromamba.tar.bz2" | sha256sum -c -
        tar -xjf "$MAMBA_ROOT_PREFIX/micromamba.tar.bz2" -C "$MAMBA_ROOT_PREFIX" bin/micromamba
    fi
fi
"$mamba" create -y -n cart-sim -f "$repo/environment.yml"
# cart_perception's package.xml asks for vision_msgs, and environment.yml leaves it out: without it lidar_obstacles ends at once
"$mamba" install -y -n cart-sim -c robostack-jazzy -c conda-forge ros-jazzy-vision-msgs
"$mamba" run -n cart-sim python -m pip install pytest
command -v gcc > /dev/null || echo "gcc is missing: the exam compiles rays.c the first time it runs"
"$mamba" run -n cart-sim python -c "import rclpy, small_gicp, vision_msgs, nav2_msgs; print('ready')"
