"""Drives trips of the exam with the cart's own recorder running beside the programs, as it will on the real cart. SIMULATION ONLY.

    bash tools/drive_loop/live.sh --lost RUN --out DIR                 # the stretches where an exam run lost its trips (exam/quick.py cuts them)
    bash tools/drive_loop/live.sh --arrived RUN --out DIR              # stretches of the trips that arrived
    bash tools/drive_loop/live.sh --cases FILE --out DIR [--times 3]   # a list of cases (exam/cases/FORMAT.md), each so many times

Each drive's folder holds what the exam writes, and cart_logs/ with the recording. The exam's files are used as they are. The recorder is the one of this
checkout, with its topics; the programs under test are those of --repo.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "exam"))
import freeze
import quick
import run_exam
import trips as listed_trips
from stack import built, fingerprint

RECORDER = ROOT / "cart_bringup" / "scripts" / "cart_log.py"
SLOWEST_END = 15                                       # s the recorder may take to close its file


def finished(folder: Path, trip: dict) -> dict | None:
    """The result of a drive that is there already. Another trip under the same name is an error: its result would pass for this one's"""
    given, done = folder / "given.json", folder / "result.json"
    if not done.exists():
        shutil.rmtree(folder, ignore_errors=True)      # broken off half-way: its recording would be read as this drive's
        return None
    if json.loads(given.read_text(encoding="utf-8")) != json.loads(json.dumps(trip)):
        raise SystemExit(f"{folder} holds another trip of that name. Give this run a folder of its own with --out")
    return json.loads(done.read_text(encoding="utf-8"))


def end(program: subprocess.Popen, patience: float) -> None:
    program.send_signal(signal.SIGINT)
    try:
        program.wait(patience)
    except subprocess.TimeoutExpired:
        program.kill()
        program.wait()


def recorded(name: str, trip: dict, repo: Path, folder: Path, alone: bool = False) -> dict:
    """One drive with the recorder on its ROS domain; the exam's result of it. alone: nothing drives beside it, as in run_exam.py"""
    result = finished(folder, trip)
    if result:
        return result
    folder.mkdir(parents=True)
    given, done = folder / "given.json", folder / "result.json"
    given.write_text(json.dumps(trip), encoding="utf-8")
    command = [sys.executable, str(run_exam.HERE / "drive.py"), "--trip", str(given), "--out", str(folder), "--repo", str(repo), *(["--alone"] if alone else [])]
    why, stopped = "the drive ended without a result", False
    with (folder / "exam.log").open("w", encoding="utf-8") as log, run_exam.own_domain() as (domain, lock):
        env = {**os.environ, "ROS_DOMAIN_ID": domain, "ROS_LOCALHOST_ONLY": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        recorder = subprocess.Popen([sys.executable, str(RECORDER), "--folder", str(folder / "cart_logs")], stdout=log, stderr=subprocess.STDOUT, env=env)
        one = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env, pass_fds=(lock,))
        try:
            stopped = one.wait(run_exam.LONGEST) in (run_exam.STOPPED, -signal.SIGINT, -signal.SIGTERM)
        except subprocess.TimeoutExpired:
            why = f"the drive went on for more than {run_exam.LONGEST} s"
        finally:
            for program in (one, recorder):
                if program.poll() is None:
                    end(program, SLOWEST_END)
    if stopped and not done.exists():
        raise SystemExit(f"{name} was stopped from outside; the same command goes on from here")
    if not done.exists():
        done.write_text(json.dumps({"harness_fault": why, "end": None, "t": 0, "s": 0, "events": []}), encoding="utf-8")
    result = json.loads(done.read_text(encoding="utf-8"))
    print(f"{name}: {result['harness_fault'] or result['end']} after {result['t']} s, {result['s']} m", flush=True)
    return result


def same_run(out: Path, repo: Path) -> None:
    """A folder belongs to one version of the code and of the exam"""
    about, told = {"code_fingerprint": fingerprint(repo), "exam_files": freeze.files()}, out / "about.json"
    if told.exists() and json.loads(told.read_text(encoding="utf-8")) != about:
        raise SystemExit(f"{out} holds drives of other code or another exam. Give this run a folder of its own with --out")
    out.mkdir(parents=True, exist_ok=True)
    told.write_text(json.dumps(about, indent=1), encoding="utf-8")


def pieces(run: Path, arrived: bool) -> dict[str, dict]:
    """The stretch of every trip of an exam run that was lost, or of every one that arrived"""
    out = {}
    for f in sorted(run.glob("trip-*/result.json")):
        end = json.loads(f.read_text(encoding="utf-8"))["end"]
        if end and (end["kind"] == "pass") == arrived and not f.parent.name.endswith(".again"):
            out[f.parent.name] = quick.piece(quick.whole(f.parent))
    return out


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--lost", type=Path, metavar="RUN")
    what.add_argument("--arrived", type=Path, metavar="RUN")
    what.add_argument("--cases", type=Path, metavar="FILE")
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--repo", type=Path, default=ROOT, help="the checkout whose programs drive")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--times", type=int, default=1, help="how often each one is driven")
    a.add_argument("--only", nargs="*", help="these names alone")
    args = a.parse_args()
    trips = listed_trips.cases(args.cases)[1] if args.cases else pieces(args.lost or args.arrived, bool(args.arrived))
    todo = [(name if k == 1 else f"{name}.{k}", trip) for k in range(1, args.times + 1) for name, trip in trips.items() if not args.only or name in args.only]
    repo = args.repo.resolve()
    built(repo)
    same_run(args.out, repo)
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda q: recorded(q[0], q[1], repo, args.out / q[0]), todo))
    for (name, trip), r in zip(todo, results):
        if r["harness_fault"]:                         # the computer spoiled it, or could have: once more, alone, and that one counts
            recorded(name + " again", trip, repo, args.out / (name + ".again"), alone=True)


if __name__ == "__main__":
    main()
