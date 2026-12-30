"""The one page of tools/drive_loop: what failed, how often, what changed since last time, what to do next. Text only; loop.py does the counting."""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "exam"))
import report

TRIPS, STRETCHES, CASES, CART = "trips", "stretches", "cases", "drives of the cart"       # what a run is made of; only like is compared with like
CHANCE = 0.05                                          # less likely than this by luck alone, and it is called a change
MOST = 10                                              # rows of a table; the rest is counted in one line
NAMES = {"lip": "slab edge", "stopped for a drop": "stopped for a drop it reported"}      # in plainer words
NEXT = {                                               # where a person or an agent looks first. Nothing here was tried
    "lip": "The walk's edges (tools/campus_walk/) and the casters; then how the cart steers over an edge",
    "lost its place: changed view": "`cart_navigation/position.py`: when to stop trusting a view with moved cars in it",
    "lost its place: GPS lied": "`cart_navigation/position.py`: a fix that claims centimetres and parts from the wheels",
    "lost its place: GPS gap": "`cart_navigation/position.py`: driving on without GPS, and taking it back",
    "lost its place: GPS was fine": "The position program's own words in that drive's recording",
    "no way through": "`cart_navigation/config/nav2_cart.yaml` and route_feed: why no way was found where there was room",
    "shove": "Not the program: weight, width, and whoever pushed",
    "stopped for nothing": "The stop programs in `cart_perception/`: what they took for a drop or a thing",
    "the log shows no trouble": "Ask whoever took it: nothing in the log says why",
    "a program gave up": "Nav2 and route_feed: their last words in the recording",
    "the wheels did not turn": "The stop button, the motor driver and its fuse, before any program",
    "stopped for a drop": "Look at the place: a step there, or nothing? Then the curb sensors",
}


def choose(n: int, k: int) -> float:
    return math.comb(n, k) if 0 <= k <= n else 0


def by_luck_paired(better: int, worse: int) -> float:
    """How likely such a split, or a more lopsided one, is if nothing had changed: the exact sign test (McNemar)"""
    n = better + worse
    return min(1.0, 2 * sum(choose(n, k) for k in range(min(better, worse) + 1)) / 2**n) if n else 1.0


def by_luck_apart(a: int, n: int, b: int, m: int) -> float:
    """The same for a of n against b of m other drives: Fisher's exact test"""
    total, most = a + b, choose(n + m, a + b)
    chance = [choose(n, k) * choose(m, total - k) / most for k in range(total + 1)]
    return min(1.0, sum(p for p in chance if p <= chance[a] * (1 + 1e-9)))


def paired(now: dict, then: dict) -> list[str]:
    """The drives that both times were the same trip: the same seed over the same stretch"""
    return [n for n, d in now["each"].items() if d["piece"] and n in then["each"] and then["each"][n]["piece"] == d["piece"]]


def _lost(d: dict, names: list[str]) -> set[str]:
    return {n for n in names if d["each"][n]["cause"]}


def _dangerous(d: dict, names: list[str]) -> int:
    return sum(d["each"][n]["end"]["kind"] == "danger" for n in names)


def _causes(d: dict, names: list[str]) -> Counter:
    return Counter(d["each"][n]["cause"][0] for n in names if d["each"][n]["cause"])


def verdict(p: float, fewer: bool) -> str:
    return ("fewer" if fewer else "more") + " than luck explains" if p < CHANCE else "could be luck"


def _others(now: dict, then: dict) -> list[str]:
    """Drives of other trips, or of another day: only the shares can be compared"""
    n, m = now["drives"], then["drives"]
    p, fewer = by_luck_apart(now["lost"], n, then["lost"], m), now["lost"] / n < then["lost"] / m
    return [f"other {'trips' if now['sort'] != CART else 'drives'}: {report.told(then['lost'], m)} of 100 lost then, {report.told(now['lost'], n)} now: **{verdict(p, fewer)}**. "
            f"Dangerous: {then['dangerous']} of {m} then, {now['dangerous']} of {n} now."]


def _same(now: dict, then: dict, both: list[str]) -> list[str]:
    """The same trips twice: which were saved and which were newly lost"""
    a, b = _lost(then, both), _lost(now, both)
    p = by_luck_paired(len(a - b), len(b - a))
    was, are = _dangerous(then, both), _dangerous(now, both)
    out = [f"the same {len(both)} trips: lost {len(a)} then, {len(b)} now. {len(a - b)} saved, {len(b - a)} newly lost: "
           f"**{'the same ones' if a == b else verdict(p, len(b) < len(a))}**. Dangerous: {was} then, {are} now{', **more**' if are > was else ''}."]
    other = sum(now["each"][n]["given"] != then["each"][n]["given"] for n in both)
    return out + ([f"What happens on them was not the same: {other} of the {len(both)} were set differently, so this is not the code's doing alone."] if other else [])


def changed(now: dict, name: str, then: dict) -> list[str]:
    if now["sort"] != then["sort"]:
        return [f"`{name}` holds {then['sort']} and this holds {now['sort']}: the two cannot be compared."]
    if now["exam"] != then["exam"]:
        return [f"`{name}` was driven with another version of the exam: the two cannot be compared."]
    both = paired(now, then)
    same = bool(both) and len(both) >= .5 * now["drives"]
    lines = _same(now, then, both) if same else _others(now, then)
    was, are = (_causes(then, both), _causes(now, both)) if same else (Counter(dict(then["causes"])), Counter(dict(now["causes"])))
    moved = sorted(((g, was[g], are[g]) for g in {**are, **was} if was[g] != are[g]), key=lambda q: -abs(q[1] - q[2]))
    of = ("", "") if same else (f" of {then['drives']}", f" of {now['drives']}")
    out = [f"Against `{name}` (code `{then['code'] or 'not said'}`), {lines[0]}", *lines[1:], *(f"- {NAMES.get(g, g)}: {x}{of[0]} then, {y}{of[1]} now" for g, x, y in moved[:MOST])]
    return out + ([f"- and {len(moved) - MOST} more causes"] if len(moved) > MOST else [])


def _where(places: list[float]) -> str:
    known = sorted(p for p in places if p is not None)
    if not known:
        return "not known"
    return f"{known[0]:.0f} m" if known[-1] - known[0] < 1 else f"{known[0]:.0f} to {known[-1]:.0f} m, half of them by {known[len(known) // 2]:.0f} m"


def failed(now: dict) -> list[str]:
    rows = ["| Why | Lost | Dangerous | Where on the route | Drives |", "|---|---|---|---|---|"]
    for group, k in now["causes"][:MOST]:
        mine = {n: d for n, d in now["each"].items() if d["cause"] and d["cause"][0] == group}
        names = list(mine)
        rows.append(f"| {NAMES.get(group, group)} | {k} | {_dangerous(now, names)} | {_where([d['end']['at_m'] for d in mine.values()])} | "
                    f"{', '.join(names[:4])}{f' and {len(names) - 4} more' if len(names) > 4 else ''} |")
    rest = sum(k for _, k in now["causes"][MOST:])
    return rows + ([f"| others | {rest} | | | |"] if rest else [])


def trust(now: dict) -> list[str]:
    """How far the cart's own log goes, by the drives whose truth is known"""
    out = []
    if now["sort"] == CART:
        out.append("The causes are what the cart's own log shows. Where two look alike to the cart, summary.json names both (`maybe`). It cannot know by itself that it touched somebody "
                   "or left the walk: that is here only if the person beside it wrote it down.")
    for full, words in ((True, "From the cart's own recording alone, all that a real drive will have"), (False, "From the exam's track alone, which lacks the wheels, the place and the GPS metres of a real recording")):
        seen = Counter(d["own"]["agrees"] for d in now["each"].values() if d["own"]["agrees"] and d["own"]["full"] == full)
        if seen:
            out.append(f"{words}: {seen['same']} of {seen.total()} named right, {seen['open']} narrowed down to two or three causes, {seen['wrong']} wrong.")
    if any(d["own"]["agrees"] for d in now["each"].values()):
        out.insert(0, "The causes above come from the exam, which knows the truth.")
    if now["unseen"]:
        out.append("Not every recording holds everything. " + "; ".join(now["unseen"]) + ".")
    if now["sort"] in (STRETCHES, CASES):
        out.append(f"These are {now['sort']} that somebody picked, not trips as they come: the share that is lost says nothing about a day on campus.")
    if now["apart"]:
        arrived = sum(what == "arrived" for what in now["apart"].values())
        out.append(f"Counted apart, because somebody picked them: {len(now['apart'])} other drives, {arrived} arrived. summary.json names them.")
    if now.get("counted_before"):
        out.append(f"Left out, because an earlier page counted them: {now['counted_before']}.")
    if now.get("told_later"):
        out.append(f"**Somebody wrote down a danger after the page was made, so that page is wrong: score it again.** {'; '.join(now['told_later'])}.")
    if now["parts"]:
        out.append(f"Counted once: {now['parts']} trips that lie in two recordings, because the recorder was started again on the way.")
    if now["no_verdict"]:
        out.append(f"**No verdict on {len(now['no_verdict'])}, not driven yet or spoiled by the computer, and not counted**: {', '.join(now['no_verdict'][:6])}{' ...' if len(now['no_verdict']) > 6 else ''}.")
    return out


def text(now: dict, last: tuple[str, dict] | None, cases: int) -> str:
    top = now["causes"][0] if now["causes"] else None
    kind = "**Drives of the real cart.**" if now["sort"] == CART else "**Simulation only.**"
    share = "" if now["sort"] in (STRETCHES, CASES) else f" Lost per 100: {report.told(now['lost'], now['drives'])}, the range in which the true number lies in 95 of 100 cases."
    out = [f"# {now['lost']} of {now['drives']} {now['sort']} lost, {now['dangerous']} dangerous", "", f"{kind}{share} Code: `{now['code'] or 'not said'}`.", ""]
    if now["differs"]:
        out += ["**Not the frozen exam:** " + "; ".join(now["differs"]) + ".", ""]
    if top:
        out += ["## What failed", "", *failed(now), ""]
    out += ["## What changed since last time", "", *(changed(now, *last) if last else ["Nothing to compare with: no earlier page of this sort beside this one."]), ""]
    if top:
        out += ["## What to look at next", "", f"1. **{NAMES.get(top[0], top[0])}**, {top[1]} of the {now['lost']}. {NEXT.get(top[0], 'Read the recordings of these drives')}."]
        if cases:
            out.append(f"2. Cases to try, in `found.json`: {cases}. Drive them three times (`live.sh --cases`); `candidates.py keep` takes those that fail again.")
        without: list[str] = [str(NAMES.get(g, g)) for g in now.get("no_case", [])]
        if without:
            out += ["", f"No case for: {', '.join(without)}. The log does not hold enough to build one."]
        out += ["", "These are proposals. Nothing was changed.", ""]
    return "\n".join([*out, "## How far to trust this", "", *(line for part in trust(now) for line in (part, ""))][:-1]) + "\n"
