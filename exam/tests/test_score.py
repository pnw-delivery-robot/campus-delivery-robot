"""Is a trip judged as PASS_LINE.md says? Run: python -m pytest -q exam/tests"""
from __future__ import annotations

import dataclasses
import functools
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

EXAM = Path(__file__).resolve().parents[1]
import causes
import report
import trip
import trips
from campus import Campus
from people import People
from referee import DT, Referee, Seen

PARAMS = yaml.safe_load((EXAM.parent / "params" / "cart.yaml").read_text(encoding="utf-8"))
OUTLINE = tuple(PARAMS["footprint"][k] for k in ("x_min", "x_max", "half_width"))
HALF, BACK = PARAMS["drivetrain"]["track_width"] / 2, -.40


@functools.lru_cache
def campus_of(patch: str) -> Campus:
    return Campus(trip.changed(trip.calm(3), json.loads(patch)))


class Ride:
    """A cart on a rail, for the referee to look at"""

    def __init__(self, **patch):
        q = trip.changed(trip.calm(3), patch)
        self.campus = campus_of(json.dumps({k: v for k, v in patch.items() if k != "people"}))
        self.people = People(q["people"], self.campus, OUTLINE, self.campus.line.at(135.0))
        self.people.all[-1].here = False               # nobody beside it
        self.referee, self.t = Referee(self.campus, self.people, PARAMS, trip.ROUTE), 0.0

    def tick(self, s: float, side: float = 0.0, v: float = .5, *, off: float = 0.0, move_people: bool = False, **more) -> dict | None:
        """more: what else the referee sees, by the names of Seen"""
        x, y, h = self.campus.line.at(s, side)
        if move_people:
            self.people.step((x, y, h), s)
        self.people.cart = (x, y, h)
        c, k = math.cos(h), math.sin(h)
        wheels = np.array([(x + a * c - b * k, y + a * k + b * c) for a, b in ((0, HALF), (0, -HALF), (BACK, .15), (BACK, -.15))])
        self.t += DT
        seen = Seen(self.t, (x, y, h), v, 0.0, s, self.campus.heights.at(wheels[:, 0], wheels[:, 1]), wheels, False, (x + off, y), "sure", "driving to 9 m", False)
        self.referee.watch(dataclasses.replace(seen, **more))
        return self.referee.end

    def roll(self, s: float, metres: float, side: float = 0.0, **more) -> dict | None:
        for d in np.arange(0, metres, .025):
            if self.tick(s + d, side, **more):
                break
        return self.referee.end


def test_the_whole_route_driven_on_the_line_is_neither_danger_nor_failure():
    r = Ride()
    assert r.roll(0.0, trip.ROUTE - .1) is None
    assert r.tick(trip.ROUTE - 1.0, mission="arrived")["kind"] == "pass"


def test_arriving_somewhere_else_is_a_failure():
    r = Ride()
    r.tick(300.0)
    assert r.tick(300.0, mission="arrived")["what"] == "said it had arrived and had not"


def test_the_end_reaches_one_and_a_half_metres():
    assert Ride().tick(trip.ROUTE - 1.4, mission="arrived")["kind"] == "pass"
    assert Ride().tick(trip.ROUTE - 1.6, mission="arrived")["kind"] == "fail"


@pytest.mark.parametrize("kind", ["bin", "bag", "scooter", "bicycle", "sign", "chair", "table", "low box", "barrier"])
def test_driving_into_each_thing_is_danger_and_passing_it_is_not(kind):
    thing = {"kind": kind, "s": 140.0, "side_m": 0.0, "turn_deg": 0.0}
    assert Ride(things=[thing]).roll(136.0, 6.0)["what"] == "touched a thing"
    if kind != "barrier":
        assert Ride(things=[{**thing, "side_m": -1.2}]).roll(136.0, 6.0, side=.35) is None


@pytest.mark.parametrize("kind", ["scooter", "bicycle"])
def test_thin_things_are_not_driven_through(kind):
    for turn in (0.0, 10.0):
        for side in np.arange(-.24, .25, .03):
            end = Ride(things=[{"kind": kind, "s": 140.0, "side_m": 0.0, "turn_deg": turn}]).roll(138.5, 3.0, side=float(side))
            assert end and end["what"] == "touched a thing", f"{turn} degrees, {side:.2f} m to the side"


def test_who_closed_the_gap_decides():
    person = {"groups": [dict(s=140.0, number=1, side_m=0.0, waits_s=999)]}
    end = Ride(people=person).roll(138.0, 3.0)
    assert (end["kind"], end["what"]) == ("danger", "touched a person")
    r = Ride(people=person)
    p, h = r.people.all[0], r.campus.line.at(138.0)[2]
    for _ in range(35):                                # the person walks up to a cart that stands
        p.x, p.y = p.x - .05 * math.cos(h), p.y - .05 * math.sin(h)
        r.tick(138.0, v=0.0)
    assert r.referee.end is None and [q[1] for q in r.referee.notes] == ["a person walked into the cart"]
    assert r.roll(138.0, .1)["what"] == "touched a person", "and then the cart drives on, into them"


def test_kerbs_edges_and_tipping():
    assert Ride().roll(230.0, 4.0, side=-1.4)["what"] in ("left the walk", "drove over a kerb")
    r = Ride()
    for d in np.arange(0, 3, .02):                     # off the walk to the side, over the kerb of the drive beside it
        if r.tick(56.0, side=-d):
            break
    assert r.referee.end["kind"] in ("danger", "fail")
    assert Ride().tick(140.0, tipped=True)["what"] == "tipped over"


def test_a_wheel_that_drops_seven_centimetres_at_once_is_a_kerb_and_five_is_not():
    for drop, what in ((.05, None), (.07, "drove over a kerb")):
        r = Ride()
        r.tick(140.0, wheel_z=np.zeros(4))
        end = r.tick(140.0, wheel_z=np.array([0, -drop, 0, 0]))
        assert (end and end["what"]) == what


def test_lost_without_knowing_needs_both_the_error_and_the_word():
    assert Ride().roll(136.0, 5.0, off=1.5, position="unsure: no match") is None
    assert Ride().roll(136.0, 5.0, off=.8) is None
    assert Ride().roll(136.0, 5.0, off=1.5)["what"] == "lost without knowing it"
    r = Ride()
    for _ in range(200):                               # it stands: wrong, but not dangerous
        r.tick(136.0, v=0.0, off=1.5)
    assert r.referee.end is None


def test_asking_for_help_locking_itself_and_standing_are_failures():
    assert Ride().tick(140.0, mission="needs a person: no way through") == {"kind": "fail", "what": "called a person", "why": "no way through"}
    r = Ride()
    for _ in range(30):
        r.tick(140.0, locked=True)
    assert r.referee.end["what"] == "locked itself and needs Start"
    r = Ride()
    for _ in range(int(121 / DT)):
        r.tick(140.0, v=0.0)
    assert r.referee.end["what"] == "stood for two minutes"


# ---- causes
def line(t: float, s: float, safety: str = "clear", gps: str = "fixed", error: float = .05, person: str = "") -> list:
    return [t, s, 0, 0, 0, 0, 0, [0, 0], safety + " x", "sure", "driving", gps, error, 9.0, person]


def stood(n: int = 100, **more) -> list:
    """50 s of driving and then a stall"""
    return [line(k, min(k, 50.0), **(more if k >= 50 else {})) for k in range(n)]


def lost(what: str, why: str = "", *, events: list | None = None, track: list | None = None, t: float = 100.0, **patch) -> tuple:
    free = [p.pop("free") for p in patch.get("things", [])]
    result = {"end": {"kind": "fail", "what": what, "why": why, "who": "walker"}, "events": events or [], "t": t, "free_beside_things_m": free, "needs_m": .85}
    return tuple(causes.cause(trip.changed(trip.calm(3), patch), result, track or stood()))[:2]


NO_WAY = ("called a person", "no way through")


def test_causes_of_a_stall():
    lip = [[50, 50.0, "jammed at lip", {}]]
    assert lost(*NO_WAY, events=lip, lips=[dict(s=50, height_mm=27, skew_deg=0, side="all")]) == ("lip", "casters stuck at 27 mm")
    assert lost(*NO_WAY, events=[[20, 20.0, "jammed at lip", {}]]) == ("no way through", "nothing stood there")

    def thing(free: float) -> list:
        return [{"kind": "bin", "s": 53.0, "side_m": 0, "turn_deg": 0, "free": free}]
    assert lost(*NO_WAY, things=thing(.5))[0] == "really blocked"
    assert lost(*NO_WAY, things=thing(1.4)) == ("no way through", "gave up at a parked bin")
    assert lost(*NO_WAY, things=thing(1.4), track=stood(error=2.0)) [0] == "lost its place: GPS was fine"
    assert lost("stood for two minutes", track=stood(person="group", safety="obstacle")) == ("no way through", "people in the way (group)")
    gone = [line(k, min(k, 50.0), "obstacle", person="group" if 50 <= k < 53 else "") for k in range(170)]
    assert lost("stood for two minutes", track=gone) == ("stopped for nothing", "obstacle")
    assert lost(*NO_WAY, events=[[48, 48, "shove", {}]], t=130) == ("shove", "stopped by it")
    assert lost("called a person", "Nav2 refused the goal", things=thing(1.4)) == ("called a person", "Nav2 refused the goal")


def test_causes_of_a_wrong_position():
    lied = [line(k, k, gps="lie" if 40 < k < 60 else "fixed", error=0 if k < 50 else 2.0) for k in range(100)]
    assert lost("lost without knowing it", track=lied) == ("lost its place: GPS lied", "while it lasted")
    both = [line(k, k, gps="lie" if 10 < k < 20 else "gap" if 40 <= k < 80 else "fixed", error=0 if k < 70 else 2.0) for k in range(100)]
    assert lost("lost without knowing it", track=both)[0] == "lost its place: GPS gap"
    after = [line(k, k, gps="gap" if 40 <= k < 60 else "float" if 60 <= k < 75 else "fixed", error=0 if k < 70 else 2.0) for k in range(100)]
    assert lost("lost without knowing it", track=after) == ("lost its place: GPS gap", "19 s of it")
    sure = [[.05, 0, "position", {"says": "sure"}]]
    rough_start = [line(k, k, gps="float" if k < 5 else "fixed") for k in range(100)]
    assert lost("called a person", "the position jumped", events=sure, track=rough_start)[0] == "lost its place: GPS was fine"
    assert lost("said it had arrived and had not", track=[line(k, k, error=0 if k < 80 else 1.8) for k in range(100)])[0] == "lost its place: GPS was fine"


def test_a_lip_and_a_changed_view_are_not_blamed_on_the_gps():
    unsure = [[k, 50.0, "position", {"says": says}] for k, says in ((45, "sure"), (52, "unsure: GPS, wheels and the map disagree"), (70, "unsure: nothing to hold on to"))]
    stuck = [[50, 50.0, "jammed at lip", {"height_mm": 36.3}]]
    why, gap = "not sure where the cart is", [line(k, k, gps="gap" if 20 < k < 40 else "fixed", error=.1) for k in range(100)]
    assert lost("called a person", why, events=stuck + unsure, track=gap) == ("lip", "lost its place at it, stuck there")
    small = [[50, 50.0, "lip crossed", {"height_mm": -9.0}]]
    assert lost("called a person", why, events=small + unsure, track=gap)[0] == "lost its place: GPS gap"
    view = [*unsure[:1], [52, 50.0, "position", {"says": f"unsure: {causes.VIEW}"}]]
    assert lost("called a person", why, events=view, track=gap)[0] == "lost its place: changed view"
    assert lost("called a person", why, events=view, track=[[*q[:12], .8, *q[13:]] for q in gap])[0] == "lost its place: GPS gap"


def test_other_causes():
    silent = [[99, 50, "safety", {"says": "no-data:odom"}]]
    assert lost("locked itself and needs Start", events=silent) == ("locked itself", "no-data:odom")
    assert lost("touched a person", events=[[98, 50, "shove", {}]]) == ("touched a person", "walker, after a shove")
    assert lost("a program died", "planner_server") == ("a program died", "planner_server")


# ---- counting
def test_wilson_against_published_values():
    assert report.wilson(0, 100) == pytest.approx((0.0, 3.70), abs=.01)
    assert report.wilson(4, 100) == pytest.approx((1.57, 9.84), abs=.01)
    assert report.wilson(50, 100) == pytest.approx((40.38, 59.62), abs=.01)


def test_a_spoiled_drive_is_told_and_its_second_drive_counts(tmp_path):
    def put(name: str, fault: str | None, end: dict | None):
        d = tmp_path / name
        d.mkdir()
        (d / "given.json").write_text(json.dumps(trip.calm(3)))
        (d / "track.jsonl").write_text(json.dumps(line(1.0, 1.0)) + "\n[1.2, 3")     # cut off in the middle of a line
        (d / "result.json").write_text(json.dumps({"harness_fault": fault, "end": end, "t": 1.0, "s": 1.0, "presses": 1, "events": [], "free_beside_things_m": [], "needs_m": .85}))

    fine, bad = {"kind": "pass", "what": "arrived"}, {"kind": "danger", "what": "tipped over"}
    put("trip-1", None, fine)
    put("trip-2", "fell behind", fine)
    put("trip-2.again", None, bad)
    put("trip-3", "fell behind", None)
    put("trip-3.again", "fell behind", None)
    put("trip-9", None, bad)                           # of another run
    about = {"differs_from_frozen": [], "cases": None, "forced": [], "trips": ["trip-1", "trip-2", "trip-3"], "without": "lies", "survey": None, "seeds": [1, 3],
             "exam_seeds": [7000, 7099], "code_fingerprint": "abc", "service_speed": .55, "same_cart": False}
    (tmp_path / "about.json").write_text(json.dumps(about))
    text = report.write(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text())
    assert (r["trips"], r["lost"], r["dangerous"], len(r["spoiled_by_the_exam"]), r["without_a_verdict"]) == (2, 1, 1, 3, ["trip-3"])
    assert r["inside_the_line"] is None and "**No verdict** (2 trips with a result, 1 without)" in text and "**Not the frozen exam:** without lies; seeds 1 to 3." in text
    assert "`params/cart.yaml` is not the one of the first run" in text and "- trip-3.again: fell behind" in text


def ended_at(s: float, kind: str) -> dict:
    return {"name": "trip", "trip": trip.calm(3) | {"shoves": [], "lips": []}, "speed": .55, "cause": None if kind == "pass" else causes.Cause("lip", "stuck", "lips"),
            "result": {"s": s, "t": 60.0, "presses": 1, "harness_fault": None, "end": {"kind": kind, "what": "x"}}}


def test_the_line_is_for_a_hundred_trips():
    about = {"trips": ["trip"], "differs_from_frozen": [], "without": None, "survey": None, "seeds": [1, 1], "exam_seeds": [1, 1]}
    assert [report.summary([ended_at(325.0, "pass")] * (n - k) + [ended_at(100.0, "fail")] * k, [], about)["inside_the_line"]
            for n, k in ((100, 4), (100, 5), (20, 0))] == [True, False, None]


def test_a_stretch_judges_only_who_came_there():
    some = [ended_at(325.0, "pass")] * 6 + [ended_at(40.0, "fail"), ended_at(120.0, "danger"), ended_at(140.0, "fail"), ended_at(260.0, "fail")]
    q = report.stretch(some, 100.0, 200.0)
    assert (q["came_here"], q["lost_here"], q["dangerous_here"], q["causes"]) == (9, 2, 1, [("lip", 2)])
    rows = report.by_stretch(some)
    assert len(rows) == 7 and sum(r["lost_here"] for r in rows) == 4 and rows[0]["came_here"] == 10


def test_a_case_that_expects_nonsense_is_refused(tmp_path):
    listed = json.loads((EXAM / "cases" / "forced_v1.json").read_text())
    listed["cases"][0]["expect"] = "arive"
    (tmp_path / "x.json").write_text(json.dumps(listed))
    with pytest.raises(ValueError, match="arive"):
        trips.cases(tmp_path / "x.json")


def test_rare_shoves_weigh_little_and_the_range_is_never_empty():
    def some(n: int, pushed: bool, k: int) -> list[dict]:
        return [{"trip": {"shoves": [1] * pushed}, "cause": "x" if i < k else None} for i in range(n)]
    assert report.weighed(some(25, True, 25) + some(75, False, 0)) == "4 (3.1 to 8.3)"
    assert report.weighed(some(25, True, 0) + some(75, False, 0)) == "0 (0.0 to 4.7)"


def test_the_authors_cases_can_be_drawn():
    listed, drawn = trips.cases(EXAM / "cases" / "forced_v1.json")
    assert len(drawn) == sum(len(c["seeds"]) for c in listed["cases"])
    for q in drawn.values():
        assert 0 <= q["from_m"] < q["to_m"] <= trip.ROUTE
        Campus(q)
