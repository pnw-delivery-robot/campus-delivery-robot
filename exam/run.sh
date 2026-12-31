#!/bin/bash
# The trip exam in one command: installs what is missing the first time, then runs run_exam.py (or EXAM_PROGRAM) with whatever follows. See README.md
set -e
here="$(cd "$(dirname "$0")" && pwd)"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/cart-exam-mamba}"
mamba="${MAMBA_EXE:-$(command -v micromamba || echo "$MAMBA_ROOT_PREFIX/bin/micromamba")}"
if ! "$mamba" run -n cart-sim python -c "import rclpy, small_gicp, vision_msgs" 2>/dev/null; then
    bash "$here/setup.sh"
fi
exec "$mamba" run -n cart-sim python "${EXAM_FOLDER:-$here}/${EXAM_PROGRAM:-run_exam.py}" "$@"
