"""The raised ground reaches the grid's rim, and an askew ramp's warning strip is a rectangle inside the ramp."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shapely

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "unity_look")]
import campus_ground as cg  # noqa: E402 - the path is set above
import ground  # noqa: E402 - the path is set above
from shapely.geometry import box  # noqa: E402 - with the imports it belongs to


def cut(raised: np.ndarray):
    g = cg.Ground.__new__(cg.Ground)
    g.raised, g._cut = raised.astype(np.float32), None
    return cg._cut(g)


def test_a_lawn_ends_at_the_models_edge_without_a_kerb() -> None:
    rects, car, polys, _, walls = cut(np.ones((cg.H, cg.W)))
    assert not car and not polys and not walls
    assert rects == [(cg.X0, cg.X0 + cg.W * cg.RES, cg.Y1 - cg.H * cg.RES, cg.Y1)]


def test_a_kerb_that_crosses_the_edge_goes_on_straight() -> None:
    c, r = np.meshgrid(np.arange(cg.W), np.arange(cg.H))
    *_, walls = cut(np.clip(0.5 + 0.2 * (c - 700.2 - 0.3 * r), 0, 1))      # raised east of an askew line
    x, y = np.array([(w[0], w[1]) for w in walls] + [(w[2], w[3]) for w in walls]).T
    east = cg.X0 + (700.7 + 0.3 * ((cg.Y1 - y) / cg.RES - 0.5)) * cg.RES
    assert y.max() == cg.Y1 and y.min() == cg.Y1 - cg.H * cg.RES
    assert np.abs(x - east).max() < 0.02


def test_the_strip_of_an_askew_ramp_is_square() -> None:
    t, n, L = np.array([1.0, 0.0]), np.array([0.0, 1.0]), 1.8
    foot, foot_b = np.array([0.0, 0.0]), np.array([3.0, 0.0])
    lean = np.array([1.8, 1.8])                                     # the sides follow a walk 45 degrees off the kerb
    a, b, c, d = np.array(cg._square_strip((foot, foot + lean, foot_b + lean, foot_b), t, n, L))
    assert abs((b - a) @ (d - a)) < 1e-6 and np.allclose(c - b, d - a)
    assert a[0] >= 0.659 and d[0] <= 3.051                          # inside the leaning sides at every height of the strip


def test_a_ramp_too_narrow_for_a_square_strip_is_refused() -> None:
    t, n, lean = np.array([1.0, 0.0]), np.array([0.0, 1.0]), np.array([1.8, 1.8])
    foot, foot_b = np.array([0.0, 0.0]), np.array([0.5, 0.0])
    with pytest.raises(SystemExit):
        cg._square_strip((foot, foot + lean, foot_b + lean, foot_b), t, n, 1.8)


def test_concrete_reaches_the_kerb_beside_it() -> None:
    lane = box(20, 0, 20.2, 5)                                      # as narrow, but away from any pad: it stays asphalt
    street = shapely.union(box(0, 0, 10, 10), lane)                 # a kerb along y = 0
    pads = ground.pads_to_the_kerb(street, box(2, 0.2, 6, 5))       # drawn 20 cm short of it
    assert pads.covers(box(2.2, 0.01, 5.8, 5))
    assert not pads.intersects(lane)
    assert pads.bounds[0] > 1.7 and pads.bounds[2] < 6.3 and pads.bounds[3] < 5.01


def test_a_drawn_lawn_replaces_the_maps_inside_its_box_only() -> None:
    inp = SimpleNamespace(extra={"ground": {"drawn_lawns": [{"within": box(0, 0, 4, 4).exterior.coords, "lawn": box(1, 0, 4, 3).exterior.coords}]}})
    pav = ground.drawn_lawns(inp, box(2, 2, 6, 6))
    assert not pav.intersects(shapely.Point(2.5, 2.5))              # the maps had paving here, the drawing lawn
    assert pav.contains(shapely.Point(0.5, 0.5)) and pav.contains(shapely.Point(2.5, 3.5))   # the rest of the box is paving
    assert pav.contains(shapely.Point(5, 5)) and not pav.intersects(shapely.Point(5, 1))     # outside the box nothing changes
    assert ground.drawn_lawns(SimpleNamespace(extra={"ground": {}}), box(0, 0, 1, 1)).equals(box(0, 0, 1, 1))


def lawn_north_of_a_kerb_at_y_10():
    """The share of road field of ground that is raised north of y = 10."""
    y = cg.Y1 - (np.arange(cg.H) + 0.5) * cg.RES
    return np.repeat(np.clip(0.5 + (y - 10) / cg.RES, 0, 1)[:, None], cg.W, axis=1)


@pytest.mark.parametrize(("flares", "ends"), [(True, {0.0, 4.0}), (["from"], {0.0}), (["to"], {4.0}), (None, set())])
def test_flares_are_built_only_at_the_ends_asked_for(flares, ends) -> None:
    e = {"name": "r", "from": [0.0, 10.0], "to": [4.0, 10.0], "flares": flares, "along": [0, 1]}
    built = cg.photo_ramps([e], lawn_north_of_a_kerb_at_y_10(), 1.8)[1]
    assert {f["bottom"][0] for f in built} == ends


@pytest.mark.parametrize("wrong", [{"flares": ["form"], "along": [0, 1]}, {"flares": ["from"]}])
def test_flares_that_would_leave_a_gap_are_refused(wrong) -> None:
    with pytest.raises(SystemExit):
        cg.photo_ramps([{"name": "r", "from": [0.0, 10.0], "to": [4.0, 10.0], **wrong}], lawn_north_of_a_kerb_at_y_10(), 1.8)


def test_a_flare_beside_an_askew_ramp_shares_its_side() -> None:
    e = {"name": "r", "from": [0.0, 10.0], "to": [4.0, 10.0], "flares": ["from"], "foot": "photo", "along": [1, 1], "strip": False}
    (ramp,), (flare,), _ = cg.photo_ramps([e], lawn_north_of_a_kerb_at_y_10(), 1.8)
    foot, far, top = np.array(flare["outline"])
    assert np.allclose(foot, [0, 10], atol=0.02) and np.allclose(top, np.array(ramp["cut"])[1], atol=0.02)
    rise = [(p - foot) @ np.array(flare["uphill"]) / flare["length_m"] for p in (far, top)]
    assert np.allclose(rise, 1, atol=0.01)                          # one kerb up at both: no ledge against ramp or kerb


def test_the_landing_of_a_flare_stays_behind_the_kerb() -> None:
    e = {"name": "r", "from": [0.0, 10.0], "to": [4.0, 10.0], "flares": ["from"], "foot": "photo", "along": [-2, 1], "strip": False}
    (flare,) = cg.photo_ramps([e], lawn_north_of_a_kerb_at_y_10(), 1.8)[1]
    assert flare["uphill"][1] < 0                                   # its steepest way up leads over the street, y < 10
    assert min(y for _, y in cg.slope_quads(flare)[1]) > 9.97


def test_ramps_that_share_a_side_leave_no_kerb_between_them() -> None:
    a, b, c = np.array([0.0, 10.0]), np.array([3.0, 10.0]), np.array([5.0, 9.0])
    ups = [np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p)) for p, q in ((a, b), (b, c))]
    side = [float(v) for v in ups[0] + ups[1]]                      # half way between the two ways up
    near = [cg._askew((p + q) / 2, (q - p) / 2, n, [along, along_b], 1.8, (0, 0))["outline"]
            for p, q, n, along, along_b in ((a, b, ups[0], [0, 1], side), (b, c, ups[1], side, list(ups[1])))]
    assert np.allclose(near[0][2:], [near[1][1], near[1][0]], atol=0.002)   # same foot, same top


def test_turf_stays_inside_a_drawn_lawn() -> None:
    g = cg.Ground.__new__(cg.Ground)
    g.raised, g._cut, g.ramps, g.flares = np.ones((cg.H, cg.W), np.float32), None, [], []
    drawn = [{"within": [[0, 0], [4, 0], [4, 4], [0, 4]], "lawn": [[0, 0], [4, 0], [0, 4]]}]
    lawn_everywhere = lambda xs, ys: np.zeros(np.broadcast(xs, ys).shape, int)  # noqa: E731 - a stub of one line
    free, kept = (cg.turf_cells(g, lawn_everywhere, (), d) for d in ((), drawn))
    x, y = np.meshgrid(cg.X0 + (np.arange(cg.W) + 0.5) * cg.RES, cg.Y1 - (np.arange(cg.H) + 0.5) * cg.RES)
    lost = free & ~kept
    assert lost.any() and not (kept & ~free).any()
    assert (x[lost] + y[lost] > 3.4).all() and (x[lost].max() < 4.3) and (y[lost].max() < 4.3)
    inside = kept & (x > 0) & (x < 4) & (y > 0) & (y < 4)
    assert (x[inside] + y[inside] <= 3.5 + 1e-6).all()              # a cell's far corner is 0.5 m further on


def test_an_opening_in_the_ground_leaves_no_ground_there():
    from truth_layer.ground_cut import cut_ground_under_buildings, sunken_areas
    from truth_layer.soup import Soup
    well = [{"e": e, "n": n} for e, n in ((2, 2), (4, 2), (4, 3), (2, 3))]
    pits = sunken_areas([{"id": "a"}, {"id": "b", "sunken": [{"name": "well", "depth_m": 1.0, "outline": well}]}])
    flat = np.array([[(0, 0, .15), (10, 0, .15), (10, 10, .15)], [(0, 0, .15), (10, 10, .15), (0, 10, .15)]], float)
    left = cut_ground_under_buildings({"ground": Soup(flat)}, {"sunken": pits}, (), "")[0]["ground"].P
    pieces = shapely.polygons(left[:, :, :2])
    assert pits.area == pytest.approx(2.0)
    assert sum(p.area for p in pieces) == pytest.approx(98.0)
    assert sum(shapely.intersection(p, pits).area for p in pieces) == pytest.approx(0.0, abs=1e-6)
    assert np.allclose(left[:, :, 2], .15)


def test_a_line_loses_the_end_that_leads_nowhere():
    import gen_campus
    nodes, paths = [[0.0, 0.0], [5.0, 0.0], [9.0, 0.0]], [{"n": [0, 1, 2]}]
    gen_campus.correct_paths([{"drop_end": [0.2, 0.0]}], paths, nodes)
    assert paths == [{"n": [1, 2]}]
    with pytest.raises(SystemExit):
        gen_campus.correct_paths([{"drop_end": [5.0, 0.0]}], paths, nodes)      # its last two points stay


@pytest.mark.parametrize("wrong", ["sunkn: []", "sunken: [{name: well, pts: [[0, 0], [1, 0], [1, 1]], depth: 1.0}]"])
def test_a_misspelt_opening_stops_the_build(tmp_path, wrong):
    from truth_layer.doors import collect_beside
    (tmp_path / "worlds_src").mkdir()
    (tmp_path / "worlds_src" / "pnw_hammond_building_details.yaml").write_text("buildings:\n  Gyte:\n    " + wrong + "\n")
    with pytest.raises(SystemExit):
        collect_beside("sunken", tmp_path)


def test_the_ground_is_drawn_up_to_an_openings_wall():
    pit = box(0, 0, 10, 3)
    strip, kerb = box(0, -0.01, 10, 0), box(10.09, -0.4, 12, 3)
    got = ground.ground_to_the_walls(shapely.union_all([strip, kerb, box(0, 3, 12, 6)]), pit)
    assert not got.contains(shapely.Point(5, -0.005)), "the strip before the wall is the street's"
    assert got.contains(shapely.Point(10.05, 1.0)), "the notch beside the wall is filled"
    assert got.contains(shapely.Point(11, 5)) and not got.contains(shapely.Point(10.05, -0.3))


def test_neighbouring_corners_share_one_height_but_a_step_stays():
    P = np.array([[1, 1, 0.1000], [1, 1, 0.1002], [1, 1, 0.15], [2, 1, 0.1001]])
    assert np.allclose(ground.weld_heights(P)[:, 2], [0.1001, 0.1001, 0.15, 0.1001])
