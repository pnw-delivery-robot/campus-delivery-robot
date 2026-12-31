"""Drives the same trips with two checkouts and compares them pair by pair. SIMULATION ONLY.

    EXAM_PROGRAM=pairs.py bash exam/version3/run.sh --before ../main --after ../fix --seeds 8300-8359 --out ~/exam-runs/pairs
    EXAM_PROGRAM=pairs.py bash exam/version3/run.sh --out ~/exam-runs/pairs --read       # what is known so far; drives nothing

Both drives of a trip get the same campus, people, cars, shoves and GPS faults, and start one right after the other, so a computer that slows down slows both. A drive that the
exam itself spoiled is driven again alone, as in the exam. A run that was broken off goes on where it stopped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import causes_after
import report
import run_exam
from causes import ERROR, POSITION
from trips import drawn

ARMS = ("before", "after")
WRONG = 1.0                                            # m: sure of a place that is so far off is the worst way to end


def luck(cured: int, broken: int) -> float:
    """How often chance alone would split the pairs that differ at least so unevenly (exact McNemar test, two-sided)"""
    n = cured + broken
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(cured, broken) + 1)) / 2**n)


def sure_of_a_wrong_place(d: dict) -> bool:
    end = d["track"][-1] if d["track"] else None
    return bool(end and end[ERROR] > WRONG and not str(end[POSITION]).startswith("unsure"))


def read(out: Path) -> tuple[dict[str, dict[str, dict]], list[str]]:
    """Trip -> arm -> its drive, for the trips that both arms have a verdict on; and what the exam itself spoiled, in words"""
    arms, spoiled = {}, []
    for arm in ARMS:
        names = sorted({f.parent.name.removesuffix(".again") for f in (out / arm).glob("*/result.json")})
        good, bad = report.verdicts(report.load(out / arm, names))
        spoiled += [f"{d['name']} {arm}: {d['result']['harness_fault'].strip().splitlines()[-1]}" for d in bad]
        arms[arm] = {d["name"].removesuffix(".again"): d for d in good}
        for d in arms[arm].values():
            d["cause"] = causes_after.cause(d["trip"], d["result"], d["track"]) if d["cause"] else None
    spoiled += [f"{f.parent.name}, taken out" for f in sorted((out / "spoiled").glob("*/result.json"))]
    return {name: {arm: arms[arm][name] for arm in ARMS} for name in sorted(arms["before"].keys() & arms["after"].keys())}, spoiled


def standing(out: Path, pairs: dict, spoiled: list[str]) -> list[str]:
    """What the comparison is about, and what is missing or was spoiled"""
    about = (out / "about.txt").read_text(encoding="utf-8").splitlines() if (out / "about.txt").exists() else []
    planned = [f"trip-{seed}" for line in about if line.startswith("seeds ") for seed in range(int(line.split()[1]), int(line.split()[3]) + 1)]
    missing = [name for name in planned if name not in pairs]
    if not planned:
        return ["**No verdict**: there is no about.txt with a line 'seeds A to B', so nobody can say what was planned and what is missing."]
    said = f"{len(pairs)} of {len(planned)} planned trips have a result on both sides." + (f" **No verdict yet**, missing: {', '.join(missing[:5])}{f' and {len(missing) - 5} more' if len(missing) > 5 else ''}." if missing else "")
    return [*(f"- {line}" for line in about), "", said, "", f"Drives that the exam itself spoiled or that were in doubt, driven again: {len(spoiled)}.", *(f"- {line}" for line in spoiled)]


def in_short(d: dict) -> str:
    c, at = d["cause"], f"{d['result']['s']:.0f} m"
    danger = "DANGEROUS, " if dangerous(d) else ""
    return f"{danger}{c.group}, {c.detail or 'no other sign'} ({at})" if c else "arrived"


def dangerous(d: dict) -> bool:
    return d["result"]["end"]["kind"] == "danger"


def counts(pairs: dict[str, dict[str, dict]]) -> list[str]:
    """How the trips ended with either side, and the causes of the lost ones"""
    n, sides = len(pairs), [[p[arm] for p in pairs.values()] for arm in ARMS]
    told = {"Arrived": lambda d: not d["cause"], "Lost": lambda d: bool(d["cause"]), "Dangerous": dangerous, f"Ended sure of a place more than {WRONG:.0f} m wrong": sure_of_a_wrong_place}
    rows = ["| | Before: trips, and per 100 with the 95 % range | After |", "|---|---|---|"]
    for words, true in told.items():
        rows.append(f"| {words} | {' | '.join(f'{k}: {report.told(k, n)}' for k in (sum(map(true, side)) for side in sides))} |")
    causes = [Counter(d["cause"].group for d in side if d["cause"]) for side in sides]
    return rows + [f"| lost by: {group} | {' | '.join(str(k[group]) for k in causes)} |" for group in sorted(causes[0].keys() | causes[1].keys())]


def table(pairs: dict[str, dict[str, dict]], about: list[str]) -> str:
    cured = [name for name, p in pairs.items() if p["before"]["cause"] and not p["after"]["cause"]]
    broken = [name for name, p in pairs.items() if p["after"]["cause"] and not p["before"]["cause"]]
    new_danger = [name for name, p in pairs.items() if dangerous(p["after"]) and not dangerous(p["before"])]
    each = [f"| {name.removeprefix('trip-')}{' **newly lost**' if name in broken else ''} | {in_short(p['before'])} | {in_short(p['after'])} |" for name, p in pairs.items()]
    return "\n".join(["# The same trips with two versions of the code", "", "**Simulation only.**", "", *about, "", *counts(pairs), "",
                      f"Cured {len(cured)}, newly lost {len(broken)}. Chance alone would split them at least so unevenly {100 * luck(len(cured), len(broken)):.1f} times in 100.",
                      f"Dangerous only after: {', '.join(new_danger) or 'none'}.", "", "| Trip | Before | After |", "|---|---|---|", *each]) + "\n"


def drive(repos: dict[str, Path], trips: dict[str, dict], out: Path, jobs: int) -> None:
    for repo in repos.values():
        run_exam.built(repo)
    todo = [(name, arm) for k, name in enumerate(trips) for arm in (ARMS if k % 2 else ARMS[::-1])]
    with ThreadPoolExecutor(jobs) as pool:
        try:
            results = list(pool.map(lambda q: run_exam.drive(f"{q[0]} {q[1]}", trips[q[0]], repos[q[1]], out / q[1] / q[0]), todo))
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    for (name, arm), r in zip(todo, results):
        if r["harness_fault"]:
            run_exam.drive(f"{name} {arm} again", trips[name], repos[arm], out / arm / f"{name}.again", alone=True)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for arm in ARMS:
        a.add_argument(f"--{arm}", type=Path, help="a checkout")
    a.add_argument("--seeds", type=run_exam.seeds)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--read", action="store_true")
    args = a.parse_args()
    if not args.read:
        if not (args.before and args.after and args.seeds):
            a.error("--before, --after and --seeds are needed, or --read")
        repos = {arm: getattr(args, arm).resolve() for arm in ARMS}
        exam = hashlib.sha256(json.dumps(run_exam.freeze.files(), sort_keys=True).encode()).hexdigest()[:12]
        told = "\n".join([f"exam version {run_exam.freeze.VERSION}: {exam}", *run_exam.freeze.differences(), *(f"{arm}: {run_exam.fingerprint(repo)}" for arm, repo in repos.items()), f"seeds {args.seeds[0]} to {args.seeds[-1]}"])
        args.out.mkdir(parents=True, exist_ok=True)
        about = args.out / "about.txt"
        if about.exists() and about.read_text(encoding="utf-8") != told:
            raise SystemExit(f"{args.out} holds another comparison (other code, seeds or exam)")
        about.write_text(told, encoding="utf-8")
        drive(repos, drawn(args.seeds), args.out, args.jobs)
    pairs, spoiled = read(args.out)
    text = table(pairs, standing(args.out, pairs, spoiled))
    (args.out / "pairs.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
