"""Lay the windows out on the walls: how many bays a storey has, and what kind of window stands in each.

A window spec comes from style.wall_spec: kind punched | ribbon | strip | strip1 | group | storefront | garage | pierstrip | none.
To add a kind: write a function (b, row) below and name it in ROWS."""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from building_parts.defaults import D
from building_parts.site import Building
from building_parts.style import base_material, wall_spec
from building_parts.walls import Wall

GLASS = "glass_dark"


@dataclass
class Window:
    """A hole in the wall face with something set back in it."""
    s0: float
    s1: float
    z0: float
    z1: float
    frame: str
    panes: tuple = (1, 1)
    mat: str = GLASS
    surround: str | None = None
    sill: bool = True
    spandrels: list = field(default_factory=list)       # [(z0, z1, material)]
    fins: bool = False
    depth: float = field(default_factory=lambda: D("window_recess_m"))


@dataclass
class Row:
    """One storey of one wall, ready for its windows."""
    w: Wall
    spec: dict
    storey: int
    floor: float                # the storey's floor and the next one
    ceiling: float
    zlo: float                  # the part of it that this wall piece covers
    zhi: float
    edges: list                 # bay lines, metres along the wall

    @property
    def bays(self) -> list:
        return list(zip(self.edges[:-1], self.edges[1:], strict=True))

    def heights(self, sill: float, h: float) -> tuple:
        z0 = self.floor + sill
        return z0, min(z0 + h, self.zhi - 0.3)


def lay_out_windows(b: Building, w: Wall) -> None:
    """Windows and material zones for one wall piece."""
    upper, ground = wall_spec(b.style, w.side, 1), wall_spec(b.style, w.side, 0)
    if upper.get("kind") == "pierstrip":
        _pier_strips(b, w, upper, b.side(w).get("panel", "precast_cream"))
    for spec in (upper, ground):
        if spec.get("kind") == "strip":
            _strips(b, w, spec)
            break
    if w.inner is None or w.L < 1.2:
        return
    for i, (floor, ceiling) in enumerate(b.storeys):
        spec = dict(wall_spec(b.style, w.side, i))
        kind = spec.get("kind", "punched")
        zlo, zhi = max(floor, w.z0), min(ceiling, w.z1, b.roof_top - 0.05)
        lo, hi = w.plain(D("end_margin_m"))
        if ceiling <= w.z0 + 0.3 or floor >= w.z1 - 0.3 or kind == "none" or zhi - zlo < 1.2 or hi - lo < 1.0:
            continue
        edges = _bay_lines(b, w, spec, i, lo, hi)
        if kind in ROWS:
            ROWS[kind](b, Row(w, spec, i, floor, ceiling, zlo, zhi, edges))


# ---- bays --------------------------------------------------------------------------------------------------------

def _bay_lines(b: Building, w: Wall, spec: dict, storey: int, lo: float, hi: float) -> list:
    """How many bays: a count from the notes, else the generator's columns, else the default width."""
    counts = b.survey(w).get("bays", {})
    seen = counts.get(storey) or (counts.get("upper") if storey > 0 else None) or counts.get("all") or (0, False)      # (n, exact)
    count = spec.get("count") or (seen[0] if seen[1] else 0)
    bay = float(spec.get("bay") or D("bay_m"))
    if count:
        b.walls_counted += 1
        return list(np.linspace(lo, hi, int(count) + 1))
    cols = b.site.column_lines(b.id, w)
    if len(cols) >= 2 and spec.get("kind") != "garage":
        return _between_columns([c for c in cols if lo - 0.5 <= c <= hi + 0.5], bay, lo, hi)
    n, at_least = max(1, int(round((hi - lo) / bay))), 0 if seen[1] else seen[0]
    if at_least and n < at_least and (hi - lo) / at_least >= 1.2:       # "about N in view": at least N bays
        b.walls_counted += 1
        return list(np.linspace(lo, hi, at_least + 1))
    b.walls_default += 1
    b.defaults.add(f"bay {bay:.2f} m")
    return list(np.linspace(lo, hi, n + 1))


def _between_columns(cols: list, bay: float, lo: float, hi: float) -> list:
    edges = sorted({lo, hi, *cols})
    edges = [e for i, e in enumerate(edges) if i == 0 or e - edges[i - 1] > 1.0]
    lines = []
    for e0, e1 in zip(edges[:-1], edges[1:], strict=True):
        k = max(1, int(round((e1 - e0) / bay))) if e1 - e0 > 1.5 * bay else 1
        lines += list(np.linspace(e0, e1, k + 1))[:-1]
    return [*lines, edges[-1]]


# ---- one window --------------------------------------------------------------------------------------------------

def _blocked(b: Building, w: Wall, s0: float, s1: float, z0: float, z1: float) -> bool:
    """Is a door too near, or another building against the wall there?"""
    if any(s1 > d["s0"] - 0.4 and s0 < d["s1"] + 0.4 and z0 < d["z1"] + 0.6 + (1.2 if d["canopy"] else 0) for d in w.doors):
        return True
    return any(b.buried(*w.before(s, 0.25), (z0 + z1) / 2) for s in (s0, (s0 + s1) / 2, s1))


def _add(b: Building, w: Wall, s0: float, s1: float, z0: float, z1: float, **look) -> bool:
    if s1 - s0 < 0.25 or z1 - z0 < 0.25 or _blocked(b, w, s0, s1, z0, z1):
        return False
    w.holes.append(Window(s0, s1, z0, z1, b.style.get("frame", "dark"), **look))
    b.windows += 1
    return True


# ---- one storey of windows, by kind ------------------------------------------------------------------------------

def _punched(b: Building, row: Row) -> None:
    """Single windows, one per bay, or a pair of narrow ones."""
    w, spec = row.w, row.spec
    width = float(spec.get("w", D("window_w_m")))
    z0, z1 = row.heights(float(spec.get("sill", D("sill_above_floor_m"))), float(spec.get("h", D("window_h_m"))))
    z0 = max(z0, row.zlo + 0.2)
    for e0, e1 in row.bays:
        c, bay = (e0 + e1) / 2, e1 - e0
        if spec.get("pair"):
            half = min(width, bay * 0.32)
            for cc in (c - half * 0.62, c + half * 0.62):
                _add(b, w, cc - half / 2, cc + half / 2, z0, z1, surround=spec.get("surround"))
        else:
            one = min(width, bay * 0.7)
            _add(b, w, c - one / 2, c + one / 2, z0, z1, panes=(int(spec.get("lights", 2)) if one > 1.1 else 1, 1), surround=spec.get("surround"))


def _ribbon(b: Building, row: Row) -> None:
    """A band of glass along the wall: in groups between light piers, or whole."""
    w, spec = row.w, row.spec
    z0 = max(row.floor + float(spec.get("sill", D("sill_above_floor_m"))), row.zlo + 0.2)
    z1 = min(z0 + float(spec.get("h", 1.4)), row.zhi - 0.3)
    pane = float(spec.get("pane", 1.5))

    def panes(width: float) -> tuple:
        return max(1, int(round(width / pane))), 1
    if spec.get("piers"):
        for e0, e1 in row.bays:
            s0, s1 = e0 + 0.25, e1 - 0.25
            if s1 - s0 > 0.8:
                _add(b, w, s0, s1, z0, z1, panes=panes(s1 - s0))
        w.zones += [(e - 0.25, e + 0.25, z0 - 0.15, z1 + 0.15, spec["piers"]) for e in row.edges]
        return
    for a0, a1 in _clear_of_doors(w, row.edges[0], row.edges[-1], z0):
        n = max(1, math.ceil((a1 - a0) / 12.0))       # very long bands get a pier every ~12 m: one hole is not a whole wall
        cuts = np.linspace(a0, a1, n + 1)
        for j in range(n):
            s0, s1 = cuts[j] + (0.15 if j else 0), cuts[j + 1] - (0.15 if j < n - 1 else 0)
            _add(b, w, s0, s1, z0, z1, panes=panes(s1 - s0), fins=spec.get("fins", False))


def _clear_of_doors(w: Wall, s0: float, s1: float, z0: float) -> list:
    out, cur = [], s0
    for c0, c1 in sorted((d["s0"] - 0.4, d["s1"] + 0.4) for d in w.doors if z0 < d["z1"] + 0.6):
        if c1 <= cur or c0 >= s1:
            continue
        if c0 > cur:
            out.append((cur, c0))
        cur = max(cur, c1)
    return [*out, (cur, s1)] if cur < s1 else out


def _strip_per_bay(b: Building, row: Row) -> None:
    """Narrow tall windows in one storey, one per bay, with pale lines between the bays."""
    w, spec = row.w, row.spec
    half = float(spec.get("w", 0.45)) / 2
    z0, z1 = row.heights(float(spec.get("sill", D("sill_above_floor_m"))), float(spec.get("h", 2.0)))
    for e0, e1 in row.bays:
        c = (e0 + e1) / 2
        _add(b, w, c - half, c + half, z0, z1, panes=(1, 2))
    w.zones += [(e - 0.12, e + 0.12, row.zlo, row.zhi, "stone_pale") for e in row.edges]


def _groups(b: Building, row: Row) -> None:
    """A few narrow windows close together in each bay, in one surround."""
    w, spec, gap = row.w, row.spec, 0.25
    n, width = int(spec.get("n", 3)), float(spec.get("w", 0.8))
    z0, z1 = row.heights(float(spec.get("sill", D("sill_above_floor_m"))), float(spec.get("h", 1.6)))
    whole = n * width + (n - 1) * gap
    for e0, e1 in row.bays:
        c = (e0 + e1) / 2
        if e1 - e0 < whole + 0.6 or _blocked(b, w, c - whole / 2 - 0.2, c + whole / 2 + 0.2, z0, z1):
            continue
        starts = [c - whole / 2 + j * (width + gap) for j in range(n)]
        drawn = [_add(b, w, s0, s0 + width, z0, z1, panes=(1, 2)) for s0 in starts]
        if any(drawn) and spec.get("surround"):
            w.zones.append((c - whole / 2 - 0.2, c + whole / 2 + 0.2, z0 - 0.2, z1 + 0.2, spec["surround"]))


def _storefront(b: Building, row: Row) -> None:
    z0, z1 = row.floor + 0.45, min(row.floor + 0.45 + 2.6, row.zhi - 0.35)
    for e0, e1 in row.bays:
        _add(b, row.w, e0 + 0.35, e1 - 0.35, z0, z1, panes=(int(row.spec.get("lights", 3)), 1), sill=False)


def _garage(b: Building, row: Row) -> None:
    """The open sides of a parking deck between its piers, drawn as recesses."""
    z0 = row.floor + 1.0 + 0.05 if row.storey else max(row.zlo + 0.15, row.floor + 0.15)
    z1 = row.ceiling - (0.95 if row.storey < len(b.storeys) - 1 else 0.3)
    pier = 0.9
    for e0, e1 in row.bays:
        _add(b, row.w, e0 + pier / 2, e1 - pier / 2, z0, z1, mat="screen_mesh" if row.storey != 1 else "deck_shadow", sill=False)


# "strip" and "pierstrip" run through several storeys: drawn once per wall in lay_out_windows
ROWS: dict[str, Callable[[Building, Row], None]] = {
    "punched": _punched, "ribbon": _ribbon, "strip1": _strip_per_bay, "group": _groups, "storefront": _storefront, "garage": _garage}


# ---- windows through several storeys -----------------------------------------------------------------------------

def _upper_storeys(b: Building, w: Wall, also_a_single_one: bool) -> list:
    """[(z0, z1)] of the storeys above the ground floor on this wall piece."""
    first = 0 if also_a_single_one and len(b.storeys) == 1 else 1
    return [(max(zs, w.z0), min(ze, w.z1)) for zs, ze in b.storeys[first:] if ze > w.z0 + 0.5 and zs < w.z1 - 0.5]


def _strips(b: Building, w: Wall, spec: dict) -> None:
    """Tall narrow window strips running through the upper storeys (Anderson, SULB south), one per bay, with
    pale spandrel panels at the floor lines inside the recess."""
    ups = _upper_storeys(b, w, also_a_single_one=True)
    if not ups:
        return
    z0, z1 = ups[0][0] + 0.8, min(ups[-1][1] - 0.5, b.roof_top - 0.3)
    if z1 - z0 < 1.0:
        return
    lo, hi = w.plain(D("end_margin_m"))
    bay = float(spec.get("bay") or D("bay_m"))
    counts = b.survey(w).get("bays", {})
    n, exact = counts.get(1) or counts.get("upper") or counts.get("all") or (0, False)
    if n and exact:
        b.walls_counted += 1
    else:
        n = max(1, int(round((hi - lo) / bay)), n)
        b.walls_default += 1
        b.defaults.add(f"strip bay {bay:.2f} m")
    half = float(spec.get("w", 0.9)) / 2
    spandrels = [(zs - 0.45, zs + 0.35, spec.get("spandrel", "precast_pale")) for zs, _ in ups[1:]]
    edges = np.linspace(lo, hi, n + 1)
    for e0, e1 in zip(edges[:-1], edges[1:], strict=True):
        c = (e0 + e1) / 2
        if not any(b.buried(*w.before(s, 0.25), (z0 + z1) / 2) for s in (c - half, c + half)):
            w.holes.append(Window(c - half, c + half, z0, z1, b.style.get("frame", "dark"), panes=(1, len(ups)), spandrels=spandrels))
            b.windows += 1


def _pier_strips(b: Building, w: Wall, spec: dict, panel: str) -> None:
    """SULB north: brick pier strips at the bay lines (the generator's piers), a dark window strip on each side
    of each pier through the upper storeys, exposed-aggregate panels between."""
    ups = _upper_storeys(b, w, also_a_single_one=False)
    if not ups:
        return
    z0, z1 = ups[0][0] + 0.6, min(ups[-1][1] - 0.6, b.roof_top - 0.3)
    piers = b.site.column_lines(b.id, w, behind=-1.0, before=2.0)
    lo, hi = w.plain(0.0)
    if len(piers) < 2:
        piers = list(np.linspace(lo + 0.6, hi - 0.6, max(1, int(round((hi - lo) / 10.0))) + 1))
        b.defaults.add("pier bays 10 m")
    else:
        b.walls_counted += 1
    pier, width = float(spec.get("pier", 1.4)), float(spec.get("w", 0.7))
    spandrels = [(zs - 0.4, zs + 0.3, "precast_pale") for zs, _ in ups[1:]]
    w.zones.append((lo, hi, ups[0][0], z1 + 0.3, panel))
    for line in sorted(piers):
        c = min(max(line, lo + pier / 2), hi - pier / 2)
        w.zones.append((c - pier / 2, c + pier / 2, ups[0][0] - 0.01, min(w.z1, b.roof_top + 0.5), base_material(b.style, w.side)))
        for s0 in (c - pier / 2 - width, c + pier / 2):
            if s0 >= lo + 0.2 and s0 + width <= hi - 0.2:
                w.holes.append(Window(s0, s0 + width, z0, z1, b.style.get("frame", "dark"), panes=(1, len(ups)), sill=False, spandrels=spandrels))
                b.windows += 1
