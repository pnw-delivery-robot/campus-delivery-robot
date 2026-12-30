#!/bin/bash
# The trip exam in one command: installs what is missing the first time, then runs quick.py: only the stretch where an earlier trip was lost
set -e
here="$(cd "$(dirname "$0")" && pwd)"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/cart-exam-mamba}"
mamba="${MAMBA_EXE:-$(command -v micromamba || echo "$MAMBA_ROOT_PREFIX/bin/micromamba")}"
if ! "$mamba" run -n cart-sim python -c "import rclpy, small_gicp, vision_msgs" 2>/dev/null; then
    bash "$here/setup.sh"
fi
exec "$mamba" run -n cart-sim python "$here/quick.py" "$@"
