"""The way from the Student Union to Calumet Hall out of the route graph, and which pieces of it the cart drives by itself. ROS-free, tested in
test/test_route_graph.py. tools/walk_map.py makes the walk map from the same links, so the route always lies on it.
"""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path
from typing import NamedTuple

from cart_navigation.route import Route, angle_between

START, GOAL = "SULB", "Calumet Hall"                   # names of nodes in the graph
ON_THE_LINE = 1.0                                      # m: a place of by_hand.json farther than this from the route belongs to another campus
LOOKS, STANDS = math.radians(55), 0.9                  # turned so far, or so many m beside it, the cart is not on the route. route_feed's own limits: 60 degrees, 1 m
FREE = 0.5                                             # m between the cart and a stretch for a person, for the error of the cart's place
SHORTEST = 3.0                                         # m: a shorter piece is not worth a press of Start


def links_of(graph: dict) -> dict[tuple[int, int], dict]:
    """(from node, to node) -> the outdoor links: "m" metres, "line" [(x, y), ...], "kind" """
    out = {}
    for f in graph["features"]:
        p = f["properties"]
        if f["geometry"]["type"] != "Point" and not p["metadata"].get("indoor"):
            line = [tuple(q) for part in f["geometry"]["coordinates"] for q in part]
            out[p["startid"], p["endid"]] = {"m": p["metadata"]["length_m"], "line": line, "kind": p["metadata"]["kind"]}
    return out


def shortest(graph: dict, without: tuple[int, int] | None = None) -> list[tuple[int, int]]:
    """The links of the shortest outdoor way from START to GOAL, in order; none when there is no way. without: a link that is shut, both ways"""
    ends = {f["properties"]["metadata"]["name"]: f["properties"]["id"] for f in graph["features"] if "name" in f["properties"].get("metadata", {})
            and f["geometry"]["type"] == "Point"}
    ways: dict[int, list] = {}
    for (a, b), link in links_of(graph).items():
        if without not in ((a, b), (b, a)):
            ways.setdefault(a, []).append((b, link["m"]))
    queue, done = [(0.0, ends[START], [])], set()
    while queue:
        metres, node, way = heapq.heappop(queue)
        if node == ends[GOAL]:
            return way
        if node not in done:
            done.add(node)
            for to, m in ways.get(node, []):
                heapq.heappush(queue, (metres + m, to, [*way, (node, to)]))
    return []


def line_of(graph: dict, way: list[tuple[int, int]]) -> list[tuple[float, float]]:
    """The links of a way as one line."""
    links, out = links_of(graph), []
    for link in way:
        out += [q for q in links[link]["line"] if not out or math.dist(q, out[-1]) > .01]
    return out


class ByHand(NamedTuple):
    begin: float                                       # metres along the route
    end: float
    why: str


class Piece(NamedTuple):
    begin: float                                       # metres along the whole route
    end: float
    points: list[tuple[float, float]]
    then: str                                          # what ends it


def _by_hand(file: Path, route: Route) -> list[ByHand]:
    """The stretches a person drives, in order. ValueError when one of them is not on this route"""
    out = []
    for q in json.loads(file.read_text(encoding="utf-8"))["stretches"]:
        (a, off_a), (b, off_b) = route.nearest(*q["from"]), route.nearest(*q["to"])
        if max(off_a, off_b) > ON_THE_LINE or b <= a:
            raise ValueError(f"{file.name} does not fit this campus: '{q['why']}' is not on the route")
        out.append(ByHand(a, b, q["why"]))
    return sorted(out)


class Way:
    """The whole route one way, with the stretches that a person drives. nose, tail: m from the cart's place to its front and to its back"""

    def __init__(self, graph: Path, by_hand: Path, back: bool, nose: float, tail: float):
        try:
            g = json.loads(graph.read_text(encoding="utf-8"))
            line = line_of(g, shortest(g))
            there = Route(line)
            stretches = _by_hand(by_hand, there)
        except (OSError, KeyError, TypeError, ValueError) as e:
            raise ValueError(f"no route: {e!r}" if isinstance(e, (KeyError, TypeError)) else f"no route: {e}") from None
        self.route = Route(line[::-1]) if back else there
        self.to = START if back else GOAL
        self.by_hand = [ByHand(there.length - q.end, there.length - q.begin, q.why) for q in stretches[::-1]] if back else stretches
        self.before, self.behind = nose + FREE, tail + FREE       # m: so far from a stretch the cart's place stays, the whole cart is outside then

    def from_here(self, x: float, y: float, heading: float) -> Piece | str:
        """The piece the cart may drive from where it stands to the next stretch for a person, or to the end; or why there is none, in words for that person"""
        whole = self.route.length
        s = self.route.nearest_along(x, y, heading, 0.0, whole, STANDS, LOOKS)
        askew = "the cart does not look along the route to " + self.to
        if s is None:
            near, off = self.route.nearest(x, y)
            return f"the cart does not stand on the route: {off:.1f} m beside it" if off > STANDS else f"{askew}, at {near:.0f} m"
        for q in self.by_hand:
            if q.begin - self.before - SHORTEST < s < q.end + self.behind:
                there = "to the end" if q.end > whole - .2 else f"to {math.ceil(q.end + self.behind)} m"
                return f"drive by hand {there}, {q.why}"
        nxt = next((q for q in self.by_hand if q.begin > s), None)
        end = nxt.begin - self.before if nxt else whole
        if end - s < SHORTEST:
            return f"the cart is at the end of the route to {self.to}"
        if angle_between(heading, self.route.heading(s + 1.0)) > LOOKS:       # just before a corner. route_feed looks at this metre before a trip and would wait
            return f"{askew}, at {s:.0f} m: turn it a little into the corner"
        a, b = round(s / .1), round(end / .1)
        points = [self.route.at(k * .1) for k in range(a, b + 1)]
        return Piece(s, end, points, f"then by hand: {nxt.why}" if nxt else f"then {self.to}")
