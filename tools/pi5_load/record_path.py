"""Drives one trip of the trip exam with the programs in the loop, and keeps the way the cart went. SIMULATION ONLY.

    python tools/pi5_load/record_path.py --seed 3 --out FOLDER         # as long as the trip takes, on a fast computer. Not on the Pi

The load test plays that trip back: make_recording.py works out again, without ROS, what every sensor said on that way. Only the way is
stored (paths/*.npz, some 200 kB), because the sensors' data of a whole trip is hundreds of MB.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "exam"))
import drive  # noqa: E402 - found through the path above
import trip as t  # noqa: E402 - found through the path above

FIELDS = ("x", "y", "heading", "lean_roll", "lean_pitch", "v", "w", "wheel_v", "going")


class Recorded(drive.Drive):
    """The exam's drive, unchanged, with a line written down for every tick."""

    def __init__(self, *args):
        super().__init__(*args)
        self.way: list[tuple[float, ...]] = []

    def tick(self, k: int) -> None:
        super().tick(k)
        b = self.body
        self.way.append((b.x, b.y, b.heading, *b.leaning(), b.v, b.w, b.wheel_v, float(self.going)))

    def result(self, *args) -> dict:
        np.savez_compressed(self.folder / "path.npz", way=np.round(np.array(self.way, np.float32), 4), trip=json.dumps(self.trip))
        return super().result(*args)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--without", choices=("lips", "shoves", "gaps", "lies", "things", "people"), action="append", default=[])
    args = a.parse_args()
    drive.Drive = Recorded
    plan = t.draw(args.seed)
    for what in args.without:
        plan = t.without(plan, what)
    r = drive.one(plan, REPO, args.out, alone=False)
    print(json.dumps({k: r[k] for k in ("harness_fault", "end", "t", "s", "late")}), flush=True)
    os._exit(0)                                        # rclpy can hang on the way out; everything is written


if __name__ == "__main__":
    main()
