"""How tools/walk_map.py decides what is walkway, on a made-up corner of a campus."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import walk_map as wm  # noqa: E402 - after the path

CURB = 0.15


def a_street():
    """20 by 20 m: a walk 4 m wide along the south, a road 6 m wide north of it, lawn beyond; the walk is a kerb higher than the road."""
    g = wm.Grid(0, 0, 20, 20)
    kind, z = np.zeros(g.shape, np.uint8), np.full(g.shape, CURB, np.float32)
    south, north = round(4 / wm.CELL), round(10 / wm.CELL)
    kind[:south], kind[south:north], z[south:north] = wm.PAVEMENT, wm.ROAD, 0.0
    return g, kind, z


def link(a, b, x0, y0, x1, y1, **more):
    return {"properties": {"startid": a, "endid": b, "metadata": {"length_m": abs(x1 - x0) + abs(y1 - y0), "kind": "footway", **more}},
            "geometry": {"type": "MultiLineString", "coordinates": [[[x0, y0], [x1, y1]]]}}


def a_graph():
    """SULB (1) to Calumet Hall (3) by way of 2, and a longer way by 4; the shortest of all goes through a building."""
    points = [{"properties": {"id": i, "metadata": {"name": n} if n else {}}, "geometry": {"type": "Point", "coordinates": [0, 0]}}
              for i, n in ((1, "SULB"), (2, ""), (3, "Calumet Hall"), (4, ""))]
    ways = [link(1, 2, 0, 2, 8, 2), link(2, 3, 8, 2, 18, 2), link(2, 4, 8, 2, 8, 12), link(4, 3, 8, 12, 18, 12), link(1, 3, 0, 0, 1, 0, indoor=True)]
    back = [{**f, "properties": {**f["properties"], "startid": f["properties"]["endid"], "endid": f["properties"]["startid"]}} for f in ways]
    return {"features": points + ways + back}


def test_the_way_round_a_shut_link_never_goes_indoors():
    direct, detours = wm.used_links(a_graph())
    assert direct == [(1, 2), (2, 3)]
    assert detours == [(2, 4), (3, 4)]


def test_nothing_near_a_kerb_that_goes_down_and_neither_map_joins_walk_and_road():
    _, kind, z = a_street()
    step, upper = wm.steps(z)
    free = ((kind == wm.PAVEMENT) | (kind == wm.ROAD)) & ~step & ~wm.by_a_drop(z, upper)         # as if the whole road were open
    kerb = round(4 / wm.CELL)
    assert not free[kerb - round(wm.EDGE / wm.CELL):kerb, 100].any()
    assert free[kerb + 2, 100]                                                                  # below a kerb the cart may stand close to it
    wide = wm.widened(free, step)
    for a, b in wm.NEXT:
        assert not (wide[a] & wide[b] & (np.abs(z[a] - z[b]) > wm.CLIMBS)).any()


def test_a_road_is_opened_only_where_a_link_crosses_it():
    g, kind, _ = a_street()
    strip, shut, rows = wm.crossings(g, kind, a_graph(), {(1, 2): "route", (2, 4): "detour"})
    assert [(r["for"], r["m"]) for r in rows] == [("detour", 6.0)]
    x = np.flatnonzero(strip[round(7 / wm.CELL)]) * wm.CELL
    assert abs(np.ptp(x) - wm.CROSSING) < 2 * wm.CELL
    assert abs(x.mean() - 8) < wm.CELL
    assert not strip[kind == wm.PAVEMENT].any()
    assert not (strip & shut).any()


def test_a_ramp_drawn_out_onto_the_road_is_road():
    _, kind, z = a_street()
    kerb, foot = round(4 / wm.CELL), round(3 / wm.CELL)
    z[foot:kerb, 100:140] = np.linspace(CURB, 0.0, kerb - foot, endpoint=False)[:, None]        # a kerb ramp down to the road, 1 m long
    kind[kerb:kerb + 12, 100:140] = wm.PAVEMENT                                                  # and 0.6 m of road beyond its foot, painted like it
    kind[foot - 1, 100:140] = wm.ROAD                                                           # the seam at its top
    kind = wm.as_the_ground_lies(kind, z)
    assert (kind[:kerb, 100:140] == wm.PAVEMENT).all()
    assert (kind[kerb:kerb + 12] == wm.ROAD).all()


def test_strips_too_narrow_for_the_cart_and_paving_nobody_can_reach_are_left_out():
    g = wm.Grid(0, 0, 20, 20)
    free = np.zeros(g.shape, bool)
    free[:60] = True                                   # a walk of 3 m
    free[60:200, 100:108] = True                       # the top of a kerb, 0.4 m wide, that leaves it
    free[300:380, 100:200] = True                      # a pad on the lawn
    walk = wm.where_the_cart_fits(free, 0.277, [wm.sampled([(1, 1.5), (18, 1.5)])], g)
    assert walk[:58, 5:-5].all()
    assert not walk[70:].any()


def test_a_post_is_seen_where_it_is_cut_level():
    g = wm.Grid(0, 0, 20, 20)
    a = np.arange(9) * np.pi / 4
    ring = np.c_[5 + .1 * np.cos(a), 5 + .1 * np.sin(a)]
    t = np.array([[(*p, 0), (*q, 0), (*q, 3)] for p, q in zip(ring, ring[1:])] + [[(*p, 0), (*q, 3), (*p, 3)] for p, q in zip(ring, ring[1:])])
    r, c = np.nonzero(g.marked(*wm.cut_level(t, .5)))
    assert len(r) >= 8
    assert np.hypot(g.x()[c] - 5, g.y()[r] - 5).max() < .15
    assert not g.marked(*wm.cut_level(t, 3.5)).any()
