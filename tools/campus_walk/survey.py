#!/usr/bin/env python3
"""Turns a filled-in measuring sheet, the phone's recordings and pins into survey.json for the trip exam, and a report on what is still missing.

    python tools/campus_walk/survey.py --sheet sheet.pdf --walk there.zip --walk back.zip --pins pins.csv --out ~/campus-survey
    python tools/campus_walk/survey.py --notes notes.csv --out ~/campus-survey       # loose texts instead of the sheet, see notes.py
    python tools/campus_walk/survey.py --blank answers.csv       # an empty table to type a photographed sheet into

A sheet is the PDF filled in, or a table with the columns `field` and `value`. A note with more steps goes on at step.13. Two sheets that say
different things about one box are a question; --fix takes a table of the answers, and its boxes win.

The exam takes a list of lips in place of ALL the lips it would draw. So the lips are written only when the whole walk was checked and every
step can be read: a half-measured walk would look smoother than it is. Until then report.md says what to ask for. The words of the format are
exam/cases/FORMAT.md's. SIMULATION INPUT: the numbers are as good as the ruler, and say nothing about how the cart rolls.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import notes as loose
import phone
import written
from route_stops import FEET, MODEL_WAY, STOPS, route
from boxes import LABELS, MORE, ROWS

DEEP = 80.0                                            # mm: in simulation the loaded cart tips off about 100 backwards and 120 forwards, never off this
LEVEL = 5.0                                            # mm: the sheet asks for steps over this; lower counts as level
TALLEST = 400.0                                        # mm: more is a wall or a slip of the pen
NARROWER = 2.0                                         # m from a ramp's or a door's letter: a width there is its own, not the walk's
SAME_STEP = 1.0                                        # m: two rows closer than this are one step
SPOT_RAMPS = ("B1", "B2", "C1", "C2", "E1", "E2")
START_ROOM, END_ROOM = 8.0, 6.0                        # m at both ends that the exam keeps free
PACE = 0.75                                            # m, as the sheet says
# what the exam can put on the walk -> (words for it, metres from its middle to its side)
ON_TOP = "note.on.top"                                 # what a phone writes or draws over a PDF's boxes
KINDS = {"bin": (("bin", "trash", "garbage", "can", "barrel"), .275), "sign": (("sign", "board"), .30), "chair": (("chair", "stool"), .22),
         "table": (("table",), .60), "bicycle": (("bike", "bicycle"), .25), "scooter": (("scooter",), .25)}
STAND_IN = "bin"                                       # a post, a bench or a wall: the exam has none, a bin is as solid
WIDEST = 4.0                                           # m: a walk wider than this without a unit may have been measured in feet; the model has 2.5 to 3
WIDTH_AT = {"C2-D1": 88.0, "D1": 120.0, "D1-D2": 158.0, "D2": 196.0, "D2-D3": 233.5, "D3": 271.0}
WHOLE = re.compile(r"(y|yes|yep|yeah|s[ií]|done|✓|✔|100 ?%)?\W*(all( of it)?|(the )?(whole|entire) (walk|thing|way|route)|whole|everything|((a|up)?( to|-) ?)?f)?")


@contextmanager
def unclear(into: list[str], name: str, after: str = "") -> Iterator[None]:
    """What cannot be read becomes a line of the report"""
    try:
        yield
    except written.Unreadable as e:
        into.append(f"{name}: {e}{after}")


@dataclass
class Found:
    """What goes into the exam, and what a person should know or be asked."""
    lips: list[dict] = field(default_factory=list)
    narrow: list[dict] = field(default_factory=list)
    width: float | None = None                         # the one the exam takes
    widths: dict[float, float] = field(default_factory=dict)   # metres along the route -> m wide, of the walk itself, not of a ramp or a door
    ask: list[str] = field(default_factory=list)       # keeps the lips out until it is answered
    unsure: list[str] = field(default_factory=list)    # read, but with an assumption
    facts: list[str] = field(default_factory=list)     # measured, and nothing the exam takes
    drops: list[str] = field(default_factory=list)     # beside the walk


def read_sheet(path: Path) -> list[tuple[str, str]]:
    """(field, what is written there); a table may hold one field twice"""
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
        try:
            pdf = PdfReader(path)
            fields = pdf.get_fields() or {}
            extra = [str(q.get("/Contents") or "a drawing").strip() for page in pdf.pages for q in (a.get_object() for a in page.get("/Annots") or [])
                     if q.get("/Subtype") not in ("/Widget", "/Link", "/Popup")]
        except (PyPdfError, OSError, ValueError, KeyError, TypeError, AttributeError, zlib.error) as e:
            raise SystemExit(f"{path.name} is damaged ({e}): ask for it again, or type its numbers into a table (--blank answers.csv)") from e
        if not any(k.startswith("ramp.") for k in fields):
            raise SystemExit(f"{path.name} has no boxes that can be read: type its numbers into a table (--blank answers.csv)")
        return [(k, str(v.get("/V") or "").strip()) for k, v in fields.items()] + [(ON_TOP, q) for q in extra]
    return [(cells[0], ",".join(cells[1:]).strip(",")) for cells in written.table(phone.decoded(path.read_bytes())) if cells[0] and cells[0].lower() != "field"]


def alike(a: str, b: str) -> bool:
    return re.sub(r"\s|mm$", "", written.tidy(a)) == re.sub(r"\s|mm$", "", written.tidy(b))


def sheets(paths: list[Path], fixes: list[Path], found: Found) -> dict[str, str]:
    """box -> answer, of all sheets together. A blank box says nothing, so it corrects nothing."""
    out: dict[str, str] = {}
    twice: dict[str, set[str]] = {}
    fixed: dict[str, str] = {}
    on_top = []
    for path in [*paths, *fixes]:
        for k, v in read_sheet(path):
            if k == ON_TOP:
                on_top.append(v)
            elif not known(k):
                found.unsure.append(f"{path.name} has a box {k!r} that the sheet does not have: left out")
            elif not v or written.nothing(v) and k in out:
                continue
            else:
                before = fixed if path in fixes else out
                if k in before and not alike(before[k], v) and not k.startswith("about."):
                    if path in fixes:
                        found.ask.append(f"{k}: two corrections say different things ({before[k]} and {v})")
                    twice.setdefault(k, set()).update((before[k], v))
                before[k] = out[k] = v
    rows: dict[str, set[str]] = {}
    for k, v in twice.items():
        if k not in fixed:
            rows.setdefault(".".join(k.split(".")[:2]), set()).update(v)
    found.ask += [f"{k} is filled in twice, differently ({' and '.join(sorted(v))}). One thing, or two? A second one needs a number of its own, from 13 on"
                  for k, v in rows.items()]
    if on_top and more(out) != "no":
        found.ask.append(f"something is written or drawn over the PDF's boxes: {'; '.join(on_top)}. Is a step in it? (type it into a table, and {MORE},no)")
    return out


def more(answers: dict[str, str]) -> str | None:
    """Is there a note with more steps? "yes" leaves the question open: once they are typed in, the answer is no."""
    try:
        return written.one_of(answers.get(MORE), {"no": "no", "none": "no", "yes": "yes"})
    except written.Unreadable:
        return None


def known(name: str) -> bool:
    m = re.fullmatch(r"(step|thing|loose)\.([1-9]\d{0,2})\.(\w+)", name)
    return f"{m[1]}.1.{m[3]}" in ROWS if m else name in (*ROWS, MORE)


def row(answers: dict[str, str], start: str) -> dict[str, str]:
    return {k[len(start) + 1:]: v for k, v in answers.items() if k.startswith(start + ".")}


def numbers(answers: dict[str, str], section: str) -> list[int]:
    """The rows with something in them; a dash or "n/a" is nothing, and "?" is a question"""
    return sorted({int(k.split(".")[1]) for k, v in answers.items() if k.startswith(section + ".") and (not written.nothing(v) or "?" in v)})


def called(section: str, n: int) -> str:
    """As whoever reads the report knows it: a row of the sheet, or a line of the table with the loose texts"""
    return f"{section} {n}" if n < loose.FIRST else f"{section} in line {n - loose.FIRST + 2} of the notes"


def full(answers: dict[str, str], section: str) -> bool:
    """Is the sheet's last row used? There may be more on the back."""
    return any(len(LABELS[section]) <= n < loose.FIRST for n in numbers(answers, section))


def heights(q: dict[str, str], smallest: float = 0.0) -> dict[str, float]:
    """left, middle and right in mm, only those that are written. A whole number under `smallest` is as unclear as a fraction of one."""
    got = {}
    for k in ("left", "middle", "right"):
        text = q.get(k, "")
        if written.tidy(text).strip(".") in ("ok", "no"):
            raise written.Unreadable(f"{k} is {text!r}: level, or not measured?")
        v = written.length_mm(text, "mm")
        if v is None:
            continue
        if v > TALLEST:
            raise written.Unreadable(f"{k} is {v:.0f} mm, too tall for a step")
        if 0 < v < LEVEL and not written.has_unit(text) and (v < smallest or re.search(r"\d*\.\d", written.tidy(text, 1))):
            raise written.Unreadable(f"{k} is {text!r}: millimetres, centimetres or inches?")
        got[k] = v
    if got and len(got) < 3 and max(got.values()) < LEVEL:
        raise written.Unreadable(f"only {' and '.join(got)} measured, and level there: how high is the rest?")
    return got


def side_of(high: dict[str, float]) -> str:
    """Which wheel tracks meet it. Where a side was not measured it counts as high."""
    left, right = high.get("left", max(high.values())), high.get("right", max(high.values()))
    if left >= LEVEL > right:
        return "left"
    return "right" if right >= LEVEL > left else "all"


def metres(text: str | None) -> float | None:
    """Metres past a letter; "12 paces" are paces, and a minus is before it"""
    t = re.sub(r"^(about|approx\.?|around|~|≈)\s*|\s*(past|after)( it)?$", "", written.tidy(text))
    if t.endswith(" before"):
        t = "-" + t.removesuffix(" before").removeprefix("-")
    paces = re.fullmatch(r"(-?)\s*(\d+(?:\.\d+)?)\s*(?:big )?(?:steps?|paces?|strides?)", t)
    if paces:
        return float(paces[2]) * PACE * (-1 if paces[1] else 1)
    back = t.startswith("-") and t != "-" * len(t)
    value = written.length_mm(t.lstrip("- ") if back else t, "m")
    return None if value is None else value / 1000 * (-1 if back else 1)


def place(q: dict[str, str], name: str, pins: dict, found: Found) -> float:
    """Metres along the route. A pin helps only where the sheet says nothing: a phone is off by metres, and so is a pin."""
    stop, past, pin = written.letter(q.get("stop"), STOPS), metres(q.get("metres")), pins.get(name)
    if stop is None:
        if pin is None:
            raise written.Unreadable("no letter and no pin: where is it?")
        found.unsure.append(f"{name}: placed by its pin, at {pin[0]:.0f} m")
        return pin[0]
    if past is None:
        if pin is None:
            found.unsure.append(f"{name}: no metres past {stop}, so it is put at {stop}")
            return STOPS[stop]
        ends = min((v for v in STOPS.values() if v > STOPS[stop]), default=STOPS["F"])
        if not STOPS[stop] - 10 <= pin[0] <= ends + 10:
            raise written.Unreadable(f"the sheet says after {stop}, its pin is at {pin[0]:.0f} m")
        found.unsure.append(f"{name}: placed by its pin, at {pin[0]:.0f} m")
        return pin[0]
    s = STOPS[stop] + past
    if not -1 <= s <= STOPS["F"] + 1:
        raise written.Unreadable(f"{past:g} m past {stop} is not on the route")
    later = [k for k, v in STOPS.items() if STOPS[stop] < v < s - 5]
    if later:
        found.unsure.append(f"{name}: {past:g} m past {stop} is already past {later[-1]}")
    if pin and abs(pin[0] - s) > 10:
        found.unsure.append(f"{name}: the sheet says {s:.0f} m, its pin {pin[0]:.0f} m; the sheet is used")
    return min(max(s, 0.0), STOPS["F"])


def skew(text: str | None, name: str, found: Found) -> float:
    angle = written.degrees(text)
    if angle is None:
        return 0.0
    if angle > 90:
        raise written.Unreadable(f"an angle of {angle:g} degrees")
    if angle >= 75:                                    # measured from the walk's edge instead of across it
        found.unsure.append(f"{name}: an angle of {angle:g} is taken as {90 - angle:g} off square")
        return 90 - angle
    return angle


def lip(s: float, high: dict[str, float], way: str, angle: float) -> dict:
    tall = max(high.values())
    return {"s": round(s, 1), "height_mm": round(tall if way == "up" else -tall, 1), "skew_deg": round(angle, 1), "side": side_of(high)}


def ramp_is_level(spot: str, what: str, q: dict[str, str], high: dict[str, float], found: Found) -> bool:
    """Is there no step at this ramp's foot? What is not clear about that is raised."""
    if not high:
        if what.strip('."') in (written.LEVEL if spot in FEET else written.NO_STEP | {"no ramp", "nothing there", "nothing here"}):
            return True
        raise written.Unreadable(f"not measured. {'What is there, and ' if not what else ''}how high is the step, left, middle and right? (\"flush\" if there is none)")
    if max(high.values()) < LEVEL:
        if written.HARD_WORDS.search(what):
            raise written.Unreadable(f"says {what!r}, and its heights say level")
        found.unsure += [f"{spot}: {max(high.values()):g} mm counts as level"] if any(high.values()) else []
        return True
    unit = [written.has_unit(q.get(k)) for k in high]
    if any(unit) and any(0 < v < LEVEL and not known_unit for v, known_unit in zip(high.values(), unit)):
        raise written.Unreadable(f"{'/'.join(q[k] for k in high)}: which unit do they have?")         # 2/2/2 cm: the unit may stand only behind the last
    return False


def ramp(spot: str, q: dict[str, str], found: Found) -> None:
    """One spot of the first table"""
    what, high = written.tidy(q.get("what")), heights(q)
    if re.search(r"stair|steps\b", what):
        found.ask.append(f"{spot}: {what!r}. The cart climbs no stairs: is there a way round?")
        return
    if "ramp" in what and "no ramp" not in what and spot not in FEET:
        found.unsure.append(f"{spot}: there is a ramp, and the campus model has none there; the exam's cart drives on the flat")
    if ramp_is_level(spot, what, q, high, found):
        return
    if len(high) < 3:
        found.unsure.append(f"{spot}: only {', '.join(high)} measured; the rest counts as just as high")
    if "flush" in what:
        found.unsure.append(f"{spot}: says flush, and {max(high.values()):g} mm; the step counts")
    way = written.up_or_down(q.get("up_down"))
    if way is None:
        way = MODEL_WAY.get(spot, "up")
        found.unsure.append(f"{spot}: up or down is not written; taken as {way}")
    elif way != MODEL_WAY.get(spot, way):
        found.unsure.append(f"{spot}: steps {way}, where the campus model goes {MODEL_WAY[spot]}")
    found.lips.append(lip(FEET.get(spot, STOPS[spot]), high, way, skew(q.get("angle"), spot, found)))


def step(name: str, q: dict[str, str], pins: dict, found: Found) -> None:
    high = heights(q, smallest=LEVEL)
    if not high:
        raise written.Unreadable("no height")
    s = place(q, name, pins, found)
    if max(high.values()) < LEVEL:
        found.facts.append(f"{name} at {s:.0f} m: {max(high.values()):g} mm counts as level")
        return
    if len(high) < 3:
        found.unsure.append(f"{name}: only {', '.join(high)} measured; the rest counts as just as high")
    way = written.up_or_down(q.get("up_down"))
    if way is None:
        way = "up"
        found.unsure.append(f"{name}: up or down is not written; taken as up, the harder way")
    found.lips.append(lip(s, high, way, skew(q.get("angle"), name, found)))


def nearby(s: float) -> str:
    return min(STOPS, key=lambda k: abs(STOPS[k] - s))


def lips(answers: dict[str, str], pins: dict, found: Found, said: loose.Notes | None = None) -> None:
    for spot in SPOT_RAMPS:
        with unclear(found.ask, spot):
            ramp(spot, row(answers, f"ramp.{spot}"), found)
    for n in numbers(answers, "step"):
        with unclear(found.ask, called("step", n)):
            step(f"step.{n}", row(answers, f"step.{n}"), pins, found)
    found.lips = each_once(found.lips, found)
    all_of_them(answers, found, said)


def all_of_them(answers: dict[str, str], found: Found, said: loose.Notes | None) -> None:
    """Did somebody look at the whole walk, and is there no second page?"""
    if more(answers) == "yes" or full(answers, "step") and more(answers) != "no":
        found.ask.append(f"all {len(LABELS['step'])} rows for steps are full. Is there a note with more? (type them in from step.13 on; then, or if there is none, {MORE},no)")
    checked = written.tidy(answers.get("checked.steps"))
    if said is not None:
        found.ask += [f"a note says that nobody looked between {a:.0f} m and {b:.0f} m ({nearby(a)} to {nearby(b)})" for a, b in said.missing]
    if said is not None and not checked:
        found.ask += [f"nobody has looked for steps between {a:.0f} m and {b:.0f} m ({nearby(a)} to {nearby(b)})" for a, b in loose.unchecked(said)]
    elif not checked.strip(" .!") or "?" in checked or not WHOLE.fullmatch(checked.strip(" .!")):
        found.ask.append("was the whole walk checked for steps over 5 mm" + (f", or only as far as {checked!r}?" if checked else "? (yes, or as far as which letter)"))


def each_once(lips_read: list[dict], found: Found) -> list[dict]:
    """A ramp's foot is easily written into both tables"""
    kept: list[dict] = []
    for q in sorted(lips_read, key=lambda q: -abs(q["height_mm"])):
        twin = next((k for k in kept if abs(k["s"] - q["s"]) < SAME_STEP and k["height_mm"] * q["height_mm"] > 0), None)
        if twin:
            twin["side"] = twin["side"] if twin["side"] == q["side"] else "all"
            found.unsure.append(f"two steps within {SAME_STEP:g} m of {twin['s']:g} m count as one, the taller, as wide as both")
        else:
            kept.append(q)
    return sorted(kept, key=lambda q: q["s"])


def clear_width(text: str | None, name: str, on_walk: bool, found: Found) -> float | None:
    """mm"""
    wide = written.length_mm(text, "m", min)
    if wide is None:
        return None
    if not written.has_unit(text):
        if wide > 20_000:
            wide /= 100                                # 260 is centimetres
            found.unsure.append(f"{name}: {text} is taken as centimetres")
        elif wide > WIDEST * 1000 and on_walk:
            raise written.Unreadable(f"{text!r}: metres or feet?")
    if not 300 <= wide <= 20_000:
        raise written.Unreadable(f"{text!r} is no width of a walk or a door")
    return wide


def width(spot: str, q: dict[str, str], found: Found) -> None:
    """One row of the sheet's third table"""
    wide = clear_width(q.get("width"), f"width at {spot}", spot in WIDTH_AT, found)
    tilt, low = written.degrees(q.get("tilt")), written.left_or_right(q.get("low"))
    if wide is not None and spot in WIDTH_AT:
        found.widths[WIDTH_AT[spot]] = wide / 1000
    said = [f"{wide / 1000:.2f} m wide" if wide else "", f"leans {tilt:g} degrees" if tilt is not None else "", f"low on the {low}" if low else ""]
    if any(said):
        found.facts.append(f"{spot}: {', '.join(p for p in said if p)}")


def widths(answers: dict[str, str], found: Found, said: loose.Notes | None = None) -> None:
    for spot in LABELS["width"]:
        with unclear(found.unsure, f"width at {spot}", "; left out"):
            width(spot, row(answers, f"width.{spot}"), found)
    for s, text in said.widths if said else []:
        with unclear(found.unsure, f"width at {s:.0f} m", "; left out"):
            wide = clear_width(text, f"width at {s:.0f} m", True, found)
            near = next((k for k in ("A", "B1", "B2", "C1", "C2", "E1", "E2", "F") if abs(STOPS[k] - s) < NARROWER), None)
            if wide is not None and near:              # as on the sheet
                found.facts.append(f"{near}: {wide / 1000:.2f} m wide; a ramp or a door, so it does not count as the walk's width")
            elif wide is not None:
                found.widths[s] = min(wide / 1000, found.widths.get(s, 99))
                found.facts.append(f"{s:.0f} m: {wide / 1000:.2f} m wide")
    walk = list(found.widths.values())
    if len(walk) >= 3:
        found.width = round(statistics.median(walk), 2)
        if min(walk) < found.width - .3:
            found.unsure.append(f"the walk is {min(walk):.2f} m at its narrowest; the exam takes one width, the middle one, {found.width:.2f} m")
    else:
        found.unsure.append(f"{len(walk)} widths of the walk: the exam goes on guessing its width (3 are enough)")


def free_walk(text: str | None, name: str, found: Found) -> float:
    """What is left of the walk beside a thing, in m"""
    if written.tidy(text) in written.NO_STEP - {"0"}:
        raise written.Unreadable(f"{text!r} is no width. How much of the walk is left beside it?")
    free = written.length_mm(text, "cm", min)
    if free is None:
        raise written.Unreadable("how much of the walk is left beside it?")
    if free and not written.has_unit(text):
        if 50 < free < 300 or free > 5000:
            raise written.Unreadable(f"{text!r} centimetres of free walk? Write the unit.")
        if free <= 50:
            free *= 100                                # 1.4 is metres
            found.unsure.append(f"{name}: {text} is taken as metres")
    return free / 1000


def kind_of(what: str, name: str, found: Found) -> str:
    """Which of the exam's things is nearest to it"""
    kind = next((k for k, (words, _) in KINDS.items() if any(re.search(rf"\b{w}s?\b", what) for w in words)), None)
    if kind is None:
        found.unsure.append(f"{name}: the exam has no {what or 'nameless thing'}; a {STAND_IN} stands in for it" + (", however long it is" if re.search("wall|fence|hedge", what) else ""))
    if re.search(r"\band\b|\+|,|&|\b[2-9]\b|\btwo\b|\bthree\b", what):
        found.unsure.append(f"{name}: {what!r} sounds like several things; one is put there")
    return kind or STAND_IN


def thing(name: str, q: dict[str, str], wide: float, pins: dict, found: Found) -> None:
    what = written.tidy(q.get("what"))
    free, side = free_walk(q.get("free"), name, found), written.left_or_right(q.get("side"))
    if side not in ("left", "right", "both"):
        raise written.Unreadable("on the left or on the right?")
    s = place(q, name, pins, found)
    here = min(found.widths, key=lambda k: abs(k - s))
    if free >= min(found.widths[here], wide):
        found.facts.append(f"{what or name} at {s:.0f} m leaves {free:.2f} m, and the walk is {found.widths[here]:.2f} m wide at {here:.0f} m: "
                           + ("it stands beside it" if free >= found.widths[here] else f"more than the {wide:.2f} m that the exam's walk has, so it is left out"))
        return
    kind = kind_of(what, name, found)
    if s < START_ROOM or s > STOPS["F"] - END_ROOM:
        found.unsure.append(f"{name}: at {s:.0f} m it stands where the exam's cart starts or arrives")
    # one thing leaves `free` between its near side and the walk's other edge; two of them have it between them, in the middle
    off = KINDS[kind][1] + (free / 2 if side == "both" else free - wide / 2)
    found.narrow += [{"kind": kind, "s": round(s, 1), "side_m": round(off * way, 2), "turn_deg": 0} for k, way in (("left", 1), ("right", -1)) if side in (k, "both")]


def things(answers: dict[str, str], pins: dict, found: Found) -> None:
    rows = numbers(answers, "thing")
    if full(answers, "thing"):
        found.unsure.append(f"all {len(LABELS['thing'])} rows for things in the way are full: is there a note with more?")
    if rows and found.width is None:
        found.unsure.append(f"{len(rows)} things in the way are left out: without the walk's width nobody knows where they stand on it")
        return
    for n in rows:
        with unclear(found.unsure, called("thing", n), " Left out"):
            thing(f"thing.{n}", row(answers, f"thing.{n}"), found.width or 0.0, pins, found)


def slopes(answers: dict[str, str], found: Found) -> None:
    for spot in STOPS:
        q = row(answers, f"ramp.{spot}")
        with unclear(found.unsure, spot):
            got = {k: v for k in ("steepest", "bottom") if (v := written.degrees(q.get(k))) is not None}
            if got:
                found.facts.append(f"ramp {spot}: " + ", ".join(f"{k} {v:.1f} degrees" for k, v in got.items()))
            if spot in ("A", "F") and any(heights(q).values()):
                found.facts.append(f"door {spot}: a step of {max(heights(q).values()):g} mm. The exam's trip starts and ends outside, so it is not in it")
    for n in numbers(answers, "step"):
        with unclear(found.unsure, called("step", n)):
            before = written.degrees(answers.get(f"step.{n}.slope"))
            if before:
                found.facts.append(f"{called('step', n)}: {before:.1f} degrees just before it")
    found.facts += [f"loose ground: {answers[k]}" for k in sorted(answers) if k.startswith("loose.")]


def walked(paths: list[Path], line, found: Found) -> list[str]:
    """What the phone's recordings say, as lines of the report"""
    out = []
    for path in paths:
        walk = phone.read(path, line)
        out += [f"- {walk.name} {note}" for note in walk.notes]
        if len(walk.places) < 2:
            continue
        first, last = walk.places[0], walk.places[-1]
        off = statistics.median(abs(p[2]) for p in walk.places)
        quiet = phone.gaps(walk)
        low, high = min(p[1] for p in walk.places), max(p[1] for p in walk.places)
        out.append(f"- {walk.name}: from {first[1]:.0f} m to {last[1]:.0f} m, between {low:.0f} and {high:.0f} m, in {(last[0] - first[0]) / 60:.0f} min, {off:.1f} m beside the drawn route (half of the time), "
                   + (f"{len(quiet)} silences of the phone's receiver, the longest {max(t for _, t in quiet):.0f} s" if quiet else "no silence of the phone's receiver"))
        letters, others = phone.at_marks(walk)
        for name, (s, _) in sorted(letters.items(), key=lambda q: STOPS[q[0]]):
            if abs(s - STOPS[name]) > 10:
                found.unsure.append(f"{name}: the phone in {walk.name} puts it at {s:.0f} m, the map at {STOPS[name]:.0f} m. Is the ramp somewhere else?")
        out.append(f"- {walk.name}: letters marked: {', '.join(sorted(letters, key=lambda k: STOPS[k])) or 'none'}" + (f"; other marks: {', '.join(others)}" if others else ""))
    return out


def as_written(answers: dict[str, str]) -> list[str]:
    """Every row with a height, word for word, for whoever holds the photo of the sheet beside it"""
    out = []
    for start, name in [*((f"ramp.{k}", k) for k in SPOT_RAMPS), *((f"step.{n}", called("step", n)) for n in numbers(answers, "step"))]:
        q = row(answers, start)
        if any(q.values()):
            out.append(f"{name}: " + " ".join(p for p in (q.get("what") or q.get("stop"), q.get("metres") and f"+ {q['metres']}", "/".join(q.get(k) or "blank" for k in ("left", "middle", "right")),
                                                           q.get("up_down")) if p))
    return out


def as_json(answers: dict[str, str], found: Found, gps: dict) -> dict:
    out: dict = {"date": answers.get("about.date") or "undated", "walked_by": answers.get("about.name") or "not written"}
    if not found.ask:
        out["lips"] = found.lips
    if found.width is not None:
        out["walk_width_m"] = found.width
        out["narrow"] = found.narrow
    return out | gps


def receiver(path: Path | None) -> dict:
    """The entries that gps_log.py made of the cart's own receiver"""
    if path is None:
        return {}
    try:
        guesses = json.loads(path.read_text(encoding="utf-8"))["guesses"]
        if set(guesses) != {"gps"} or not isinstance(guesses["gps"], dict):
            raise KeyError("gps")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"{path} is no survey-gps.json of gps_log.py ({e!r})") from e
    return {"guesses": guesses}


def report(answers: dict[str, str], found: Found, walks: list[str], gps: dict) -> str:
    def listed(title: str, lines: list[str]) -> list[str]:
        return ["", f"## {title}", "", *(q if q.startswith("- ") else f"- {q}" for q in lines)] if lines else []

    over = ", ".join(f"{sum(abs(q['height_mm']) > h for q in found.lips)} over {h} mm" for h in (13, 20, 25, 30))
    lines = [f"# Campus walk of {answers.get('about.date') or 'an unknown day'}", ""]
    lines += [f"**The lips are not in survey.json yet: {len(found.ask)} open questions.** Until they are answered the exam goes on guessing them."] if found.ask else \
             [f"**The exam gets {len(found.lips)} measured lips** ({over}) in place of its guessed ones."]
    lines += listed("Ask before the lips can be used", found.ask)
    lines += listed("Lips read so far" if found.ask else "Lips", [f"{q['s']:g} m: {abs(q['height_mm']):g} mm {'up' if q['height_mm'] > 0 else 'down'}, "
              f"{ {'all': 'the full width', 'left': 'left side only', 'right': 'right side only'}[q['side']]}, {q['skew_deg']:g} degrees off square" for q in found.lips])
    lines += listed("In the exam as well", ([f"the walk is {found.width:.2f} m wide (middle of the widths)"] if found.width else [])
                    + [f"a {q['kind']} at {q['s']:g} m, {abs(q['side_m']):g} m to the {'left' if q['side_m'] > 0 else 'right'} of the middle" for q in found.narrow])
    lines += listed("Read with an assumption: check these", found.unsure)
    lines += listed("Drops beside the walk, which the exam does not have", found.drops)
    lines += listed("The heights as they were written, left/middle/right", as_written(answers))
    lines += listed("Measured, and nothing the exam takes", found.facts)
    lines += listed("The phone's recordings", walks)
    lines += listed("The cart's own receiver", [f"{k}: {json.dumps(v)}" for k, v in gps.get("guesses", {}).get("gps", {}).items()])
    lines += ["", "## Not measured by this walk", "", "- " + ("Whether the cart's own GPS receiver ever claims centimetres and is wrong." if gps else
              "How the cart's own GPS receiver does: how often it drops out, for how long, and whether it lies. A phone cannot tell."),
              "- The cart itself: grip, brakes, how its casters take a real lip.", ""]
    return "\n".join(lines)


def arguments() -> argparse.Namespace:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sheet", type=Path, action="append", default=[], help="the filled-in PDF, or a table field,value; may be given again")
    a.add_argument("--notes", type=Path, help="a table of loose texts, one line each, as notes.py describes it")
    a.add_argument("--fix", type=Path, action="append", default=[], help="a table field,value whose boxes win over the sheets")
    a.add_argument("--walk", type=Path, action="append", default=[], help="a zip that Sensor Logger exported; may be given again")
    a.add_argument("--pins", type=Path, help="name, latitude, longitude; or a KML file")
    a.add_argument("--gps", type=Path, help="survey-gps.json of gps_log.py")
    a.add_argument("--out", type=Path, default=Path("campus-survey"))
    a.add_argument("--blank", type=Path, help="write an empty table to fill in, and stop")
    args = a.parse_args()
    if not args.sheet and not args.notes and not args.blank:
        a.error("--sheet or --notes is missing")
    if lost := [str(p) for p in [*args.sheet, *args.fix, args.notes, args.pins, args.gps] if p and not p.is_file()]:
        a.error(f"not there, or no file: {', '.join(lost)}")
    if args.out.exists() and not args.out.is_dir():
        a.error(f"{args.out} is a file; --out is a folder")
    return args


def with_notes(answers: dict[str, str], said: loose.Notes, found: Found) -> dict[str, str]:
    """The sheet's boxes and the loose texts together. Where they differ it is a question, and "nothing from A to F" is an answer for the ramps in it."""
    found.ask += said.ask + [f"{k}: the sheet says {answers[k]!r}, a note {v!r}" for k, v in said.answers.items() if answers.get(k) and not alike(answers[k], v)]
    found.unsure += said.unsure
    smooth = {f"ramp.{k}.what": "flush" for k in SPOT_RAMPS if any(a <= min(STOPS[k], FEET.get(k, STOPS[k])) and max(STOPS[k], FEET.get(k, STOPS[k])) <= b for a, b in said.smooth)}
    found.unsure += [f"{k.split('.')[1]}: flush, because a note says there is nothing in the whole stretch around it" for k in smooth if not any(q.startswith(k[:-4]) for q in (*said.answers, *(k for k, v in answers.items() if v)))]
    return {**smooth, **said.answers, **{k: v for k, v in answers.items() if v}}


def drops(said: loose.Notes) -> list[str]:
    """What lies lower beside the walk, the deepest first"""
    return [f"{where}, {side}: {mm:g} mm" + (". DEEP: the loaded cart may tip off it (simulation)" if mm > DEEP else "") for where, mm, side in sorted(said.drops, key=lambda q: -q[1])]


def pinned(path: Path, line, answers: dict[str, str], found: Found) -> dict[str, tuple[float, float]]:
    pins, about = phone.pins(path, line)
    used = {f"{t}.{n}" for t in ("step", "thing") for n in numbers(answers, t)}
    found.unsure += about + [f"the pin {k!r} at {s:.0f} m belongs to no row of the sheet: is something there?" for k, (s, _) in pins.items() if k not in used | set(STOPS)]
    found.unsure += [f"the pin {k} lies at {pins[k][0]:.0f} m, the map has {k} at {STOPS[k]:.0f} m" for k in STOPS if k in pins and abs(pins[k][0] - STOPS[k]) > 10]
    return pins


def main() -> int:
    args = arguments()
    if args.blank:
        args.blank.write_text("field,value\n" + "".join(f"{k},\n" for k in ROWS), encoding="utf-8")
        return 0
    line, found, gps = route(), Found(), receiver(args.gps)
    answers, said = sheets(args.sheet, args.fix, found), loose.read(args.notes, line) if args.notes else None
    if said:
        answers = with_notes(answers, said, found)
        found.drops = drops(said)
    pins = pinned(args.pins, line, answers, found) if args.pins else {}
    lips(answers, pins, found, said)
    widths(answers, found, said)
    things(answers, pins, found)
    slopes(answers, found)
    walks = walked(args.walk, line, found)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "survey.json").write_text(json.dumps(as_json(answers, found, gps), indent=1) + "\n", encoding="utf-8")
    text = report(answers, found, walks, gps)
    (args.out / "report.md").write_text(text, encoding="utf-8")
    print(text)
    return 1 if found.ask else 0


if __name__ == "__main__":
    sys.exit(main())
