"""Loose texts and photos instead of the sheet, typed into a simple table: one line per thing somebody wrote. survey.py takes it with --notes.

    what,where,height,across,up_down,angle,width,side,free,words
    step,20 m after C2,14,whole,up,0,,,,"bump 14mm all the way across 20m after C2"
    step,B1,12/15/9,,down,,,,,left middle right at the ramp
    nothing,C1,,,,,,,,smooth at C1
    nothing,C2 to D1,,,,,,,,no bumps until D1
    not measured,D1 to D2,,,,,,,,it was dark
    width,halfway D1 to D2,,,,,2.6,,,
    bin,3 m before D2,,,,,,left,140,
    drop,D1 to D2,9 cm,,,,,right,,the grass is 9 cm lower than the walk

A stretch that nobody mentions was not measured. "nothing" is a measurement: somebody looked, and there is none. "checked" is a stretch where every
step there is has a line of its own.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import phone
import written
from route_stops import STOPS, beside, campus_xy

COLUMNS = ("what", "where", "height", "across", "up_down", "angle", "width", "side", "free", "words")
FIRST = 102                                            # line 2 of the table is row 102, so that no row meets one of the sheet's
RAMPS = ("B1", "B2", "C1", "C2", "E1", "E2")
LETTER = r"(?:door |stop )?([a-f]\s?-?[123]?)"
STEP = {"step", "bump", "lip", "edge", "crack", "curb", "kerb", "ramp", "joint", "slab"}
UNMEASURED = re.compile(r"\?+|un(measured|known|checked)|missing|skip(ped)?|closed|blocked|n/?a|(not|no|did ?n.?t|did not|could ?n.?t|could not|can.?t|was ?n.?t)\b.*(measure|check|done|look|ruler|time|access|see).*")
NOTHING = {"nothing", "none", "flush", "smooth", "level", "no step", "no steps", "no bumps"}
DROP = {"drop", "drop off", "dropoff", "drop-off", "drops"}
SEAM = 3.0                                             # m between two checked stretches that count as joined


@dataclass
class Notes:
    answers: dict[str, str] = field(default_factory=dict)      # as if they stood in the sheet's boxes
    checked: list[tuple[float, float]] = field(default_factory=list)   # stretches in which somebody looked for steps
    missing: list[tuple[float, float]] = field(default_factory=list)   # what somebody says was left out
    smooth: list[tuple[float, float]] = field(default_factory=list)    # stretches with nothing in them, ramps too
    widths: list[tuple[float, str]] = field(default_factory=list)      # (metres along the route, what is written)
    drops: list[tuple[str, float, str]] = field(default_factory=list)  # beside the walk: (where, mm, which side)
    ask: list[str] = field(default_factory=list)
    unsure: list[str] = field(default_factory=list)


def at_letter(text: str) -> float:
    name = written.letter(text, STOPS)
    if name is None:
        raise written.Unreadable("no letter")
    return STOPS[name]


def spot(text: str, line) -> tuple[str, float]:
    """-> (letter, metres past it): "20 m after C2", "C2 + 20", "3m before D2", "D1", or a photo's latitude and longitude"""
    t = written.tidy(text)
    place = re.fullmatch(r"\(?(-?\d{1,2}\.\d{3,})\s*[,; ]\s*(-?\d{1,3}\.\d{3,})\)?", t)
    if place:
        s, left = beside(line, *campus_xy(float(place[1]), float(place[2])))
        if abs(left) > phone.FAR:
            raise written.Unreadable(f"{text!r} is {abs(left):.0f} m from the route")
        return "A", s
    t = re.sub(r"^(about|around|approx\.?|~|at|the|foot of|ramp|door)\s*(the )?", "", re.sub(r"^(about|around|approx\.?|~|at)\s*", "", t))
    before = re.fullmatch(rf"(.+?)\s*(after|past|from|before)\s+{LETTER}", t)
    plus = re.fullmatch(rf"{LETTER}\s*([+-])\s*(\d.*)", t)
    if plus and not re.fullmatch(r"[a-f]", plus[1].strip()):   # C2 + 20; but "D-1" is a letter
        distance, sign, name = plus[3], -1 if plus[2] == "-" else 1, plus[1]
    elif before:
        distance, sign, name = before[1], -1 if before[2] == "before" else 1, before[3]
        if before[2] == "from":
            raise written.Unreadable(f"{text!r}: before or after the letter?")
    else:
        letter = written.letter(t, STOPS)
        if letter is None:
            raise written.Unreadable("no place")
        return letter, 0.0
    past = re.fullmatch(r"(?:about |~)?(\d+(?:\.\d+)?)\s*(m|meters?|metres?|ft|feet|steps?|paces?)?\.?", distance.strip().replace(",", "."))
    if not past:
        raise written.Unreadable(f"{text!r}: how many metres?")
    unit = {"f": .3048, "s": .75, "p": .75}.get((past[2] or "m")[0], 1.0)
    at_letter(name)
    return str(written.letter(name, STOPS)), sign * float(past[1]) * unit


def stretch(text: str) -> tuple[float, float] | None:
    """"C2 to D1" or "the whole walk"; None where it is a single spot"""
    t = written.tidy(text)
    if re.fullmatch(r"(the )?(whole|entire|all)( of the| the)?( walk| way| route| thing)?|everywhere", t):
        return 0.0, STOPS["F"]
    two = re.fullmatch(rf"(?:from |between )?{LETTER}\s*(?:to|until|till|and|-|/)\s*{LETTER}", t)
    if not two or t.upper().replace("-", "").replace(" ", "") in STOPS:
        return None
    a, b = at_letter(two[1]), at_letter(two[2])
    return min(a, b), max(a, b)


def _heights(q: dict[str, str], name: str, out: Notes) -> dict[str, str]:
    """One height and how far across it goes -> left, middle and right"""
    three, everywhere = [p.strip() for p in q["height"].split("/")], ("left", "middle", "right")
    across = re.sub(r"\b(half|side|only|the|just|on)\b", "", written.tidy(q["across"])).strip(" .")
    if len(three) == 3 and not across:
        unit = re.search(r"[a-z\"']+$", written.tidy(three[-1]))                        # 2/2/2 cm
        return dict(zip(everywhere, [p if written.has_unit(p) or not unit or written.nothing(p) else p + unit[0] for p in three]))
    if written.nothing(across):
        out.unsure.append(f"{name}: nobody says whether it crosses the whole walk; taken as if it did")
    elif across in ("l", "left", "r", "right"):
        return {k: q["height"] if k[0] == across[0] else "0" for k in everywhere}
    elif across in ("m", "middle", "center", "centre"):                                  # the exam knows left, right or all; a wheel that may meet it does
        out.unsure.append(f"{name}: in the middle only; the exam has it across the whole walk")
    elif not re.fullmatch(r"y|yes|both( sides)?|(yes,? )?(all |right )?((the )?(whole|full|entire|all)( (of )?(the )?(walk|path|width|way|thing))?)?( across)?( it)?", across):
        raise written.Unreadable(f"{q['across']!r}: whole, left or right?")
    return dict.fromkeys(everywhere, q["height"])


def metres(where: str, line) -> float:
    letter, past = spot(where, line)
    return STOPS[letter] + past


def _looked(n: int, what: str, q: dict[str, str], line, out: Notes) -> None:
    """Somebody looked for steps, or says that nobody did: along a stretch, or at one spot"""
    if any(q[k] for k in ("height", "across", "up_down")):
        raise written.Unreadable(f"{what!r}, and a height. A step needs a line of its own")
    if what in NOTHING and (written.HARD_WORDS.search(written.tidy(q["words"])) or re.search(r"\b(except|but|apart|besides|only)\b", q["words"].lower())):
        raise written.Unreadable("nothing there, and the words say more. A step needs a line of its own")
    unmeasured = UNMEASURED.fullmatch(what)
    if there := stretch(q["where"]):
        (out.missing if unmeasured else out.checked).append(there)
        if what in NOTHING:
            out.smooth.append(there)
        return
    letter, past = spot(q["where"], line)
    box = f"ramp.{letter}.what"
    if unmeasured:
        if past or letter not in RAMPS or out.answers.get(box):
            raise written.Unreadable("not measured. What is there?")
        out.answers[box] = "?"
    elif letter not in RAMPS or past:
        out.unsure.append(f"line {n - 100}: {what} at {q['where']}: a single spot, so it says nothing about the way to it")
    elif what in NOTHING:
        if out.answers.get(box) == "?":
            raise written.Unreadable("another line says it was not measured")
        out.answers.setdefault(box, "flush")


def _one(n: int, q: dict[str, str], line, out: Notes) -> None:
    what = written.tidy(q["what"]).strip(" .")
    if what in ("name", "date", "phone", "weather"):
        out.answers[f"about.{what}"] = q["where"]
    elif what == "checked" or what in NOTHING or UNMEASURED.fullmatch(what):
        _looked(n, what, q, line, out)
    elif what == "width":
        _width(q, line, out)
    elif what in DROP:
        _drop(q, line, out)
    else:
        _solid(n, q, line, out)


def _width(q: dict[str, str], line, out: Notes) -> None:
    if not q["width"]:
        raise written.Unreadable("a width, and nothing in its column")
    half = re.sub(r"^(half ?way|middle|mid)\s*(between|from|of|,)?\s*", "", written.tidy(q["where"]))
    out.widths.append((sum(between) / 2 if (between := stretch(half)) else metres(q["where"], line), q["width"]))


def _drop(q: dict[str, str], line, out: Notes) -> None:
    """The ground beside the walk is lower than the walk. Not a step on it: the exam's cart never meets it, a real one that leaves the walk does."""
    if stretch(q["where"]) is None:
        spot(q["where"], line)                         # raises where nobody can tell where it is
    if q["across"]:
        raise written.Unreadable("a drop is beside the walk. If the cart has to cross it, it is a step")
    deep, side = written.length_mm(q["height"], "mm"), written.left_or_right(q["side"])
    if not deep:
        raise written.Unreadable("a drop, and no height")
    if deep < 5 and not written.has_unit(q["height"]):
        raise written.Unreadable(f"{q['height']!r}: millimetres or centimetres?")
    out.drops.append((q["where"], deep, side or "side not said"))


def _solid(n: int, q: dict[str, str], line, out: Notes) -> None:
    """A step, or a thing in the way"""
    what = written.tidy(q["what"])
    if stretch(q["where"]):
        raise written.Unreadable(f"where between {q['where']}?")
    letter, past = spot(q["where"], line)
    if q["height"] and (q["free"] or q["side"]):
        raise written.Unreadable("a height, and a free walk or a side. A step and a thing need a line each (for a step, across says left or right)")
    if not q["free"] and not q["side"] or set(re.findall(r"[a-z]+", what)) & STEP:
        if written.nothing(q["height"]):
            raise written.Unreadable("no height. A step needs one; a thing in the way needs its side and the free walk beside it")
        start = f"ramp.{letter}" if letter in RAMPS and not past and f"ramp.{letter}.left" not in out.answers else f"step.{n}"
        boxes = {**_heights(q, f"line {n - 100}", out), "up_down": q["up_down"], "angle": q["angle"]}
        boxes |= {"what": "ramp"} if start.startswith("ramp") else {"stop": letter, "metres": f"{past:g}"}
    else:
        start, boxes = f"thing.{n}", {"what": q["what"], "stop": letter, "metres": f"{past:g}", "side": q["side"], "free": q["free"]}
    out.answers |= {f"{start}.{k}": v for k, v in boxes.items() if v}


def read(path: Path, line) -> Notes:
    out, rows = Notes(), written.table(phone.decoded(path.read_bytes()))
    if not rows or [c.lower() for c in rows[0][:2]] != ["what", "where"]:
        raise SystemExit(f"{path.name}: its first line has to be {','.join(COLUMNS)}")
    names = [c.lower() for c in rows[0]]
    if strange := set(names) - {*COLUMNS, ""}:
        raise SystemExit(f"{path.name}: there is no column {', '.join(sorted(strange))}; there are {', '.join(COLUMNS)}")
    for n, cells in enumerate(rows[1:], FIRST):
        q = dict.fromkeys(COLUMNS, "") | dict(zip(names, cells))
        words = f"line {n - 100}, {' '.join(c for c in cells if c)!r}"
        try:
            if len(cells) > len(names):
                raise written.Unreadable("more cells than columns. A comma without quotation marks?")
            _one(n, q, line, out)
        except written.Unreadable as e:  # noqa: PERF203 - one bad line must not lose the others
            other = not q["height"] and (q["what"].lower() == "width" or q["free"] or q["side"])          # no step can hide in it
            (out.unsure if other else out.ask).append(f"{words}: {e}")
    return out


def unchecked(notes: Notes) -> list[tuple[float, float]]:
    """The stretches of the route in which nobody looked for steps"""
    holes, at = [], 0.0
    for a, b in sorted(notes.checked):
        if a > at + SEAM:
            holes.append((at, a))
        at = max(at, b)
    if at < STOPS["F"] - SEAM:
        holes.append((at, STOPS["F"]))
    return holes
