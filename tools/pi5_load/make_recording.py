"""Works out what every sensor of the cart said on a stored trip, and writes it to files that player.py plays. No ROS runs here. SIMULATION ONLY.

    python tools/pi5_load/make_recording.py paths/whole_trip.npz FOLDER        # once, a few minutes; some 500 MB

The world is the trip exam's: its campus, people, lidars and GPS. The cart is put where it really went on that trip (record_path.py).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "exam"))
import drive  # noqa: E402 - found through the path above

KINDS = ("odom", "level", "gps", "cloud", "scan", "tof")
INDEX = np.dtype([("t", "f8"), ("kind", "i4"), ("at", "i8"), ("many", "i4")])        # s since the route was given; numbers of 4 bytes in data.bin
STANDING = 6.0                                         # s of standing before the route: player.py repeats them until the programs are up


class Paper:
    """Takes the place of the exam's ROS node: writes down what it is told to send."""
    words, locked, believed = {"mission": "", "position": "", "safety": ""}, True, None

    def __init__(self):
        self.t, self.index, self.at, self.file = 0.0, [], 0, None

    def keep(self, kind: str, *numbers) -> None:
        data = np.concatenate([np.ravel(np.asarray(q, "<f4")) for q in numbers])
        self.index.append((self.t, KINDS.index(kind), self.at, len(data)))
        self.at += len(data)
        if self.file is not None:
            self.file.write(data.tobytes())

    def say_odom(self, place, v, w) -> None:
        self.keep("odom", place, [v, w])

    def say_level(self, roll, pitch) -> None:
        self.keep("level", [roll, pitch])

    def say_gps(self, fix) -> None:
        self.keep("gps", fix[0], [fix[1]])

    def say_cloud(self, parts, apart) -> None:
        self.keep("cloud", [apart, len(parts)], [len(p) for p in parts], *parts)

    def say_scan(self, ranges, step) -> None:
        self.keep("scan", [step], ranges)

    def say_tof(self, ranges, side) -> None:
        self.keep("tof", [side], ranges)


class Again(drive.Drive):
    """The exam's drive with the cart led along a stored way."""

    def lead(self, way: np.ndarray, file) -> None:
        self.node.file, b, begun = file, self.body, int(np.argmax(way[:, 8] > 0))
        first = max(0, begun - round(STANDING / drive.DT))
        for k in range(first, len(way)):
            b.x, b.y, b.heading, roll, pitch, b.v, b.w, b.wheel_v, going = (float(q) for q in way[k])
            b.leaning = lambda r=roll, p=pitch: (r, p)
            self.going = going > 0
            self.t += drive.DT * self.going
            self.node.t = (k - begun) * drive.DT
            self._where()
            if self.going:
                self.people.step((b.x, b.y, b.heading), self.s)
            self.wheel_z = self.sensors.stand(b.x, b.y, b.heading, b.leaning(), b.v, k * drive.DT)
            self._sense(k)
            if (k - first) % 2000 == 0:
                print(f"{self.t:5.0f} s, {self.s:5.1f} m", flush=True)


def make(path: Path, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with np.load(path) as f:
        way, plan = f["way"], json.loads(str(f["trip"]))
    drive.CartNode = Paper
    d = Again(plan, REPO, folder)
    with (folder / "data.bin").open("wb") as file:
        d.lead(way, file)
    d.track.close()
    (folder / "track.jsonl").unlink()
    np.save(folder / "index.npy", np.array(d.node.index, INDEX))
    about = {"told": d.told, "trip": plan, "seconds": float(d.node.t), "metres": round(d.s, 1), "standing": STANDING}
    if not all(map(math.isfinite, d.told)):
        raise ValueError("the trip has no start")
    (folder / "about.json").write_text(json.dumps(about), encoding="utf-8")        # last: with it the recording is whole


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("path", type=Path)
    a.add_argument("folder", type=Path)
    args = a.parse_args()
    make(args.path, args.folder)


if __name__ == "__main__":
    main()
