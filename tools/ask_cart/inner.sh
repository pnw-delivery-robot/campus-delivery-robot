#!/usr/bin/env bash
# Runs INSIDE an empty network namespace (bench.py starts it): only "lo" exists, so nothing here can reach a robot,
# and nothing outside can reach this. $1 = colcon workspace, $2 = folder for logs. The scenario comes on stdin.
set -e
export PYTHONPATH="${ROS_PYPATH:-$PYTHONPATH}"     # bench.py runs without ROS's Python packages, this needs them
python3 - <<'PY'                         # "ip link set lo up", for machines without ip
import fcntl, socket, struct
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
fcntl.ioctl(s, 0x8914, struct.pack("16sh22x", b"lo", 0x1 | 0x40))      # SIOCSIFFLAGS: IFF_UP | IFF_RUNNING
PY
mount -t tmpfs tmpfs /dev/shm            # ROS passes messages through here: not shared with other benches either
source "$1/install/setup.bash"
here="$(cd "$(dirname "$0")" && pwd)"
export ROS_LOG_DIR="$2/ros" ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST PYTHONUNBUFFERED=1 PYTHONWARNINGS=ignore
params="$(ros2 pkg prefix cart_description)/share/cart_description/params/cart.yaml"
ros2 launch cart_perception perception.launch.py ai:=false > "$2/perception.log" 2>&1 &
ros2 launch cart_bringup control.launch.py use_sim_time:=false > "$2/control.log" 2>&1 &
ros2 launch rosbridge_server rosbridge_websocket_launch.xml address:=127.0.0.1 port:=9090 > "$2/rosbridge.log" 2>&1 &
exec python "$here/cart_stub.py" "$params" 2> "$2/stub.log"
