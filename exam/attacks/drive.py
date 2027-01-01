"""Drives one trip like version 3, and does to it what its field `attack` says. SIMULATION ONLY.

Run by run_exam.py. The programs, the referee, the clock and the way a drive is judged are version 3's.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import drive_3
import numpy as np
from body import Body
from campus import Line
from drive_3 import STOPPED, main

DT = drive_3.DT
SPREAD = 10.0                                          # m over which a bend of the saved map begins and ends, as a mapper would spread it


class Carried(Body):
    """The cart's body, which somebody may pick up. Off the ground its wheels turn as they are told, and the encoders count that."""
    lift: dict | None = None

    def step(self, t, cmd):
        if self.lift is None:
            super().step(t, cmd)
            return
        q = self.lift
        q.setdefault("from", (self.x, self.y, 0.0))
        x, y, done = q["from"]
        done = min(1.0, done + DT / q["seconds"])
        q["from"] = x, y, done
        self._sent.append((t + self.traits.delay, cmd[0], cmd[1]))
        self._motors(t)
        c, s = math.cos(self.heading), math.sin(self.heading)
        self.x, self.y = x + done * (q["ahead_m"] * c - q["left_m"] * s), y + done * (q["ahead_m"] * s + q["left_m"] * c)
        self.v = self.w = self._kick = 0.0
        self.wheel_v, self.wheel_w = self._roll_v, self._roll_w
        self.jammed = None
        self._crossing.clear()
        if done >= 1:
            self.lift = None


class Drive(drive_3.Drive):
    def __init__(self, trip, repo, folder):
        super().__init__(trip, repo, folder)
        self.faults = [dict(q, since=None) for q in trip["attack"]["faults"]]
        self.lifts = [dict(q) for q in trip["attack"]["lifts"]]
        self.stood = 0.0

    def tick(self, k):
        if self.going:
            self._attack()
        super().tick(k)

    def _attack(self) -> None:
        self.stood = self.stood + DT if abs(self.body.v) < .02 else 0.0
        for q in self.faults:
            if q["since"] is None and self.s >= q["at_m"]:
                q["since"] = self.t
                self.note("a sensor began to lie", sensor=q["what"])
        self.sensors.on = {q["what"]: q for q in self.faults if q["since"] is not None and self.t - q["since"] < q["seconds"]}
        for q in [q for q in self.lifts if self.s >= q["at_m"] and self.stood >= q["after_s"]]:
            self.lifts.remove(q)
            self.body.lift = q
            self.note("somebody lifted the cart", ahead_m=q["ahead_m"], left_m=q["left_m"])


def bent(points: np.ndarray, line: Line, bends: list[dict]) -> np.ndarray:
    """The saved map with parts of it drawn beside where they are"""
    out = points.copy()
    s = line.s[line.tree.query(points[:, :2])[1]]
    heading = np.array([line.at(q)[2] for q in np.arange(0, line.length + 1)])[s.astype(int)]
    for q in bends:
        share = np.clip(np.minimum(s - q["from_m"], q["to_m"] - s) / SPREAD, 0, 1)
        out[:, 0] -= share * q["left_m"] * np.sin(heading)
        out[:, 1] += share * q["left_m"] * np.cos(heading)
    return out


class Stack(drive_3.Stack):
    def __init__(self, install: Path, saved_map: Path, start, folder: Path):
        bends = json.loads((folder / "trip.json").read_text(encoding="utf-8"))["attack"]["bends"]
        if bends:
            with np.load(saved_map) as f, np.load(Path(__file__).with_name("campus.npz")) as model:
                points, route = f["points"], json.loads(str(model["things"]))["route"]
            saved_map = folder / "saved_map.npz"
            np.savez_compressed(saved_map, points=bent(points, Line(route), bends))
        super().__init__(install, saved_map, start, folder)


drive_3.Body, drive_3.Drive, drive_3.Stack = Carried, Drive, Stack     # drive_3.one() builds a drive from these


if __name__ == "__main__":
    main()

__all__ = ["STOPPED"]
