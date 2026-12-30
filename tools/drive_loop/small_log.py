"""One small log for one drive: what the cart itself knew, simulated or real, in the same shape. No ROS needed to read or write it.

    <name>.drive.json.gz   {"format", "name", "kind": "simulation" or "cart", "code", "heard", "whole", "rows", "events", ...}

resumed  true: the recording began in the middle of the drive
rows     5 a second, COLUMNS in this order; null: this drive's recording doesn't have it
events   [s, what, words] whenever a word changed: mission, position, safety, gps, drives, locked, person, fault

Never in it: pictures, lidar points, how near anybody was, or where people walked (CLAUDE.md rule 3); no names or addresses either: of a program's error
only the words of programs we know are kept, without anything in quotes and without addresses, paths and numbers. `check` refuses what it doesn't know.
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

FORMAT, EVERY, END = 1, 0.2, ".drive.json.gz"          # EVERY: s between two rows
COLUMNS = ("t", "asked_v", "asked_w", "wheels_v", "wheels_w", "x", "y", "heading", "spread", "gps_x", "gps_y", "lean")
T, ASKED_V, ASKED_W, WHEELS_V, WHEELS_W, X, Y, HEADING, SPREAD, GPS_X, GPS_Y, LEAN = range(len(COLUMNS))
FAULT, OTHER = "another program reported an error", "other words"
SAY = r"[A-Za-z0-9 ,:;.-]{0,200}"
WORDS = {                                              # what each kind of event can say. Anything else is written as OTHER
    "mission": rf"driving to [\d.]+ of [\d.]+ m|(arrived|waiting for|needs a person:|standing:){SAY}", "position": rf"sure|unsure:{SAY}", "safety": r"[a-z-]*(:[a-z0-9,-]+)?",
    "gps": "fixed|rough|none", "drives": "auto|(hand|hold):[a-z-]*", "locked": "yes|no", "person": "pressed (Start|stop)", "fault": r"[^'\"@/\\]*"}
BY_ITSELF = ("auto", "hold:sensor-silent", "hold:press-start", "hold:start")       # /drive/mode, from hand.py: no person has the cart
FIELDS = {"format", "name", "kind", "code", "heard", "whole", "rows", "events", "said", "resumed"}
KINDS = ("simulation", "cart")
SAID = {"dangerous", "t"}                              # what a person can add, and what may have been dangerous: the exam's own words
DANGERS = ("touched a person", "touched a thing", "tipped over", "drove over a kerb", "left the walk")
OURS = re.compile(r"^(cart_position|position|route_feed|safety_monitor|front_clearance|curb_detector|lidar_obstacles|ground_points|twist_mux|wheels|imu|gps|tof|"
                  r"controller_server|planner_server|behavior_server|bt_navigator\w*|collision_monitor|lifecycle_manager\w*|local_costmap|global_costmap|motor[ _]driver)\b")
PRIVATE = re.compile(r"""'.*'|".*"|\([^)]*\)|\S*@\S*|\S*/\S*|\S*\\\S*|\b[0-9a-fA-F]{2}([:-][0-9a-fA-F]{2}){2,}\b""")
SAFETY = re.compile(r"^[a-z-]+(:[a-z0-9,-]+)?")        # the reason alone: the distances behind it are how near somebody was


def check(log: dict) -> dict:
    """The log itself, if it holds what it should and nothing else"""
    if log.get("format") != FORMAT:
        raise ValueError(f"a drive log of format {log.get('format')!r}; this program reads {FORMAT}")
    if log.keys() != FIELDS:
        raise ValueError(f"a drive log has the fields {sorted(FIELDS)}; here differ {sorted(log.keys() ^ FIELDS)}")
    if log["kind"] not in KINDS:
        raise ValueError(f"kind is {log['kind']!r} and should be one of {KINDS}")
    if any(len(row) != len(COLUMNS) for row in log["rows"]):
        raise ValueError(f"every row has {len(COLUMNS)} columns: {', '.join(COLUMNS)}")
    strange = [(what, words) for _, what, words in log["events"] if what not in WORDS or known(what, words) != words]
    if strange:
        raise ValueError(f"unknown events, {strange[0]} the first; they are {', '.join(WORDS)}, each with the words that small_log.py lists")
    said = log["said"]
    if not isinstance(said, dict) or said.keys() - SAID or said and said.get("dangerous") not in DANGERS or not isinstance(said.get("t", 0), (int, float)):
        raise ValueError(f'what a person says of a drive is {{"dangerous": one of {DANGERS}, "t": seconds}}, and here it is {said}')
    return log


def known(what: str, words: str) -> str:
    """The words of an event, if they are of the kind that our programs say"""
    return words if re.fullmatch(WORDS[what], words) else OTHER


def make(name: str, kind: str, rows: list, events: list, **more) -> dict:
    about = {"code": "", "heard": [], "whole": True, "said": {}, "resumed": False, **more}
    return check({"format": FORMAT, "name": name, "kind": kind, "rows": rows, "events": sorted(events, key=lambda e: e[0]), **about})


def write(log: dict, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / (log["name"] + END)
    text = json.dumps(check(log), separators=(",", ":"))
    file.write_bytes(gzip.compress(text.encode(), 6, mtime=0))
    return file


def read(file: Path) -> dict:
    return check(json.loads(gzip.decompress(file.read_bytes())))


def reason(safety: str) -> str:
    """The safety monitor's reason without its numbers"""
    found = SAFETY.match(safety)
    return found[0] if found else ""


def fault(who: str, words: str) -> str:
    """An error in the words of a program that we know, without what could name or find a person; of any other program only that there was one.
    hand_drive is not among them: its words can hold the name that somebody gave a gamepad"""
    who = who.strip().lstrip("/").replace(".", " ")
    known = OURS.match(who)
    return f"{known[0]}: {' '.join(re.sub(r'[-+]?[0-9][0-9.]*', '#', PRIVATE.sub(' ', words)).split())[:100]}" if known else FAULT


class Changes:
    """Collects events, and only when a word changed"""

    def __init__(self):
        self.events: list[list] = []
        self.now: dict[str, str] = {}

    def say(self, t: float, what: str, words: str) -> None:
        words = known(what, words)
        if self.now.get(what) != words:
            self.now[what] = words
            self.events.append([t, what, words])


def spans(log: dict, what: str) -> list[tuple[float, float, str]]:
    """[(from, to, words)] of one kind of event, up to the end of the log"""
    found, end = [e for e in log["events"] if e[1] == what], log["rows"][-1][T] if log["rows"] else 0.0
    return [(e[0], after[0] if after else end, e[2]) for e, after in zip(found, [*found[1:], None])]
