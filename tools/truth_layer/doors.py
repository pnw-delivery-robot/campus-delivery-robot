"""Doors: where the sources put them, and onto which wall each one goes."""
from __future__ import annotations

import math
import re
from pathlib import Path

import yaml
from truth_layer.geometry import seg_dist, sub, unit
from truth_layer.shells import WALL_T

ROOT = Path(__file__).resolve().parents[2]
DOOR_W, DOOR_H = 1.8, 2.1     # m, default opening (task)
DOOR_SNAP = 0.75              # m: a written position counts as "on a wall" within this distance. Positions in
#                               the street-view notes are whole metres, so up to 0.71 m of rounding
DOOR_END_GAP = 0.05           # m of wall left between an opening and the end of its wall's inner face
BUILDING_KEYS = {"canopies", "columns", "courtyards", "doors", "furniture", "low_parts", "open_ground_floor", "seen_not_built", "sunken"}
FACING = {"north": (0.0, 1.0), "south": (0.0, -1.0), "east": (1.0, 0.0), "west": (-1.0, 0.0)}


def collect_beside(kind: str, root: Path = ROOT) -> dict:
    """{building name: [{name, outline, depth_m}]}: what stands or opens against a building outside its outline
    (worlds_src/pnw_hammond_building_details.yaml). The truth layer draws none of it, the landmark layer does.
    low_parts: parts lower than the building's one height; the ground under them is the building's.
    sunken: openings in the ground, such as window wells and a stair down to a basement door (depth_m; 0 for a low part):
    the ground is left out there."""
    det = yaml.safe_load((root / "worlds_src" / "pnw_hammond_building_details.yaml").read_text()) or {}
    for n, d in (det.get("buildings") or {}).items():
        if set(d) - BUILDING_KEYS or not all(p.get("depth_m", 0) > 0 for p in d.get("sunken") or []):
            raise SystemExit(f"pnw_hammond_building_details.yaml, {n}: an unknown key {sorted(set(d) - BUILDING_KEYS)} "
                             "or an opening in `sunken` without a depth_m")
    return {n: [{"name": str(p["name"]), "depth_m": float(p.get("depth_m", 0.0)),
                 "outline": [{"e": float(x), "n": float(y)} for x, y in p["pts"]]} for p in d[kind]]
            for n, d in (det.get("buildings") or {}).items() if d.get(kind)}


def collect_doors(root: Path = ROOT) -> dict:
    """Every door position that is written down with coordinates and a source, outside the Street View notes.
    {"records": [{building, name, e, n, facing, facade_edge, kind, source, origin}], "without_position": [{building, file, where}]}
    Sources read: worlds_src/pnw_hammond_building_details.yaml (doors with `at`) and worlds_src/pnw_hammond_extra.yaml
    (`endpoints.*.door`). worlds_src/street_view/*.yaml is NOT read here: Street View never gives a position
    (team rule), so its doors are only listed, without coordinates, by collect_entrances_noted."""
    src = root / "worlds_src"
    recs, nopos = [], []
    det = yaml.safe_load((src / "pnw_hammond_building_details.yaml").read_text()) or {}
    for bname, d in (det.get("buildings") or {}).items():
        for k, door in enumerate(d.get("doors") or []):
            if not door.get("at"):
                nopos.append({"building": bname, "file": "pnw_hammond_building_details.yaml", "where": str(door.get("name", k))})
                continue
            recs.append({"building": bname, "name": str(door.get("name", f"door {k}")), "e": float(door["at"][0]),
                         "n": float(door["at"][1]), "facing": door.get("facing"), "facade_edge": None,
                         "kind": door.get("kind", ""), "origin": "building_details",
                         "source": f"worlds_src/pnw_hammond_building_details.yaml, {bname}, doors[{k}]: {door.get('source', 'no source given')}"})
    extra = yaml.safe_load((src / "pnw_hammond_extra.yaml").read_text())
    for label, ep in (extra.get("endpoints") or {}).items():
        if ep.get("door"):
            recs.append({"building": ep["building"], "name": f"delivery endpoint {label}", "e": float(ep["door"][0]),
                         "n": float(ep["door"][1]), "facing": None, "facade_edge": None, "kind": "delivery endpoint",
                         "origin": "endpoint",
                         "source": f"worlds_src/pnw_hammond_extra.yaml, endpoints.{label}.door (where the cart stops; estimated until surveyed)"})
    return {"records": recs, "without_position": nopos}


# A coordinate written into a note's words: "[x, y]" (with "about", "near", "from" before it) or "x about -118",
# "y about 93 to 97", "about x 150 to 160", "(footprint y about 88 to 92)", "x = 150".
_NUM = r"-?\d+(?:\.\d+)?"
_XY = r"[xy]\s*(?:=|about)?\s*" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"
_LEFT_OUT = "(position left out)"
_COORD_PATTERNS = [
    re.compile(r"\(\s*(?:about|near)?\s*\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]\s*\)"),                # (near [x, y])
    re.compile(r"\((?:footprint\s+)?(?:about\s+)?" + _XY + r"(?:\s*,\s*" + _XY + r")?\s*\)"),              # (x about 45 to 50, y ...)
    re.compile(r"\b(?:about|near)\s*\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]"),                         # about [x, y]
    re.compile(r"\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]"),                                            # [x, y]
    re.compile(r"\b(?:about\s+)?[xy]\s*(?:=|about)\s*" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"),             # x about -118, y = 3
    re.compile(r"\babout\s+[xy]\s+" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"),                               # about y 93 to 97
]
_COORD_LEFT = re.compile(r"\[\s*-?\d|\b[xy]\s*(?:=|about)\s*-?\d|\babout\s+[xy]\s+-?\d")


def strip_coordinates(text: str) -> tuple:
    """(the words with every coordinate replaced by "(position left out)", whether one was replaced). Street View
    gives no positions, so a coordinate in a note's words is somebody's estimate and must not travel on as if it
    were a measured place."""
    src = str(text).strip()
    out = src
    for rx in _COORD_PATTERNS:
        out = rx.sub(_LEFT_OUT, out)
    lo = re.escape(_LEFT_OUT)
    out = re.sub(r"\(\s*" + lo + r"\s*\)", _LEFT_OUT, out)
    out = re.sub(lo + r"(?:\s*(?:,|and)\s*" + lo + r")+", _LEFT_OUT, out)
    out = re.sub(r"\s{2,}", " ", out)
    if _COORD_LEFT.search(out):
        raise ValueError(f"a coordinate survived in {out!r}")
    return out, out != src


def _capture_dates(views) -> str:
    return ", ".join(sorted({str(v.get("captured")) for v in views or [] if isinstance(v, dict) and v.get("captured")}))


def _doors_of(node, side: dict):
    """Every door in a building's entry, wherever it sits, with the side of the building it is listed under."""
    if isinstance(node, list):
        for v in node:
            yield from _doors_of(v, side)
    elif isinstance(node, dict):
        if "side" in node:
            side = node
        for key, v in node.items():
            if key in ("doors", "entrances") and isinstance(v, list):
                yield from ((door, side) for door in v if isinstance(door, dict))
            else:
                yield from _doors_of(v, side)


def _imagery(door: dict, side: dict, otherwise: str) -> str:
    """The capture months of the pictures a door was seen in; the nearest note that gives one counts."""
    own = door.get("imagery") if isinstance(door.get("imagery"), str) else ""
    used = side.get("imagery_used")
    img = own or (used if isinstance(used, str) else _capture_dates(side.get("views"))) or otherwise
    return ", ".join(sorted(set(re.findall(r"\b(?:19|20)\d\d-\d\d\b", img)))) or "not stated"


def collect_entrances_noted(root: Path = ROOT) -> dict:
    """Every door or entrance a Street View note describes, per building, WITHOUT coordinates.
    {building name: [{side, where, kind, leaves, steps, imagery, confidence, source_file}]} and the count of
    entries whose words carried a coordinate that was left out. Reads the `doors` lists of the older notes and
    the `entrances` lists of entrances_2026-12-09.yaml, wherever they sit in a building's entry."""
    out, stripped = {}, 0
    for f in sorted((root / "worlds_src/street_view").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text()) or {}
        if not isinstance(doc, dict):
            continue
        for b in doc.get("buildings") or []:
            if not isinstance(b, dict) or not b.get("name"):
                continue
            seen = _capture_dates(b.get("imagery")) or str(doc.get("imagery_date") or "")
            for door, side in _doors_of(b, {}):
                where, cut = strip_coordinates(door.get("where", ""))
                kind, cut_k = strip_coordinates(door.get("kind", ""))
                stripped += cut or cut_k
                out.setdefault(b["name"], []).append({
                    "side": strip_coordinates(side.get("side", "not stated"))[0],
                    "where": where, "kind": kind,
                    "leaves": str(door.get("leaves", door.get("count", ""))),
                    "steps": str(door.get("steps", "")),
                    "imagery": _imagery(door, side, seen),
                    "confidence": str(side.get("confidence", "")),
                    "source_file": f"worlds_src/street_view/{f.name}"})
    return {"by_building": out, "coordinates_left_out": stripped}


def _walls_near(p, walls, snap: float, facing: str | None) -> list:
    """[(distance, metres along the wall, wall)] of the walls within `snap` of p that face the stated way, nearest first."""
    fx, fy = FACING[facing] if facing else (0.0, 0.0)
    found = []
    for w in walls:
        dist, s, _ = seg_dist(w["a"], w["b"], p)
        if dist <= snap and (not facing or w["n_out"][0] * fx + w["n_out"][1] * fy > 0.5):
            found.append((dist, s, w))
    return sorted(found, key=lambda c: c[0])


def place_doors(records, walls, snap=DOOR_SNAP, width=DOOR_W) -> tuple:
    """Put the written positions of one building onto its ground-floor walls.
    Returns ([placed door], [not placed, with the reason]). A door goes on the nearest wall within `snap`. A
    stated facing must agree. A street-view note belongs to one side of its building (`edge_campus_m`): a wall
    within `snap` that runs along that side wins over a nearer one that does not; when there is none the
    nearest wall is used and the door says so ("wall_along_noted_side": "no"). Along its wall the opening is
    moved just far enough to fit whole."""
    placed, refused = [], []
    for r in records:
        p = (r["e"], r["n"])
        cands = _walls_near(p, walls, snap, r.get("facing"))
        if not cands:
            near = min(seg_dist(w["a"], w["b"], p)[0] for w in walls)
            refused.append(dict(r, reason=(f"the nearest wall is {near:.2f} m from the written position (limit {snap} m)"
                                           if near > snap else f"no wall within {snap} m faces {r['facing']}")))
            continue
        along_facade = None
        if r.get("facade_edge"):               # the note belongs to one side of the building: a wall along that side first
            fd = unit(sub(r["facade_edge"][1], r["facade_edge"][0]))
            parallel = [c for c in cands if abs(c[2]["d"][0] * fd[0] + c[2]["d"][1] * fd[1]) >= 0.9]
            along_facade = bool(parallel)
            cands = parallel or cands
        dist, s, w = cands[0]
        lo, hi = w["s_lo"] + DOOR_END_GAP + width / 2, w["s_hi"] - DOOR_END_GAP - width / 2
        if hi < lo:
            refused.append(dict(r, reason=f"its wall has only {w['s_hi'] - w['s_lo']:.2f} m of plain wall: a {width} m opening does not fit"))
            continue
        sc = max(lo, min(hi, s))
        if abs(sc - s) > width / 2 + WALL_T + DOOR_END_GAP + 1e-9:
            refused.append(dict(r, reason=f"the opening would have to move {abs(sc - s):.2f} m along the wall to fit"))
            continue
        if any(q["wall"] is w and abs(q["s"] - sc) < width + 0.1 for q in placed):
            twin = next(q for q in placed if q["wall"] is w and abs(q["s"] - sc) < width + 0.1)
            if math.dist((twin["rec_e"], twin["rec_n"]), p) < 0.5:       # the same door written down twice
                twin["source"] += " | also: " + r["source"]
                continue
            refused.append(dict(r, reason=f"overlaps the opening '{twin['name']}' on the same wall"))
            continue
        placed.append({"name": r["name"], "wall": w, "s": sc, "e": w["a"][0] + w["d"][0] * sc, "n": w["a"][1] + w["d"][1] * sc,
                       "rec_e": r["e"], "rec_n": r["n"], "snap_m": dist, "shift_m": abs(sc - s), "kind": r["kind"],
                       "along_facade": along_facade,
                       "source": r["source"], "width_m": width})
    return placed, refused
