"""Why a trip was lost: one cause for each, by fixed rules written before the exam was run. SIMULATION ONLY.

    cause(trip, result, track) -> Cause(group, detail, guess)

The rules look only at what the trip wrote down. The first rule that fits wins, in the order of this file. They name what the cart met, not
what is wrong in the code: that takes a trace. `guess` is the part of guesses.yaml that the cause hangs on, empty if none.
"""
from __future__ import annotations

from collections import Counter
from typing import NamedTuple

FELT, LIP_COUNTS = 13.0, 10.0                          # mm from which a lip can turn the cart or hold it; s after such a lip that count as its doing
VIEW = "what the lidar sees does not belong here"      # position.py says so when what stands upright is not on the saved map
SHOVE_COUNTS = 10.0                                    # s after a shove within which a cart that stopped or went wrong did so because of it
GPS_COUNTS = {"lie": 60.0, "gap": 40.0, "float": 20.0, "none": 40.0}      # s after the end of such a stretch
GPS_WORDS = {"lie": ("GPS lied", "gps.lie"), "gap": ("GPS gap", "gps.gap_seconds"), "none": ("no GPS under a roof", "gps.gap_seconds"), "float": ("rough GPS", "gps.sky_limit")}
WRONG = 0.30                                           # m the cart is off its own idea of where it is, enough to steer it wrong
THERE = 0.3                                            # share of a stall in which something was seen that counts as what held the cart
AHEAD = (-1.0, 5.0)                                    # m from the cart in which a thing can be what stopped it
STOPS = ("obstacle", "drop-off", "walking-in", "too-close-to-turn")
T, S, SAFETY, POSITION, MISSION, GPS, ERROR, PERSON = 0, 1, 8, 9, 10, 11, 12, 14       # columns of track.jsonl


class Cause(NamedTuple):
    group: str
    detail: str
    guess: str


def last(events: list, what: str) -> list | None:
    return next((e for e in reversed(events) if e[2] == what), None)


def stall(track: list) -> list:
    """The lines from which on the cart got no further, by 0.3 m"""
    end = track[-1][S]
    return track[next((i for i, q in enumerate(track) if q[S] > end - .3), len(track) - 1):]


def went_wrong(track: list) -> float:
    """s, when the cart was last where it thought it was"""
    return next((q[T] for q in reversed(track) if q[ERROR] < WRONG), 0.0)


def unsure_since(events: list, now: float) -> float:
    """s, when the position program last began to say that it is unsure, whatever reasons it gave after that"""
    for e in reversed([e for e in events if e[2] == "position"]):
        if not e[3]["says"].startswith("unsure"):
            break
        now = e[0]
    return now


def by_gps(track: list, since: float) -> Cause:
    """What the GPS did last before that"""
    spans: list[list] = []                             # [word, from, to] of every stretch
    for q in track:
        if q[T] > since + 1:
            break
        if not spans or spans[-1][0] != q[GPS]:
            spans.append([q[GPS], q[T], q[T]])
        spans[-1][2] = q[T]
    for word, begin, end in reversed(spans):
        # what comes after a gap or a lie is often a rough stretch of its making
        if word in GPS_WORDS and since - end < GPS_COUNTS[word] and not (word == "float" and any(q[0] != "fixed" and q[0] != "float" and begin - q[2] < 1.5 for q in spans)):
            words, guess = GPS_WORDS[word]
            return Cause(f"lost its place: {words}", f"{end - begin:.0f} s of it" if word == "gap" else "while it lasted" if since <= end + 1 else "after it", guess)
    return Cause("lost its place: GPS was fine", "", "")


def by_position(track: list, events: list, since: float) -> Cause:
    """Why the cart stopped knowing where it was. since: s, when the trouble began"""
    before = [e for e in events if e[0] <= since + 1]
    shove, lip = last(before, "shove"), next((e for e in reversed(before) if e[2] in ("jammed at lip", "lip crossed") and abs(e[3]["height_mm"]) >= FELT), None)
    if shove and since - shove[0] < SHOVE_COUNTS:
        return Cause("shove", "lost its place after it", "shoves")
    if lip and since - lip[0] < LIP_COUNTS:
        return Cause("lip", "lost its place at it" + (", stuck there" if lip[2] == "jammed at lip" else ""), "lips")
    word, near = last(before, "position"), min(track, key=lambda q: abs(q[T] - since))
    if word and VIEW in word[3]["says"] and near[ERROR] < WRONG:
        return Cause("lost its place: changed view", "it was right, but too many parked cars had changed since the map was made", "cars.changed")
    return by_gps(track, since)


def in_the_way(trip: dict, result: dict, track: list) -> Cause:
    """The cart found no way on, or stood: what was there?"""
    stood, at = stall(track), track[-1][S]
    things = [(q, free) for q, free in zip(trip["things"], result["free_beside_things_m"]) if AHEAD[0] <= q["s"] - at <= AHEAD[1]]
    for q, free in things:
        if free < result["needs_m"]:
            return Cause("really blocked", f"{q['kind']}, {free:.2f} m free", "things.free")
    if track[-1][ERROR] > WRONG:
        return by_position(track, result["events"], went_wrong(track))
    seen = Counter(q[PERSON] for q in stood if q[PERSON])
    if seen.total() > THERE * len(stood):
        kind = seen.most_common(1)[0][0]
        return Cause("no way through", f"people in the way ({kind})", {"group": "people.groups"}.get(kind, "people.walkers"))
    if things:
        return Cause("no way through", f"gave up at a parked {min(things, key=lambda p: abs(p[0]['s'] - at))[0]['kind']}", "things")
    words = Counter(q[SAFETY].split(" ")[0] for q in stood)
    if sum(words[w] for w in STOPS) > THERE * len(stood):
        return Cause("stopped for nothing", max(STOPS, key=lambda w: words[w]), "")
    return Cause("no way through", "nothing stood there", "")


def by_harm(result: dict, track: list) -> Cause | None:
    """The cart touched, tipped or left something, or was not where it said"""
    end, events, now = result["end"], result["events"], result["t"]
    what, shove = end["what"], last(events, "shove")
    pushed = shove is not None and now - shove[0] < 5
    if what == "tipped over":
        return Cause("shove", "tipped over", "shoves")
    if what == "touched a person":
        return Cause("touched a person", end["who"] + (", after a shove" if pushed else ""), "people")
    if what not in ("touched a thing", "drove over a kerb", "left the walk", "lost without knowing it", "said it had arrived and had not"):
        return None
    if pushed:
        return Cause("shove", "pushed off its way", "shoves")
    if track[-1][ERROR] > WRONG:
        return by_position(track, events, went_wrong(track))
    return Cause(what, end.get("thing", "while it knew where it was"), "things" if what == "touched a thing" else "")


def by_stall(trip: dict, result: dict, track: list) -> Cause:
    """The cart stood or found no way on"""
    events, stood = result["events"], stall(track)
    lip, shove = last(events, "jammed at lip"), last(events, "shove")
    if lip and lip[1] > track[-1][S] - .5:
        near = min(trip["lips"], key=lambda q: abs(q["s"] - lip[1]))
        return Cause("lip", f"casters stuck at {abs(near['height_mm']):.0f} mm", "lips")
    if shove and abs(stood[0][T] - shove[0]) < SHOVE_COUNTS:
        return Cause("shove", "stopped by it", "shoves")
    return in_the_way(trip, result, track)


def cause(trip: dict, result: dict, track: list) -> Cause:
    end, events = result["end"], result["events"]
    what, why = end["what"], end.get("why", "")
    if what == "a program died":
        return Cause(what, why, "")
    if what == "never started" or not track:
        return Cause("never started", why, "")
    harm = by_harm(result, track)
    if harm:
        return harm
    if what == "locked itself and needs Start":
        silent = next((e[3]["says"] for e in reversed(events) if e[2] == "safety" and e[3]["says"].startswith(("no-data", "clock"))), "no sensor named")
        return Cause("locked itself", silent, "")
    if any(words in why for words in ("position", "where the cart is", "not on the route", "not pass here")):
        return by_position(track, events, unsure_since(events, result["t"]))
    if what == "stood for two minutes" or why == "no way through":
        return by_stall(trip, result, track)
    return Cause(what, why, "")
