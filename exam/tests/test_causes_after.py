"""The rules of the second ranking. Run: python -m pytest -q exam/tests"""
from __future__ import annotations

import causes_after
import pytest
import trip
from test_score import line, stood

NO_WAY = ("called a person", "no way through")
UNSURE = ("called a person", "not sure where the cart is")


def lost(what: str, why: str, events: list, track: list, lips: list | None = None, t: float = 100.0) -> tuple:
    plan = trip.changed(trip.calm(3), {"lips": [{"skew_deg": 0, "side": "all", **q} for q in lips or []]})
    return tuple(causes_after.cause(plan, {"end": {"kind": "fail", "what": what, "why": why}, "events": events, "t": t, "free_beside_things_m": [], "needs_m": .85}, track))[:2]


def test_a_stop_before_a_tall_edge_is_the_edges_doing():
    held = stood(safety="drop-off")
    assert lost(*NO_WAY, [], held, [{"s": 51.0, "height_mm": 40.0}]) == ("lip", "stopped before a step up of 40 mm")
    assert lost(*NO_WAY, [], held, [{"s": 51.0, "height_mm": 20.0}, {"s": 51.1, "height_mm": 18.0}]) == ("lip", "stopped before a step up of 38 mm")
    assert lost(*NO_WAY, [], held, [{"s": 50.6, "height_mm": -40.0}]) == ("lip", "stopped before a step down of 40 mm")
    assert lost(*NO_WAY, [], held, [{"s": 49.8, "height_mm": 44.0}]) == ("lip", "astride a step up of 44 mm, the curb sensors reported a drop")
    assert lost(*NO_WAY, [], held, [{"s": 51.0, "height_mm": 20.0}]) == ("stopped for nothing", "drop-off")
    assert lost(*NO_WAY, [], held, [{"s": 53.0, "height_mm": 40.0}]) == ("stopped for nothing", "drop-off")
    assert lost(*NO_WAY, [], stood(), [{"s": 51.0, "height_mm": 40.0}]) == ("no way through", "nothing stood there")


def test_casters_that_came_free_were_not_stuck():
    jam, edge = [50, 50.0, "jammed at lip", {"height_mm": 25.0}], [{"s": 49.6, "height_mm": 25.0}, {"s": 50.1, "height_mm": 7.0}]
    assert lost("stood for two minutes", "", [jam], stood(), edge) == ("lip", "casters stuck at 25 mm")
    assert lost("stood for two minutes", "", [jam, [60, 50.1, "free of lip", {}]], stood(), edge) == ("no way through", "nothing stood there")


def test_a_changed_view_within_the_programs_own_aim_and_a_last_moment_of_sure():
    says = [[k, 50.0, "position", {"says": word}] for k, word in ((40, "sure"), (52, f"unsure: {causes_after.VIEW}"), (97, "sure"), (99, "unsure: the position jumped"))]
    assert lost(*UNSURE, says, [line(k, k, error=.4) for k in range(100)])[0] == "lost its place: changed view"
    assert lost(*UNSURE, says, [line(k, k, error=.8) for k in range(100)])[0] == "lost its place: GPS was fine"
    long_sure = [*says[:2], [70, 50.0, "position", {"says": "sure"}], *says[3:]]
    assert causes_after.unsure_since(says, 99) == 52 and causes_after.unsure_since(long_sure, 99) == 99


def test_the_table_counts_the_same_trips_and_says_what_moved():
    edge = trip.changed(trip.calm(3), {"lips": [{"s": 51.0, "height_mm": 40.0, "skew_deg": 0, "side": "all"}]})
    result = {"end": {"kind": "fail", "what": "called a person", "why": "no way through"}, "events": [], "t": 100.0, "s": 50.0, "free_beside_things_m": [], "needs_m": .85}
    drive = {"name": "trip-1", "trip": edge, "result": result, "track": stood(safety="drop-off")}
    text = causes_after.table([{**drive, "cause": causes_after.causes.cause(edge, result, drive["track"])}, {**drive, "name": "trip-2", "cause": None}])
    assert "| lip | 1 | 0 |" in text and "- trip-1: stopped for nothing, now lip" in text and "trip-2" not in text


def test_details_that_differ_in_a_number_become_one():
    assert causes_after.in_words([("stuck at 12 mm", 2), ("stuck at 37 mm", 1), ("", 1)]) == "stuck at 12 to 37 mm (3); no other sign (1)"


def test_a_cause_taken_away_leaves_the_others_their_chance():
    def ended(s: float, group: str) -> dict:
        return {"result": {"s": s}, "cause": causes_after.Cause(group, "", "") if group else None}
    trips = [ended(10, "lip"), ended(20, "shove"), ended(325, ""), ended(325, "")]
    assert causes_after.left(trips, ()) == pytest.approx(50)
    assert causes_after.left(trips, ("lip",)) == pytest.approx(100 / 3)      # one of the three that came to 20 m is lost there
    assert causes_after.left(trips, ("lip", "shove")) == 0
