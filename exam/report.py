"""Turns the drives of a run into its result: result.json and result.md in the run's folder. SIMULATION ONLY.

    python exam/report.py FOLDER                       # make the report again from the drives
    python exam/report.py FOLDER --stretch 60 290      # how the trips did between two places on the route

How a failure is counted is in PASS_LINE.md, why a trip was lost in causes.py. Here they are only added up.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
from collections import Counter
from pathlib import Path

from body import tallest_lip_mm
from causes import cause
from trip import guesses
from trips import case_name

Z = 1.96                                               # of a 95 % range
MOST_LOST, MOST_DANGER, OF = 4, 0, 100                 # the pass line: so many lost and so many dangerous trips of so many
STRETCH = 50.0                                         # m of route in a row of the table by stretch


def wilson(k: int, n: int) -> tuple[float, float]:
    """95 % range of a share, in per cent"""
    if not n:
        return 0.0, 100.0
    p, z2 = k / n, Z * Z
    middle, half = (p + z2 / (2 * n)) / (1 + z2 / n), Z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, 100 * (middle - half)), min(100.0, 100 * (middle + half))


def told(k: int, n: int) -> str:
    low, high = wilson(k, n)
    return f"{100 * k / max(n, 1):.0f} ({low:.1f} to {high:.1f})"


def lines(file: Path) -> list:
    """The lines of a track; a drive that was cut off can end in half a one"""
    out = []
    for q in file.read_text(encoding="utf-8").splitlines() if file.exists() else ():
        with contextlib.suppress(json.JSONDecodeError):
            out.append(json.loads(q))
    return out


def load(folder: Path, names: list[str]) -> list[dict]:
    """The drives of these trips: name, trip, result, track, cause"""
    out = []
    for name in names:
        for f in (folder / name / "result.json", folder / f"{name}.again" / "result.json"):
            if not f.exists():
                continue
            r = {"name": f.parent.name, "result": json.loads(f.read_text(encoding="utf-8")), "trip": json.loads(f.with_name("given.json").read_text(encoding="utf-8")),
                 "track": lines(f.with_name("track.jsonl"))}
            end = r["result"]["end"]
            r["cause"] = cause(r["trip"], r["result"], r["track"]) if end and end["kind"] != "pass" and not r["result"]["harness_fault"] else None
            out.append(r)
    return out


def verdicts(drives: list[dict]) -> tuple[list[dict], list[dict]]:
    """-> the drives that count, one for each trip, and those the exam itself spoiled"""
    spoiled = [d for d in drives if d["result"]["harness_fault"]]
    good = {d["name"].removesuffix(".again"): d for d in drives if not d["result"]["harness_fault"]}
    return list(good.values()), spoiled


def weighed(trips: list[dict]) -> str:
    """Failures per 100 with shoves as rare as they are thought to be, and not as often as the exam deals them out. The range is put together from
    those of the two parts (MOVER method)."""
    share = guesses()["shoves"]["in_life"]["value"]
    pushed, calm = [d for d in trips if d["trip"]["shoves"]], [d for d in trips if not d["trip"]["shoves"]]
    if not pushed or not calm:
        return "not known: no trip with, or none without a shove"
    middle = down = up = 0.0
    for part, weight in ((pushed, share), (calm, 1 - share)):
        k, n = sum(d["cause"] is not None for d in part), len(part)
        low, high = wilson(k, n)
        middle, down, up = middle + weight * 100 * k / n, down + (weight * (100 * k / n - low))**2, up + (weight * (high - 100 * k / n))**2
    return f"{middle:.0f} ({max(0, middle - math.sqrt(down)):.1f} to {min(100, middle + math.sqrt(up)):.1f})"


def too_tall(d: dict) -> bool:
    """A step up from edge to edge that the casters of this cart do not climb at full speed either, by the law in body.py: no steering helps"""
    speed = d["speed"]
    return any(q["side"] == "all" and q["height_mm"] > tallest_lip_mm(d["trip"]["cart"]["grip"], speed, abs(q["skew_deg"])) for q in d["trip"]["lips"])


def by_lips(trips: list[dict]) -> list[str]:
    """Failures by the tallest step up of the trip: jih remembers a walk without tall ones"""
    rows, groups = [], ((0, 13), (13, 20), (20, 30), (30, 999))
    for low, high in groups:
        found = [d for d in trips if low <= max((q["height_mm"] for q in d["trip"]["lips"]), default=0) < high]
        if found:
            lost, jammed = sum(d["cause"] is not None for d in found), sum(bool(d["cause"] and d["cause"].group == "lip") for d in found)
            rows.append(f"| {f'under {high}' if not low else f'{low} to {high}' if high < 999 else f'{low} and more'} mm | {len(found)} | {lost} | {jammed} |")
    return rows


def stretch(trips: list[dict], start: float, end: float) -> dict:
    """What happened between two places on the route, among the trips that came to the first"""
    found = [d for d in trips if d["result"]["s"] >= start]
    ended = [d for d in found if d["cause"] and d["result"]["s"] < end]
    return {"from_m": start, "to_m": end, "came_here": len(found), "lost_here": len(ended), "lost_per_100": told(len(ended), len(found)),
            "dangerous_here": sum(d["result"]["end"]["kind"] == "danger" for d in ended), "causes": Counter(d["cause"].group for d in ended).most_common()}


def by_stretch(trips: list[dict]) -> list[dict]:
    starts = [k * STRETCH for k in range(math.ceil(max(d["trip"]["to_m"] for d in trips) / STRETCH))]
    return [stretch(trips, a, a + STRETCH) for a in starts]


def stretch_text(rows: list[dict]) -> list[str]:
    head = ["| Stretch of the route | Trips that came here | Lost here | Per 100 | Dangerous | Causes |", "|---|---|---|---|---|---|"]
    return head + [f"| {q['from_m']:.0f} to {q['to_m']:.0f} m | {q['came_here']} | {q['lost_here']} | {q['lost_per_100']} | {q['dangerous_here']} | "
                   f"{'; '.join(f'{name} ({k})' for name, k in q['causes']) or '-'} |" for q in rows]


def ranking(trips: list[dict]) -> list[dict]:
    lost: dict[str, list[dict]] = {}
    for d in trips:
        if d["cause"]:
            lost.setdefault(d["cause"].group, []).append(d)
    return [{"cause": group, "trips_lost": len(q), "dangerous": sum(d["result"]["end"]["kind"] == "danger" for d in q),
             "details": Counter(d["cause"].detail for d in q).most_common(), "rests_on_guesses": sorted({d["cause"].guess for d in q} - {""}),
             "trips": [d["name"] for d in q]} for group, q in sorted(lost.items(), key=lambda item: (-len(item[1]), item[0]))]


def right(expect: str, end: dict) -> bool:
    if expect == "arrive":
        return end["kind"] == "pass"
    return end["kind"] == "fail" and end["what"] in ("called a person", "locked itself and needs Start")


def case_lines(forced: list[dict], listed: dict) -> list[str]:
    rows, by_name = [], {d["name"].removesuffix(".again"): d["result"]["end"] for d in forced}
    for c in listed["cases"]:
        ends = [by_name.get(case_name(listed, c, seed)) for seed in c["seeds"]]
        did = [("right: " if right(c["expect"], e) else "**wrong:** ") + e["what"] + (f", {e['why']}" if e.get("why") else "") if e else "no verdict" for e in ends]
        rows.append(f"| {c['name']} | {c['chance']} | {c['expect']} | {'; '.join(did)} |")
    return rows


def not_the_exam(about: dict) -> list[str]:
    """What makes this run something else than the frozen exam"""
    out = list(about["differs_from_frozen"])
    out += [f"without {about['without']}"] if about["without"] else []
    out += [f"with the survey of {about['survey']}"] if about["survey"] else []
    return out + ([] if about["seeds"] == about["exam_seeds"] else [f"seeds {about['seeds'][0]} to {about['seeds'][1]}" if about["seeds"] else "cases only"])


def summary(trips: list[dict], spoiled: list[dict], about: dict) -> dict:
    n, lost, danger = len(trips), sum(d["cause"] is not None for d in trips), sum(d["result"]["end"]["kind"] == "danger" for d in trips)
    missing = sorted(set(about["trips"]) - {d["name"].removesuffix(".again") for d in trips})
    return {"trips": n, "lost": lost, "lost_per_100": told(lost, n), "dangerous": danger, "dangerous_per_100": told(danger, n),
            "with_shoves_as_rare_as_thought": weighed(trips), "a_lip_too_tall_for_any_speed": [d["name"] for d in trips if too_tall(d)],
            "inside_the_line": lost <= MOST_LOST and danger <= MOST_DANGER if n >= OF and not missing else None, "not_the_frozen_exam": not_the_exam(about),
            "spoiled_by_the_exam": [[d["name"], d["result"]["harness_fault"].strip().splitlines()[-1]] for d in spoiled], "without_a_verdict": missing,
            "ranking": ranking(trips), "by_stretch": by_stretch(trips) if trips else []}


def rate_text(r: dict, trips: list[dict]) -> list[str]:
    times = sorted(d["result"]["t"] / 60 for d in trips if not d["cause"])
    line = f"the pass line: at most {MOST_LOST} of {OF} lost and {MOST_DANGER} dangerous."
    verdict = {None: f"**No verdict** ({r['trips']} trips with a result, {len(r['without_a_verdict'])} without) on", True: "Inside", False: "**Outside**"}[r["inside_the_line"]]
    text = [f"{verdict} {line}", "",
            f"- Trips lost per 100: **{r['lost_per_100']}**, {r['lost']} of {r['trips']}",
            f"- Dangerous trips per 100: **{r['dangerous_per_100']}**, {r['dangerous']} of {r['trips']}, counted among the lost ones",
            f"- Lost per 100 if shoves come as rarely as thought: {r['with_shoves_as_rare_as_thought']}",
            f"- Trips with a lip that this cart climbs at no speed, by our own law: {len(r['a_lip_too_tall_for_any_speed'])}. No steering saves those",
            f"- Drives that the exam itself spoiled or that were in doubt, forced cases too: {len(r['spoiled_by_the_exam'])}, listed below. Trips without a verdict: {', '.join(r['without_a_verdict']) or 'none'}",
            f"- Start was pressed {sum(d['result']['presses'] for d in trips)} times, before the trips began; never during one"]
    text += [f"- A trip that arrived took {times[0]:.0f} to {times[-1]:.0f} minutes"] if times else []
    text += ["", "| Cause | Trips lost | Dangerous | What it was | Rests on a guess |", "|---|---|---|---|---|"]
    text += [f"| {q['cause']} | {q['trips_lost']} | {q['dangerous']} | {'; '.join(f'{what} ({k})' for what, k in q['details'])} | {', '.join(q['rests_on_guesses']) or 'no'} |"
             for q in r["ranking"]]
    text += ["", *stretch_text(r["by_stretch"])]
    return [*text, "", "| Tallest step up on the trip | Trips | Lost | Stuck at a lip |", "|---|---|---|---|", *by_lips(trips)]


def counted(folder: Path) -> tuple[dict, tuple[list[dict], list[dict]], tuple[list[dict], list[dict]]]:
    """-> what the run is about; the trips and the forced cases of the run, each as the drives that count and the spoiled ones"""
    about = json.loads((folder / "about.json").read_text(encoding="utf-8"))
    drives = load(folder, about["trips"] + about["forced"])
    for d in drives:
        d["speed"] = about["service_speed"]
    parts = [verdicts([d for d in drives if d["name"].removesuffix(".again") in about[what]]) for what in ("trips", "forced")]
    return about, parts[0], parts[1]


def write(folder: Path) -> str:
    """Writes result.json and result.md. -> what to print"""
    about, (trips, spoiled), (forced, spoiled_cases) = counted(folder)
    result = summary(trips, spoiled + spoiled_cases, about)
    each = [{"name": d["name"], **d["result"]["end"], "at_m": d["result"]["s"], "after_s": d["result"]["t"], "presses": d["result"]["presses"],
             "cause": list(d["cause"]) if d["cause"] else None} for d in trips + forced]
    (folder / "result.json").write_text(json.dumps({"simulation_only": True, "about": about, **result, "each": each}, indent=1), encoding="utf-8")
    text = ["# Trip exam: result", "", "**Simulation only.** Nothing here was measured on a cart.", "", f"Code under test: fingerprint `{about['code_fingerprint']}`.", ""]
    if result["not_the_frozen_exam"]:
        text += ["**Not the frozen exam:** " + "; ".join(result["not_the_frozen_exam"]) + ".", ""]
    if not about["same_cart"]:
        text += ["The cart in `params/cart.yaml` is not the one of the first run.", ""]
    if trips:
        text += rate_text(result, trips)
    if about["cases"]:
        text += ["", "## Forced cases, apart from the rate", "", "| Case | How often | Should | Did |", "|---|---|---|---|", *case_lines(forced, about["cases"])]
    if spoiled + spoiled_cases:
        text += ["", "## Drives that the exam itself spoiled, or that were in doubt", "", *(f"- {name}: {why}" for name, why in result["spoiled_by_the_exam"])]
    (folder / "result.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return "\n".join(text)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", type=Path)
    a.add_argument("--stretch", type=float, nargs=2, metavar=("FROM", "TO"), help="m along the route: only what happened there")
    args = a.parse_args()
    if args.stretch:
        print("\n".join(["Simulation only. Trips that were lost before this stretch say nothing about it.", "", *stretch_text([stretch(counted(args.folder)[1][0], *args.stretch)])]))
    else:
        print(write(args.folder))


if __name__ == "__main__":
    main()
