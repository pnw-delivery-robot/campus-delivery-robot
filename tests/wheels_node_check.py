#!/usr/bin/env python3
"""The program `wheels` under real ROS 2, on a pretend motor board behind a pretend serial port, with a pretend tilt sensor and the real safety
monitor. NO HARDWARE: a pass says that the programs fit together, nothing about the real board.

    colcon build --packages-select cart_base cart_sensors cart_description cart_perception && source install/setup.bash
    python tests/wheels_node_check.py

It drives, then kills one thing after the other (tilt sensor, board, USB cable, the program itself) and measures how long until the safety monitor's
/cmd_vel is zero and until the pretend board has no speed to hold. Prints JSON; exit code 0 when every case passes.
"""
from __future__ import annotations

import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import suppress
from pathlib import Path

import rclpy
import yaml
from cart_perception import messages
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Imu, LaserScan
from std_msgs.msg import Bool, Float32, String
from std_srvs.srv import Trigger
from tf2_msgs.msg import TFMessage

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "cart_base/test"), str(ROOT / "cart_base")]
from fake_roboclaw import FakeRoboClaw  # noqa: E402 - it lies in a test folder, found through the line above

TRACK = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["drivetrain"]["track_width"]
ODOM_LIMIT, LATE, STEP = .3, .15, .05       # s: the safety monitor's limit for /odom, the limit of `wheels` for its sensors, one tick of either
DRIVE = (.3, .2)                            # m/s, rad/s


PAYLOAD = {14: 1, 32: 2, 33: 2, 34: 4, 38: 8, 39: 8, 40: 12, 94: 4, 133: 8, 134: 8}       # bytes after address and command, before the 2 of the checksum; the others only ask


def packets(data):
    """What came in one read, cut into packets: two are in it when this pretend board was slow"""
    while len(data) >= 2:
        n = 2 + (PAYLOAD[data[1]] + 2 if data[1] in PAYLOAD else 0)
        yield data[:n]
        data = data[n:]


class Board:
    """The pretend RoboClaw behind a pseudo terminal, moving in real time. `link` is its name, like one under /dev/serial/by-id/"""
    def __init__(self, folder):
        self.link, self.claw, self.lock = folder / "board", FakeRoboClaw(), threading.Lock()
        self.fd, self.at, self.x, self.y, self.yaw = None, time.monotonic(), 0.0, 0.0, 0.0
        self.plug()
        threading.Thread(target=self._serve, daemon=True).start()

    def plug(self):
        device, program = os.openpty()
        self.link.unlink(missing_ok=True)
        self.link.symlink_to(os.ttyname(program))
        self.keep = program
        self.fd = device

    def pull(self):
        fd, self.fd = self.fd, None
        self.link.unlink()
        os.close(self.keep)
        os.close(fd)

    def _serve(self):
        while True:
            fd = self.fd
            if fd is None:
                time.sleep(.01)
                continue
            with suppress(OSError):
                for asked in packets(os.read(fd, 256)):
                    with self.lock:
                        self._move()
                        self.claw.write(asked)
                        answer = self.claw.read(64)
                    if answer:
                        os.write(fd, answer)

    def _move(self):
        """Time goes on in steps of at most 5 ms"""
        now = time.monotonic()
        while self.at < now:
            dt = min(.005, now - self.at)
            self.at += dt
            left, right = (a / 3305.17 for a in self.claw.speed)
            self.yaw += (right - left) / TRACK * dt
            self.x, self.y = self.x + (left + right) / 2 * dt * math.cos(self.yaw), self.y + (left + right) / 2 * dt * math.sin(self.yaw)
            self.claw.step(dt)

    def place(self):
        with self.lock:
            self._move()
            return self.x, self.y, self.yaw, max(map(abs, self.claw.speed)) / 3305.17


class Check:
    def __init__(self, folder):
        self.board, self.procs, self.results = Board(folder), [], []
        os.environ.update(messages.environment())       # as the launch files do it: this check has to hear the cart's programs
        rclpy.init()
        self.node = n = rclpy.create_node("wheels_node_check")
        self.imu_on, self.imu_at, self.ask = True, 0.0, (0.0, 0.0)
        self.odom, self.tf, self.words, self.cmd, self.stopped, self.stood = [], [], [], None, None, None
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        n.create_subscription(Odometry, "/odom", lambda m: self.odom.append((time.monotonic(), time.time(), m, self.board.place())), 20)
        n.create_subscription(TFMessage, "/tf", lambda m: self.tf.append(m.transforms[0]), 20)
        n.create_subscription(String, "/wheels/state", lambda m: self.words.append(m.data), latched)
        n.create_subscription(Twist, "/cmd_vel", self._cmd, 10)
        self.pub = {name: n.create_publisher(kind, name, qos) for name, kind, qos in (
            ("/imu", Imu, qos_profile_sensor_data), ("/scan", LaserScan, qos_profile_sensor_data), ("/perception/clear_3d", Float32, 10),
            ("/perception/drop_left", Bool, 10), ("/perception/drop_right", Bool, 10), ("/perception/curb_speed_limit", Float32, 10),
            ("/cmd_vel_in", Twist, 10), ("/drive/mode", String, 10))}
        self.reset = n.create_client(Trigger, "/wheels/reset")

    def _cmd(self, m):
        self.cmd = (m.linear.x, m.angular.z)
        if self.stopped is None and self.cmd == (0.0, 0.0):
            self.stopped = time.monotonic()

    def start(self, *command):
        self.procs.append(subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
        return self.procs[-1]

    def run(self, seconds, until=lambda: False):
        """The world goes on: tilt sensor 100 Hz, everything that the safety monitor wants 20 Hz"""
        end, i = time.monotonic() + seconds, 0
        next_at = time.monotonic()
        while time.monotonic() < end and not until():
            if time.monotonic() >= next_at:
                next_at, i = next_at + .01, i + 1
                _, _, yaw, speed = self.board.place()
                if speed < .01 and self.stood is None:
                    self.stood = time.monotonic()
                if self.imu_on:
                    self._imu(yaw, i)
                if i % 5 == 0:
                    self._rest()
            rclpy.spin_once(self.node, timeout_sec=.002)

    def _imu(self, yaw, i):
        m = Imu()
        m.header.stamp, m.header.frame_id = self.node.get_clock().now().to_msg(), "imu"
        shake = .001 * math.sin(i)
        m.orientation.x, m.orientation.z, m.orientation.w = shake, math.sin(yaw / 2), math.cos(yaw / 2)
        left, right = self.board.claw.speed
        m.angular_velocity.z = (right - left) / 3305.17 / TRACK + shake
        self.pub["/imu"].publish(m)
        self.imu_at = time.monotonic()

    def _rest(self):
        scan = LaserScan(angle_min=-math.pi, angle_max=math.pi, angle_increment=math.pi / 180, range_min=.05, range_max=12.0, ranges=[8.0] * 361)
        scan.header.stamp = self.node.get_clock().now().to_msg()
        self.pub["/scan"].publish(scan)
        for name, m in (("clear_3d", Float32(data=9.0)), ("curb_speed_limit", Float32(data=9.0)), ("drop_left", Bool()), ("drop_right", Bool())):
            self.pub[f"/perception/{name}"].publish(m)
        t = Twist()
        t.linear.x, t.angular.z = self.ask
        self.pub["/cmd_vel_in"].publish(t)
        self.pub["/drive/mode"].publish(String(data="hand:walk"))        # a person drives: by itself it would test its brakes first (tests/brake_test_check.py)

    def ready(self):
        """Stand for a moment, then drive"""
        self.ask = (0.0, 0.0)
        self.run(20, lambda: self.words and self.words[-1].startswith("/odom ok | motors: ready") and self.cmd is not None)
        self.run(1.5)
        self.ask = DRIVE
        self.run(3)

    def case(self, name, passed, **more):
        self.results.append(case(name, passed, more))

    def kill(self, name, act, limit, stands, reason):
        """Do something bad while driving. limit: s until /cmd_vel is zero. stands: s until the wheels stand"""
        driving = self.cmd is not None and self.cmd[0] > .1 and self.board.place()[3] > .1
        self.stopped = self.stood = None
        self.words.clear()
        act()
        at, before = time.monotonic(), len(self.odom)
        self.run(3)
        cmd = self.stopped - at if self.stopped else 99.0
        stood = self.stood - at if self.stood else 99.0
        after = [t for t, *_ in self.odom[before:] if t > at + .03]
        said = next((w for w in self.words if reason in w), None)
        self.case(name, driving and cmd <= limit and stood <= stands and not after and (said or not reason), zero_on_cmd_vel_after_s=cmd, allowed_s=limit,
                  wheels_stand_after_s=stood, odom_messages_after=len(after), state=said)


def case(name, passed, more):
    return {"case": name, "pass": bool(passed), **{k: round(v, 3) if isinstance(v, float) else v for k, v in more.items()}}


def cpu_seconds(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def pid_of(process):
    """The node itself, below `ros2 launch`"""
    for pid in subprocess.run(["pgrep", "-g", str(process.pid)], capture_output=True, text=True, check=False).stdout.split():
        if "lib/cart_base/wheels" in Path(f"/proc/{pid}/cmdline").read_text():
            return int(pid)
    raise RuntimeError("the program `wheels` does not run")


def good_drive(c, wheels):
    first, pid = len(c.odom), pid_of(wheels)
    used, began = cpu_seconds(pid), time.monotonic()
    c.run(20)
    load, got = (cpu_seconds(pid) - used) / (time.monotonic() - began), c.odom[first:]
    stamps = [m.header.stamp.sec + m.header.stamp.nanosec * 1e-9 for _, _, m, _ in got]
    gaps, ages = [b - a for a, b in zip(stamps, stamps[1:])], [wall - s for (_, wall, _, _), s in zip(got, stamps)]
    a, b = got[0], got[-1]
    turn = [2 * math.atan2(m.pose.pose.orientation.z, m.pose.pose.orientation.w) for _, _, m, _ in (a, b)]
    turned = math.remainder((turn[1] - turn[0]) - (b[3][2] - a[3][2]), 2 * math.pi)
    way = [math.hypot(b[2].pose.pose.position.x - a[2].pose.pose.position.x, b[2].pose.pose.position.y - a[2].pose.pose.position.y),
           math.hypot(b[3][0] - a[3][0], b[3][1] - a[3][1])]
    c.case("it drives and tells where it is", len(got) > 380 and max(gaps) < .15 and max(ages) < .1 and abs(turned) < .03 and abs(way[0] - way[1]) < .03,
           odom_hz=len(got) / 20, longest_gap_s=max(gaps), oldest_at_arrival_s=max(ages), heading_off_rad=turned, chord_off_m=way[0] - way[1], cpu_share_of_one_core=load)
    m, t = c.odom[-1][2], next(t for t in reversed(c.tf) if t.header.stamp == c.odom[-1][2].header.stamp)
    c.case("the transform is the same place", (t.header.frame_id, t.child_frame_id, m.header.frame_id, m.child_frame_id) == ("odom", "base_link") * 2
           and (t.transform.translation.x, t.transform.rotation.z) == (m.pose.pose.position.x, m.pose.pose.orientation.z))


def after_a_gap(c, name):
    """The next /odom is at least 0.6 s from the last one by its stamp"""
    s = [m.header.stamp.sec + m.header.stamp.nanosec * 1e-9 for _, _, m, _ in c.odom]
    c.case(name, max(b - a for a, b in zip(s, s[1:])) >= .6 and time.monotonic() - c.odom[-1][0] < .2)


def red_button(c):
    """The board reports its E-stop input: the wheels stand, the place goes on, and a command that never stopped does not start the cart after the reset"""
    first = len(c.odom)
    c.board.claw.status = 1
    c.run(2)
    stood, going_on, c.board.claw.status = c.board.place()[3] == 0, len(c.odom) - first > 35, 0
    answer = c.reset.call_async(Trigger.Request())
    c.run(3)
    waits = c.board.place()[3] == 0 and "said zero once" in c.words[-1] and c.cmd[0] > .1
    c.case("red button, reset, and still somebody asks for speed: it waits for a stop command", stood and going_on and answer.done()
           and answer.result().success and waits, state=c.words[-1])
    c.ready()


def person_resets(c):
    c.ask = (0.0, 0.0)
    c.run(1)
    answer = c.reset.call_async(Trigger.Request())
    c.run(3, answer.done)
    return answer.result() if answer.done() else None


def checks(c):
    launch = ["ros2", "launch", "cart_base", "wheels.launch.py", f"port:={c.board.link}", "stop_loop:=false"]
    idle = c.start(*launch)
    c.start("ros2", "run", "cart_perception", "safety_monitor", "--ros-args", "-p", "require_odom:=true")
    c.ask = DRIVE
    c.run(30, lambda: c.odom)
    c.run(4)
    listens = {i.node_name for i in c.node.get_subscriptions_info_by_topic("/cmd_vel")}
    c.case("without drive:=true it does not listen and does not move", c.odom and "wheels" not in listens and c.board.place()[3] == 0 and c.cmd[0] > .1,
           state=c.words[-1] if c.words else None)
    os.killpg(idle.pid, signal.SIGINT)
    idle.wait(10)

    wheels = c.start(*launch, "drive:=true", "remote_stop:=true")      # no hand_drive here
    c.ready()
    good_drive(c, wheels)
    red_button(c)

    c.kill("the tilt sensor dies", lambda: setattr(c, "imu_on", False), ODOM_LIMIT + 2 * STEP, 1.0, "/imu has been silent")
    c.odom, c.imu_on = c.odom[-1:], True
    c.run(2)
    after_a_gap(c, "tilt sensor back: /odom again, after a gap")
    c.run(1.5)
    c.kill("the board says nothing more", lambda: setattr(c.board.claw, "mute", True), ODOM_LIMIT + 2 * STEP, 1.0, "no wheel counts")
    c.board.claw.mute, c.odom = False, c.odom[-1:]
    c.run(2)
    after_a_gap(c, "board back: /odom again, after a gap")
    c.case("board back: it stands until a person resets", c.board.place()[3] == 0 and "/wheels/reset" in c.words[-1], state=c.words[-1])
    answer = person_resets(c)
    c.case("the person's reset", answer and answer.success, answer=answer and answer.message)
    c.ready()
    c.kill("the USB cable is pulled", c.board.pull, ODOM_LIMIT + 2 * STEP, 1.0, "no port")
    c.board.plug()
    c.run(3)
    c.case("cable back: port open again by itself, wheels stand", c.words[-1].startswith("/odom ok") and "/wheels/reset" in c.words[-1] and c.board.place()[3] == 0,
           state=c.words[-1])
    person_resets(c)
    c.ready()
    c.kill("the program is killed", lambda: os.kill(pid_of(wheels), signal.SIGKILL), ODOM_LIMIT + 2 * STEP, 1.0, "")


def main():
    folder = Path(tempfile.mkdtemp(prefix="wheels_check_"))
    c = Check(folder)
    try:
        checks(c)
    finally:
        for p in c.procs:
            with suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGINT)
        time.sleep(1.5)
        for p in c.procs:
            with suppress(ProcessLookupError):          # what is left of it
                os.killpg(p.pid, signal.SIGKILL)
    good = len(c.results) == 13 and all(r["pass"] for r in c.results)
    print(json.dumps({"all_pass": good, "cases": c.results}, indent=1))
    sys.stdout.flush()
    os._exit(0 if good else 1)


if __name__ == "__main__":
    main()
