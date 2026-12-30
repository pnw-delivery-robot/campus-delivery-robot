"""What people write on a sheet, as numbers: "14", "~1.4 cm", "13/14", "1/2 in", "8%", "flush". Tested in tools/tests/test_campus_walk.py."""
from __future__ import annotations

import csv
import io
import math
import re

UNITS = {"mm": 1.0, "millimeters": 1.0, "millimetres": 1.0, "cm": 10.0, "m": 1000.0, "meters": 1000.0, "metres": 1000.0, "meter": 1000.0, "metre": 1000.0,
         "in": 25.4, "inch": 25.4, "inches": 25.4, '"': 25.4, "ft": 304.8, "feet": 304.8, "foot": 304.8, "'": 304.8}
NOTHING = {"", "-", "--", "?", "na", "n/a", "x", "skip", "skipped", "unknown", "not measured", "didn't measure", "didnt measure", "nm"}
LEVEL = {"0", "flush", "level", "flat", "no step", "zero", "smooth", "straight", "square"}
NO_STEP = LEVEL | {"none", "no", "nothing", "ok"}      # as a height that is level; as the answer to "what is there?" it is not clear
TIMID = r"^(about|approx\.?|approximately|around|abt\.?|ca\.?|max\.?|up to|~|≈|<|=)\s*|\s*(\?+|ish|or so|high|tall|wide)$"      # says nothing about the number
FRACTIONS = {"½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅛": " 1/8", "⅜": " 3/8", "⅝": " 5/8", "⅞": " 7/8"}
NUMBER = r"\d+\s+\d+/\d+|\d+/\d+|\d*\.\d+|\d+\.?"
UNIT = "|".join(sorted((re.escape(u) for u in UNITS), key=len, reverse=True))

HARD_WORDS = re.compile(r"\d\s*(mm|cm|in|inch|inches|\")(?![a-z])|(?<!no )\b(step|curb|kerb|lip|ledge)\b")      # beside "flush" they are a contradiction


class Unreadable(ValueError):
    """Something is written there, and it is not clear what it means."""


def tidy(text: object, decimals: int = 2) -> str:
    """Small letters, plain signs. A comma with up to `decimals` digits behind it is a decimal comma."""
    out = str(text if text is not None else "").strip().lower()
    for a, b in {**FRACTIONS, "’": "'", "′": "'", "‘": "'", "”": '"', "“": '"', "″": '"', "''": '"', "−": "-", "–": "-", "—": "-"}.items():
        out = out.replace(a, b)
    out = re.sub(rf"(?<=\d),(?=\d{{1,{decimals}}}(?!\d))", ".", out)
    return re.sub(r"\s+", " ", out).strip()


def has_unit(text: object) -> bool:
    return re.search(rf"\d\.?\s*(?:{UNIT})(?![a-z])", tidy(text)) is not None


def nothing(text: object) -> bool:
    return tidy(text).rstrip(".") in NOTHING


def _value(number: str) -> float:
    total = 0.0
    for part in number.split():
        top, _, bottom = part.partition("/")
        if bottom and not float(bottom):
            raise Unreadable(f"{number!r} divides by nothing")
        total += float(top) / float(bottom) if bottom else float(top)
    return total


def length_mm(text: object, unit: str, pick=max) -> float | None:
    """In mm, or None where nothing is written. A number without a unit is in `unit`. Of several numbers `pick` takes one: a step is as bad as
    its highest part, a walk as narrow as its narrowest. "13/14" and "14,20" are two heights, "2,65" is a width and "1/2 in" half an inch."""
    t = tidy(text, 1 if unit == "mm" else 2)
    if nothing(t):
        return None
    t = re.sub(r"^\((.*)\)$|^\"(.*)\"$", lambda m: m[1] or m[2] or "", t)
    if t.rstrip(".") in NO_STEP:
        return 0.0
    for _ in range(2):                                          # "about 14?"
        t = re.sub(TIMID, "", t)
    t = re.sub(r"\s*/\s*", "/", re.sub(r"^half (an? )?(?=in)", "1/2 ", t))
    t = re.sub(r"\b(\d+)-(\d+/\d+)", r"\1 \2", t)              # 1-1/2" is one and a half inches, no range
    t = re.sub(r"(?<=\d) (?=\d+(\.\d+)?(?![\d/]))", " to ", t)
    if re.fullmatch(r"(\d+ )?\d+/(2|4|8|16|32)", t) and _value(t.split()[-1]) < 1:
        raise Unreadable(f"{str(text).strip()!r}: inches, or something else? Write the unit")
    whole = re.fullmatch(rf"(?:({NUMBER})\s*(?:ft|feet|foot|')\s*(?:and\s*)?)({NUMBER})\s*(?:in|inch|inches|\")?", t)
    if whole:
        return _value(whole[1]) * UNITS["ft"] + _value(whole[2]) * UNITS["in"]
    if "/" in t and not re.search(r"(in|inch|inches|\"|ft|feet|')\b|\"$", t):
        t = t.replace("/", " to ")                              # heights in mm: nobody writes 13/14 of a millimetre
    parts = re.split(r"\s*(?:-|to|or|and|&|;|,|\|)\s*", t)
    units = re.findall(rf"(?:{NUMBER})\s*({UNIT})(?![a-z])", t)
    found = []
    for part in parts:
        m = re.fullmatch(rf"[~≈<]?\s*({NUMBER})\s*({UNIT})?\.?", part.strip())
        if not m:
            raise Unreadable(f"{str(text).strip()!r} is no length")
        found.append(_value(m[1]) * UNITS[m[2] or (units[-1] if units else unit)])
    return pick(found)


def degrees(text: object) -> float | None:
    """A slope in degrees, always positive; "8%" and "1:12" are turned into degrees."""
    t = tidy(text)
    if nothing(t):
        return None
    if t.rstrip(".") in LEVEL:
        return 0.0
    t = re.sub(r"^(about|approx\.?|around|ca\.?|max\.?|~|≈|\+|-)\s*|\s*\?+$", "", t)
    ratio = re.fullmatch(r"1\s*(?::|in|/)\s*(\d+(?:\.\d+)?)", t)
    if ratio:
        if not float(ratio[1]):
            raise Unreadable(f"{str(text).strip()!r} is no slope")
        return math.degrees(math.atan(1 / float(ratio[1])))
    values = []
    for part in re.split(r"\s*(?:-|to|or|/)\s*", t):
        m = re.fullmatch(r"(\d*\.\d+|\d+\.?)\s*(%|percent|°|º|deg\.?|degrees?|d)?", part)
        if not m:
            raise Unreadable(f"{str(text).strip()!r} is no slope")
        percent = (m[2] or ("%" if "%" in t else "")) in ("%", "percent")
        values.append(math.degrees(math.atan(float(m[1]) / 100)) if percent else float(m[1]))
    return max(values)


def table(text: str) -> list[list[str]]:
    """The cells of a table from any office program: Excel writes ; in half of the world. A quotation mark that never ends would swallow the rest."""
    between = max(",;\t", key=text.splitlines()[0].count) if text.strip() else ","
    try:
        return [[c.strip() for c in q] for q in csv.reader(io.StringIO(text, newline=""), delimiter=between, strict=True) if any(c.strip() for c in q)]
    except csv.Error as e:
        raise SystemExit(f"The table cannot be read ({e}). Is there a quotation mark that is never closed?") from e


def one_of(text: object, words: dict[str, str]) -> str | None:
    """The one meaning of the words that are known; None where nothing is written."""
    if nothing(text):
        return None
    said = re.findall(r"[a-z]+|[↑↓←→⬆⬇]", tidy(text))
    found = {words[w] for w in said if w in words}
    if len(found) == 1 and not {"not", "back", "facing", "return", "returning"} & set(said):
        return found.pop()
    raise Unreadable(f"{str(text).strip()!r} is none of {', '.join(sorted(set(words.values())))}")


def up_or_down(text: object) -> str | None:
    return one_of(text, {"up": "up", "u": "up", "↑": "up", "⬆": "up", "upward": "up", "upwards": "up", "uphill": "up", "rise": "up", "rises": "up", "higher": "up",
                         "down": "down", "d": "down", "dn": "down", "↓": "down", "⬇": "down", "downward": "down", "downwards": "down", "downhill": "down", "drop": "down", "drops": "down", "lower": "down"})


def left_or_right(text: object) -> str | None:
    if re.fullmatch(r"(l|left)\W*(and|or)?\W*(r|right)|(r|right)\W*(and|or)?\W*(l|left)", tidy(text)):
        return "both"
    return one_of(text, {"left": "left", "l": "left", "←": "left", "right": "right", "r": "right", "→": "right", "both": "both", "middle": "middle",
                         "m": "middle", "center": "middle", "centre": "middle"})


def letter(text: object, known) -> str | None:
    """A stop's letter: "d1", "D-1" and "stop D 1" are D1."""
    if nothing(text):
        return None
    t = re.sub(r"^((just )?after|past|door|stop|spot|letter|at|point|pin)(?=[^a-z])", "", tidy(text)).upper()
    t = re.sub(r"[^A-Z0-9]", "", t)
    if t in known:
        return t
    if any(k.startswith(t) for k in known) and t:
        raise Unreadable(f"{str(text).strip()!r} could be any of {', '.join(k for k in known if k.startswith(t))}")
    raise Unreadable(f"{str(text).strip()!r} is no letter on the map")
