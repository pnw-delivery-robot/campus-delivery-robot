#!/usr/bin/env python3
"""Logs what a GPS receiver says while someone carries it along the route, and where it had no centimetre fix. NOT TESTED ON HARDWARE.

    python tools/campus_walk/gps_log.py --port /dev/ttyACM0 --out ~/gps-there      # needs pyserial; Ctrl-C ends it
    python tools/campus_walk/gps_log.py --replay old/raw.nmea --out ~/again        # the same from a recording

Type a stop's letter and Enter when you stand on it. For any receiver that speaks NMEA 0183 over a serial port. The speed is that of the kit on the
parts list, Waveshare's LG290P, by the maker's page: 460800 baud. It writes, line by line, so that a pulled plug loses nothing:

    raw.nmea   every byte as it came, with the computer's clock before each line
    fixes.csv  one row per GGA sentence: time, place, quality, satellites, hdop, age of the corrections, metres along the route
    marks.csv  the letters
    report.md, survey-gps.json   made at the end, or later with --replay: every stretch without a centimetre fix, and entries for the exam,
                                 which survey.py takes with --gps

A receiver gives centimetres only while it gets corrections over the internet. This program sends it none: without a caster running beside it,
the whole walk is one gap, and the report says that instead of making exam entries.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import re
import statistics
import sys
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

from route_stops import ROOT, STOPS, beside, campus_xy, route

BAUD = 460_800
FIXED, QUALITY = 4, {0: "no fix", 1: "plain GPS", 2: "plain GPS with corrections", 3: "military", 4: "fixed, centimetres", 5: "float, decimetres", 6: "a guess", 7: "by hand",
                     8: "simulator"}
NEAR = 1.6                                             # s between a typed letter and the sentence that says where one stood
SHORTEST = 1.6                                         # s: a gap shorter than this for the cart is a hiccup it does not notice
MISSED = 1.5                                           # times the usual time between two sentences: one of them is missing
STEP = 5.0                                             # s: the computer's clock and the receiver's do not drift apart this far by themselves
EDGE = 3.0                                             # m: a fix that comes later than this from the door, or ends sooner, left a gap there
TURNED = 15.0                                          # m walked back: that is a second walk in the same recording
PLENTY = 0.5                                           # share of the walk that has to be fixed before gaps mean anything
LONGEST = 317.0                                        # m of route the exam has for its gaps
ENDS = 15.0                                            # m: a walk has to come this close to both ends
LENGTH = STOPS["F"]
FAR = 40.0                                             # m beside the route, half of the time: that was somewhere else
COLUMNS = ("clock", "utc", "latitude", "longitude", "height", "quality", "satellites", "hdop", "age", "s", "left")


@dataclass
class Fix:
    clock: float                                       # s, the computer's
    utc: str
    latitude: float
    longitude: float
    height: float
    quality: int
    satellites: int
    hdop: float
    age: float                                         # s since the last correction
    talker: str = "GN"                                 # GN: all satellites together
    t: float = 0.0                                     # s since the start, on the receiver's own clock (see on_one_clock)


def checked(sentence: str) -> str | None:
    """What stands between $ and *, or None when the checksum is wrong or missing: a damaged sentence can carry a good-looking place."""
    start, star = sentence.rfind("$"), sentence.rfind("*")
    if start < 0 or star < start:
        return None
    body, total = sentence[start + 1:star], 0
    for c in body:
        total ^= ord(c)
    try:
        return body if int(sentence[star + 1:star + 3], 16) == total else None
    except ValueError:
        return None


def _number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        return math.nan


def _degrees(text: str, half: str) -> float:
    """4135.0679,N -> 41.5845"""
    v = _number(text)
    if not math.isfinite(v) or half not in "NSEW" or not half:
        return math.nan
    whole = int(v / 100)
    return (whole + (v - 100 * whole) / 60) * (-1 if half in "SW" else 1)


def gga(sentence: str, clock: float) -> Fix | None:
    """A GGA sentence of any satellite system, or None"""
    body = checked(sentence)
    if body is None:
        return None
    f = body.split(",")
    if len(f) < 14 or f[0][2:] != "GGA" or not f[6].isdigit():
        return None
    q = Fix(clock, f[1], _degrees(f[2], f[3]), _degrees(f[4], f[5]), _number(f[9]), int(f[6]), int(f[7]) if f[7].isdigit() else 0, _number(f[8]), _number(f[13]), f[0][:2])
    if not (math.isfinite(q.latitude) and math.isfinite(q.longitude)) or (q.latitude, q.longitude) == (0, 0):
        q.quality = 0                                  # it may say what it likes: without a place there is no fix
    return q


def replayed(path: Path) -> Iterator[tuple[float, str]]:
    """(clock, sentence) of a raw.nmea, or of a plain NMEA file: that has no clock, so the sentences' own time is taken"""
    midnights, last, clocked = 0, -1.0, False
    with path.open(encoding="ascii", errors="replace", newline="\n") as f:              # noise may hold a lone carriage return
        for text in f:
            clock, tab, sentence = text.rstrip("\r\n").partition("\t")
            if clocked or tab and math.isfinite(_number(clock)):
                if not tab or not math.isfinite(_number(clock)):
                    continue
                clocked = True
                yield float(clock), sentence
                continue
            body = checked(text)
            t = body.split(",")[1] if body and body[2:5] == "GGA" else ""
            if len(t) >= 6 and math.isfinite(_number(t)):
                now = int(t[:2]) * 3600 + int(t[2:4]) * 60 + float(t[4:])
                midnights += now < last - 43_200
                last = now
                yield now + 86_400 * midnights, text.rstrip("\r\n")


def heard(port: str, baud: int, raw) -> Iterator[tuple[float, str]]:
    """(clock, sentence) from the receiver until Ctrl-C. A pulled plug is waited out: that is a gap too, and the walk goes on."""
    import serial                                      # only here, so that a replay needs no pyserial
    while True:
        try:
            with serial.Serial(port, baud, timeout=1) as wire:
                rest = b""
                while True:
                    rest += wire.read(wire.in_waiting or 1)
                    *whole, rest = rest.split(b"\n")
                    rest = rest[-4096:]                # the wrong speed gives noise without an end
                    for line in whole:
                        clock, text = time.time(), line.decode("ascii", errors="replace").strip()
                        raw.write(f"{clock:.3f}\t{text}\n")
                        yield clock, text
        except (serial.SerialException, OSError) as e:  # noqa: PERF203 - a pulled plug is what this loop is for
            print(f"{port}: {e}. Trying again", file=sys.stderr)
            time.sleep(1)


def letters(path: Path) -> None:
    """Writes every line typed on the keyboard with its time, until the input ends"""
    with path.open("a", newline="", encoding="utf-8", buffering=1) as f:
        for text in sys.stdin:
            if text.strip():
                csv.writer(f).writerow([f"{time.time():.3f}", text.strip()])
                print(f"marked {text.strip()}", file=sys.stderr)


def on_one_clock(fixes: list[Fix]) -> list[Fix]:
    """The sentences with their time on the receiver's own clock, one per moment. A computer's clock may be set in the middle of a walk, and the
    sentences reach it late and in bunches. Where a sentence has no time, or a jump no receiver makes, the computer's clock fills in."""
    out: list[Fix] = []
    own_last: tuple[float, float] | None = None        # what the receiver's clock said, and t then
    known = False                                      # before its first place a receiver may not know the time; afterwards it keeps it
    for q in fixes:
        own = int(q.utc[:2]) * 3600 + int(q.utc[2:4]) * 60 + float(q.utc[4:]) if re.fullmatch(r"\d{6}(\.\d*)?", q.utc) else None
        if not out:
            q.t = 0.0
        else:
            waited = max(q.clock - out[-1].clock, 0.0)
            q.t = out[-1].t + waited
            if own is not None and own_last is not None:
                since = (own - own_last[0] + 43_200) % 86_400 - 43_200
                if since == 0:                         # the same moment again, from another set of satellites
                    if q.talker == "GN" != out[-1].talker:
                        q.t = out[-1].t
                        out[-1] = q
                    continue
                if since > 0 and (known or abs(own_last[1] + since - q.t) < STEP):
                    q.t = max(own_last[1] + since, out[-1].t)
        if own is not None:
            own_last = (own, q.t)
        known = known or q.quality > 0
        out.append(q)
    return out


@dataclass
class Gap:
    start: float                                       # m along the route
    seconds: float                                     # as walked
    metres: float
    cart: float                                        # s the cart needs for it
    refix: float | None = None                         # s from the first place of any kind to the centimetre fix, after a real loss of signal


def gaps(fixes: list[Fix], places: list[tuple[float, float]], speed: float) -> list[Gap]:
    """Every stretch without a centimetre fix that the cart would notice: on the receiver's clock, and never shorter than the cart needs for its metres"""
    usual, good = usual_step(fixes), [i for i, q in enumerate(fixes) if q.quality == FIXED]
    out = []
    if not good:
        return out
    out += [Gap(min(door, places[i][0]) if door else 0.0, 0.0, metres, metres / speed) for door, i, metres in at_doors(fixes, places) if metres > EDGE]
    for i, k in zip(good, good[1:]):
        seconds = fixes[k].t - fixes[i].t
        if k == i + 1 and seconds <= MISSED * usual:
            continue
        inside = [places[j][0] for j in range(i + 1, k + 1) if fixes[j].quality]
        metres = max(abs(s - places[i][0]) for s in inside)
        dark = [j for j in range(i + 1, k) if fixes[j].quality == 0]
        back = fixes[k].t - next(fixes[j].t for j in range(dark[0], k + 1) if fixes[j].quality) if dark else None
        gap = Gap(places[i][0], seconds, metres, max(seconds, metres / speed), back if seconds > SHORTEST else None)
        if gap.cart > SHORTEST:
            out.append(gap)
    return sorted(out, key=lambda q: q.start)


def at_doors(fixes: list[Fix], places: list[tuple[float, float]]) -> list[tuple[float, int, float]]:
    """(the door's metres, the first or last centimetre fix, metres between them), for the door the walk began at and the one it ended at"""
    good, known = [i for i, q in enumerate(fixes) if q.quality == FIXED], [p[0] for q, p in zip(fixes, places) if q.quality]
    doors = [round(s / LENGTH) * LENGTH for s in (known[0], known[-1])]
    return [(door, i, abs(places[i][0] - door)) for door, i in zip(doors, (good[0], good[-1]))]


def usual_step(fixes: list[Fix]) -> float:
    return statistics.median([b.t - a.t for a, b in zip(fixes, fixes[1:]) if b.t > a.t] or [1.0])


def share_fixed(fixes: list[Fix]) -> float:
    span, longest = fixes[-1].t - fixes[0].t, MISSED * usual_step(fixes)
    good = sum(b.t - a.t for a, b in zip(fixes, fixes[1:]) if a.quality == b.quality == FIXED and b.t - a.t <= longest)
    return good / span if span > 0 else 0.0


def walked_back(places: list[float]) -> float:
    """m: how far a walk went both ways"""
    low = high = places[0]
    there = back = 0.0
    for s in places:
        low, high = min(low, s), max(high, s)
        there, back = max(there, s - low), max(back, high - s)
    return min(there, back)


def exam_entries(found: list[Gap]) -> tuple[dict, list[str]]:
    """The gps entries of a survey.json, and notes on them. The exam gives each trip one gap of every length listed."""
    notes, back = [], [q.refix for q in found if q.refix is not None]
    out: dict = {"gap_seconds": {"value": sorted(round(q.cart, 1) for q in found)}}
    if len(back) >= 3:
        out["refix"] = {"low": round(max(min(back) - .1, 0), 1), "typical": round(statistics.median(back), 1), "high": round(max(back) + .1, 1)}
        notes.append(f"after a loss of signal a centimetre fix took {min(back):.1f} to {max(back):.1f} s, {statistics.median(back):.1f} s half of the time")
    else:
        notes.append(f"{len(back)} returns after a real loss of signal: too few to say how long a fix takes to come back (3 are enough)")
    return {"guesses": {"gps": out}}, notes


def wrong_walk(fixes: list[Fix], places: list[tuple[float, float]], found: list[Gap], speed: float) -> str:
    """Why this recording cannot stand for the route, or nothing"""
    seen = [p for q, p in zip(fixes, places) if q.quality]
    if not seen:
        return "The receiver never knew where it was: was its antenna outside, with the sky above it?"
    if statistics.median(abs(p[1]) for p in seen) > FAR:
        return "This was not on the route."
    low, high = min(p[0] for p in seen), max(p[0] for p in seen)
    if low > ENDS or high < LENGTH - ENDS:
        return f"It covers only {low:.0f} m to {high:.0f} m of {LENGTH:.0f}."
    if (fixed := share_fixed(fixes)) >= PLENTY:
        too_long = sum(q.cart * speed + 12 for q in found) > LONGEST
        return "Its gaps together are longer than the exam's route can hold. Walk it again without standing still in a gap." if too_long else ""
    if not any(q.quality == FIXED for q in fixes):
        return "The receiver never had centimetres: did it get corrections?"
    return f"A centimetre fix for {fixed:.0%} of the time says more about the corrections than about the route."


def at_letters(marks: list[tuple[float, str]], fixes: list[Fix], places: list[tuple[float, float]]) -> list[str]:
    """Where the receiver was when a letter was typed, against the map"""
    out = []
    for clock, text in marks:
        k = min(range(len(fixes)), key=lambda i: abs(fixes[i].clock - clock), default=None)
        name = text.strip().upper()
        if k is None or abs(fixes[k].clock - clock) > NEAR or not fixes[k].quality:
            out.append(f"{text}: no place at that moment")
        else:
            out.append(f"{text}: at {places[k][0]:.1f} m, {places[k][1]:+.1f} m beside the route, {QUALITY.get(fixes[k].quality, '?')}"
                       + (f"; the map has it at {STOPS[name]:g} m" if name in STOPS else ""))
    return out


def remarks(fixes: list[Fix], places: list[tuple[float, float]], span: float, refused: bool) -> list[str]:
    out = []
    if abs(fixes[-1].clock - fixes[0].clock - span) > STEP:
        out.append("the computer's clock was set during the walk, or lost touch with the receiver's: the times are the receiver's")
    if not refused:
        out += [f"no fix for the {metres:.1f} m at the door at {door:.0f} m: too short to count" for door, _, metres in at_doors(fixes, places) if 1 < metres <= EDGE]
    if walked_back([p[0] for q, p in zip(fixes, places) if q.quality] or [0.0]) > TURNED:
        out.append("there and back in one recording: the exam gets every gap twice, and one in which you turned round counts too short")
    return out


def report(fixes: list[Fix], places: list[tuple[float, float]], speed: float, marks: list[tuple[float, str]] = ()) -> tuple[str, dict]:
    """-> report.md, and what goes into survey-gps.json (empty when the walk cannot say it)"""
    lines = ["# What the GPS receiver did on the walk", ""]
    fixes, places = clean(fixes, places)
    if len(fixes) < 2:
        return "\n".join([*lines, "**Nothing was recorded.** Is the port right, and the speed? raw.nmea shows what came."]) + "\n", {}
    span, found = fixes[-1].t - fixes[0].t, gaps(fixes, places, speed)
    why_not = wrong_walk(fixes, places, found, speed)
    counts = {k: sum(q.quality == k for q in fixes) for k in sorted({q.quality for q in fixes})}
    entries, notes = ({}, []) if why_not else exam_entries(found)
    notes += remarks(fixes, places, span, bool(why_not))
    lines += [f"**No exam entries. {why_not}**" if why_not else
              f"**Fixed for {share_fixed(fixes):.0%} of the walk, with {len(found)} gaps, the longest {max((q.cart for q in found), default=0):.0f} s for the cart.**"]
    lines += ["", f"- {span / 60:.1f} min, {len(fixes)} sentences, {statistics.median(q.satellites for q in fixes):.0f} satellites half of the time",
              *(f"- {QUALITY.get(k, k)}: {n / len(fixes):.0%} of the sentences" for k, n in counts.items())]
    if found:
        lines += ["", "| Gap starts at | Seconds | Metres | Seconds for the cart |", "| --- | --- | --- | --- |",
                  *(f"| {q.start:.0f} m | {f'{q.seconds:.1f}' if q.seconds else 'at the door'} | {q.metres:.0f} | {q.cart:.0f} |" for q in found), "",
                  f"The cart drives {speed:g} m/s, slower than a walker, so the exam gets the longer time of the two."]
    lines += ["", *(f"- {q}" for q in [*at_letters(marks, fixes, places), *notes]), "",
              "One walk is one hour of one day: satellites and trees change. Whether the receiver ever claims centimetres and is wrong needs a mark whose place is known.", ""]
    return "\n".join(lines), entries


def clean(fixes: list[Fix], places: list[tuple[float, float]]) -> tuple[list[Fix], list[tuple[float, float]]]:
    where = {id(q): p for q, p in zip(fixes, places)}
    fixes = on_one_clock(fixes)
    return fixes, [where[id(q)] for q in fixes]


def typed(path: Path) -> list[tuple[float, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8", errors="replace") as f:
        return [(float(q[0]), q[1]) for q in csv.reader(f) if len(q) == 2 and math.isfinite(_number(q[0]))]


def arguments() -> argparse.Namespace:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = a.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="such as /dev/ttyACM0, /dev/cu.usbmodem1101 or COM5")
    source.add_argument("--replay", type=Path, help="a raw.nmea, or any file of NMEA sentences")
    a.add_argument("--baud", type=int, default=BAUD)
    a.add_argument("--out", type=Path, required=True, help="a new folder")
    args = a.parse_args()
    if args.out.exists() and not args.out.is_dir():
        a.error(f"{args.out} is a file; --out is a folder")
    if args.out.exists() and any(args.out.iterdir()):
        a.error(f"{args.out} is not empty: every walk gets a folder of its own")
    if args.replay and not args.replay.is_file():
        a.error(f"{args.replay} is not a file")
    if args.port and importlib.util.find_spec("serial") is None:
        a.error("python -m pip install pyserial   # first")
    return args


def recorded(sentences: Iterator[tuple[float, str]], file) -> tuple[list[Fix], list[tuple[float, float]]]:
    """Every GGA sentence and its place on the route, written into fixes.csv as it comes, until the sentences end or Ctrl-C"""
    line, table, fixes, places, shown = route(), csv.writer(file), [], [], None
    table.writerow(COLUMNS)
    try:
        for clock, sentence in sentences:
            q = gga(sentence, clock)
            if q is None:
                continue
            last = places[-1] if places else (0.0, 0.0)
            place = beside(line, *campus_xy(q.latitude, q.longitude)) if q.quality else last
            fixes.append(q)
            places.append(place)
            table.writerow([f"{q.clock:.3f}", q.utc, f"{q.latitude:.8f}", f"{q.longitude:.8f}", q.height, q.quality, q.satellites, q.hdop, q.age,
                            f"{place[0]:.1f}", f"{place[1]:.2f}"])
            if q.quality != shown:
                shown = q.quality
                print(f"{place[0]:5.0f} m  {QUALITY.get(shown, shown)}, {q.satellites} satellites", file=sys.stderr)
    except KeyboardInterrupt:
        print(file=sys.stderr)
    return fixes, places


def main() -> int:
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    speed = yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8"))["drivetrain"]["service_speed"]
    if args.port:
        threading.Thread(target=letters, args=(args.out / "marks.csv",), daemon=True).start()
    with (args.out / "raw.nmea").open("w", encoding="ascii", errors="replace", buffering=1) as raw, \
            (args.out / "fixes.csv").open("w", newline="", encoding="utf-8", buffering=1) as f:
        fixes, places = recorded(heard(args.port, args.baud, raw) if args.port else replayed(args.replay), f)
    if args.replay:
        (args.out / "raw.nmea").unlink()               # the recording is where it was
    text, entries = report(fixes, places, speed, typed((args.replay.parent if args.replay else args.out) / "marks.csv"))
    (args.out / "report.md").write_text(text, encoding="utf-8")
    if entries:
        (args.out / "survey-gps.json").write_text(json.dumps(entries, indent=1) + "\n", encoding="utf-8")
    print(text)
    return 0 if entries else 1


if __name__ == "__main__":
    sys.exit(main())
