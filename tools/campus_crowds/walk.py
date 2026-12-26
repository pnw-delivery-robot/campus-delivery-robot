"""Give every trip a way over the campus walks, let SUMO walk them, count people per walk and quarter hour."""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from campus_crowds.day import LOTS
from campus_crowds.walks import TASTES

# SUMO's strip model as we run it. With its defaults hundreds of people a day locked up face to face on the 2 m walk by
# Gyte, at a flow a real walk of that width carries easily: a third of the strips is kept for the other direction, but
# not where walks meet, and the random dawdling (10 % off everyone's wished speed) is off (docs/campus-crowds.md).
STRIPS = ["--pedestrian.striping.stripe-width", "0.5", "--pedestrian.striping.reserve-oncoming", "0.34",
          "--pedestrian.striping.reserve-oncoming.junctions", "0", "--pedestrian.striping.dawdling", "0"]
BIN = 900                               # seconds: the 15 minutes the rerouting repository works in


def tool(name):
    beside = Path(sys.executable).with_name(name)
    found = str(beside) if beside.exists() else shutil.which(name)
    if not found:
        sys.exit(f"{name} not found: pip install eclipse-sumo==1.29.0.1")
    return found


def assign(trips, walks, seed):
    """-> [(depart, speed, edge ids, first node, trip)], sorted by depart. Trips with no door on the graph are counted out."""
    rng = np.random.default_rng([seed, 1])
    lot_of, out, lost = {}, [], {}
    stalls = np.array([s for s, _ in walks.lots])
    lot_nodes = [n for _, n in walks.lots]

    def lot(person, building):
        if person not in lot_of:
            dist, _ = walks.tree(0, walks.doors[building][0])
            w = stalls * np.exp(-np.array([dist[n] for n in lot_nodes]) / 150.0)
            lot_of[person] = lot_nodes[rng.choice(len(w), p=w / w.sum())]
        return [lot_of[person]]

    for t in trips:
        a, b = t.origin, t.target
        bad = next((x for x in (a, b) if x != LOTS and x not in walks.doors), None)
        if bad or a == b:
            lost[bad or a] = lost.get(bad or a, 0) + 1
            continue
        start = lot(t.person, b) if a == LOTS else walks.doors[a]
        end = lot(t.person, a) if b == LOTS else walks.doors[b]
        taste = int(rng.integers(TASTES))
        # the door that gives the shortest way
        best = min((walks.tree(taste, s)[0][e], s, e) for s in start for e in end)
        if best[0] == 0:
            continue
        ids = walks.edge_ids(walks.tree(taste, best[1])[1][best[2]])
        go = t.depart if t.arrive_by is None else max(t.depart, t.arrive_by - walks.length(ids) / t.speed)
        out.append((go, t.speed, ids, best[1], t))
    out.sort(key=lambda r: r[0])
    return out, lost


def write_people(routes, path: Path, t0=0.0, t1=math.inf):
    with open(path, "w") as f:
        f.write('<routes>\n<vType id="walker" vClass="pedestrian" speedFactor="1"/>\n')
        for i, (go, v, ids, _, _) in enumerate(routes):
            if t0 <= go < t1:
                f.write(f'<person id="p{i}" type="walker" depart="{go:.1f}"><walk edges="{" ".join(f"e{k}" for k in ids)}" speed="{v:.2f}"/></person>\n')
        f.write("</routes>\n")


def run_sumo(net, people, out: Path, step=0.5, seed=1):
    log = out / "sumo.log"
    r = subprocess.run([tool("sumo"), "-n", str(net), "-r", str(people), "--step-length", str(step), "--seed", str(seed),
                        "--tripinfo-output", str(out / "trips.xml"), "--vehroute-output", str(out / "ways.xml"),
                        "--vehroute-output.exit-times", "--no-step-log", "--ignore-route-errors", "--time-to-teleport", "-1",
                        *STRIPS, "--log", str(log)], capture_output=True, text=True, check=False)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])


def read_back(out: Path, routes):
    """-> (entries, walked): entries = array of (edge id, enter s, person); walked = (id, metres, seconds, wished speed)."""
    entries = []
    for _, el in ET.iterparse(out / "ways.xml"):
        if el.tag != "person":
            continue
        i = int(el.attrib["id"][1:])
        w = el.find("walk")
        if w is not None and w.get("exitTimes"):
            t = float(el.get("depart"))
            for e, x in zip(w.attrib["edges"].split(), w.attrib["exitTimes"].split()):
                entries.append((int(e[1:]), t, i))
                t = float(x) if float(x) >= 0 else t
        el.clear()
    walked = []
    for _, el in ET.iterparse(out / "trips.xml"):
        if el.tag == "personinfo":
            w = el.find("walk")
            i = int(el.attrib["id"][1:])
            if w is not None and float(w.get("duration")) > 0:
                walked.append((i, float(w.get("routeLength")), float(w.get("duration")), routes[i][1]))
            el.clear()
    return np.array(entries, float).reshape(-1, 3), np.array(walked, float).reshape(-1, 4)


def counts(entries, n_edges, width=BIN):
    """People entering each walk in each slice of the day: array [edge, slice]."""
    slices = 24 * 3600 // width
    c = np.zeros((n_edges, slices), int)
    ok = entries[:, 1] < 24 * 3600
    np.add.at(c, (entries[ok, 0].astype(int), (entries[ok, 1] // width).astype(int)), 1)
    return c
