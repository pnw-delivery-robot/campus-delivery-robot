#!/usr/bin/env python3
"""The real program `wheels` in real time, with a pretend motor board that has a speed loop, pretend motors, relays and brakes: are its pulses even enough
to hold relay K8, and do they end when a wire breaks? NO HARDWARE: a pass says nothing about a real board or a real relay.

    colcon build --packages-select cart_base cart_sensors cart_description && source install/setup.bash
    python tests/broken_wires_check.py [--busy]           # --busy: with every core of this computer at work beside it

The pins are a piece of shared memory: the program runs as it is, only its class Board is replaced. Prints JSON; exit code 0 when every case passes.
"""
from __future__ import annotations

import importlib
import json
import mmap
import multiprocessing
import os
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "cart_base/test"), str(ROOT / "tests")]
PINS = struct.Struct("=dBBBBffQB")                     # last change of the pulse pin (steady clock), pulse, off; back: before, after, A, A; number of changes; relay K10
SIZE, KEPT = 65536, 8000                               # bytes; changes of the pin that are remembered: 200 s
EARLY = 0.074                                          # s without a change after which the worst K8 lets go (cart-electrical, notes/pi-program.md)


def put(memory, at, form, *values):
    """In one copy. struct.pack_into clears the place first, and the other program then reads a button that nobody pressed"""
    new = struct.pack(form, *values)
    memory[at:at + len(new)] = new


class SharedPins:
    """What the program sees instead of the Pi's pins"""

    def __init__(self):
        fd = os.open(os.environ["PRETEND_PINS"], os.O_RDWR)
        self.m = mmap.mmap(fd, SIZE)
        self.last, self.n = 1, 0

    def write(self, pulse, off):
        if pulse != self.last:
            self.last, self.n = pulse, self.n + 1
            now = time.monotonic()
            put(self.m, 0, "=d", now)
            put(self.m, 24, "=Q", self.n)
            put(self.m, 64 + 8 * (self.n % KEPT), "=d", now)
        put(self.m, 8, "=BB", pulse, off)

    def read(self): return tuple(bool(b) for b in self.m[10:12])
    def coils(self): return struct.unpack_from("=ff", self.m, 12)
    def clamp(self, on): put(self.m, 32, "=B", on)
    def close(self): self.write(1, 1)


def program():
    stop_loop, wheels_node = (importlib.import_module(f"cart_base.{x}") for x in ("stop_loop", "wheels_node"))
    for part in (stop_loop, wheels_node):
        vars(part)["Board"] = SharedPins
    sys.argv = sys.argv[:1] + sys.argv[2:]
    wheels_node.main()


if __name__ == "__main__" and "--program" in sys.argv[:2]:
    program()
    sys.exit()

import rclpy  # noqa: E402 - the program under test above runs without these
from cart_perception import messages  # noqa: E402 - the program under test above runs without these
from geometry_msgs.msg import Twist  # noqa: E402 - the program under test above runs without these
from rclpy.qos import DurabilityPolicy, QoSProfile  # noqa: E402 - the program under test above runs without these
from std_msgs.msg import String  # noqa: E402 - the program under test above runs without these
from std_srvs.srv import Trigger  # noqa: E402 - the program under test above runs without these
from wheels_node_check import case, packets  # noqa: E402 - the program under test above runs without these
from wired_cart import WiredBoard  # noqa: E402 - the program under test above runs without these


def tested(folder):
    """What a passed brake test leaves behind: without it nothing drives, not even by hand"""
    (folder / "brakes.json").write_text('{"brakes": "hold", "words": ""}')
    return folder / "brakes.json"


class Cart:
    """WiredBoard in real time, behind a pseudo terminal and the shared pins"""

    def __init__(self, folder, board=WiredBoard, **more):
        self.lock, self.zero, self.pins, self.over = threading.Lock(), time.monotonic(), folder / f"pins{time.monotonic_ns()}", False
        self.pins.write_bytes(bytes(SIZE))
        self.fd, program_side = os.openpty()
        self.port, self.m = os.ttyname(program_side), mmap.mmap(os.open(self.pins, os.O_RDWR), SIZE)
        self.b = board(k8=(EARLY, .02), **more)
        for loop in (self._serve, self._world):
            threading.Thread(target=loop, daemon=True).start()

    def _move(self):
        now = time.monotonic() - self.zero
        edge, pulse, off = struct.unpack_from("=dBB", self.m, 0)
        while self.b.now < now:
            self.b.edge = edge - self.zero if edge else -9.0
            if off and not self.b.off:
                self.b.off_at = self.b.now
            self.b.pin, self.b.off, self.b.k10 = pulse, off, bool(self.m[32])
            self.b.step(.002)
        put(self.m, 10, "=BBff", not self.b.button, self.b.k8(), *self.b.coils())

    def _world(self):
        while not self.over:
            with self.lock:
                self._move()
            time.sleep(.002)

    def _serve(self):
        while True:
            for asked in packets(os.read(self.fd, 256)):
                with self.lock:
                    self._move()
                    self.b.write(asked)
                    answer = self.b.read(64)
                if answer:
                    os.write(self.fd, answer)

    def do(self, act):
        with self.lock:
            act(self.b)

    def changes(self):
        """When the pin changed, by the cart's clock"""
        n = struct.unpack_from("=Q", self.m, 24)[0]
        at = sorted(struct.unpack_from(f"={KEPT}d", self.m, 64))[-min(n, KEPT - 1):]
        return [a - self.zero for a in at]


class Check:
    def __init__(self, folder):
        self.folder, self.results = folder, []
        os.environ.update(messages.environment())       # without it a program that starts to listen holds up the pulses, and K8 lets go
        rclpy.init()
        self.node = rclpy.create_node("broken_wires_check")
        self.cmd, self.mode = self.node.create_publisher(Twist, "/cmd_vel", 1), self.node.create_publisher(String, "/drive/mode", 1)
        self.words = ""
        self.node.create_subscription(String, "/wheels/state", lambda m: setattr(self, "words", m.data), QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.reset = self.node.create_client(Trigger, "/wheels/reset")
        self.ask, self.p = (0.0, 0.0), None

    def begin(self):
        """A new cart and a new program, tested, green pressed, driving"""
        self.end()
        self.cart, self.words, self.ask = Cart(self.folder), "", (0.0, 0.0)
        params = ["--ros-args", "-p", f"port:={self.cart.port}", "-p", "drive:=true", "-p", "remote_stop:=true", "-p", f"brake_file:={tested(self.folder)}"]
        self.p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--program", *params], env={**os.environ, "PRETEND_PINS": str(self.cart.pins)},
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.run(60, lambda: "press the green button" in self.words)
        self.cart.do(lambda b: setattr(b, "green", True))
        self.run(.4)
        self.cart.do(lambda b: setattr(b, "green", False))
        self.run(2.0)
        self.ask = (.55, 0.0)
        self.run(2.5)
        return self.cart

    def end(self):
        if self.p:
            with suppress(ProcessLookupError):
                self.p.kill()
            self.p.wait()
            self.cart.over = True

    def run(self, seconds, until=lambda: False):
        end, nxt = time.monotonic() + seconds, 0.0
        while time.monotonic() < end and not until():
            if time.monotonic() >= nxt:
                nxt = time.monotonic() + .05
                m = Twist()
                m.linear.x, m.angular.z = self.ask
                self.cmd.publish(m)
                self.mode.publish(String(data="hand:walk"))        # a person drives: by itself it would test its brakes first (tests/brake_test_check.py)
            rclpy.spin_once(self.node, timeout_sec=.005)

    def case(self, name, passed, **more):
        self.results.append(case(name, passed, more))

    def broken(self, name, act, within, way):
        cart = self.begin()
        drove, began, at = cart.b.v[0] > .5, cart.b.way, time.monotonic()
        act(cart.b) if not isinstance(act, int) else os.kill(self.p.pid, act)
        self.run(3, lambda: not cart.b.k4)
        power = time.monotonic() - at
        self.run(1.5)
        self.case(name, drove and power <= within and cart.b.way - began <= way and max(map(abs, cart.b.v)) < .001, power_off_after_s=power, allowed_s=within,
                  way_m=cart.b.way - began, state=self.words)


def checks(c, busy):
    cart = c.begin()
    began = cart.b.now
    c.run(60, lambda: not cart.b.k4)
    at = [a for a in cart.changes() if a > began]
    if not cart.b.k4 and cart.b.off_at > at[-1]:        # it came too late, saw that K8 had gone, and gave no more
        at.append(cart.b.off_at)
    gaps = [b - a for a, b in zip(at, at[1:])]
    c.case("a minute of driving: K8 stays in, even the one that lets go first", cart.b.k4 and cart.b.v[0] > .5 and "stop circuit closed" in c.words,
           longest_wait_between_changes_s=max(gaps, default=None), drove_s=cart.b.now - began, k8_lets_go_after_s=EARLY, usual_s=sorted(gaps)[len(gaps) // 2] if gaps else None, state=c.words)
    late = .1 if busy else 0.0
    c.broken("the command wire breaks", lambda b: b.cut.add("to board"), .4 + late, .45)
    c.broken("the answer wire breaks", lambda b: b.cut.add("from board"), .4 + late, .45)
    c.broken("the motor board dies and holds its last push", lambda b: (setattr(b, "how_dead", "hold"), setattr(b, "killed", True)), .4 + late, .45)
    c.broken("a wheel loses its counts", lambda b: b.cut.add("encoder left supply"), .5 + late, .45)
    c.broken("both wheels lose their counts", lambda b: b.cut.update({"encoder left supply", "encoder right supply"}), .5 + late, .5)
    c.broken("12 V on a motor's wire", lambda b: b.rub.update(left=1), .65 + late, .55)
    c.broken("the program is killed", signal.SIGKILL, .2 + late, .35)
    c.broken("the program hangs", signal.SIGSTOP, .2 + late, .35)


def work():
    while True:
        pass


def main():
    busy = "--busy" in sys.argv
    if busy:
        for _ in range(os.cpu_count()):
            multiprocessing.Process(target=work, daemon=True).start()
    c = Check(Path(tempfile.mkdtemp(prefix="broken_wires_")))
    try:
        checks(c, busy)
    finally:
        c.end()
    good = len(c.results) == 9 and all(r["pass"] for r in c.results)
    print(json.dumps({"all_pass": good, "busy": busy, "cases": c.results}, indent=1))
    sys.stdout.flush()
    for p in multiprocessing.active_children():
        p.kill()
    os._exit(0 if good else 1)


if __name__ == "__main__":
    main()
