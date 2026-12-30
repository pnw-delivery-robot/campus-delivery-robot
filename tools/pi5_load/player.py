"""Plays a recording of a whole trip to the cart's programs, in place of the sensors' drivers, and plants obstacles. SIMULATION ONLY.

    python player.py RECORDING OUT --up FILE        # run.py starts it

Writes OUT/planted.txt: "when what" by the steady clock: 2d or 3d for an obstacle, cloud for every turn of the L2,
asked and answered for a route, and "end why" as its last line.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from pathlib import Path

import numpy as np
import rclpy
import yaml
from nav2_msgs.action import ComputeRoute
from rclpy.action import ActionClient
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import Empty

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "exam"))
from campus import Campus  # noqa: E402 - found through the path above
from cart_node import CartNode  # noqa: E402 - found through the path above
from make_recording import KINDS  # noqa: E402 - found through the path above
from sensors import turn  # noqa: E402 - found through the path above

FASTER = 5.55 / 5                                      # the exam's L2 turns 5 times a second, the maker's 5.55 (params/cart.yaml): the trip is played so much faster
LEVELS = 10                                            # /imu ten times as often as the exam sends it: 100 a second, as params/cart.yaml says
AHEAD, FOR = 0.40, 0.40                                # m from the bumper to a planted obstacle; s it stands there
EVERY = {"2d": 4.1, "3d": 17.3}                        # s between planted obstacles. Nav2 looks at the 3D cloud too, so that one comes seldom
ROUTE_EVERY = 20.0                                     # s between routes asked of the Route Server


class Player(CartNode):
    def __init__(self, recording: Path, out: Path):
        super().__init__()
        about = json.loads((recording / "about.json").read_text(encoding="utf-8"))
        self.told, self.trip, self.standing = about["told"], about["trip"], about["standing"]
        self.index, self.data = np.load(recording / "index.npy"), (recording / "data.bin").open("rb")
        params = yaml.safe_load((REPO / "params" / "cart.yaml").read_text(encoding="utf-8"))
        self.wall_x = params["footprint"]["x_max"] + AHEAD
        self.c1_x, l2 = params["sensors"]["lidar"]["pose"][0], params["sensors"]["lidar3d"]["pose"]
        y, z = (q.ravel() for q in np.meshgrid(np.linspace(-.25, .25, 12), np.linspace(.1, .8, 15)))
        self.wall = ((np.c_[np.full(len(y), self.wall_x), y, z] - l2[:3]) @ turn(*l2[3:])).astype("<f4")      # base_link -> the lidar's own frame
        self.planted = (out / "planted.txt").open("w", encoding="utf-8")
        self.until, self.next = {"2d": 0.0, "3d": 0.0}, {"2d": math.inf, "3d": math.inf}
        self.router, self.route_next = ActionClient(self, ComputeRoute, "compute_route"), math.inf

    def _plant(self, which: str) -> bool:
        """Does an obstacle stand there now? Writes down when a new one is sent for the first time"""
        now = time.monotonic()
        if now >= self.next[which]:
            self.next[which], self.until[which] = now + EVERY[which], now + FOR
            self.planted.write(f"{now:.4f} {which}\n")
        return now < self.until[which]

    def send(self, row) -> None:
        self.data.seek(int(row["at"]) * 4)
        q, kind = np.frombuffer(self.data.read(int(row["many"]) * 4), "<f4"), KINDS[row["kind"]]
        if kind == "odom":
            self.say_odom([float(v) for v in q[:3]], float(q[3]), float(q[4]))
        elif kind == "level":
            self.say_level(float(q[0]), float(q[1]))
        elif kind == "gps":
            self.say_gps((q[:2].astype(float), float(q[2])))
        elif kind == "tof":
            self.say_tof([float(v) for v in q[1:]], int(q[0]))
        elif kind == "scan":
            r = q[1:].astype(float)
            if self._plant("2d"):
                a = -math.pi + np.arange(len(r)) * q[0]
                with np.errstate(divide="ignore"):
                    wall = (self.wall_x - self.c1_x) / np.cos(a)
                r = np.where((np.cos(a) > 0) & (np.abs(wall * np.sin(a)) < .25), np.minimum(r, wall), r)
            self.say_scan(r, float(q[0]))
        else:
            n = int(q[1])
            many, points = q[2:2 + n].astype(int), q[2 + n:].reshape(-1, 3)
            parts = np.split(points, np.cumsum(many)[:-1])
            if self._plant("3d"):
                parts[-1] = np.vstack([parts[-1], self.wall])
            self.planted.write(f"{time.monotonic():.4f} cloud\n")
            self.say_cloud(parts, float(q[0]))

    def ask_route(self) -> None:
        """What Andre's rerouting and a new destination ask of the Route Server"""
        now = time.monotonic()
        if now < self.route_next:
            return
        self.route_next = now + ROUTE_EVERY
        self.planted.write(f"{now:.4f} asked\n")
        goal = ComputeRoute.Goal(use_poses=True, use_start=True)
        goal.start.header.frame_id = goal.goal.header.frame_id = "map"
        for pose, place in ((goal.start.pose, self.told), (goal.goal.pose, self.end)):
            pose.position.x, pose.position.y, pose.orientation.w = place[0], place[1], 1.0
        self.router.send_goal_async(goal).add_done_callback(self._route_taken)

    def _route_taken(self, sent) -> None:
        if sent.result().accepted:
            sent.result().get_result_async().add_done_callback(
                lambda done: self.planted.write(f"{time.monotonic():.4f} answered {len(done.result().result.route.nodes)}\n"))

    # ---- the whole run
    def play(self, rows: np.ndarray, go_on) -> None:
        """Sends rows in their own rhythm for as long as go_on() is true"""
        began, t0 = time.monotonic(), rows["t"][0]
        levels: list[tuple[float, int]] = []
        for i, row in enumerate(rows):
            due = began + (row["t"] - t0) / FASTER
            while levels and levels[0][0] < due:
                self._sleep(levels[0][0])
                self.send(rows[levels.pop(0)[1]])
            self._sleep(due)
            if not go_on():
                return
            self.send(row)
            if KINDS[row["kind"]] == "level":
                levels = [(due + n * .1 / LEVELS / FASTER, i) for n in range(1, LEVELS)]

    @staticmethod
    def _sleep(until: float) -> None:
        left = until - time.monotonic()
        if left > 0:
            time.sleep(left)

    def run(self, up: Path, stop_after: float) -> str:
        campus, deadline, pressed = Campus(self.trip), time.monotonic() + 180, 0.0
        self.end = campus.line.at(self.trip["to_m"])
        standing, trip = self.index[self.index["t"] < 0], self.index[self.index["t"] >= 0]
        said = False

        def waiting() -> bool:
            nonlocal pressed, said
            if not said and self.maps[0].get_subscription_count():
                self.say_walk(campus, self.trip["walk"]["map_off_m"])
                said = True
            word, now = self.words["safety"], time.monotonic()
            if up.exists() and word and not word.startswith(("no-data", "clock")) and now - pressed > 1.5:
                self.start.publish(Empty())            # the person at the pad presses Start
                pressed = now
            return self.locked and now < deadline

        while waiting():
            self.play(standing, waiting)
        if self.locked:
            return f"never started: {self.words['safety'].split(' ')[0]}"
        self.say_route(campus.line, self.trip["from_m"], self.trip["to_m"], self.trip["walk"]["map_off_m"])
        began = time.monotonic()
        self.planted.write(f"{began:.4f} route\n")
        again = began + 3
        self.next, self.route_next = {k: began + 10 + v / 2 for k, v in EVERY.items()}, began + 5

        def going() -> bool:
            nonlocal again
            now = time.monotonic()
            if self.words["mission"].startswith("needs a person") and now > again:      # the cart goes on as recorded, so Nav2 has to as well
                self.say_route(campus.line, self.trip["from_m"], self.trip["to_m"], self.trip["walk"]["map_off_m"])
                again = now + 3
            self.ask_route()
            return time.monotonic() - began < stop_after

        self.play(trip, going)
        return "played"


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("recording", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--up", type=Path, required=True, help="a file that appears when Nav2 is up")
    a.add_argument("--seconds", type=float, default=math.inf)
    args = a.parse_args()
    rclpy.init()
    node, executor = Player(args.recording, args.out), SingleThreadedExecutor()
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    why = node.run(args.up, args.seconds)
    node.planted.write(f"{time.monotonic():.4f} end {why}\n")
    node.planted.close()


if __name__ == "__main__":
    main()
