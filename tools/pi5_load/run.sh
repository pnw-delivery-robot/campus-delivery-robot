#!/bin/bash
# The Raspberry Pi 5 load test in one command. Run it on the Pi, with nothing else open:
#   bash tools/pi5_load/run.sh
# The first time it installs ROS 2, Nav2 and this repo's Python packages (about 5 GB, away from everything else, no root) and works out the
# sensors' data of a whole trip (some 400 MB). Then it plays that trip, 14 minutes, and says PASSED or NOT PASSED. Results: ~/pi5-load/
# Needs no lidar, no motors, no GPS and no Jetson. Whatever follows goes to run.py, for example --seconds 60 for a first look.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; repo="$(cd "$here/../.." && pwd)"
place="$HOME/pi5-load"; mkdir -p "$place"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/cart-exam-mamba}"
mamba="${MAMBA_EXE:-$(command -v micromamba || echo "$MAMBA_ROOT_PREFIX/bin/micromamba")}"

if [ "$(uname -m)" = aarch64 ]; then
    [ "$(getconf LONG_BIT)" = 64 ] || { echo "This needs a 64-bit system on the Pi."; exit 2; }
    command -v gcc > /dev/null || { echo "gcc is missing. Install it first: sudo apt install gcc"; exit 2; }
    free_mb=$(df -m --output=avail "$HOME" | tail -1)
    if [ ! -d "$MAMBA_ROOT_PREFIX/envs/cart-sim" ] && [ "$free_mb" -lt 9000 ]; then echo "It needs 9 GB free on the card, and there are $free_mb MB."; exit 2; fi
    if [ ! -x "$mamba" ]; then           # exam/setup.sh has this for x86 only
        file=micromamba-2.10.0-0.tar.bz2
        mkdir -p "$MAMBA_ROOT_PREFIX/bin"
        curl -fsSL -o "$MAMBA_ROOT_PREFIX/$file" "https://conda.anaconda.org/conda-forge/linux-aarch64/$file"
        echo "890bc4906e6ab17f1b393f0da21547f75e000078e573a156316ec925b92a4a4c  $MAMBA_ROOT_PREFIX/$file" | sha256sum -c -
        tar -xjf "$MAMBA_ROOT_PREFIX/$file" -C "$MAMBA_ROOT_PREFIX" bin/micromamba
    fi
fi
if [ -d /proc/device-tree ] && [[ " $* " != *" --cloud "* ]]; then python3 "$here/meter.py" --can-you; fi
export MAMBA_EXE="$mamba"
in_env() { "$mamba" run -n cart-sim "$@"; }
if ! in_env python -c "import rclpy, small_gicp, vision_msgs, nav2_msgs" 2> /dev/null; then bash "$repo/exam/setup.sh"; fi

trip="$place/recording-$(sha256sum "$here/paths/whole_trip.npz" "$here/make_recording.py" "$repo"/exam/*.py | sha256sum | cut -c1-12)"
if [ ! -f "$trip/about.json" ]; then
    echo "Working out what the sensors said on the whole trip. Only this once."
    in_env python "$here/make_recording.py" "$here/paths/whole_trip.npz" "$trip"
    sleep 60                             # to let the board cool down before it is measured
fi
out="$place/$(date +%Y-%m-%d_%H-%M-%S)"
echo "Playing the trip. Leave the Pi alone until the result is here."
in_env python "$here/run.py" "$trip" "$out" "$@" && code=0 || code=$?
echo "Everything is in $out. Keep result.md."
exit $code
