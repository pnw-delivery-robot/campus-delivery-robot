"""The route out of the graph, and the stretches a person drives."""
import json
import math
from pathlib import Path

import pytest

from cart_navigation.route import Route, angle_between
from cart_navigation.route_graph import SHORTEST, Piece, Way
from cart_navigation.walk_map_file import CELL, load

HERE = Path(__file__).resolve().parents[1]
GRAPH, BY_HAND, MAP = HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", HERE / "maps/pnw_hammond_walk.npz"
NOSE, TAIL = .26, .51


@pytest.fixture(scope="module", params=[False, True], ids=["there", "back"])
def way(request):
    return Way(GRAPH, BY_HAND, request.param, NOSE, TAIL)


def stands(way, s, beside=0.0, turned=0.0):
    (x, y), h = way.route.at(s), way.route.heading(s + .5)
    return x - beside * math.sin(h), y + beside * math.cos(h), h + turned


def test_the_way_back_is_the_same_way(way):
    other = Way(GRAPH, BY_HAND, True, NOSE, TAIL)
    assert way.route.length == pytest.approx(325.5, abs=.3)
    assert other.route.at(0) == pytest.approx((-76.9, -289.8), abs=.1)
    assert other.to == "SULB"


def test_no_piece_from_anywhere_touches_a_stretch_for_a_person(way):
    pieces = 0
    for k in range(int(way.route.length * 2)):
        s = k * .5
        p = way.from_here(*stands(way, s))
        if isinstance(p, str):
            continue
        pieces += 1
        assert p.end - p.begin >= SHORTEST
        assert p.begin == pytest.approx(s, abs=.15)
        for q in way.by_hand:
            assert p.end + NOSE + .4 < q.begin or p.begin - TAIL - .4 > q.end
        line = Route(p.points)
        assert math.dist(line.at(0), stands(way, s)[:2]) < .15
        assert angle_between(line.heading(1.0), way.route.heading(p.begin + 1.0)) < math.radians(60)
        assert line.length == pytest.approx(p.end - p.begin, abs=.25)
    assert pieces > 300                                # half metres: over 150 of the 325 m


def test_route_feed_takes_every_piece_from_a_cart_that_stands_askew(way):
    """Else the person reads "press Start", presses, and nothing moves. These are the limits of route_feed's start check"""
    for k in range(int(way.route.length * 2)):
        for beside, turned in ((-.8, -.95), (0, -.95), (0, .95), (.8, .95), (.8, -.95)):
            x, y, h = stands(way, k * .5, beside, turned)
            p = way.from_here(x, y, h)
            if isinstance(p, Piece):
                line = Route(p.points)
                assert math.dist((x, y), line.at(0)) < 1.0
                assert angle_between(h, line.heading(1.0)) < math.radians(60)


def test_every_place_of_the_route_says_what_to_do(way):
    corners = 0
    for k in range(int(way.route.length * 2)):
        p = way.from_here(*stands(way, k * .5))
        corners += (corner := isinstance(p, str) and p.endswith("into the corner"))
        assert corner or isinstance(p, Piece) or p.startswith(("drive by hand to ", "the cart is at the end"))
    assert corners <= 2                                # half metres, of 651


@pytest.mark.parametrize(("beside", "turned", "says"), [(1.5, 0, "does not stand on the route"), (0, math.pi, "does not look along"), (0, math.radians(75), "does not look along")])
def test_a_cart_that_is_not_on_the_route_gets_none(way, beside, turned, says):
    assert says in way.from_here(*stands(way, 200.0, beside, turned))


def test_a_road_that_the_route_crosses_is_driven_by_hand():
    """Until Jih says otherwise. tools/walk_map.py lists where it opened a road for the route."""
    way, crossings = Way(GRAPH, BY_HAND, False, NOSE, TAIL), [c for c in load(MAP, GRAPH).info["crossings"] if c["for"] == "route"]
    assert crossings
    for c in crossings:
        a, b = (way.route.nearest(*c[k])[0] for k in ("from", "to"))
        assert any(q.begin - .2 <= a and b <= q.end + .2 for q in way.by_hand), c


def test_every_piece_lies_on_the_walk_map(way):
    walk, _, info = load(MAP, GRAPH)
    for s in (0.0, way.by_hand[0].end + 1.1, way.by_hand[1].end + 1.1):
        p = way.from_here(*stands(way, min(s, way.route.length - .5)))
        for x, y in p.points if isinstance(p, Piece) else []:
            assert walk[int((y - info["south_m"]) / CELL), int((x - info["west_m"]) / CELL)], (x, y)


@pytest.mark.parametrize("wrong", ["gone", "not json", "elsewhere", "turned round", "no list"])
def test_a_list_that_does_not_fit_means_no_route_at_all(tmp_path, wrong):
    good, file = json.loads(BY_HAND.read_text()), tmp_path / "by_hand.json"
    q = good["stretches"][0]
    if wrong == "elsewhere":
        q["from"] = [q["from"][0] + 3, q["from"][1] + 3]
    elif wrong == "turned round":
        q["from"], q["to"] = q["to"], q["from"]
    elif wrong == "no list":
        del good["stretches"]
    if wrong != "gone":
        file.write_text("{" if wrong == "not json" else json.dumps(good))
    with pytest.raises(ValueError, match="no route: "):
        Way(GRAPH, file, False, NOSE, TAIL)


def test_with_an_empty_list_it_goes_all_the_way(tmp_path):
    file = tmp_path / "by_hand.json"
    file.write_text('{"stretches": []}')
    way = Way(GRAPH, file, False, NOSE, TAIL)
    p = way.from_here(*stands(way, 0.0))
    assert (p.begin, p.end) == (0.0, pytest.approx(way.route.length))


@pytest.mark.parametrize("broken", ["{}", '{"features": []}', "nonsense"])
def test_a_broken_graph_is_no_route(tmp_path, broken):
    file = tmp_path / "g.geojson"
    file.write_text(broken)
    with pytest.raises(ValueError, match="no route: "):
        Way(file, BY_HAND, False, NOSE, TAIL)
