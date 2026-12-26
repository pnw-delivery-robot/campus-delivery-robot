#!/usr/bin/env python3
"""The pages that describe today's route must give the numbers of the committed route graph.

    python tests/route_numbers_check.py

Reads `cart_navigation/graphs/pnw_hammond.geojson` (written by tools/gen_campus.py) and works out the shortest way
from SULB to Calumet Hall that stays outdoors, in metres along the middle of the walks
(on the map: nobody has measured it on foot), and the graph's size. Then
it reads the live pages (README, CLAUDE.md, docs/, .claude/skills/) and fails where one gives another route length
or another number of nodes or edges. Dated records keep the number of their day and are not read: log/,
docs/reports/, docs/spikes/ and docs/unity/research/.
"""
import heapq
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH = "cart_navigation/graphs/pnw_hammond.geojson"
LIVE = ("README.md", "CLAUDE.md", "docs/", ".claude/skills/")
DATED = ("docs/reports/", "docs/spikes/", "docs/unity/research/")
START, GOAL = "SULB", "Calumet Hall"
ROUTE_M = range(200, 500)        # a length in this range, in a sentence about the route, is taken for the route's length

SENTENCE = re.compile(r"(?:[^.|]|\.(?=\S))+")            # up to a full stop or a table cell's edge; 325.5 stays whole
ABOUT_ROUTE = re.compile(r"\broute\b(?! graph)|(?:SULB|Student Union).*Calumet Hall|Calumet Hall.*(?:SULB|Student Union)", re.S | re.I)
METRES = re.compile(r"(?<![\d.,$])(\d{3}(?:\.\d+)?)(?:\s|&nbsp;|-)*(?:m|met(?:er|re)s?)\b", re.I)     # 276 m, 276m, 276 meters, 276-metre
GRAPH_SIZE = re.compile(r"(\d+)\s*(?:nodes|points)\b[^.|]*?(\d+)\s*(?:directed\s+)?(?:edges|links)\b", re.S | re.I)


def graph_numbers(graph: dict) -> tuple[float, int, int]:
    """Length of the shortest outdoor route, number of nodes, number of directed edges."""
    nodes = [f["properties"] for f in graph["features"] if f["geometry"]["type"] == "Point"]
    edges = [f["properties"] for f in graph["features"] if f["geometry"]["type"] != "Point"]
    named = {n["metadata"]["name"]: n["id"] for n in nodes if "metadata" in n}
    ways: dict[int, list[tuple[int, float]]] = {}
    for e in edges:
        if not e["metadata"].get("indoor"):
            ways.setdefault(e["startid"], []).append((e["endid"], e["metadata"]["length_m"]))
    queue, done = [(0.0, named[START])], set()
    while queue:
        length, node = heapq.heappop(queue)
        if node == named[GOAL]:
            return length, len(nodes), len(edges)
        if node not in done:
            done.add(node)
            for to, metres in ways.get(node, []):
                heapq.heappush(queue, (length + metres, to))
    raise ValueError(f"no outdoor route from {START} to {GOAL} in {GRAPH}")


def problems(text: str, route: float, nodes: int, edges: int) -> list[tuple[int, str]]:
    """(line, what is wrong) for every number in the text that is not the graph's."""
    found = []
    for sentence in SENTENCE.finditer(text):
        if ABOUT_ROUTE.search(sentence.group()):
            for m in METRES.finditer(sentence.group()):
                # 325 m and 325.5 m are both right for 325.51: within one unit of the last digit written
                unit = 10.0 ** -len(m[1].partition(".")[2])
                if int(float(m[1])) in ROUTE_M and abs(float(m[1]) - route) >= unit:
                    found.append((sentence.start() + m.start(), f"route of {m[1]} m; the map gives {route:.1f} m"))
    for m in GRAPH_SIZE.finditer(text):
        if (int(m[1]), int(m[2])) != (nodes, edges):
            found.append((m.start(), f"{m[1]} nodes and {m[2]} edges; the map has {nodes} and {edges}"))
    return [(text.count("\n", 0, at) + 1, what) for at, what in sorted(found)]


def main() -> int:
    route, nodes, edges = graph_numbers(json.loads((ROOT / GRAPH).read_text(encoding="utf-8")))
    listed = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    pages = [p for p in listed.splitlines() if p.startswith(LIVE) and not p.startswith(DATED)]
    wrong = [f"{p}:{line}  {what}" for p in pages
             for line, what in problems((ROOT / p).read_text(encoding="utf-8"), route, nodes, edges)]
    print(*wrong, sep="\n")
    print(f"route {route:.1f} m, {nodes} nodes, {edges} edges: {len(wrong)} wrong numbers in {len(pages)} pages")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
