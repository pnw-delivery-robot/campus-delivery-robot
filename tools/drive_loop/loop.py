"""Scores drives, names why the lost ones were lost, says what changed since last time, and offers the failures as cases for the simulator, where the log is enough for one.
It proposes; it changes no code and no list by itself.

    bash tools/drive_loop/loop.sh ~/exam-runs/main --out ~/drive-loop/main           # a run of the trip exam
    python tools/drive_loop/loop.py cart_logs --out ~/drive-loop/jan-20              # the cart's own recordings (tools/read_log.py --from copies them)
    bash tools/drive_loop/loop.sh RUN --out DIR --since ~/drive-loop/main          # compare with that one; if not given, the newest of its sort beside DIR

Writes into DIR: page.md (one page: read this), summary.json (for the next comparison), small/ (one small log per drive), found.json (cases to try, for live.sh).
Needs numpy, scipy, pyyaml and mcap-ros2-support; without them loop.py says what to install. A run of the exam goes through loop.sh, because the exact
cases of simulated drives need the exam's environment (or --no-cases).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import candidates
import from_cart
import from_exam
import judge
import page
import where
import small_log as sl
from page import CART, CASES, STRETCHES, TRIPS

sys.path.insert(0, str(where.EXAM))
import causes_after
import report


WHOLE = 0.9                                            # of the route: less is a stretch of a trip


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def recorded(folder: Path, code: str) -> dict | None:
    """The small log of the cart's own recording of a simulated drive, the longest if the recorder was started again on the way"""
    logs = folder / "cart_logs"
    found = [d for run in sorted(logs.iterdir()) if run.is_dir() for d in from_cart.small(run, folder.name, "simulation", code)] if logs.exists() else []
    return max(found, key=lambda d: len(d["rows"]), default=None)


def simulated(folder: Path, code: str) -> dict | None:
    """One drive of an exam run, judged by the exam, with the cart's own reading of it beside that. None: the exam itself spoiled it"""
    given, result = (json.loads((folder / name).read_text(encoding="utf-8")) for name in ("given.json", "result.json"))
    if result["harness_fault"] or not result["end"]:
        return None
    own_log = recorded(folder, code)
    log, end = {**(own_log or from_exam.small(folder, code)), "name": folder.name}, result["end"]
    cause = causes_after.cause(given, result, from_exam.track_of(folder)) if end["kind"] != "pass" else None
    own_end = judge.ending(log)
    own = judge.reading(log, own_end)
    sort = CASES if not folder.name.startswith("trip-") else TRIPS if given["to_m"] - given["from_m"] > WHOLE * where.ROUTE else STRETCHES
    return {"name": folder.name.removesuffix(".again"), "kind": "simulation", "sort": sort, "given": given, "log": log, "folder": folder, "cause": cause,
            "end": {"kind": end["kind"], "what": end["what"], "why": end.get("why", ""), "t": result["t"], "at_m": result["s"]},
            "own": {"end": own_end.what, "group": own.group if own else "", "maybe": list(own.maybe) if own else [], "full": own_log is not None,
                    "agrees": None if not cause else judge.agrees(own, cause.group) if own else "wrong"}}


def real(log: dict) -> dict:
    """One drive of the cart, judged by its own log and by what the person beside it said. A trip whose log ends on the way did not arrive"""
    end = judge.ending(log)
    kind = "fail" if end.kind == "open" else end.kind
    own = judge.reading(log, end)
    return {"name": log["name"], "kind": "cart", "sort": CART, "given": None, "log": log, "folder": None, "cause": own,
            "end": {"kind": kind, "what": end.what, "why": end.why, "t": end.t, "at_m": where.place(log, end.t)},
            "own": {"end": end.what, "group": own.group if own else "", "maybe": list(own.maybe) if own else [], "full": True, "agrees": None}}


def said(run: Path, logs: list[dict]) -> list[dict]:
    """What the person beside the cart wrote into said.json of that recording: {"1": {"dangerous": "touched a person", "t": 40}}; 1 is the first drive in it"""
    file = run / "said.json"
    notes = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    names = {str(k): log for k, log in enumerate(logs, 1)}
    if not isinstance(notes, dict):
        raise SystemExit(f'{file} should look like {{"1": {{"dangerous": "touched a person", "t": 40}}}}')
    if notes.keys() - names.keys():
        raise SystemExit(f"{file} speaks of drive {', '.join(sorted(notes.keys() - names.keys()))}, and that recording holds {len(logs)}: write \"1\" for the first")
    try:
        return [sl.check({**log, "said": notes.get(k, {})}) for k, log in names.items()]
    except ValueError as e:
        raise SystemExit(f"{file}: {e}") from e


def goes_on(first: dict, rest: dict) -> bool:
    """Is `rest` the second part of the trip that `first` began? The recorder was started again on the way: the next number, the same day, the same route"""
    a, b = (re.fullmatch(r"(\d+)_(.*)-\d+", log["name"]) for log in (first, rest))
    if not (a and b and rest["resumed"] and int(b[1]) == int(a[1]) + 1 and a[2] == b[2]):
        return False
    route, same = ({words.split(" of ")[1] for _, what, words in log["events"] if what == "mission" and " of " in words} for log in (first, rest))
    return not (route and same and route.isdisjoint(same))


def joined(logs: list[dict]) -> list[dict]:
    """Two parts of one trip count once: the first part if it was lost there, else the second"""
    out: list[dict] = []
    last = None                                        # the part before this one, whether it counts or not
    for log in logs:
        if last and goes_on(last, log) and judge.ending(out[-1]).kind != "pass":
            if judge.ending(out[-1]).kind == "open":
                out[-1] = {**log, "said": log["said"] or out[-1]["said"]}
        else:
            out.append(log)
        last = log
    return out


def collect(source: Path, code: str) -> tuple[list[dict], dict, list[str]]:
    """-> the drives in a folder, of an exam run or of the cart; what the run says about itself; the names of those without a verdict"""
    results = sorted(source.glob("*/result.json"))
    if results:
        file = source / "about.json"
        about = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        found = {f.parent.name: simulated(f.parent, code or about.get("code_fingerprint", "")) for f in results}
        good = {d["name"]: d for d in found.values() if d}         # sorted: a second drive of a spoiled trip comes after the first and counts
        wanted = {name.removesuffix(".again") for name in found} | set(about.get("trips", []))
        return list(good.values()), about, sorted(wanted - good.keys())
    runs = from_cart.read_log.all_runs(source) or ([source] if from_cart.read_log.log_files(source) else [])
    logs = [log for run in runs for log in said(run, from_cart.small(run, code=code))]
    drives = [real(log) for log in joined(logs)]
    names = Counter(d["name"] for d in drives)
    if any(n > 1 for n in names.values()):
        raise SystemExit(f"two recordings have the same number and day ({', '.join(n for n, k in names.items() if k > 1)}): put one into another folder")
    return drives, {"parts": len(logs) - len(drives)} if len(logs) > len(drives) else {}, []


def offered(drives: list[dict], most: int) -> list[dict]:
    """Cases for lost drives, at most so many for each cause and way of losing: the exact stretch of a simulated trip, or what a real log is enough for"""
    out: list[dict] = []
    alike: Counter = Counter()
    for d in drives:
        if d["cause"] is None or d["sort"] == CASES:   # a case that somebody set is one already
            continue
        way = (d["cause"].group, candidates.shape(d["cause"].detail))
        if alike[way] >= most:
            continue
        if d["kind"] == "cart":
            made = candidates.of_cart(d["log"], judge.ending(d["log"]), d["cause"])
        else:
            made = candidates.of_simulation(d["folder"], d["cause"], d["end"]["at_m"])
        if made:
            alike[way] += 1
            out.append(made)
    return out


def unseen(drives: list[dict]) -> list[str]:
    """What these recordings had no word of, and what stays unseen without it"""
    needs = {"/imu": "whether it tipped or was pushed", "/drive/mode": "whether a person took it", "/gps": "a GPS that lies", "/odom": "wheels that turn on the spot"}
    logs = [d["log"] for d in drives if d["own"]["full"]]
    return [f"{sum(topic not in log['heard'] for log in logs)} of {len(logs)} without `{topic}`: {what}" for topic, what in needs.items() if any(topic not in log["heard"] for log in logs)]


def told(d: dict) -> dict:
    """One drive in summary.json"""
    return {"end": d["end"], "cause": list(d["cause"])[:2] if d["cause"] else None, "own": d["own"], "piece": [d["given"][k] for k in ("seed", "from_m", "to_m")] if d["given"] else None,
            "given": fingerprint(json.dumps(d["given"], sort_keys=True))}


def summary(drives: list[dict], about: dict, silent: list[str]) -> dict:
    """What the page is made of. Cases that somebody set are counted apart from trips: they say nothing about how often a trip is lost"""
    sort = next(q for q in (TRIPS, STRETCHES, CART, CASES) if any(d["sort"] == q for d in drives))
    mine, apart = [d for d in drives if d["sort"] == sort], {d["name"]: d["end"]["what"] for d in drives if d["sort"] != sort}
    lost = [d for d in mine if d["cause"] is not None]
    exam = about.get("exam_files")
    return {"sort": sort, "code": mine[0]["log"]["code"], "exam": fingerprint(json.dumps(exam, sort_keys=True)) if exam else "",
            "differs": report.not_the_exam(about) if about.get("exam_seeds") else [], "drives": len(mine), "lost": len(lost), "dangerous": sum(d["end"]["kind"] == "danger" for d in lost),
            "causes": Counter(d["cause"].group for d in lost).most_common(), "apart": apart, "no_verdict": [n for n in silent if n not in apart], "unseen": unseen(mine), "parts": about.get("parts", 0),
            "each": {d["name"]: told(d) for d in mine}}


def before(out: Path, since: Path | None, sort: str) -> tuple[str, dict] | None:
    """The run to compare with: the given one; else the one this folder was compared with already; else the newest of the same sort beside it"""
    if since:
        return since.name, json.loads((since / "summary.json").read_text(encoding="utf-8"))
    beside = pages_beside(out)
    mine = beside.pop(out.resolve().name, None)
    if mine:
        name = mine.get("compared_with")
        return (name, beside[name]) if name in beside else None
    name = max((n for n, q in beside.items() if q.get("sort") == sort), key=lambda n: beside[n].get("made", ""), default=None)
    return (name, beside[name]) if name else None


def pages_beside(out: Path) -> dict[str, dict]:
    return {f.parent.name: json.loads(f.read_text(encoding="utf-8")) for f in out.resolve().parent.glob("*/summary.json")}


def not_yet_counted(drives: list[dict], out: Path, last: tuple[str, dict] | None) -> tuple[list[dict], dict]:
    """The cart's recordings pile up in one folder: what another page has counted is left out here. -> the others; what the page says of those left out"""
    others = {**({last[0]: last[1]} if last else {}), **{name: q for name, q in pages_beside(out).items() if name != out.resolve().name}}
    there = {drive: (name, d["end"]["kind"]) for name, q in others.items() if q.get("sort") == CART for drive, d in q["each"].items()}
    old = [d for d in drives if d["name"] in there]
    if len(old) == len(drives):
        raise SystemExit("every drive in there was counted by an earlier page already: nothing new")
    late = [f"{d['name']}, on `{there[d['name']][0]}`" for d in old if d["end"]["kind"] == "danger" and there[d["name"]][1] != "danger"]
    return [d for d in drives if d["name"] not in there], {"counted_before": len(old), "told_later": late}


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("source", type=Path)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--since", type=Path, metavar="DIR", help="the --out of an earlier time")
    a.add_argument("--code", default="", help="which code drove, for the page")
    a.add_argument("--most", type=int, default=2, help="cases for each cause and way of losing")
    a.add_argument("--no-cases", action="store_true", help="only score")
    args = a.parse_args()
    if importlib.util.find_spec("mcap_ros2") is None:
        raise SystemExit(f"One thing is missing. Run this once:  {sys.executable} -m pip install mcap-ros2-support")
    drives, about, silent = collect(args.source, args.code)
    if not drives:
        raise SystemExit(f"no drive found in {args.source}: it holds neither an exam run nor recordings of the cart with a trip in them")
    if args.out.resolve() == args.source.resolve():
        raise SystemExit("--out has to be another folder than the one with the drives")
    now = summary(drives, about, silent)
    last = before(args.out, args.since, now["sort"])
    if now["sort"] == CART:
        drives, more = not_yet_counted(drives, args.out, last)
        now = {**summary(drives, about, silent), **more}
    now |= {"compared_with": last[0] if last else None, "made": datetime.now(timezone.utc).isoformat()}
    for d in drives:
        sl.write(d["log"], args.out / "small")
    found = args.out / "found.json"
    found.unlink(missing_ok=True)
    (args.out / "summary.json").write_text(json.dumps(now, indent=1), encoding="utf-8")
    (args.out / "page.md").write_text(page.text(now, last, 0), encoding="utf-8")       # it stands even if the cases cannot be made here
    cases = [] if args.no_cases else offered(drives, args.most)
    if cases:
        found.write_text(candidates.as_text({"name": "found", "version": 1, "cases": cases}), encoding="utf-8")
    now["no_case"] = [] if args.no_cases else sorted({d["cause"].group for d in drives if d["cause"] and d["sort"] != CASES} - {c["cause"] for c in cases})
    text = page.text(now, last, len(cases))
    (args.out / "page.md").write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
