#!/usr/bin/env python3
"""The tilt sensor's program under real ROS 2 with a pretend BNO085: on a pretend serial port, and on a pretend I2C bus. No hardware.

    colcon build --packages-select cart_description cart_sensors && source install/setup.bash
    python tests/imu_node_check.py

Expected on /imu: 100 messages a second with the time of the measurement, first after 0.6 s; nothing from a silent, broken, frozen or pulled sensor,
and at least 0.6 s of nothing after the chip or the program starts anew; nothing old after the computer stood still. /imu/state says why.
The rules by themselves run without ROS in cart_sensors/test/test_imu.py. Prints JSON; exit code 0 when all passed.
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
from ament_index_python.packages import get_package_prefix
from cart_perception import messages
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Imu
from std_msgs.msg import String

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cart_sensors/test"))
from fake_bno import GREETING, Cart, Hub, rvc  # noqa: E402 - the path comes first

PROGRAM = Path(get_package_prefix("cart_sensors")) / "lib/cart_sensors/imu"


class SerialChip(threading.Thread):
    """Speaks 100 times a second into a pretend serial port, whose name is `path`"""

    def __init__(self, path: Path):
        super().__init__(daemon=True)
        self.path, self.cart, self.how, self.i, self.fd = path, Cart(3), "well", 0, -1
        self.last = b""
        self.plug()

    def plug(self) -> None:
        self.fd, other = os.openpty()
        self.path.unlink(missing_ok=True)
        self.path.symlink_to(os.ttyname(other))
        os.set_blocking(self.fd, False)
        self.other = other

    def pull(self) -> None:
        fd, self.fd = self.fd, -1
        os.close(fd)
        os.close(self.other)

    def anew(self) -> None:
        self.how = "silent"
        time.sleep(.12)
        self._say(GREETING)
        self.i, self.how = 0, "well"

    def _say(self, data: bytes) -> None:
        if self.fd >= 0:
            with suppress(BlockingIOError):            # nobody reads: a real wire loses it too
                os.write(self.fd, data)

    def run(self) -> None:
        due = time.monotonic()
        while True:
            due += .01
            time.sleep(max(0.0, due - time.monotonic()))
            t, self.i = self.i / 100, self.i + 1
            m = rvc(self.i, self.cart.angles(t), self.cart.accel(t))
            if self.how == "wrong sums":
                m = m[:-1] + bytes([m[-1] ^ 1])
            elif self.how == "half":
                m = m[:9]
            elif self.how == "frozen":                 # the counter runs on
                m = m[:2] + bytes([self.i % 256]) + self.last[3:18]
                m += bytes([sum(m[2:]) & 255])
            else:
                self.last = m
            if self.how != "silent":
                self._say(m)


class Listener:
    def __init__(self):
        self.node = rclpy.create_node("imu_node_check")
        self.got, self.word = [], ""                   # (when it came, its age, message); the last /imu/state
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.node.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)
        self.node.create_subscription(String, "/imu/state", lambda m: setattr(self, "word", m.data), latched)

    def _imu(self, m: Imu) -> None:
        age = self.node.get_clock().now().nanoseconds * 1e-9 - m.header.stamp.sec - m.header.stamp.nanosec * 1e-9
        self.got.append((time.monotonic(), age, m))

    def hear(self, seconds: float) -> list:
        """The messages of the next so many seconds"""
        self.got = []
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            rclpy.spin_once(self.node, timeout_sec=.02)
        return self.got

    def forget(self) -> None:
        """What a program that has ended still had in the post is not the next one's word"""
        self.hear(.5)
        self.word = ""

    def wait_for(self, word: str, seconds: float = 15.0) -> bool:
        until = time.monotonic() + seconds
        while word not in self.word and time.monotonic() < until:
            rclpy.spin_once(self.node, timeout_sec=.02)
        return word in self.word


def silence(got: list) -> float:
    """s, the longest between two messages"""
    return max((b[0] - a[0] for a, b in zip(got, got[1:])), default=0.0)


def cpu(pid: int) -> float:
    """s of processor time so far"""
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


class Run:
    def __init__(self):
        self.ear, self.results, self.numbers = Listener(), [], {}

    def check(self, case: str, passed: bool, **seen) -> None:
        self.results.append({"case": case, "pass": bool(passed), "state": self.ear.word, **{k: round(v, 3) if isinstance(v, float) else v for k, v in seen.items()}})

    def start(self, *settings: str, command: tuple = (str(PROGRAM),)) -> subprocess.Popen:
        args = [a for s in settings for a in ("-p", s)]
        return subprocess.Popen([*command, "--ros-args", *args], stderr=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)

    def well(self, case: str, pid: int, seconds: float = 10.0) -> None:
        before, began = cpu(pid), time.monotonic()
        got = self.ear.hear(seconds)
        used = (cpu(pid) - before) / (time.monotonic() - began)
        ages = sorted(a for _, a, _ in got)
        self.numbers[case] = {"cpu_percent_of_a_core": round(100 * used, 2), "messages_a_second": round(len(got) / seconds, 1),
                              "age_ms_middle_and_most": [round(1e3 * ages[len(ages) // 2], 1), round(1e3 * ages[-1], 1)] if ages else None}
        self.check(case, 95 < len(got) / seconds < 105 and ages[0] > 0 and ages[-1] < .06 and silence(got) < .08 and self.ear.word == "ok",
                   messages=len(got), oldest=ages[-1] if ages else None, longest_silence=silence(got))

    def stops_and_returns(self, case: str, stop, again, says: str, within: float = .35, quiet: float = .6) -> None:
        self.ear.hear(.3)
        stop()
        began = time.monotonic()
        got = self.ear.hear(3.0)
        last = got[-1][0] - began if got else 0.0
        word = self.ear.word
        again()
        back = self.ear.wait_for("ok")
        gap = time.monotonic() - began - last
        self.check(case, last < within and says in word and back and gap > quiet, last_after=last, said=word, gap=gap)


def serial_cases(run: Run, folder: Path) -> None:
    ear, chip = run.ear, SerialChip(folder / "imu")
    chip.start()
    program = run.start("reader:=rvc", f"port:={chip.path}")
    ear.hear(2.0)
    run.check("nobody has checked which way yaw counts: it stays silent and says so", not ear.got and "turn the board left by hand" in ear.word, said=ear.word)
    program.kill()
    ear.forget()
    settings = ("reader:=rvc", "yaw_left:=1", f"port:={chip.path}")
    program, began = run.start(*settings), time.monotonic()
    run.check("the first message comes after the first silence", ear.wait_for("ok") and time.monotonic() - began > .6)
    run.well("serial: all is well", program.pid, 20.0)
    m = ear.got[-1][2]
    q = m.orientation
    run.check("the message is whole: frame, length 1, no turning rate, acceleration with gravity",
              m.header.frame_id == "imu" and abs(math.hypot(q.w, q.x, q.y, q.z) - 1) < 1e-6 and m.angular_velocity_covariance[0] == -1
              and m.linear_acceleration_covariance[0] > 0 and 8 < m.linear_acceleration.z < 12)
    how = lambda word: lambda: setattr(chip, "how", word)
    run.stops_and_returns("the wire goes silent", how("silent"), how("well"), "no word")
    run.stops_and_returns("wrong sums", how("wrong sums"), how("well"), "no word")
    # two halves joined can have a right sum by chance (1 in 256): then the rules refuse it, in other words than "no word"
    run.stops_and_returns("half messages", how("half"), how("well"), "nothing usable")
    run.stops_and_returns("every number frozen", how("frozen"), how("well"), "again and again", within=1.2, quiet=0.0)
    ear.hear(.5)
    threading.Timer(.3, chip.anew).start()
    got = ear.hear(2.0)
    run.check("the chip starts anew: at least 0.6 s of nothing", silence(got) > .6 and ear.word == "ok", gap=silence(got))
    for stood in (.5, 5.0):                            # after 5 s the port's own store has run over
        program.send_signal(signal.SIGSTOP)
        time.sleep(stood)
        program.send_signal(signal.SIGCONT)
        got = ear.hear(2.5)[-150:]
        oldest = max(a for _, a, _ in got)
        run.check(f"the computer stands still for {stood} s: nothing old, then on again", oldest < .06 and len(got) > 50, oldest=oldest)
    run.stops_and_returns("the cable is pulled and put back", chip.pull, chip.plug, "tilt sensor")
    program.kill()
    program.wait()
    ear.forget()
    program = run.start(*settings)
    run.check("the program is killed and started again", ear.wait_for("ok") and len(ear.hear(1.0)) > 80)
    program.send_signal(signal.SIGINT)
    run.check("it ends when asked to", program.wait(5) == 0)
    ear.forget()
    program = run.start(*settings, "level_deg:=[6.0, 0.0]")
    run.check("a tilt zero over 5 degrees: silent, and it says so", ear.wait_for("over 5 degrees") and not ear.hear(2.0))
    program.kill()
    chip.cart = Cart(4, moving=False)
    program = run.start(*settings, "measure_level:=true")
    said = program.communicate(timeout=30)[0].splitlines()
    run.check("measuring the tilt zero: roll 0.57, pitch -1.15 degrees", program.returncode == 0 and "level_deg: [0.57, -1.15]" in said, said=said)
    chip.how = "silent"


def i2c_cases(run: Run) -> None:
    ear = run.ear
    ear.forget()
    program = run.start("reader:=i2c", command=(sys.executable, __file__, "pretend-i2c"))
    run.check("I2C: it comes up", ear.wait_for("ok"))
    run.well("I2C: all is well (the pretend chip's own work is in the processor time)", program.pid, 20.0)
    m = ear.got[-1][2]
    run.check("I2C: with the turning rate", abs(m.angular_velocity.z - .5) < .05 and m.angular_velocity_covariance[0] > 0)
    threading.Timer(.3, program.send_signal, (signal.SIGUSR1,)).start()
    got = ear.hear(2.0)
    run.check("I2C: the chip starts anew: at least 0.6 s of nothing", silence(got) > .6 and ear.word == "ok", gap=silence(got))
    dead = lambda: program.send_signal(signal.SIGUSR2)
    run.stops_and_returns("I2C: the chip dies and comes back", dead, dead, "tilt sensor")
    program.send_signal(signal.SIGSTOP)
    time.sleep(.5)
    program.send_signal(signal.SIGCONT)
    got = ear.hear(2.5)[-150:]
    oldest = max(a for _, a, _ in got)
    run.check("I2C: the computer stands still for 0.5 s: nothing old, then on again", oldest < .06 and len(got) > 50, oldest=oldest)
    program.kill()


def pretend_i2c() -> None:
    """The real program, with a made-up chip in the place of the bus. SIGUSR1: the chip starts anew. SIGUSR2: dies, or lives again"""
    import cart_sensors.imu_i2c as i2c
    import cart_sensors.imu_node as program
    hub = Hub(Cart(5), time.monotonic, time.sleep)
    signal.signal(signal.SIGUSR1, lambda *_: hub.reset())
    signal.signal(signal.SIGUSR2, lambda *_: setattr(hub, "dead", not hub.dead))
    i2c.I2cBus = lambda _path: hub
    sys.argv.remove("pretend-i2c")
    program.main()


def main() -> None:
    os.environ.update(messages.environment())       # as the launch files do it: this check has to hear the cart's programs
    rclpy.init()
    run = Run()
    with tempfile.TemporaryDirectory(prefix="imu_check_") as folder:
        serial_cases(run, Path(folder))
    i2c_cases(run)
    ok = all(r["pass"] for r in run.results) and len(run.results) == 22
    print(json.dumps({"all_pass": ok, "on": "a cloud computer, not the cart's", "numbers": run.numbers, "cases": run.results}, indent=1))
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    pretend_i2c() if "pretend-i2c" in sys.argv else main()
