"""The lettered stops of the survey map (docs/survey/route_survey_stops.png) and the route they stand on, as metres from the Student Union."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "cart_navigation")]
from cart_navigation.route import Route  # noqa: E402 - found through the path above
from gen_campus import dijkstra  # noqa: E402 - the same

GRAPH = ROOT / "cart_navigation/graphs/pnw_hammond.geojson"
META = ROOT / "worlds_src/indiana/meta.json"
START, GOAL = "SULB", "Calumet Hall"

STOPS = {"A": 0.0, "B1": 17.0, "B2": 37.0, "C1": 49.0, "C2": 56.0, "D1": 120.0, "D2": 196.0, "D3": 271.0, "E1": 293.0, "E2": 299.0, "F": 325.5}
# where the campus model has the foot of each ramp: the exam's cart meets it there, so that is where its lip has to lie
FEET = {"B1": 16.6, "C2": 56.7, "E1": 292.6, "E2": 299.2}
MODEL_WAY = {"B1": "down", "C2": "up", "E1": "down", "E2": "up"}


def campus_xy(lat: float, lon: float) -> tuple[float, float]:
    meta = json.loads(META.read_text(encoding="utf-8"))
    return (lon - meta["lon0"]) * math.cos(math.radians(meta["lat0"])) * 111320, (lat - meta["lat0"]) * 110574


def latlon(x: float, y: float) -> tuple[float, float]:
    meta = json.loads(META.read_text(encoding="utf-8"))
    return meta["lat0"] + y / 110574, meta["lon0"] + x / (math.cos(math.radians(meta["lat0"])) * 111320)


def route() -> Route:
    """The planned way between the two buildings, outdoors, out of the committed route graph."""
    features = json.loads(GRAPH.read_text(encoding="utf-8"))["features"]
    named, ways = {}, {}
    for f in features:
        p = f["properties"]
        if f["geometry"]["type"] == "Point":
            named[p.get("metadata", {}).get("name")] = p["id"]
        elif not p["metadata"].get("indoor"):
            ways.setdefault(p["startid"], []).append((p["endid"], p["metadata"]["length_m"], f["geometry"]["coordinates"][0]))
    _, pieces = dijkstra(ways, named[START], named[GOAL])
    return Route([xy for piece in pieces for xy in piece])


def beside(line: Route, x: float, y: float) -> tuple[float, float]:
    """-> metres along the route, and metres to the left of it (right is negative)"""
    s, off = line.nearest(x, y)
    (x0, y0), h = line.at(s), line.heading(max(s, .5))
    return s, math.copysign(off, -(x - x0) * math.sin(h) + (y - y0) * math.cos(h))
