"""Runs the trip exam: every trip in real time, a few side by side. SIMULATION ONLY.

    bash exam/run.sh                                            # the exam: 100 trips, then the author's forced cases, then the report
    bash exam/run.sh --repo ../fix --seeds 7200-7299 --out ~/exam-runs/fix         # another checkout on fresh seeds, with this exam
    bash exam/run.sh --cases exam/cases/attacker_v1.json --out ~/exam-runs/attacks   # a list of cases and nothing else
    bash exam/run.sh --without lies --out ~/exam-runs/no-lies   # the same trips without one kind of trouble: did it cost them?
    bash exam/run.sh --survey survey.json --out ~/exam-runs/survey   # with measured numbers in place of guesses

A run that was broken off goes on where it stopped. A trip that the exam itself spoiled is driven once more, alone, at the end; both
drives are kept and told.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import freeze
import report
import yaml
from drive import STOPPED
from stack import CACHE, built, fingerprint, versions
from trips import cases, drawn

HERE = Path(__file__).parent
DOMAINS = range(20, 95)                                # ROS domains of the drives; every drive on this computer holds its own
LONGEST = 1800                                         # s after which a drive is stopped from outside: a fault of the exam


@contextlib.contextmanager
def own_domain():
    """A ROS domain that no other drive uses, from this run or from another one, and the lock on it. The drive holds the lock as well: a drive that goes
    on after this program was stopped keeps its domain."""
    for n in DOMAINS:
        with (CACHE / f"domain-{n}.lock").open("w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            yield str(n), lock.fileno()
            return
    raise RuntimeError("every ROS domain is taken")


class Stopped(RuntimeError):
    pass


def drive(name: str, trip: dict, repo: Path, folder: Path, alone: bool = False) -> dict:
    """One trip in a process of its own; its result, or what went wrong"""
    done = folder / "result.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    shutil.rmtree(folder, ignore_errors=True)          # a drive that somebody stopped half-way
    folder.mkdir(parents=True)
    given = folder / "given.json"
    given.write_text(json.dumps(trip), encoding="utf-8")
    command = [sys.executable, str(HERE / "drive.py"), "--trip", str(given), "--out", str(folder), "--repo", str(repo), *(["--alone"] if alone else [])]
    with (folder / "exam.log").open("w", encoding="utf-8") as log, own_domain() as (domain, lock):
        env = {**os.environ, "ROS_DOMAIN_ID": domain, "ROS_LOCALHOST_ONLY": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        one = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env, pass_fds=(lock,))
        try:
            if one.wait(LONGEST) in (STOPPED, -signal.SIGINT, -signal.SIGTERM):
                raise Stopped(f"{name} was stopped from outside; the same command goes on from here")
        except subprocess.TimeoutExpired:
            one.terminate()                            # it stops its programs itself
            with contextlib.suppress(subprocess.TimeoutExpired):
                one.wait(30)
            one.kill()
    if not done.exists():
        done.write_text(json.dumps({"harness_fault": "the drive ended without a result", "end": None, "t": 0, "s": 0, "events": []}), encoding="utf-8")
    result = json.loads(done.read_text(encoding="utf-8"))
    print(f"{name}: {result['harness_fault'] or result['end']} after {result['t']} s, {result['s']} m", flush=True)
    return result


def run(trips: dict[str, dict], repo: Path, out: Path, jobs: int) -> None:
    built(repo)
    with ThreadPoolExecutor(jobs) as pool:
        try:
            results = dict(zip(trips, pool.map(lambda item: drive(*item, repo, out / item[0]), trips.items())))
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    for name in [n for n, r in results.items() if r["harness_fault"]]:
        drive(name + " again", trips[name], repo, out / (name + ".again"), alone=True)


def seeds(text: str) -> range:
    first, _, final = text.partition("-")
    return range(int(first), int(final or first) + 1)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds", type=seeds, default=freeze.EXAM_SEEDS)
    a.add_argument("--repo", type=Path, default=HERE.parent, help="the checkout to test")
    a.add_argument("--out", type=Path, default=Path.home() / "exam-runs" / "main")
    a.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 1) * 3 // 4))
    a.add_argument("--cases", type=Path)
    a.add_argument("--without", choices=("lips", "shoves", "gaps", "lies", "things", "people"))
    a.add_argument("--survey", type=Path)
    args = a.parse_args()
    repo, listed = args.repo.resolve(), None
    survey = json.loads(args.survey.read_text(encoding="utf-8")) if args.survey else None
    trips, forced = {} if args.cases else drawn(args.seeds, survey, args.without), {}
    if args.cases or args.seeds == freeze.EXAM_SEEDS and not (survey or args.without):
        listed, forced = cases(args.cases or HERE / "cases" / "forced_v1.json")
    speed = yaml.safe_load((repo / "params" / "cart.yaml").read_text(encoding="utf-8"))["drivetrain"]["service_speed"]
    about = {"differs_from_frozen": freeze.differences(), "same_cart": freeze.same_cart(repo), "code_fingerprint": fingerprint(repo), "service_speed": speed, "versions": versions(),
             "seeds": [args.seeds[0], args.seeds[-1]] if trips else None, "exam_seeds": [freeze.EXAM_SEEDS[0], freeze.EXAM_SEEDS[-1]], "without": args.without,
             "survey": survey and survey.get("date", "undated"), "trips": list(trips), "forced": list(forced), "cases": listed, "exam_files": freeze.files()}
    args.out.mkdir(parents=True, exist_ok=True)
    told = args.out / "about.json"
    if told.exists() and json.loads(told.read_text(encoding="utf-8")) != about:
        raise SystemExit(f"{args.out} holds another run (other code, seeds or exam). Give this one a folder of its own with --out")
    told.write_text(json.dumps(about, indent=1), encoding="utf-8")
    print("\n".join(about["differs_from_frozen"]) or "this is the frozen exam", flush=True)
    run({**trips, **forced}, repo, args.out, args.jobs)
    print(report.write(args.out))


if __name__ == "__main__":
    main()
