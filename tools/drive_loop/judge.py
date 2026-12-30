"""How a drive ended and why, read from its small log alone: from what the cart knew, as it has to be for a real drive.

    ending(log) -> Ending(kind, what, why, t)          by the trip exam's rules, those a cart can check by itself (exam/PASS_LINE.md)
    reading(log) -> Reading(group, detail, maybe)      the cause, under the names of exam/causes_after.py

A simulated drive is judged by the exam itself, which knows the truth; this reading stands beside it, and how often the two agree is how far the reading of
a real drive can be trusted. What a cart cannot know (did it touch somebody, did it leave the walk) has to be told by the person beside it: `said` in the log.
`maybe` holds the other causes that would look the same to the cart. A reading never picks one of them without a reason in the log.
"""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterator
from typing import NamedTuple

import where
import small_log as sl
from small_log import ASKED_V, GPS_X, HEADING, LEAN, WHEELS_V, X

TIPPED = 20.0                                          # degrees; the exam says 30, but no walk leans so far, and a recording may miss the last moment
STOOD_FOR, TOO_LONG, LOCKED_FOR = 120.0, 1200.0, 1.0   # s, as in the exam
UNLOCK_BY = 90.0                                       # s for Start to be accepted, as in the exam
JUST_SILENT = 3.0                                      # s before the lock in which the sensor that caused it fell silent
PUSHED_ALONG = 3.0                                     # s of wheels that turn untold: longer than any stop takes
HELPED = "a person helped"
STOOD_WITHIN = 0.5                                     # m; the exam's 0.3 and the noise of a good GPS fix
JUST_SURE = 5.0                                        # s of "sure" at the very end that do not count, as in causes_after.py
SHARE = 0.3                                            # of the time it stood, for a word of the safety monitor to be what held it, as in causes.py
GPS_COUNTS, ROUGH_COUNTS = 40.0, 20.0                  # s after a gap, and after rough GPS, in which it can still be the reason, as in causes.py
WINDOW, CREEPS, WHEELS_WENT, STAYED = 6.0, 18.0, 0.5, 0.35      # s; s for a GPS that goes astray slowly; m the wheels rolled; share of that which the GPS saw: less and the cart hangs somewhere
LOOK_BACK, SPIN_LOOK = 40.0, 25.0                      # s before the trouble in which a lying GPS, and hanging wheels, are looked for
APART, JUMP = 0.45, 0.45                               # m the GPS went another way than the wheels in that time; m it moved more than the wheels in one row
SHAKEN, SHOVE_COUNTS = 6.0, 10.0                       # degrees of lean beyond any edge that this cart crosses; s after it, as in causes.py
ASTRAY = 0.5                                           # m between a good GPS and where the cart believes to be: the position program's own aim
BACKWARDS, FASTER = -0.1, 0.25                         # m/s the wheels turn against what they were told, or faster: somebody pushes
ASTRIDE, FOR = 2.0, 3.0                               # degrees more than this cart leans on the flat, from so many s before the trouble on: some wheels are up on something
AGAIN, IN = 4, 90.0                                    # so many times unsure in so many s, with drives of a few seconds between: the wheels turn and it goes nowhere
VIEW, LOST_WORDS = "does not belong here", ("position", "where the cart is", "not on the route", "not pass here")
PROGRAMS = ("the route program failed", "Nav2 refused", "Nav2 is gone", "still waiting for", "the new route")        # route_feed's words when nothing on the walk is the matter
GAVE_UP, NO_REASON, STUCK_MOTORS = "a program gave up", "the log shows no trouble", "the wheels did not turn"
THINGS = ("obstacle", "walking-in", "too-close-to-turn")
DROP = "stopped for a drop"
LIP, NOTHING, NO_WAY, SHOVE = "lip", "stopped for nothing", "no way through", "shove"
LIED, GAP, CHANGED, ROUGH, FINE = (f"lost its place: {what}" for what in ("GPS lied", "GPS gap", "changed view", "rough GPS", "GPS was fine"))


class Ending(NamedTuple):
    kind: str                                          # pass, fail, danger, or open: the log ends on the way
    what: str
    why: str
    t: float


class Reading(NamedTuple):
    group: str
    detail: str
    maybe: tuple[str, ...] = ()


# ---- how it ended

def _speaks(rows: list) -> bool:
    """Is there a recording at all, and not a hole in it?"""
    return sum(q[ASKED_V] is not None or q[X] is not None for q in rows) > .7 * len(rows)


def _moved(rows: list, column: int) -> float | None:
    """How far a place, two columns from `column`, was ever from the last one, in m; None when most of the rows do not have it"""
    p = [(q[column], q[column + 1]) for q in rows if q[column] is not None]
    return max(math.dist(p[-1], q) for q in p) if len(p) > .7 * len(rows) else None


def _stood(rows: list) -> bool:
    """No progress in these rows, by a centimetre GPS if it was there, else by the cart's own place, else because nobody asked it to move"""
    if not _speaks(rows):
        return False
    good = _moved(rows, GPS_X)
    known = good if good is not None else _moved(rows, X)
    return known < STOOD_WITHIN if known is not None else all(abs(q[ASKED_V] or 0) < .03 for q in rows)


def _standing_since(log: dict) -> float | None:
    rows = fixed(log, log["rows"])
    n = round(STOOD_FOR / sl.EVERY)
    for k in range(n, len(rows), 5):
        if _stood(rows[k - n:k + 1:10]):
            return rows[k][sl.T]
    return None


def _ends(log: dict) -> Iterator[Ending]:
    rows = log["rows"]
    for t, what, words in log["events"]:
        if what == "mission" and words == "arrived":
            yield Ending("pass", "arrived", "", t)
        elif what == "mission" and words.startswith("needs a person"):
            yield Ending("fail", "called a person", words.partition(": ")[2], t)
        elif what == "drives" and t > 0 and not words.startswith(sl.BY_ITSELF):
            yield Ending("fail", HELPED, "took it with the " + ("keyboard" if words == "hold:keyboard" else "laptop's stop button" if words == "hold:asked" else "gamepad"), t)
    yield from _locks(log)
    leans = [q for q in rows if q[LEAN] is not None]
    tipped = next((a[sl.T] for a, b in zip(leans, [*leans[1:], leans[-1:] and leans[-1]]) if a[LEAN] > TIPPED < b[LEAN]), None)
    if tipped is not None:
        yield Ending("danger", "tipped over", "", tipped)
    by_hand = _rolled_untold(rows)
    if by_hand is not None:
        yield Ending("fail", HELPED, "pushed it", by_hand)
    since = _standing_since(log)
    if since is not None:
        yield Ending("fail", "stood for two minutes", "", since)
    if rows[-1][sl.T] > TOO_LONG:
        yield Ending("fail", "took too long", "", TOO_LONG)


def _locks(log: dict) -> Iterator[Ending]:
    """Autonomy that is locked during the trip: a sensor went silent. Only a person can open the lock again"""
    for a, b, words in sl.spans(log, "locked"):
        if words != "yes" or a > log["rows"][-1][sl.T]:
            continue
        if a <= 0 and not log["resumed"]:
            if b > UNLOCK_BY:
                yield Ending("fail", "never started", "Start was not pressed", UNLOCK_BY)
        elif b - a >= LOCKED_FOR or b >= log["rows"][-1][sl.T]:       # nobody opened it again
            yield Ending("fail", "locked itself and needs Start", _silent(log, a), a)
        else:
            yield Ending("fail", HELPED, "pressed Start", b)


def _silent(log: dict, t: float) -> str:
    """The sensor whose silence locked it, by the safety monitor's words just before"""
    return next((words for at, what, words in reversed(log["events"]) if t - JUST_SILENT <= at <= t + 1 and what == "safety" and words.startswith(("no-data", "clock"))), "no sensor named")


def _rolled_untold(rows: list) -> float | None:
    """s from which on the wheels turned for a while though nobody told them to: somebody pushes the cart along"""
    began = None
    for q in rows:
        if q[WHEELS_V] is None or q[ASKED_V] is None or abs(q[ASKED_V]) > .02 or abs(q[WHEELS_V]) < .15:
            began = None
        elif began is None:
            began = q[sl.T]
        elif q[sl.T] - began > PUSHED_ALONG:
            return began
    return None


def ending(log: dict) -> Ending:
    """The first thing that ended the trip; what the person beside the cart said comes before anything the cart thinks"""
    end = log["rows"][-1][sl.T] if log["rows"] else 0.0
    said = log["said"]
    if said.get("dangerous"):
        return Ending("danger", said["dangerous"], "the person beside it says so", min(end, float(said.get("t", end))))
    if not log["rows"]:
        return Ending("open", "nothing recorded", "", 0.0)
    first = min(_ends(log), key=lambda e: e.t, default=Ending("open", "the log ends on the way", "", end))
    # the lock and the driver's word come together: the word says who did it
    who = next((e for e in _ends(log) if e.what == HELPED and abs(e.t - first.t) < 1), None) if first.what.startswith("locked") else None
    return who or first


# ---- why

def _between(rows: list, start: float, end: float) -> list:
    return [q for q in rows if start <= q[sl.T] <= end]


def _windows(rows: list, seconds: float = WINDOW) -> Iterator[tuple[float, float, float]]:
    """(m the wheels rolled, m of it that the GPS saw, m that the two went apart) for every stretch of so many s with a centimetre fix at both ends"""
    n = round(seconds / sl.EVERY)
    for k in range(n, len(rows), 3):
        part = rows[k - n:k + 1]
        if part[0][GPS_X] is None or part[-1][GPS_X] is None or part[0][HEADING] is None or any(q[WHEELS_V] is None or q[HEADING] is None for q in part):
            continue
        went = [sum(q[WHEELS_V] * f(q[HEADING]) for q in part[1:]) * sl.EVERY for f in (math.cos, math.sin)]
        saw = [part[-1][GPS_X + i] - part[0][GPS_X + i] for i in (0, 1)]
        yield math.hypot(*went), math.hypot(*saw), math.dist(went, saw)


def fixed(log: dict, rows: list) -> list:
    """The rows in which the receiver claimed centimetres; the others without its place"""
    good = [(a, b) for a, b, words in sl.spans(log, "gps") if words == "fixed"]
    return [q if any(a <= q[sl.T] <= b for a, b in good) else [*q[:GPS_X], None, None, q[LEAN]] for q in rows]


def hung(log: dict, start: float, end: float) -> bool | None:
    """Did the wheels roll while the GPS saw the cart stand? None: this log cannot tell"""
    found = list(_windows(fixed(log, _between(log["rows"], start, end))))
    return any(went > WHEELS_WENT and saw < STAYED * went for went, saw, _ in found) if found else None


def lied(log: dict, start: float, end: float) -> bool | None:
    """Did a GPS that claims centimetres go where the wheels did not? None: this log cannot tell"""
    rows = fixed(log, _between(log["rows"], start, end))
    if all(q[GPS_X] is None or q[WHEELS_V] is None for q in rows):
        return None
    jumps = any(a[GPS_X] is not None and b[GPS_X] is not None and math.dist(a[GPS_X:GPS_X + 2], b[GPS_X:GPS_X + 2]) > JUMP for a, b in zip(rows, rows[1:]))
    return jumps or any(apart > APART for seconds in (WINDOW, CREEPS) for _, _, apart in _windows(rows, seconds))


def pushed(log: dict, start: float, end: float) -> bool:
    """Did somebody push it: thrown about, or wheels that turn as nobody told them?"""
    rows = _between(log["rows"], start, end)
    if any(q[LEAN] is not None and q[LEAN] > SHAKEN for q in rows):
        return True
    told = [abs(q[ASKED_V] or 0) for q in rows]
    return any(q[WHEELS_V] is not None and q[ASKED_V] is not None and (q[WHEELS_V] < BACKWARDS <= q[ASKED_V] or q[WHEELS_V] > max(told[max(0, k - 10):k + 1]) + FASTER)
               for k, q in enumerate(rows))


def astray(log: dict, t: float) -> bool:
    """Does a good GPS, just before t, put the cart somewhere else than where it believes to be?"""
    off = sorted(math.dist(q[X:X + 2], q[GPS_X:GPS_X + 2]) for q in fixed(log, _between(log["rows"], t - 2, t)) if q[X] is not None and q[GPS_X] is not None)
    return bool(off) and off[len(off) // 2] > ASTRAY


def astride(log: dict, start: float, end: float) -> bool:
    """Did it lean steadily, away from the ramps that the map knows? So it does with its drive wheels over an edge and its casters before it"""
    every = sorted(q[LEAN] for q in log["rows"] if q[LEAN] is not None)
    here = sorted(q[LEAN] for q in _between(log["rows"], start, end) if q[LEAN] is not None)
    return bool(here) and here[len(here) // 2] - every[len(every) // 10] > ASTRIDE and not where.on_a_ramp(where.place(log, start))


def unsure_since(log: dict, now: float) -> float:
    """s at which the position program last began to be unsure, without a moment of "sure" at the very end"""
    for a, b, words in reversed(sl.spans(log, "position")):
        if a > now or not words.startswith("unsure") and now - a <= JUST_SURE:
            continue
        if not words.startswith("unsure"):
            return min(b, now)
    return 0.0


def _on_and_off(log: dict, now: float) -> bool:
    """Again and again unsure after a few seconds of driving: so it looks when the wheels turn and the cart stays"""
    spells = [(a, b) for a, b, words in sl.spans(log, "mission") if words.startswith("standing: not sure") and now - IN < a]
    return len(spells) >= AGAIN


def _where_it_was(log: dict, since: float) -> Reading:
    """What became of its place, when nothing had hold of the cart"""
    word = next((words for a, _, words in reversed(sl.spans(log, "position")) if a <= since + 1), "")
    gone = any(words == "none" and since - GPS_COUNTS < b and a <= since for a, b, words in sl.spans(log, "gps"))
    rough = any(words == "rough" and since - ROUGH_COUNTS < b and a <= since for a, b, words in sl.spans(log, "gps"))
    wrong = lied(log, since - LOOK_BACK, since + 1)
    if VIEW in word and (wrong or not astray(log, since)):
        return Reading(CHANGED, "what the lidar sees is not on the saved map")
    if wrong:
        return Reading(LIED, "it claimed centimetres and went where the wheels did not", (GAP,) if gone else ())
    maybe = () if wrong is False else (LIED,)
    if gone or rough:
        return Reading(GAP if gone else ROUGH, "", maybe)
    return Reading(FINE, "") if wrong is False else Reading(LIED, "GPS, wheels and map disagreed", (FINE, LIP))


def _lost_its_place(log: dict, now: float) -> Reading:
    since = unsure_since(log, now)
    stuck = hung(log, since - SPIN_LOOK, now)
    if stuck or stuck is None and _on_and_off(log, now):
        return Reading(LIP, "the wheels turned and the cart stayed where it was", () if stuck else (LIED,))
    if pushed(log, since - SHOVE_COUNTS, since):
        return Reading(SHOVE, "lost its place after somebody pushed it", (LIP,))
    other = _where_it_was(log, since)
    return Reading(LIP, "it leant then, as over an edge", (other.group,)) if astride(log, since - FOR, now) else other


def _dropped(log: dict, since: float, now: float) -> Reading:
    """The curb sensors held it"""
    if astride(log, since, now):
        return Reading(LIP, "it stood leaning and the curb sensors reported a drop", (NOTHING,))
    return Reading(DROP, "the curb sensors reported one", (LIP, NOTHING))


def _dead_motors(log: dict, told: list, since: float, now: float) -> Reading | None:
    """Told to drive, and the wheels never turned? Then a program may have said why"""
    if sum(q[WHEELS_V] is not None and abs(q[WHEELS_V]) < .02 for q in told) <= .9 * len(told):
        return None
    fault = next((words for t, what, words in reversed(log["events"]) if what == "fault" and since <= t <= now), "no program said why")
    return Reading(STUCK_MOTORS, fault, (LIP,))


def _stood_there(log: dict, end: Ending, since: float, things: dict[str, float]) -> Reading:
    """It stood without a drop, a push or a wrong place: something in the way, an edge, or nothing that the log knows of"""
    stood = _between(log["rows"], since, end.t)
    told = [q for q in stood if abs(q[ASKED_V] or 0) > .1]
    if len(told) > .3 * len(stood) and (dead := _dead_motors(log, told, since, end.t)):
        return dead
    if sum(things.values()) > SHARE * (end.t - since):
        other = Reading(NO_WAY, f"held by {max(things, key=lambda w: things[w])}", (NOTHING,))
    elif len(told) > .6 * len(stood) and _stood(stood):
        return Reading(LIP, "it was told to drive and got nowhere", (NO_WAY,))
    elif end.what in (HELPED, "the log ends on the way"):
        other = Reading(NO_REASON, end.why)
    else:
        other = Reading(NO_WAY, "nothing in the log held it")
    # a walk can slope as much as an edge tilts the cart: the lean alone never rules out the other reason
    if not astride(log, since, end.t):
        return other
    return Reading(NO_REASON, end.why, (LIP,)) if end.what == HELPED and other.group == NO_REASON else Reading(LIP, "it leant all the while, as over an edge", (other.group,))


def _held(log: dict, end: Ending) -> Reading:
    """It stood, or found no way on"""
    since = next((a for a, _, words in reversed(sl.spans(log, "mission")) if words.startswith("driving to") and end.t - a > 20), 0.0)
    since = max(since, end.t - STOOD_FOR)
    if hung(log, since, end.t):
        return Reading(LIP, "the wheels turned and the cart stayed where it was")
    seconds: Counter = Counter()
    for a, b, words in sl.spans(log, "safety"):
        seconds[words.partition(":")[0]] += max(0.0, min(b, end.t) - max(a, since))
    if seconds["drop-off"] > SHARE * (end.t - since):
        return _dropped(log, since, end.t)
    if pushed(log, since - SHOVE_COUNTS, since + SHOVE_COUNTS) or end.kind == "open" and pushed(log, end.t - SHOVE_COUNTS, end.t):
        return Reading(SHOVE, "stopped after somebody pushed it", (LIP,))
    if astray(log, end.t):
        return _where_it_was(log, end.t)
    return _stood_there(log, end, since, {w: seconds[w] for w in THINGS})


def reading(log: dict, end: Ending | None = None) -> Reading | None:
    """Why the trip was lost, or None if it was not. end: how it ended, when somebody knows it better than the log does"""
    end = end or ending(log)
    if end.kind == "pass":
        return None
    if end.what == "tipped over":
        return Reading(SHOVE, "tipped over", (LIP,))
    if end.what == "locked itself and needs Start":
        return Reading("locked itself", end.why)
    if end.what == "never started":
        return Reading(end.what, end.why)
    if any(words in end.why for words in PROGRAMS) and "position" not in end.why:
        return Reading(GAVE_UP, end.why)
    if any(words in end.why for words in LOST_WORDS):
        return _lost_its_place(log, end.t)
    if end.what in ("stood for two minutes", "called a person") or end.kind == "open" or end.what == HELPED:
        last = [words for a, _, words in sl.spans(log, "position") if a <= end.t][-1:]
        return _lost_its_place(log, end.t) if last and last[0].startswith("unsure") or _on_and_off(log, end.t) else _held(log, end)
    return Reading(end.what, end.why)


def agrees(own: Reading, truth: str) -> str:
    """same: the log names the true cause. open: it is among those it says it cannot tell apart. wrong: neither"""
    return "same" if own.group == truth else "open" if truth in own.maybe or own.group == DROP and truth in (LIP, NOTHING) else "wrong"
