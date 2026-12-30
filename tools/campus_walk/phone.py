"""Reads what the phone recorded on the walk: Sensor Logger's "CSV in Zip File" and a list of pins.

What a phone cannot tell: how the cart's own receiver does. A phone is off by metres and never says "fixed", so nothing here becomes a GPS number
of the exam. It places the marks and says where the walk really went.
"""
from __future__ import annotations

import csv
import io
import math
import re
import statistics
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import written
from route_stops import STOPS, beside, campus_xy

WANTED = ("location.csv", "annotation.csv", "metadata.csv")
LARGEST = 200_000_000                                  # bytes of one table: more is no walk
STOOD = 10.0                                           # s one stands still at a letter before tapping the pencil
SILENT = 3.0                                           # s without a new place that count as a gap in the phone's own fixes
FAR = 40.0                                             # m beside the route: that place has nothing to do with it


@dataclass
class Walk:
    """One recording. Places are (seconds since the start, metres along the route, metres to the left, the phone's own guess of its error)."""
    name: str
    places: list[tuple[float, float, float, float]] = field(default_factory=list)
    marks: list[tuple[float, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def number(text: object) -> float:
    try:
        return float(str(text).strip())
    except ValueError:
        return math.nan


def decoded(data: bytes) -> str:
    """Text from any app: Excel on Windows still writes the old code page, and some write UTF-16"""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig").replace("\0", "")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace").replace("\0", "")


def _tables(path: Path) -> dict[str, list[dict[str, str]]]:
    """The wanted tables of a zip or a folder, by name in small letters. Nothing is unpacked onto the disk."""
    raw: dict[str, bytes] = {}
    if path.is_dir():
        raw = {p.name.lower(): p.read_bytes() for p in sorted(path.rglob("*.csv")) if p.name.lower() in WANTED and p.stat().st_size < LARGEST}
    else:
        with zipfile.ZipFile(path) as z:
            for entry in z.infolist():
                name = Path(entry.filename).name.lower()
                if name in WANTED and name not in raw and "__MACOSX" not in entry.filename:
                    if entry.file_size > LARGEST:
                        raise ValueError(f"{path.name}: {entry.filename} is too large for a walk")
                    raw[name] = z.read(entry)
    out = {}
    for name, data in raw.items():
        text = decoded(data)
        out[name] = [{(k or "").strip().lower(): (v or "") for k, v in row.items() if not isinstance(v, list)} for row in csv.DictReader(io.StringIO(text))]
    return out


def seconds(row: dict[str, str]) -> float:
    """Since the recording began. An export without that column still has the clock, in nanoseconds."""
    own = number(row.get("seconds_elapsed"))
    return own if math.isfinite(own) else number(row.get("time")) / 1e9


def said(row: dict[str, str]) -> str:
    """The text of a mark. The app's page does not name that column, so: the one called text, else the last that is no number."""
    if row.get("text", "").strip():
        return row["text"]
    words = [v for k, v in row.items() if k not in ("time", "seconds_elapsed") and v.strip() and not math.isfinite(number(v))]
    return words[-1] if words else ""


def read(path: Path, line) -> Walk:
    walk = Walk(path.name)
    try:
        tables = _tables(path)
    except (zipfile.BadZipFile, zlib.error, csv.Error, OSError, RuntimeError, ValueError) as e:       # a password is a RuntimeError
        walk.notes.append(f"cannot be opened ({e}): ask for the export again, as \"CSV in Zip File\"")
        return walk
    rows = tables.get("location.csv")
    if not rows:
        walk.notes.append("has no Location.csv: Location was off, it was exported in another format, or this is a zip of zips")
        return walk
    seen, bad, far = set(), 0, 0
    for row in rows:
        t, lat, lon = seconds(row), number(row.get("latitude")), number(row.get("longitude"))
        if not (math.isfinite(t) and abs(lat) <= 90 and abs(lon) <= 180) or (lat, lon) == (0, 0):
            bad += 1
            continue
        if t in seen or t < -1:                        # a place from before the start is an old one the phone still knew
            continue
        seen.add(t)
        s, left = beside(line, *campus_xy(lat, lon))
        if abs(left) > FAR:
            far += 1
            continue
        walk.places.append((t, s, left, number(row.get("horizontalaccuracy"))))
    walk.places.sort()
    if bad:
        walk.notes.append(f"{bad} of {len(rows)} places are damaged and left out")
    if far:
        walk.notes.append(f"{far} of {len(rows)} places are more than {FAR:.0f} m from the route and left out")
    walk.marks = sorted((seconds(r), said(r).strip()) for r in tables.get("annotation.csv", []) if math.isfinite(seconds(r)) and said(r).strip())
    if not walk.marks:
        walk.notes.append("has no marks: nobody tapped the pencil, so the letters cannot be placed")
    return walk


def at_marks(walk: Walk) -> tuple[dict[str, tuple[float, float]], list[str]]:
    """letter -> (metres along, metres left) where the phone says one stood, and the marks that are no letter"""
    found, others = {}, []
    for t, text in walk.marks:
        try:
            name = written.letter(text, STOPS)
        except written.Unreadable:
            name = None
        near = [p for p in walk.places if t - STOOD <= p[0] <= t + 2]
        if name is None or not near:
            others.append(text if name is None else f"{name} (no place recorded then)")
            continue
        if name in found:                              # on the way back; each way has its own recording
            others.append(f"{name} again")
            continue
        found[name] = (statistics.median(p[1] for p in near), statistics.median(p[2] for p in near))
    return found, others


def gaps(walk: Walk) -> list[tuple[float, float]]:
    """(metres along, seconds) of every silence of the phone's receiver"""
    return [(a[1], b[0] - a[0]) for a, b in zip(walk.places, walk.places[1:]) if b[0] - a[0] > SILENT]


def _kml(text: str) -> list[tuple[str, float, float]]:
    found = []
    for block in re.findall(r"<Placemark\b.*?</Placemark>", text, re.DOTALL | re.IGNORECASE):
        name = re.search(r"<name>(.*?)</name>", block, re.DOTALL | re.IGNORECASE)
        at = re.search(r"<coordinates>\s*([-\d.]+),([-\d.]+)", block, re.IGNORECASE)
        if at:
            found.append((re.sub(r"<!\[CDATA\[|\]\]>", "", name[1]).strip() if name else "", number(at[2]), number(at[1])))
    return found


def _lines(text: str) -> list[tuple[str, float, float]]:
    found = []
    for row in text.splitlines():
        point = re.search(r"POINT\s*\(\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)[^)]*\)", row, re.IGNORECASE)          # Google My Maps: longitude first
        at = re.search(r"(-?\d{1,2}\.\d{3,})\s*[,;\t ]\s*(-?\d{1,3}\.\d{3,})", row)
        if point:
            rest = (row[:point.start()] + row[point.end():]).strip(' ,;\t"')
            found.append((next(csv.reader([rest]), [""])[0].strip() if rest else "", float(point[2]), float(point[1])))
        elif at:
            found.append(((row[:at.start()] + " " + row[at.end():]).strip(" ,;:\t\"()@"), float(at[1]), float(at[2])))
    return found


def _unzipped(data: bytes) -> bytes:
    """A KMZ is a KML in a zip"""
    if data[:2] != b"PK":
        return data
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return next((z.read(k) for k in z.infolist() if k.filename.lower().endswith(".kml") and k.file_size < LARGEST), b"")
    except (zipfile.BadZipFile, zlib.error, OSError, RuntimeError):
        return b""


def pins(path: Path, line) -> tuple[dict[str, tuple[float, float]], list[str]]:
    """name -> (metres along, metres left). Takes a table with name, latitude and longitude, a KML or KMZ file, Google My Maps' table, or lines like
    "step 3: 41.58, -87.47"."""
    text = decoded(_unzipped(path.read_bytes()))
    found = _kml(text) if "<kml" in text[:2000].lower() else _lines(text)
    out, notes = {}, []
    for i, (name, lat, lon) in enumerate(found, 1):
        if not (abs(lat) <= 90 and abs(lon) <= 180):
            notes.append(f"pin {name or i} has no place on earth")
            continue
        s, left = beside(line, *campus_xy(lat, lon))
        if abs(left) > FAR:
            notes.append(f"pin {name or i} is {abs(left):.0f} m from the route and left out")
            continue
        if not name:
            notes.append(f"a pin at {s:.0f} m has no name")
        key = pin_name(name) or f"pin {i}"
        if key in out:
            notes.append(f"two pins are called {key}, at {out[key][0]:.0f} m and at {s:.0f} m: the first is used. Is there a step without a row?")
            continue
        out[key] = (s, left)
    if not found:
        notes.append(f"{path.name} holds no pins that can be read. Name, latitude and longitude as decimal degrees, or a KML file, can be")
    return out, notes


def pin_name(name: str) -> str:
    """"Step 3", "no. 3" and "3" are step.3; a letter of the map stays that letter"""
    n = re.fullmatch(r"(?:step|lip|no\.?|number|#)?\s*(\d{1,3})", name.strip(), re.IGNORECASE)
    if n:
        return f"step.{int(n[1])}"
    thing = re.fullmatch(r"(?:thing|object)\s*(\d{1,3})", name.strip(), re.IGNORECASE)
    if thing:
        return f"thing.{int(thing[1])}"
    try:
        return written.letter(name, STOPS) or name
    except written.Unreadable:
        return name
