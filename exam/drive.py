"""Drives one trip: the real programs in real time, everything round them simulated. SIMULATION ONLY.

    python exam/drive.py --trip trip.json --out FOLDER [--repo CHECKOUT]

Writes result.json (how it ended and all that led there), track.jsonl (5 lines a second) and programs.log. run_exam.py calls this for
each trip in a process of its own.

Real: Nav2, the position program, route_feed, the ground and stop programs, the safety monitor, the mux and hand_drive, from the checkout.
Stand-ins: the campus, the cart's body, every sensor and its driver, the walk map, the saved map, the route, and the hand on Start.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import math
import os
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import rclpy
import yaml
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import Empty

from body import Body, Lip, Shove, Traits
from campus import Campus
from cart_node import CartNode
from gps import Gps
from people import People
from referee import Referee, Seen
from sensors import Sensors
from stack import CACHE, OLD_CLOUDS, Stack, built

HERE = Path(__file__).parent
DT = 0.05
STOPPED = 3                                            # exit code of a drive that somebody stopped: it never took place
UNLOCK_BY = 90.0                                       # s for the programs to come up and Start to be accepted
PRESS_EVERY = 1.5                                      # s; hand_drive counts presses under 1 s apart as one
WAIT = 0.15                                            # s an ordinary program may have to wait for the computer (canary.py)
PAUSE, PAUSES = 0.2, 2.0                               # s the simulation may fall behind at once, and in all: 0.3 s without /odom locks the cart

STARTED_BY = 35.0                                      # s; route_feed gives up 40 s after it came up, so a slower start is a trip lost before it began
BESIDE = 0.15                                          # m the cart needs on each side of it to pass a thing
TOO_LATE = 10                                          # times Nav2 may say that a loop ran late or a cloud came old. With room to spare it never does


@dataclass
class Clock:
    """Keeps the simulation in step with the real time the programs live in."""
    began: float = field(default_factory=time.monotonic)
    ticks: int = 0
    behind: float = 0.0                                # s lost in all
    worst: float = 0.0

    def wait(self) -> None:
        self.ticks += 1
        ahead = self.began + self.ticks * DT - time.monotonic()
        if ahead > 0:
            time.sleep(ahead)
        elif ahead < -.1:                              # cannot be caught up: the world stood still for that long
            self.behind, self.worst, self.began = self.behind - ahead, max(self.worst, -ahead), self.began - ahead


class Drive:
    def __init__(self, trip: dict, repo: Path, folder: Path):
        self.trip, self.folder = trip, folder
        params = yaml.safe_load((repo / "params" / "cart.yaml").read_text(encoding="utf-8"))
        self.campus = Campus(trip)
        line, f, start = self.campus.line, params["footprint"], trip["start"]
        x, y, h = line.at(trip["from_m"])
        self.told = (x, y, h)
        pose = (x + start["x_m"], y + start["y_m"], h + math.radians(start["turned_deg"]))
        lips = [Lip(q.x, q.y, q.heading, q.height, q.left, q.right) for q in self.campus.steps]
        self.body = Body(params, Traits(**trip["cart"]), lips, *pose)
        self.people = People(trip["people"], self.campus, (f["x_min"], f["x_max"], f["half_width"]), pose)
        self.sensors = Sensors(params, trip["sensors"], self.campus, self.people, trip["seed"])
        self.gps, self.referee = Gps(trip["gps"], trip["seed"]), Referee(self.campus, self.people, params, trip["to_m"])
        self.shoves = [dict(q) for q in trip["shoves"]]
        self.dead = [dict(q, since=None) for q in trip["sensors"]["dead"]]
        self.node, self.clock = CartNode(), Clock()
        self.s, self.t, self.driven = trip["from_m"], 0.0, 0.0    # metres along the route (never back), s since the route was given, m
        self.going, self.presses, self.pressed_at = False, 0, -math.inf
        self.parts: list[np.ndarray] = []
        self.events: list[list] = []
        self.said: dict[str, str] = {}
        self.strangers: list[str] = []
        self.killed = ""                                # a program under test that somebody ended from outside
        self.needs = 2 * (f["half_width"] + BESIDE)
        self.woke, self.route_at = time.monotonic(), math.inf                        # when the route was given, by the steady clock
        self.late: dict[str, int] = {}                 # what Nav2 had said of being late before the trip began
        self.wheel_z = self.sensors.stand(*pose, (0.0, 0.0), 0.0, 0.0)
        self.track = (folder / "track.jsonl").open("w", encoding="utf-8")

    def note(self, what: str, **more) -> None:
        self.events.append([round(self.t, 2), round(self.s, 1), what, more])

    # ---- one tick of the world
    def tick(self, k: int) -> None:
        b, n, now = self.body, self.node, k * DT
        before = b.x, b.y
        if self.going:
            self._shove(now)
        b.step(now, n.command())
        self.driven += math.dist(before, (b.x, b.y))
        self._where()
        if self.going:
            self.people.step((b.x, b.y, b.heading), self.s)
        self.wheel_z = self.sensors.stand(b.x, b.y, b.heading, b.leaning(), b.v, now)
        self._sense(k)
        for at, what, more in b.events:
            self.note(what, **{q: v for q, v in more.items() if not isinstance(v, dict)}, clock=round(at, 2))
        b.events.clear()

    def _where(self) -> None:
        s, _ = self.campus.line.nearest(self.body.x, self.body.y)
        if s < self.s + 3:                              # the route comes near itself nowhere, but a cart far off could be nearest to a later part
            self.s = max(self.s, s)

    def _shove(self, now: float) -> None:
        for q in [q for q in self.shoves if self.s >= q["at_m"]]:
            self.shoves.remove(q)
            self.body.shove(Shove(now + DT, q["force_n"], q["seconds"], q["height_m"], math.radians(q["direction_deg"])))

    def _alive(self, sensor: str) -> bool:
        for q in self.dead:
            if q["since"] is None and self.going and self.s >= q["at_m"]:
                q["since"] = self.t
                self.note("a sensor went silent", sensor=q["sensor"])
            if q["sensor"] == sensor and q["since"] is not None and self.t - q["since"] < q["seconds"]:
                return False
        return True

    def _sense(self, k: int) -> None:
        q, n = self.sensors, self.node
        v, w = q.wheels_and_gyro(self.body.wheel_v, self.body.w)
        if self._alive("odom"):
            n.say_odom(q.odom, v, w)
        if k % 2 and self._alive("imu"):
            n.say_level(*q.level())
        if k % 4 == 1:
            fix = self.gps.fix(self.t, self.s if self.going else -1.0, q.at + q.rotation @ q.antenna, self.campus.cast)
            if fix is not None and self._alive("gps"):
                n.say_gps(fix)
            self._changed("gps", self.gps.word)
        self.parts.append(q.l2())
        if len(self.parts) == 4:
            if self._alive("l2"):
                n.say_cloud(self.parts, DT)
            self.parts = []
        if k % 2 and self._alive("c1"):
            n.say_scan(q.c1(), q.c1_step)
        for side, ranges in enumerate(q.tof()):
            if self._alive(("curb left", "curb right")[side]):
                n.say_tof(ranges, side)

    def _changed(self, name: str, word: str) -> None:
        if self.said.get(name) != word:
            self.said[name] = word
            self.note(name, says=word)

    def _write(self) -> None:
        b, n, r = self.body, self.node, self.referee
        self.track.write(json.dumps([round(self.t, 1), round(self.s, 2), round(b.x, 2), round(b.y, 2), round(b.heading, 3), round(b.v, 2), round(b.w, 2),
                                     [round(q, 2) for q in n.asked], n.words["safety"].split(" inch")[0], n.words["position"], n.words["mission"], self.gps.word,
                                     round(r.error, 2), round(min(g for g, _ in self.people.gaps()), 2), self.people.ahead()]) + "\n")

    # ---- before the trip: somebody presses Start, once
    def _get_ready(self, stack: Stack) -> bool:
        """Sensors on, programs up, walk map out, Start pressed. False: Start was never accepted"""
        heard, up = 0.0, False
        for k in range(int(UNLOCK_BY / DT)):
            self.tick(k)
            if k == 40:
                self.node.say_walk(self.campus, self.trip["walk"]["map_off_m"])
            word = self.node.words["safety"]
            heard = heard + DT if word and not word.startswith(("no-data", "clock")) else 0.0
            now = time.monotonic()
            if not self.node.locked:
                self.note("autonomy unlocked", presses=self.presses)
                return True
            up = up or k % 10 == 0 and stack.up()
            if up and heard > 1.0 and now - self.pressed_at > PRESS_EVERY:
                self.node.start.publish(Empty())
                self.presses, self.pressed_at = self.presses + 1, now
            if k % 40 == 0 and self._program_ended(stack):
                return False
            self.clock.wait()
        return False

    def run(self, stack: Stack, started) -> None:
        """The whole drive; `started` is called when the programs are up, so that the next drive may start its own"""
        if not self._get_ready(stack):
            why = self.node.words["safety"].split(" ")[0] if stack.up() else "Nav2 did not come up"
            self.referee.end = self.referee.end or {"kind": "fail", "what": "never started", "why": why}
            return
        started()
        self.node.say_route(self.campus.line, self.trip["from_m"], self.trip["to_m"], self.trip["walk"]["map_off_m"])
        self.going, k = True, self.clock.ticks
        self.late, self.route_at = stack.late(), time.monotonic()
        self.clock.behind = self.clock.worst = 0.0        # while a dozen programs start, the simulation may lag: nothing moves yet
        while self.referee.end is None:
            self.t += DT
            self.tick(k)
            self._judge()
            if k % 4 == 0:
                self._write()
            if k % 20 == 0:
                self._program_ended(stack)
                self.strangers = self.strangers or self.node.strangers()
            k += 1
            self.clock.wait()
        self._write()

    def _program_ended(self, stack: Stack) -> bool:
        gone = stack.ended()
        for name, killed in gone:
            self.note("a program ended", name=name)
            if killed and not self.referee.end:
                self.killed = name
            self.referee.end = self.referee.end or {"kind": "fail", "what": "a program died", "why": name}
        return bool(gone)

    def _judge(self) -> None:
        b, n, q = self.body, self.node, self.sensors
        c, s = math.cos(b.heading), math.sin(b.heading)
        wheels = np.c_[b.x + c * q.wheels[:, 0] - s * q.wheels[:, 1], b.y + s * q.wheels[:, 0] + c * q.wheels[:, 1]]
        self._changed("mission", n.words["mission"])
        self._changed("position", n.words["position"])
        self._changed("safety", n.words["safety"].split(" ")[0])
        self.referee.watch(Seen(self.t, (b.x, b.y, b.heading), b.v, b.w, self.s, self.campus.heights.at(wheels[:, 0], wheels[:, 1]), wheels, b.tipped,
                                n.believed, n.words["position"], n.words["mission"], n.locked))

    def _spoiled(self, wait: float) -> str | None:
        """What the exam or the computer did to this drive"""
        c = self.clock
        if self.killed:
            return f"somebody ended {self.killed}"
        if self.strangers:
            return f"another drive spoke on {self.strangers}"
        if self.going and (c.behind > PAUSES or c.worst > PAUSE):
            return f"the simulation fell {c.behind:.1f} s behind, {c.worst:.1f} s at once"
        return f"the computer was too busy: a program waited {wait:.2f} s" if self.going and wait > WAIT else None

    def _doubtful(self, late: dict[str, int]) -> str | None:
        """What a busy computer can do as well as the cart: worth a second drive, alone, and that one counts"""
        end = self.referee.end or {}
        if not self.going or self.route_at - self.woke > STARTED_BY:
            return f"doubtful, driven again: {end.get('what')} after a slow start"
        if sum(late.values()) > TOO_LATE:
            return f"doubtful, driven again: {late}"
        silent = [e[3]["says"] for e in self.events[-20:] if e[2] == "safety" and e[3]["says"].startswith("no-data")]
        if end.get("what") == "locked itself and needs Start" and silent and not self.dead:
            return f"doubtful, driven again: {silent[-1]}, and the exam had silenced nothing"
        return None

    def result(self, stack: Stack, crashed: str | None, alone: bool) -> dict:
        """alone: this is a second drive, with nothing beside it; what was in doubt the first time counts now"""
        r, wait = self.referee, stack.longest_wait(self.route_at)
        late = {k: v - self.late.get(k, 0) for k, v in stack.late().items()}
        if any(q["sensor"] == "l2" for q in self.dead):
            late[OLD_CLOUDS] = 0                         # the trip itself holds the clouds back
        fault = crashed or self._spoiled(wait) or (None if alone else self._doubtful(late))
        return {"harness_fault": fault, "end": r.end, "t": round(self.t, 1), "s": round(self.s, 1), "driven_m": round(self.driven, 1), "presses": self.presses,
                "closest_person_m": round(r.close, 2), "behind_s": round(self.clock.behind, 2), "late": late, "longest_wait_s": min(wait, 999.0), "notes": r.notes,
                "free_beside_things_m": [round(self.campus.free_beside(q), 2) for q in self.campus.things], "needs_m": round(self.needs, 2), "events": self.events}


def one(trip: dict, repo: Path, folder: Path, alone: bool) -> dict:
    """Drives the trip and returns its result. A fault of the exam itself is named as one, never as a failed trip."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "trip.json").write_text(json.dumps(trip), encoding="utf-8")
    install = built(repo)
    with contextlib.suppress(PermissionError):         # on a cart the sensors do not wait for the computer that listens to them
        os.nice(-10)
    rclpy.init()
    d = Drive(trip, repo, folder)
    executor, alive = SingleThreadedExecutor(), threading.Event()
    executor.add_node(d.node)
    listener = threading.Thread(target=lambda: [executor.spin_once(timeout_sec=.05) for _ in iter(alive.is_set, True)], daemon=True)
    listener.start()
    turn = (CACHE / "starting.lock").open("w")           # a dozen programs that start disturb the drives beside them: one drive at a time
    fcntl.flock(turn, fcntl.LOCK_EX)
    stack, crashed = Stack(install, HERE / "saved_map.npz", d.told, folder), None
    d.clock, d.woke = Clock(), time.monotonic()
    try:
        d.run(stack, turn.close)
    except Exception:  # noqa: BLE001 - whatever breaks here is a fault of the exam and has to be told as one
        crashed = traceback.format_exc()
    finally:
        stack.stop()
        turn.close()
        alive.set()
        listener.join(2)
        d.track.close()
    if crashed and not rclpy.ok():                      # somebody stopped the run: this drive never took place
        os._exit(STOPPED)
    result = d.result(stack, crashed, alone)
    (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return result


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--trip", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--repo", type=Path, default=HERE.parent)
    a.add_argument("--alone", action="store_true", help="a second drive with nothing beside it")
    args = a.parse_args()
    r = one(json.loads(args.trip.read_text(encoding="utf-8")), args.repo.resolve(), args.out, args.alone)
    print(json.dumps({k: r[k] for k in ("harness_fault", "end", "t", "s", "presses")}), flush=True)
    os._exit(0)                                        # rclpy can hang on the way out; everything is written


if __name__ == "__main__":
    main()
