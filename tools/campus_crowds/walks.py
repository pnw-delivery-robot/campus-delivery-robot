"""The campus walks as a graph: doors, car parks, shortest ways, and the same graph as a SUMO network.

Reads the campus as tools/unity_look/build_all.py builds it (campus_life.json: the committed route graph without its
indoor links, joined to the building doors) and the car parks of the OpenStreetMap extract.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from xml.sax.saxutils import quoteattr

import networkx as nx
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
# tools/gen_campus.py WALK_WIDTH: what the campus is drawn with, not a survey
WIDTH = {"footway": 2.0, "sidewalk": 1.8, "crossing": 2.5, "pedestrian": 4.0, "traffic_island": 2.0, "door_link": 2.5}
STALL_M2 = 30.0                         # one car's share of a car park, lanes included (usual planning figure)
GARAGE = ("169th St. Parking Garage", 4)   # decks: a guess
TASTES = 6                              # so many different ideas of the shortest way
LOT_LINK_MAX = 90.0


def area(p):
    return abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2


class Walks:
    def __init__(self, life: Path, manifest: Path, taste=0.12):
        d = json.loads(Path(life).read_text())
        names = {b["id"]: b["name"] for b in json.loads(Path(manifest).read_text())["buildings"]}
        self.xy = [(p["e"], p["n"]) for p in d["walk_nodes"]]
        self.edges = []                 # id -> (a, b, points, length, kind)
        G = nx.Graph()
        for i, e in enumerate(d["walk_edges"]):
            pts = [(q["e"], q["n"]) for q in e["points"]]
            self.edges.append((e["a"], e["b"], pts, max(e["length_m"], 0.1), e["kind"]))
            if not G.has_edge(e["a"], e["b"]) or G[e["a"]][e["b"]]["w0"] > e["length_m"]:
                G.add_edge(e["a"], e["b"], id=i, w0=max(e["length_m"], 0.1))
        whole = max(nx.connected_components(G), key=len)
        self.left_out = G.number_of_nodes() - len(whole)
        self.G = G.subgraph(whole).copy()
        self.doors = {}
        for p in d["portals"]:
            if p["node"] in whole:
                self.doors.setdefault(names.get(p["building_id"], p["building_id"]), []).append(p["node"])
        osm = json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text())
        lots = [(area(p), np.mean(p[:-1], 0)) for p in osm["parking"]]
        g = next(b for b in osm["buildings"] if b["name"] == GARAGE[0])
        lots.append((area(g["pts"]) * GARAGE[1], np.mean(g["pts"][:-1], 0)))
        self.lots = []                  # (stalls, node)
        for a, c in lots:
            n = min((n for n in whole), key=lambda n: math.dist(self.xy[n], c))
            if math.dist(self.xy[n], c) <= LOT_LINK_MAX:
                self.lots.append((a / STALL_M2, n))
        rng = np.random.default_rng(7)  # the tastes are part of the map, the same every day
        self._trees = [{} for _ in range(TASTES)]
        for _, _, e in self.G.edges(data=True):
            for k in range(TASTES):
                e[f"w{k + 1}"] = e["w0"] * float(rng.lognormal(0, taste))

    def tree(self, taste: int, source: int):
        t = self._trees[taste]
        if source not in t:
            t[source] = nx.single_source_dijkstra(self.G, source, weight=f"w{taste + 1}")
        return t[source]

    def nearest(self, taste, source, nodes):
        dist, path = self.tree(taste, source)
        n = min(nodes, key=lambda n: dist[n])
        return n, path[n]

    def edge_ids(self, nodes):
        return [self.G[a][b]["id"] for a, b in zip(nodes, nodes[1:])]

    def length(self, ids):
        return sum(self.edges[i][3] for i in ids)

    def network(self, out: Path, netconvert: str) -> Path:
        """Write the graph as a SUMO network of footpaths."""
        used = {e["id"] for _, _, e in self.G.edges(data=True)}
        nodes = sorted({n for i in used for n in self.edges[i][:2]})
        out.mkdir(parents=True, exist_ok=True)
        (out / "w.nod.xml").write_text("<nodes>\n" + "".join(
            f'<node id="n{n}" x="{self.xy[n][0]:.2f}" y="{self.xy[n][1]:.2f}"/>\n' for n in nodes) + "</nodes>\n")
        (out / "w.edg.xml").write_text("<edges>\n" + "".join(
            f'<edge id="e{i}" from="n{self.edges[i][0]}" to="n{self.edges[i][1]}" numLanes="1" speed="5" '
            f'spreadType="center" allow="pedestrian" width="{WIDTH.get(self.edges[i][4], 2.0)}" shape='
            + quoteattr(" ".join(f"{x:.2f},{y:.2f}" for x, y in self.edges[i][2])) + "/>\n" for i in sorted(used)) + "</edges>\n")
        net = out / "walks.net.xml"
        r = subprocess.run([netconvert, "-n", str(out / "w.nod.xml"), "-e", str(out / "w.edg.xml"), "-o", str(net),
                            "--walkingareas", "--no-turnarounds", "--offset.disable-normalization", "--no-warnings",
                            "--geometry.max-angle", "180"], capture_output=True, text=True, check=False)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
        return net
