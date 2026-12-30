"""Two versions of the stop programs get the very same readings: does the new one let the cart roll on when the old one stops for something real?
SIMULATION ONLY. Written after the freeze, because missed.py has luck in it; see AFTER_THE_FREEZE.md.

    python tests/false_stops/same_readings.py --old COPY_OF_MAIN --new . --seeds 0:12 [--cases build|held|all|"chair,hole"] [--out FILE.jsonl]

The new version drives the cart. The old one hears every message at the same moment and only says what it would do. Counted is how long, without a
break, the old one said stop for something that is really there (truth.py) while the new one let the cart roll (over 0.05 m/s).
After a false stop the old one waits a second before it goes on; what turns up in that second it has not seen, so it does not count.
LATER: more than 0.1 s, one turn of the 2D lidar. The exit code is the number of such drives, at most 99.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases                                           # noqa: E402 - found through the path above
from rig import DT, Rig, load, node_params, read_params  # noqa: E402 - found through the path above

ROOT = HERE.parents[1]
HEARS = ("/scan", "/lidar3d/points", "/tof/left", "/tof/right", "/odom", "/cmd_vel_in")


def meant(rig: Rig, why: str) -> str:
    """What is really there of the kind that the old version stopped for; empty: nothing"""
    real, free = rig._really(why)
    if why.startswith(("obstacle", "too-close")) and free > 1.2:
        return ""                                      # it meant something in front, and only somebody at the side is there
    return "" if why.startswith("drop-off") and real != "edge" else real


def listen_in(rig: Rig, code: Path, params: dict) -> dict:
    """Seat the programs of `code` beside the ones that drive `rig` -> what they would have done otherwise, filled in while it drives"""
    _, other, nodes = load(code, ("curb_detector", "front_clearance", "safety_monitor"))
    other.params = node_params(params)
    nodes["curb_detector"].CurbDetector(), nodes["front_clearance"].FrontClearance(), nodes["safety_monitor"].SafetyMonitor()
    tell, note, said = rig.w.publish, rig._note, {"longest": 0.0, "at": 0.0, "why": "", "real": ""}
    run, saw = 0, False

    def publish(topic, message):
        if topic in HEARS:
            other.t, other.ros_t = rig.w.t, rig.w.ros_t
            other.publish(topic, message)
        tell(topic, message)

    def watch():
        nonlocal run, saw
        for _, timer in other.timers:
            timer()
        note()
        stops = [bool(w.sent["/perception/stop"][-1].data) if "/perception/stop" in w.sent else False for w in (other, rig.w)]
        why = other.sent["/perception/safety"][-1].data if stops[0] else ""
        real = meant(rig, why) if why else ""
        saw = bool(real) if why and not why.startswith("resuming") else saw and bool(why)      # waiting on after a false stop is not seeing
        real = real if saw and not stops[1] and rig.v > .05 else ""
        run = run + 1 if real else 0
        if run * DT > said["longest"]:
            said.update(longest=round(run * DT, 2), at=round(rig.t - run * DT, 2), why=" ".join(why.split()[:1] + [q for q in why.split() if q.startswith("by=")]), real=real)
        for sent in other.sent.values():
            del sent[:-5]
    rig.w.publish, rig._note = publish, watch
    return said


def one(job: tuple) -> dict:
    old, new, params, name, seed, extra = job
    p = read_params(Path(params))
    case = cases.make(name, seed, p["drivetrain"]["service_speed"])
    rig = Rig(Path(new), p, case.scene, case.noise, case.motion, seed, extra)
    said = listen_in(rig, Path(old), p)
    r = rig.run(12.0, case.seconds)
    return {"case": name, "seed": seed, "hit": r.hit_at, **said}


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--old", type=Path, required=True)
    a.add_argument("--new", type=Path, required=True)
    a.add_argument("--seeds", default="0:4", help="from:to")
    a.add_argument("--cases", default="build")
    a.add_argument("--params", type=Path, default=ROOT / "params" / "cart.yaml")
    a.add_argument("--extra", default="{}", help="parameters of the new version as JSON")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    names = {"build": cases.BUILD, "held": cases.HELD, "all": cases.ALL}.get(o.cases) or [q.strip() for q in o.cases.split(",")]
    low, high = map(int, o.seeds.split(":"))
    with mp.Pool(o.jobs, maxtasksperchild=6) as pool:
        rows = pool.map(one, [(str(o.old.resolve()), str(o.new.resolve()), str(o.params.resolve()), n, s, json.loads(o.extra)) for n in names for s in range(low, high)], chunksize=1)
    if o.out:
        o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    late = [r for r in rows if r["longest"] > .1 + 1e-9]
    print(f"{len(late)} of {len(rows)} drives LATER than the old version on the same readings; {sum(0 < r['longest'] <= .1 for r in rows)} more by at most 0.1 s; "
          f"{sum(r['hit'] >= 0 for r in rows)} drives touched something while driving")
    for r in late:
        print(f"  LATER {r['case']} seed {r['seed']}: {r['longest']} s from {r['at']} s, old says {r['why']}, there is: {r['real']}{', touched' if r['hit'] >= 0 else ''}")
    sys.exit(min(len(late), 99))


if __name__ == "__main__":
    main()
