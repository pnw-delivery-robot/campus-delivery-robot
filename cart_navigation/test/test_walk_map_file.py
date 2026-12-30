"""The file of the walk map: what goes in comes out, and what is wrong with it is noticed. No ROS."""
import json
from pathlib import Path

import numpy as np
import pytest

from cart_navigation.walk_map_file import CELL, WalkMaps, fingerprint, load, occupancy, save

PACKAGE = Path(__file__).resolve().parents[1]
MAP, GRAPH = PACKAGE / "maps/pnw_hammond_walk.npz", PACKAGE / "graphs/pnw_hammond.geojson"


def a_walk(**info) -> WalkMaps:
    """A walk 40 m long and 3 m wide on a map of 43 by 7 m, whose cells do not fill the last byte"""
    walk = np.zeros((140, 861), bool)
    walk[40:100, 30:830] = True
    wide = np.zeros_like(walk)
    wide[38:102, 28:832] = True
    return WalkMaps(walk, wide, {"west_m": -12, "south_m": 7, **info})


@pytest.fixture
def file(tmp_path):
    save(tmp_path / "walk.npz", a_walk())
    return tmp_path / "walk.npz"


def rewritten(file, **changes):
    """The same file with other things in it"""
    with np.load(file) as f:
        np.savez_compressed(file, **{**f, **changes})
    return file


def test_what_goes_in_comes_out(file):
    m = load(file)
    assert (m.walk == a_walk().walk).all()
    assert (m.wide == a_walk().wide).all()
    assert (m.info["west_m"], m.info["south_m"], m.info["frame"], m.info["cell_m"]) == (-12, 7, "map", CELL)


def test_cells_as_ros_wants_them():
    assert occupancy(np.array([True, False])).tolist() == [0, 100]
    assert occupancy(np.array([True, False])).dtype == np.int8


def test_no_file():
    with pytest.raises(ValueError, match="there is no file"):
        load(Path("/nowhere/walk.npz"))


@pytest.mark.parametrize("keep", [0, 10, 0.5, 0.99])
def test_half_a_file(file, keep):
    raw = file.read_bytes()
    file.write_bytes(raw[:int(keep * len(raw)) if keep < 1 else keep])
    with pytest.raises(ValueError, match="cannot be read"):
        load(file)


def test_every_byte_that_turned_over_is_noticed_or_does_not_matter(file):
    raw, dice, whole = file.read_bytes(), np.random.default_rng(5), a_walk()
    noticed = 0
    for i in dice.integers(0, len(raw), 200):
        file.write_bytes(raw[:i] + bytes([raw[i] ^ 0x55]) + raw[i + 1:])
        try:
            m = load(file)
        except ValueError:
            noticed += 1
        else:
            assert (m.walk == whole.walk).all()
            assert (m.wide == whole.wide).all()
    assert noticed > 100                               # the rest are dates and names inside the zip


def test_one_cell_changed_by_hand(file):
    with np.load(file) as f:
        bits = f["walk"].copy()
    bits[0] ^= 1
    with pytest.raises(ValueError, match="damaged"):
        load(rewritten(file, walk=bits))


@pytest.mark.parametrize(("changes", "why"), [
    ({"frame": "odom"}, "frame 'odom'"), ({"cell_m": 0.1}, "cells of 0.1 m"), ({"format": "walk map 9"}, "walk map 9"),
    ({"rows": 141}, "size the text says"), ({"rows": 10 ** 6, "columns": 10 ** 6}, "cells"), ({"rows": -1}, "cells"),
    ({"west_m": float("nan")}, "where it lies"), ({"south_m": None}, "where it lies")])
def test_a_map_of_something_else(file, monkeypatch, changes, why):
    monkeypatch.setattr("cart_navigation.walk_map_file._checksum", lambda *_: "the same")        # only what the text says is under test
    with np.load(file) as f:
        info = json.loads(str(f["info"]))
    rewritten(file, info=np.array(json.dumps({**info, **changes})), sha256=np.array("the same"))
    with pytest.raises(ValueError, match=why):
        load(file)


def test_an_empty_map_and_a_wide_map_that_is_not_wider(tmp_path):
    m = a_walk()
    save(tmp_path / "a.npz", m._replace(walk=np.zeros_like(m.walk)))
    with pytest.raises(ValueError, match="no walkway"):
        load(tmp_path / "a.npz")
    save(tmp_path / "b.npz", m._replace(wide=np.zeros_like(m.walk)))
    with pytest.raises(ValueError, match="leaves out walkway"):
        load(tmp_path / "b.npz")


def test_a_map_of_another_route_graph_is_stale(tmp_path):
    graph = tmp_path / "graph.geojson"
    graph.write_text("{}")
    save(tmp_path / "walk.npz", a_walk(graph_sha256=fingerprint(graph)))
    assert load(tmp_path / "walk.npz", graph).walk.any()
    graph.write_text("{ }")
    for g in (graph, tmp_path / "gone.geojson"):
        with pytest.raises(ValueError, match="stale"):
            load(tmp_path / "walk.npz", g)


def test_the_committed_map_belongs_to_the_committed_graph():
    m = load(MAP, GRAPH)                               # stale? python tests/walk_maps_check.py says what to run
    assert m.info["campus_commit"]
    assert m.walk.size < 20e6                          # a byte each, in five programs
