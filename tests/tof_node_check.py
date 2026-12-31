#!/usr/bin/env python3
"""The curb sensors' program under real ROS 2 with two pretend sensors on a pretend I2C bus, and the real curb_detector and safety_monitor behind it. No hardware.

    colcon build --packages-select cart_description cart_perception cart_sensors && source install/setup.bash
    python tests/tof_node_check.py

Expected: /tof/left and /tof/right some 17 times a second on flat ground, nothing from a sick sensor, nothing old after the computer stood still; and /cmd_vel at zero soon after
an edge, a dead, a stuck or a dirty sensor. The rules by themselves run without ROS in cart_sensors/test/test_tof.py. Prints JSON; exit code 0 when all passed.
"""
from __future__ import annotations

import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import rclpy
from ament_index_python.packages import get_package_prefix
from cart_perception import messages
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32, String

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cart_sensors/test"))
from fake_tof import OFFSET, PITCH, FakeBus, FakeChip, FakePins, Z, beam  # noqa: E402 - the path comes first
from processor_time import cpu  # noqa: E402 - the path comes first

SEEN = {side: (beam(PITCH + math.radians(6 + t), lambda _: 0.0), beam(PITCH - math.radians(6 - t), lambda _: 0.0)) for side, t in (("left", 0), ("right", 2))}
FLAT = [f"{side}:='top {near:.3f} {far:.3f}'" for side, (near, far) in SEEN.items()]       # the right bracket looks 2 degrees too far down
SPEED = 0.4                                            # m/s


class Ears:
    """Listens to both sides and to the safety monitor, and plays the rest of the cart: the wish to drive on, wheels that obey, and two LiDARs that see nothing"""

    def __init__(self):
        self.node = rclpy.create_node("tof_node_check")
        self.got, self.word, self.speed, self.safety = {"left": [], "right": []}, "", math.nan, ""
        self.way = 0.0
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        for side in self.got:
            self.node.create_subscription(LaserScan, f"/tof/{side}", lambda m, s=side: self._tof(s, m), qos_profile_sensor_data)
        self.node.create_subscription(String, "/tof/state", lambda m: setattr(self, "word", m.data), latched)
        self.node.create_subscription(String, "/perception/safety", lambda m: setattr(self, "safety", m.data), 10)
        self.node.create_subscription(Twist, "/cmd_vel", lambda m: setattr(self, "speed", m.linear.x), 10)
        make = self.node.create_publisher
        self.wish, self.odom, self.clear, self.scan = make(Twist, "/cmd_vel_in", 10), make(Odometry, "/odom", 20), make(Float32, "/perception/clear_3d", 10), make(LaserScan, "/scan", qos_profile_sensor_data)
        self.node.create_timer(.05, self._cart)

    def _tof(self, side: str, m: LaserScan) -> None:
        age = self.node.get_clock().now().nanoseconds * 1e-9 - m.header.stamp.sec - m.header.stamp.nanosec * 1e-9
        self.got[side].append((time.monotonic(), age, list(m.ranges)))

    def _cart(self) -> None:
        stamp = self.node.get_clock().now().to_msg()
        wish = Twist()
        wish.linear.x = SPEED
        self.wish.publish(wish)
        odom = Odometry()
        odom.header.stamp, odom.header.frame_id, odom.child_frame_id = stamp, "odom", "base_link"
        odom.twist.twist.linear.x = 0.0 if math.isnan(self.speed) else self.speed
        self.way += odom.twist.twist.linear.x * .05
        odom.pose.pose.position.x, odom.pose.pose.orientation.w = self.way, 1.0
        self.odom.publish(odom)
        self.clear.publish(Float32(data=99.0))
        half = math.radians(115)
        scan = LaserScan(angle_min=-half, angle_max=half, angle_increment=2 * half / 318, range_min=.05, range_max=12.0, ranges=[8.0] * 319)
        scan.header.stamp, scan.header.frame_id = stamp, "lidar"
        self.scan.publish(scan)

    def hear(self, seconds: float, until=lambda: False) -> float:
        """Listens for so long or until something is so. Returns how long it took"""
        for got in self.got.values():
            got.clear()
        began = time.monotonic()
        while (now := time.monotonic()) < began + seconds and not until():
            rclpy.spin_once(self.node, timeout_sec=.01)
        return now - began


def silence(got: list) -> float:
    return max((b[0] - a[0] for a, b in zip(got, got[1:])), default=math.inf)


class Run:
    def __init__(self, folder: Path):
        self.ears, self.results, self.numbers, self.orders = Ears(), [], {}, folder / "orders"
        self.orders.write_text("{}")

    def check(self, case: str, passed: bool, **seen) -> None:
        self.results.append({"case": case, "pass": bool(passed), "state": self.ears.word, **{k: round(v, 3) if isinstance(v, float) else v for k, v in seen.items()}})

    def order(self, **sides) -> None:
        """What the pretend sensors do from now on: left={"faults": [...], "low": m}"""
        new = self.orders.with_suffix(".new")
        new.write_text(json.dumps(sides))
        new.replace(self.orders)

    def start(self, *settings: str) -> subprocess.Popen:
        args = [a for s in settings for a in ("-p", s)]
        return subprocess.Popen([sys.executable, __file__, "pretend", str(self.orders), "--ros-args", *args], stderr=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)

    def stops(self, case: str, says: str, within: float, sides: dict, safety: str = "") -> None:
        ears = self.ears
        self.order()
        driving = ears.hear(20, lambda: ears.speed > .3) < 20
        way = ears.way
        self.order(**sides)
        took = ears.hear(within + 5, lambda: ears.speed == 0)
        way = ears.way - way
        ears.hear(1.5)
        still, word, reason = ears.speed == 0, ears.word, ears.safety
        self.order()
        back = ears.hear(20, lambda: ears.speed > .3)
        self.check(case, driving and took < within and still and says in word and safety in reason and back < 20, driving=driving, stopped_after=took, rolled=way,
                   said=word, safety=reason[:60], drives_again_after=back)


def before_driving(run: Run) -> None:
    ears = run.ears
    program = run.start()
    ears.hear(20.0, lambda: ears.word)                 # a busy computer takes some seconds to start a program
    ears.hear(3.0)
    run.check("nobody has measured the flat floor: silent, and it says so", not any(ears.got.values()) and ears.word.count("measure_flat") == 2 and ears.speed == 0)
    program.kill()
    program.wait()
    program = run.start("measure_flat:=true")
    said = program.communicate(timeout=60)[0]
    run.check("measuring the flat floor", program.returncode == 0 and "flat: {left: top 0.4" in said and "right: top 0.4" in said, said=said.splitlines())


def driving(run: Run) -> None:
    ears, program = run.ears, run.start(*FLAT)
    run.check("it comes up and the cart drives", ears.hear(20, lambda: ears.speed > .3) < 20)
    before = cpu(program.pid)
    ears.hear(20.0)
    used = (cpu(program.pid) - before) / 20
    ages = sorted(a for got in ears.got.values() for _, a, _ in got)
    rate = {side: len(got) / 20 for side, got in ears.got.items()}
    run.numbers = {"cpu_percent_of_a_core": round(100 * used, 1), "messages_a_second": rate, "age_ms_middle_and_most": [round(1e3 * ages[len(ages) // 2]), round(1e3 * ages[-1])]}
    want = [Z / math.sin(PITCH + s * OFFSET) for s in (1, -1)]
    off = max(abs(sum(r[i] for _, _, r in got) / len(got) - want[i]) for got in ears.got.values() for i in (0, 1))
    run.check("all is well: rate, age, and both sides as a sensor that sits as drawn", min(rate.values()) > 14 and ages[-1] < .15 and off < .005 and ears.word == "left=ok right=ok"
              and all(silence(g) < .2 for g in ears.got.values()), worst_off=off)
    trouble(run)
    standing_still(run, program)


def trouble(run: Run) -> None:
    run.stops("an edge of 10 cm on the left", "left=ok right=ok", .45, {"left": {"low": .10}}, "drop-off")
    run.stops("no light comes back on the right", "left=ok right=ok", .45, {"right": {"faults": ["dark"]}}, "drop-off")
    run.stops("the left one dies", "left=it does not answer", .7, {"left": {"faults": ["dead"]}}, "no-data:curb-left")
    run.stops("the right one gives the same numbers again and again", "right=the same numbers", .95, {"right": {"faults": ["frozen"]}}, "no-data:curb-right")
    run.stops("the left one answers and never measures", "left=it answers but does not measure", .8, {"left": {"faults": ["mute"]}}, "no-data:curb-left")
    run.stops("the wires hang", "left=it does not answer", .7, {"hangs": True}, "no-data")
    run.stops("dirt on the right one, after a metre", "is there dirt", 4.5, {"right": {"faults": ["dirt"]}}, "no-data:curb-right")


def standing_still(run: Run, program: subprocess.Popen) -> None:
    ears = run.ears
    ears.hear(20, lambda: ears.speed > .3)
    for stood in (.3, 2.0):
        program.send_signal(signal.SIGSTOP)
        ears.hear(stood)
        program.send_signal(signal.SIGCONT)
        ears.hear(2.0)
        # One message may be caught between its stamp and the wire (1 of 120 times here). Its stamp tells its age, and curb_detector refuses it by that
        caught = [got[0][1] for got in ears.got.values() if got and got[0][1] >= .16]
        oldest = max(a for got in ears.got.values() for _, a, _ in got if a not in caught[:1])
        run.check(f"the program stands still for {stood} s: nothing old, then on again", oldest < .16 and all(len(g) > 15 for g in ears.got.values()), oldest=oldest, caught=caught)
    program.kill()
    program.wait()
    took = ears.hear(5, lambda: ears.speed == 0)
    run.check("the program is killed", took < .6, stopped_after=took)
    program = run.start(*FLAT)
    run.check("and started again", ears.hear(20, lambda: ears.speed > .3) < 20)
    program.send_signal(signal.SIGINT)
    run.check("it ends when asked to", program.wait(5) == 0)


def pretend(orders: Path) -> None:
    """The real program, with made-up sensors in the place of the bus and of the pins. The other process writes into a file what goes wrong"""
    import cart_sensors.i2c_bus as i2c
    import cart_sensors.reset_pins as reset
    import cart_sensors.tof_node as program
    chips = {side: FakeChip(i, tilt=math.radians(t)) for i, (side, t) in enumerate((("left", 0), ("right", 2)))}

    class Bus(FakeBus):
        read_at = 0.0

        def _who(self, address, n):
            if time.monotonic() - self.read_at > .01:
                self.read_at, now = time.monotonic(), json.loads(orders.read_text())
                self.hangs = now.get("hangs", False)
                for side, chip in self.chips.items():
                    how = now.get(side, {})
                    chip.faults, low = set(how.get("faults", ())), how.get("low", 0.0)
                    chip.ground = lambda _, low=low: -low
            return super()._who(address, n)

    i2c.I2cBus = lambda _path: Bus(chips, time.monotonic, time.sleep)
    reset.ResetPins = lambda _pins: FakePins(chips, time.monotonic)
    del sys.argv[1:3]
    program.main()


def main() -> None:
    os.environ.update(messages.environment())       # as the launch files do it: this check has to hear the cart's programs
    rclpy.init()
    lib = Path(get_package_prefix("cart_perception")) / "lib/cart_perception"
    behind = [subprocess.Popen([str(lib / name), "--ros-args", *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for name, args in (("curb_detector", ()), ("safety_monitor", ()))]
    try:
        with tempfile.TemporaryDirectory(prefix="tof_check_") as folder:
            run = Run(Path(folder))
            before_driving(run)
            driving(run)
    finally:
        for p in behind:
            p.kill()
    ok = all(r["pass"] for r in run.results) and len(run.results) == 16
    print(json.dumps({"all_pass": ok, "on": "a cloud computer, not the cart's", "numbers": run.numbers, "cases": run.results}, indent=1))
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    pretend(Path(sys.argv[2])) if "pretend" in sys.argv else main()
