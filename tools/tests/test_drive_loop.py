"""tools/drive_loop on made-up drives: what goes into the small log and what never does, how a drive is read, the page, the list of cases.

    pip install numpy scipy pyyaml mcap-ros2-support pytest && python -m pytest tools/tests/test_drive_loop.py
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "drive_loop"), str(ROOT / "tests")]
pytest.importorskip("mcap_ros2")                       # CI runs this file in the step of the cart's logger, which installs it
import candidates
import from_cart
import from_exam
import judge
import loop
import page
import where
import small_log as sl
import trip
from test_cart_log import SEP, Fake

SPEED = 0.55


def drive(seconds: float, events: list, *, wheels=lambda _: SPEED, gps=lambda _, x: (x, 0.0), asked=lambda _: SPEED, lean=lambda _: 0.5, place=None, **more) -> dict:
    """A drive along x. wheels, asked, lean: of the time; gps: of the time and of how far it believes to have come, None: no fix"""
    rows, x = [], 0.0
    for k in range(round(seconds / sl.EVERY)):
        t = round(k * sl.EVERY, 2)
        x += wheels(t) * sl.EVERY
        fix = gps(t, x)
        at = place(t, x) if place else x
        rows.append([t, asked(t), 0.0, wheels(t), 0.0, at, 0.0, 0.0, 0.05, *(fix or (None, None)), lean(t)])
    first = [[0.0, "mission", "driving to 8.0 of 325.1 m"], [0.0, "position", "sure"], [0.0, "safety", "clear"], [0.0, "gps", "fixed"], [0.0, "drives", "auto"], [0.0, "locked", "no"]]
    return sl.make("made-up", "cart", rows, first + events, **more)


def called(t: float, why: str) -> list:
    return [t, "mission", f"needs a person: {why}"]


LOST = "not sure where the cart is"
DISAGREE, STRANGE = "unsure: GPS, wheels and the map disagree", "unsure: what the lidar sees does not belong here"


# ---- the small log

def test_it_comes_back_as_it_was_written(tmp_path):
    log = drive(10, [[9, "mission", "arrived"]])
    file = sl.write(log, tmp_path)
    assert sl.read(file) == log and file.name == "made-up.drive.json.gz"


def test_it_refuses_what_it_does_not_know(tmp_path):
    log = drive(1, [])
    for bad in ({**log, "people": []}, {**log, "format": 2}, {**log, "kind": "dream"}, {**log, "rows": [[0.0]]}, {**log, "events": [[0, "walker", "2 m ahead"]]}):
        with pytest.raises(ValueError):
            sl.write(bad, tmp_path)


def test_the_distance_to_whoever_was_there_stays_out():
    assert sl.reason("obstacle clear_m=0.62 clear3d_m=0.71 by=2d") == "obstacle"
    assert sl.reason("no-data:2d-lidar,curb-left clear_m=none") == "no-data:2d-lidar,curb-left"


def exam_folder(folder: Path, words: list, end: dict | None = None, *, seed: int = 7, to_m: float = 325.5, fault: str | None = None, safety: str = "obstacle", s: float = 0.0) -> Path:
    """A drive of the exam. s: the metre at which it stands; else it rolls on from 50"""
    folder.mkdir(parents=True)
    rows = [[round(k * .2, 1), s or 50 + k * .1, -52.5, 13.3, -2.5, .5, 0, [.55, 0.0], f"{safety} clear_m=0.62 by=2d", "sure", "driving to 60.0 of 325.1 m", word, 0.0 if s else 1.23, .37, "" if s else "walker"]
            for k, word in enumerate(words)]
    (folder / "track.jsonl").write_text("\n".join(json.dumps(q) for q in rows) + '\n[0.1, 0.', encoding="utf-8")
    result = {"harness_fault": fault, "end": end or {"kind": "pass", "what": "arrived"}, "t": rows[-1][0], "s": rows[-1][1], "events": [], "free_beside_things_m": [], "needs_m": .85}
    (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
    given = {"seed": seed, "from_m": 0, "to_m": to_m, "lips": [], "things": []}
    (folder / "given.json").write_text(json.dumps(given), encoding="utf-8")
    return folder


def test_nothing_that_only_the_exam_knows_gets_into_the_small_log(tmp_path):
    log = from_exam.small(exam_folder(tmp_path / "trip-7", ["fixed", "lie", "lie", "gap", "float"]))
    text = json.dumps(log)
    assert [e[2] for e in log["events"] if e[1] == "gps"] == ["fixed", "none", "rough"]
    assert not any(secret in text for secret in ("lie", "walker", "1.23", "0.62", "-52.5"))


# ---- the cart's own recording

HEADER = "std_msgs/Header header\n"
POSE = SEP + "geometry_msgs/Pose\nPoint position\nQuaternion orientation" + SEP + "geometry_msgs/Point\nfloat64 x\nfloat64 y\nfloat64 z" + SEP + \
    "geometry_msgs/Quaternion\nfloat64 x\nfloat64 y\nfloat64 z\nfloat64 w"
STAMP = SEP + "std_msgs/Header\nbuiltin_interfaces/Time stamp\nstring frame_id" + SEP + "builtin_interfaces/Time\nint32 sec\nuint32 nanosec"
WITH_COV = ("geometry_msgs/msg/PoseWithCovarianceStamped", HEADER + "geometry_msgs/PoseWithCovariance pose" + STAMP + SEP
            + "geometry_msgs/PoseWithCovariance\nPose pose\nfloat64[36] covariance" + POSE)
H = {"stamp": {"sec": 0, "nanosec": 0}, "frame_id": "map"}


class Recording(Fake):
    hangs = False                                      # the receiver sends its last fix again and again

    def pose(self, topic: str, x: float, y: float, var: float, turn: float = 0.0) -> None:
        self.send(topic, WITH_COV, {"header": H, "pose": {"pose": {"position": {"x": x, "y": y, "z": 0.0}, "orientation": {"x": 0.0, "y": 0.0, "z": math.sin(turn / 2), "w": math.cos(turn / 2)}},
                                                          "covariance": [var] + [0.0] * 35}})

    def go(self, seconds: float, x: float = 0.0, fix: float | None = 4e-4, turn: float = 0.0) -> None:
        for k in range(round(seconds * 20)):
            self.twist("/cmd_vel", SPEED)
            self.text("/perception/safety", "clear clear_m=5.00 by=- stop_m=0.80")
            self.pose("/position/pose", x, 0.0, 0.01, turn)
            if fix is not None and k % 4 == 0:
                tremble = 1e-4 * (k % 7) if not self.hangs else 0.0
                self.pose("/gps", x + tremble + from_cart.ANTENNA_X * math.cos(turn), from_cart.ANTENNA_X * math.sin(turn), fix)
            self.t += 0.05


@pytest.fixture
def run(tmp_path):
    folder = tmp_path / "0003_2027-01-20_10-00-00"
    folder.mkdir()
    return folder


def recording(run: Path, whole: bool = True, moved: float = 0.0) -> None:
    f = Recording(run / f"{run.name}_0.mcap")
    f.text("/position/state", "sure")
    f.text("/mission/state", "waiting for the route")
    f.go(2)
    f.text("/mission/state", "driving to 8.0 of 325.1 m")
    f.go(4, turn=1.0)
    if moved:
        f.t += moved
        (run / "notes.txt").write_text(f"2027-01-20 up 6 s: clock moved by {moved:+.1f} s\n", encoding="utf-8")
    f.go(4, fix=None)
    f.text("/mission/state", f"needs a person: {LOST}")
    f.go(20)
    f.text("/mission/state", "waiting for the route")
    f.go(1)
    f.text("/mission/state", "driving to 8.0 of 100.0 m")
    f.go(3)
    f.text("/mission/state", "arrived")
    f.go(1)
    f.close(whole)


def test_a_recording_holds_two_drives_and_each_begins_at_zero(run):
    recording(run)
    first, second = from_cart.small(run)
    assert (first["name"], second["name"]) == ("0003_2027-01-20-1", "0003_2027-01-20-2")
    assert first["rows"][0][0] == 0 and 12.5 < first["rows"][-1][0] < 13.5      # 8 s of driving and 5 s after
    assert judge.ending(first)[:3] == ("fail", "called a person", LOST) and judge.ending(second).kind == "pass"
    assert [e[2] for e in first["events"] if e[1] == "gps"][:2] == ["fixed", "none"]
    assert [0.0, "position", "sure"] in second["events"]             # said once, long before this drive


def test_a_trip_that_never_got_away_is_a_drive_too(run):
    f = Recording(run / f"{run.name}_0.mcap")
    f.text("/mission/state", "waiting for the route, a sure position")
    f.go(3)
    f.text("/mission/state", "waiting for a sure position")
    f.go(2)
    f.text("/mission/state", "waiting for a sure position, lidar points")
    f.go(2)
    f.text("/mission/state", "needs a person: still waiting for a sure position")
    f.go(8)
    f.close()
    (only,) = from_cart.small(run)
    end = judge.ending(only)
    assert end.why == "still waiting for a sure position" and end.t == pytest.approx(4, abs=.2)


def test_the_gps_is_told_for_the_axle_and_not_for_the_mast(run):
    recording(run)
    row = from_cart.small(run)[0]["rows"][10]
    assert row[sl.GPS_X] == pytest.approx(row[sl.X], abs=.002) and row[sl.GPS_Y] == pytest.approx(row[sl.Y], abs=.002)


def test_a_clock_that_jumps_does_not_make_the_drive_longer(run):
    recording(run, moved=7200.0)
    first = from_cart.small(run)[0]
    assert first["rows"][-1][0] < 14


def test_a_recording_cut_by_a_power_cut_gives_what_is_there(run):
    recording(run, whole=False)
    drives = from_cart.small(run)
    assert drives and drives[0]["rows"]


def test_a_recorder_that_starts_again_on_the_way_loses_no_trip(run):
    f = Recording(run / f"{run.name}_0.mcap")
    f.go(20)
    f.text("/mission/state", "needs a person: no way through")
    f.go(8)
    f.close()
    (rest,) = from_cart.small(run)
    assert rest["resumed"] and judge.ending(rest).why == "no way through" and judge.ending(rest).t == pytest.approx(20, abs=.5)


def test_a_new_trip_right_after_the_last_is_a_drive_of_its_own(run):
    f = Recording(run / f"{run.name}_0.mcap")
    for ends in ("arrived", "needs a person: no way through"):
        f.text("/mission/state", "driving to 8.0 of 325.1 m")
        f.go(10)
        f.text("/mission/state", ends)
        f.go(2)
    f.close()
    assert [judge.ending(d).kind for d in from_cart.small(run)] == ["pass", "fail"]


def test_a_receiver_that_hangs_and_one_that_is_not_there_give_no_place(run):
    f = Recording(run / f"{run.name}_0.mcap")
    f.hangs = True
    f.text("/mission/state", "driving to 8.0 of 325.1 m")
    f.go(10)
    f.close()
    (only,) = from_cart.small(run)
    assert only["rows"][-2][sl.GPS_X] is None and [e[2] for e in only["events"] if e[1] == "gps"][-1] == "none"
    f = Recording(run / f"{run.name}_0.mcap")
    f.text("/mission/state", "driving to 8.0 of 325.1 m")
    f.go(5, fix=None)
    f.close()
    assert [e[2] for e in from_cart.small(run)[0]["events"] if e[1] == "gps"] == ["none"]


def test_a_clock_that_jumps_without_a_note_does_not_fill_the_log(run):
    f = Recording(run / f"{run.name}_0.mcap")
    f.text("/mission/state", "driving to 8.0 of 325.1 m")
    f.go(5)
    f.t += 86400
    f.go(5)
    f.text("/mission/state", "arrived")
    f.go(1)
    f.close()
    (only,) = from_cart.small(run)
    assert len(only["rows"]) < 120 and judge.ending(only).kind == "pass"


def test_no_name_and_no_address_gets_into_the_small_log(tmp_path):
    assert sl.fault("/route_feed", "'Alex Example's Gamepad' [ac:de:fb:ca:fe:ed] at /home/alex/x lost, mail a.b@example.edu") == "route_feed: [ ] at lost, mail"
    assert sl.fault("joy_node (Alex Example iPhone 192.168.4.17)", "Alex is here") == sl.fault("person tracker", "walker at 1.2 3.4") == sl.fault("hand_drive", "Alex Example's Gamepad lost") == "another program reported an error"
    assert sl.fault("motor driver", "over 12.5 V") == "motor driver: over # V"
    for what, words in (("mission", "Alex walks at 41.58"), ("position", "sure: Alex"), ("person", "Alex"), ("drives", "Alex"), ("mission", "needs a person: a.b@example.edu")):
        with pytest.raises(ValueError):
            sl.write(drive(1, [[0.5, what, words]]), tmp_path)
    assert from_cart.number_and_day(Path("0003_2027-01-20_10-00-00")) == "0003_2027-01-20" and "Alex" not in from_cart.number_and_day(Path("Alex_took_it"))
    for said in ("touched a person", {"dangerous": "hit Alex"}, {"danger": "touched a person"}, {"dangerous": "touched a person", "who": "Alex"}):
        with pytest.raises(ValueError):
            sl.write({**drive(1, []), "said": said}, tmp_path)


def test_what_is_no_orientation_is_no_lean():
    class Q:
        def __init__(self, *v):
            self.x, self.y, self.z, self.w = v
    assert from_cart.lean(Q(1, 1, 1, 1)) is None and from_cart.lean(Q(0, 0, 0, 0)) is None and from_cart.lean(Q(math.nan, 0, 0, 1)) is None
    assert from_cart.lean(Q(math.sin(.1), 0, 0, math.cos(.1))) == pytest.approx(math.degrees(.2))


# ---- how a drive is read

def test_the_endings():
    assert judge.ending(drive(30, [[29, "mission", "arrived"]])).kind == "pass"
    helped = judge.ending(drive(30, [[12, "drives", "hand:walk"], [29, "mission", "arrived"]]))
    assert helped[:2] == ("fail", "a person helped") and helped.t == 12
    keyboard = judge.ending(drive(30, [[2, "safety", "no-data:2d-lidar"], [3, "safety", "clear"], [12, "drives", "hold:keyboard"], [12, "locked", "yes"]]))
    assert keyboard[1:3] == ("a person helped", "took it with the keyboard")
    assert judge.ending(drive(30, [[12, "person", "pressed Start"], [29, "mission", "arrived"]])).kind == "pass"      # it was driving itself already
    assert judge.ending(drive(30, [[12, "locked", "yes"], [12.5, "locked", "no"], [29, "mission", "arrived"]]))[1:3] == ("a person helped", "pressed Start")
    assert judge.ending(drive(30, [[9.5, "safety", "no-data:3d-lidar"], [10, "locked", "yes"]]))[1:3] == ("locked itself and needs Start", "no-data:3d-lidar")
    along = drive(30, [[29, "mission", "arrived"]], wheels=lambda t: .8 if 10 < t < 16 else SPEED, asked=lambda t: 0.0 if 10 < t < 16 else SPEED)
    assert judge.ending(along)[1:3] == ("a person helped", "pushed it")
    never = drive(100, [])
    never["events"] = [[0.0, "locked", "yes"], [0.0, "mission", "driving to 8.0 of 325.1 m"]]
    assert judge.ending(never)[1:3] == ("never started", "Start was not pressed")
    assert judge.ending(drive(30, [], lean=lambda t: 24 if t > 20 else 1)).kind == "danger"
    assert judge.ending(drive(30, [[29, "mission", "arrived"]], lean=lambda t: 90 if t == 20 else 1)).kind == "pass"  # one bad reading
    assert judge.ending(drive(30, [])).kind == "open"
    assert judge.ending(drive(30, [[29, "mission", "arrived"]], said={"dangerous": "touched a person", "t": 11}))[:2] == ("danger", "touched a person")


def test_two_minutes_without_progress_even_when_the_wheels_turn():
    stands = drive(200, [], gps=lambda t, x: (min(x, 11.0), 0.0))
    assert judge.ending(stands).what == "stood for two minutes" and 135 < judge.ending(stands).t < 145
    assert judge.reading(stands).group == judge.LIP
    assert judge.ending(drive(200, [])).kind == "open"               # it drives, and nothing says that it should not


def test_standing_under_trees_and_a_hole_in_the_recording():
    stands = [[20, "safety", "obstacle"], [20, "gps", "rough"]]
    still = {"wheels": lambda t: SPEED if t < 20 else 0.0, "asked": lambda t: SPEED if t < 20 else 0.0}
    rough = drive(200, stands, gps=lambda t, x: (x + math.sin(t) if t > 20 else x, 0.0), **still)
    assert judge.ending(rough).what == "stood for two minutes" and judge.reading(rough).group == judge.NO_WAY
    hole = drive(300, [[299, "mission", "arrived"]])
    hole["rows"] = [q if not 100 < q[0] < 240 else [q[0], *[None] * 11] for q in hole["rows"]]
    assert judge.ending(hole).kind == "pass"


def test_no_cause_is_invented_when_somebody_takes_a_cart_that_is_well():
    own = judge.reading(drive(60, [[50, "drives", "hand:walk"]]))
    assert own.group == judge.NO_REASON
    assert judge.reading(drive(60, [called(50, "Nav2 refused the goal")])).group == judge.GAVE_UP
    assert judge.reading(drive(60, [called(50, "still waiting for Nav2, lidar points")])).group == judge.GAVE_UP


def test_motors_that_do_not_turn_are_no_edge():
    dead = drive(200, [[21, "fault", "motor_driver: outputs off"]], wheels=lambda t: SPEED if t < 20 else 0.0)
    assert judge.reading(dead)[:2] == (judge.STUCK_MOTORS, "motor_driver: outputs off")


def test_a_sloping_walk_never_makes_an_edge_certain():
    held = {"wheels": lambda t: SPEED if t < 20 else 0.0, "asked": lambda t: SPEED if t < 20 else 0.0, "lean": lambda t: 3.4 if t > 20 else .5}
    own = judge.reading(drive(200, [[20, "safety", "obstacle"]], **held))
    assert own.group == judge.LIP and judge.NO_WAY in own.maybe


def lost(seconds: float, word: str, *before: list, **how) -> judge.Reading:
    return judge.reading(drive(seconds + 31, [*before, [seconds, "position", word], [seconds + .1, "mission", "standing: not sure where the cart is"], called(seconds + 30, LOST)],
                               wheels=lambda t: SPEED if t < seconds else 0.0, asked=lambda t: SPEED if t < seconds else 0.0, **how))


def test_why_it_lost_its_place():
    assert lost(60, STRANGE).group == judge.CHANGED
    assert lost(60, DISAGREE).group == judge.FINE
    assert lost(60, DISAGREE, gps=lambda t, x: (x, 3.0 if t > 50 else 0.0)).group == judge.LIED           # a jump
    assert lost(60, DISAGREE, gps=lambda t, x: (x, max(0.0, t - 40) * .1)).group == judge.LIED            # it creeps away
    assert lost(60, DISAGREE, gps=lambda t, x: (x, max(0.0, t - 40) * .04)).group == judge.LIED           # and slower
    assert lost(60, DISAGREE, gps=lambda t, x: (min(x, 22.0), 0.0)).group == judge.LIP                    # 20 s of turning wheels
    assert lost(60, DISAGREE, [30, "gps", "none"], [50, "gps", "fixed"], gps=lambda t, x: None if 30 < t < 50 else (x, 0.0)).group == judge.GAP
    assert lost(60, DISAGREE, lean=lambda t: 12 if 55 < t < 55.5 else 1).group == judge.SHOVE


def test_wheels_that_turn_as_nobody_told_them_were_pushed():
    away = [[60, "position", DISAGREE], called(90, LOST)]
    back = drive(91, away, wheels=lambda t: -0.3 if 55 < t < 56 else SPEED if t < 60 else 0.0, asked=lambda t: SPEED if t < 60 else 0.0)
    assert judge.reading(back).group == judge.SHOVE
    stops = drive(91, away, wheels=lambda t: SPEED if t < 60.4 else 0.0, asked=lambda t: SPEED if t < 60 else 0.0)      # rolling out is no push
    assert judge.reading(stops).group == judge.FINE


def test_a_view_that_does_not_fit_because_the_cart_is_somewhere_else():
    assert lost(60, STRANGE, gps=lambda t, x: (x, 0.7)).group == judge.FINE           # a good GPS, all along beside where the cart believes to be
    assert lost(60, STRANGE, gps=lambda t, x: (x, 0.2)).group == judge.CHANGED


def test_an_edge_shows_in_how_the_cart_leans():
    held = {"wheels": lambda t: SPEED if t < 20 else 0.0, "asked": lambda t: SPEED if t < 20 else 0.0}
    drop = [[20, "safety", "drop-off"], called(100, "no way through")]
    assert judge.reading(drive(101, drop, lean=lambda t: 4.0 if t > 20 else 1.0, **held)).group == judge.LIP
    assert judge.reading(drive(101, drop, lean=lambda t: 4.0, **held)).group == judge.DROP       # the sensor itself sits askew
    on_ramp = drive(101, drop, lean=lambda t: 4.0 if t > 20 else 1.0, **held)
    x, y, _ = where.line().at(16.0)
    for q in on_ramp["rows"]:
        q[sl.X], q[sl.Y] = x, y
    assert judge.reading(on_ramp).group == judge.DROP


def test_a_moment_of_sure_at_the_very_end_does_not_count():
    log = drive(90, [[50, "position", STRANGE], [79, "position", "sure"], [80, "position", DISAGREE], called(81, "the cart is not on the route")])
    assert judge.unsure_since(log, 81) == 50 and judge.reading(log).group == judge.CHANGED


def test_it_says_so_when_it_cannot_tell():
    held = [[20, "safety", "drop-off"], called(100, "no way through")]
    stood = {"wheels": lambda t: SPEED if t < 20 else 0.0, "asked": lambda t: SPEED if t < 20 else 0.0}
    own = judge.reading(drive(101, held, **stood))
    assert own.group == judge.DROP and set(own.maybe) == {judge.LIP, judge.NOTHING}
    assert judge.agrees(own, judge.LIP) == "open" and judge.agrees(own, judge.SHOVE) == "wrong"
    assert judge.reading(drive(101, [[20, "safety", "obstacle"], called(100, "no way through")], **stood)).group == judge.NO_WAY


# ---- the loop and its page

TIPPED = {"kind": "danger", "what": "tipped over"}
CALLED = {"kind": "fail", "what": "called a person", "why": "no way through"}


def exam_run(folder: Path, ends: list, first: int = 0, **about) -> Path:
    """An exam run with a trip for each end; None: it arrived"""
    for k, end in enumerate(ends, first):
        exam_folder(folder / f"trip-{k}", ["fixed"] * 20, end, seed=k)
    if about:
        (folder / "about.json").write_text(json.dumps(about), encoding="utf-8")
    return folder


def score(monkeypatch, source: Path, out: Path, *more: str) -> tuple[str, dict]:
    monkeypatch.setattr(sys, "argv", ["loop.py", str(source), "--out", str(out), "--no-cases", *more])
    loop.main()
    return (out / "page.md").read_text(encoding="utf-8"), json.loads((out / "summary.json").read_text(encoding="utf-8"))


def test_a_run_of_the_exam_is_scored_and_compared(tmp_path, monkeypatch, capsys):
    then, now = exam_run(tmp_path / "then", [TIPPED] * 6 + [None] * 6), exam_run(tmp_path / "now", [None] * 12)
    exam_folder(now / "forced-v1-something-61", ["fixed"] * 20, TIPPED)
    text, _ = score(monkeypatch, then, tmp_path / "out" / "then")
    assert text.startswith("# 6 of 12 trips lost, 6 dangerous\n") and "Nothing to compare with" in text
    text, got = score(monkeypatch, now, tmp_path / "out" / "now")
    assert capsys.readouterr().out.endswith(text)
    assert text.startswith("# 0 of 12 trips lost, 0 dangerous\n") and "1 other drives, 0 arrived" in text
    assert "6 saved, 0 newly lost: **fewer than luck explains**. Dangerous: 6 then, 0 now." in text and "- shove: 6 then, 0 now" in text
    assert len(list((tmp_path / "out" / "now" / "small").iterdir())) == 13 and got["compared_with"] == "then"
    text, _ = score(monkeypatch, then, tmp_path / "out" / "later", "--since", str(tmp_path / "out" / "now"))
    assert "0 saved, 6 newly lost: **more than luck explains**. Dangerous: 0 then, 6 now, **more**." in text


def test_as_many_lost_but_more_of_them_dangerous_is_said(tmp_path, monkeypatch):
    score(monkeypatch, exam_run(tmp_path / "a", [CALLED] * 5 + [None] * 5), tmp_path / "out" / "a")
    text, _ = score(monkeypatch, exam_run(tmp_path / "b", [TIPPED] * 5 + [None] * 5), tmp_path / "out" / "b")
    assert "**the same ones**. Dangerous: 0 then, 5 now, **more**." in text


def test_two_saved_trips_can_be_luck_and_a_trip_set_differently_is_told(tmp_path, monkeypatch):
    score(monkeypatch, exam_run(tmp_path / "a", [CALLED] * 5 + [None] * 5), tmp_path / "out" / "a")
    b = exam_run(tmp_path / "b", [CALLED] * 3 + [None] * 7)
    given = json.loads((b / "trip-4" / "given.json").read_text(encoding="utf-8"))
    (b / "trip-4" / "given.json").write_text(json.dumps({**given, "lips": [{"s": 1, "height_mm": 5, "skew_deg": 0, "side": "all"}]}), encoding="utf-8")
    text, _ = score(monkeypatch, b, tmp_path / "out" / "b")
    assert "2 saved, 0 newly lost: **could be luck**" in text and "1 of the 10 were set differently" in text


def test_other_trips_are_compared_by_their_share(tmp_path, monkeypatch):
    score(monkeypatch, exam_run(tmp_path / "a", [CALLED] * 20), tmp_path / "out" / "a")
    text, _ = score(monkeypatch, exam_run(tmp_path / "b", [None] * 20 + [CALLED], first=100), tmp_path / "out" / "b")
    assert "other trips" in text and "**fewer than luck explains**" in text and "20 of 20 then, 1 of 21 now" in text


def test_what_cannot_be_compared_is_not(tmp_path, monkeypatch):
    score(monkeypatch, exam_run(tmp_path / "a", [CALLED] * 5, exam_files={"x": "1"}), tmp_path / "out" / "a")
    text, _ = score(monkeypatch, exam_run(tmp_path / "b", [None] * 5, exam_files={"x": "2"}), tmp_path / "out" / "b")
    assert "another version of the exam" in text and "luck" not in text
    c = tmp_path / "c"
    exam_folder(c / "trip-1", ["fixed"] * 20, CALLED, seed=1, to_m=40)
    text, _ = score(monkeypatch, c, tmp_path / "out" / "c")
    assert text.startswith("# 1 of 1 stretches lost") and "Nothing to compare with" in text and "says nothing about a day on campus" in text and "per 100" not in text
    text, _ = score(monkeypatch, c, tmp_path / "out" / "d", "--since", str(tmp_path / "out" / "a"))
    assert "cannot be compared" in text and "luck" not in text


def test_a_run_that_is_not_finished_says_so_and_a_spoiled_drive_does_not_count(tmp_path, monkeypatch):
    run = exam_run(tmp_path / "a", [CALLED, None], trips=[f"trip-{k}" for k in range(9)])
    exam_folder(run / "trip-2", ["fixed"] * 20, CALLED, seed=2, fault="the computer was too busy")
    exam_folder(run / "trip-3", ["fixed"] * 20, CALLED, seed=3, fault="the computer was too busy")
    exam_folder(run / "trip-3.again", ["fixed"] * 20, None, seed=3)
    text, got = score(monkeypatch, run, tmp_path / "out" / "a")
    assert text.startswith("# 1 of 3 trips lost") and "No verdict on 6" in text and "trip-2" in got["no_verdict"] and not got["each"]["trip-3"]["cause"]


def test_scoring_again_keeps_what_it_was_compared_with(tmp_path, monkeypatch):
    a, b = exam_run(tmp_path / "a", [CALLED] * 5), exam_run(tmp_path / "b", [None] * 5)
    score(monkeypatch, a, tmp_path / "out" / "a")
    assert score(monkeypatch, b, tmp_path / "out" / "b")[1]["compared_with"] == "a"
    score(monkeypatch, exam_run(tmp_path / "c", [None] * 4), tmp_path / "out" / "c", "--since", str(tmp_path / "out" / "a"))
    assert score(monkeypatch, b, tmp_path / "out" / "b")[1]["compared_with"] == "a"                   # and not c, which is newer
    assert score(monkeypatch, a, tmp_path / "out" / "a")[1]["compared_with"] is None                  # not with a run that was compared with it


def cart_logs(folder: Path, day: int, ends: list) -> Path:
    run = folder / f"{day:04d}_2027-01-{day:02d}_10-00-00"
    run.mkdir(parents=True)
    f = Recording(run / f"{run.name}_0.mcap")
    for end in ends:
        f.text("/mission/state", "waiting for the route")
        f.go(1)
        f.text("/mission/state", "driving to 8.0 of 325.1 m")
        f.go(5)
        if end:
            f.text("/mission/state", end)
        f.go(6)
    f.close()
    return run


def test_days_with_the_cart_are_counted_once(tmp_path, monkeypatch):
    logs, out = tmp_path / "cart_logs", tmp_path / "out"
    first = cart_logs(logs, 1, ["arrived", "needs a person: no way through"])
    text, _ = score(monkeypatch, logs, out / "day-1")
    assert text.startswith("# 1 of 2 drives of the cart lost, 0 dangerous") and "**Drives of the real cart.**" in text and "Simulation" not in text
    assert "without `/imu`: whether it tipped" in text and "2 of 2 without `/drive/mode`" in text
    cart_logs(logs, 2, ["arrived"])
    text, _ = score(monkeypatch, logs, out / "day-2")
    assert text.startswith("# 0 of 1 drives of the cart lost") and "an earlier page counted them: 2" in text and "Against `day-1`" in text
    cart_logs(logs, 3, [None])
    text, got = score(monkeypatch, logs, out / "day-3")
    assert text.startswith("# 1 of 1 drives of the cart lost") and (got["each"]["0003_2027-01-03-1"]["end"]["kind"], got["each"]["0003_2027-01-03-1"]["end"]["what"]) == ("fail", "the log ends on the way")
    text, got = score(monkeypatch, logs, out / "day-1")                                                   # again: what the later pages counted is not its own
    assert text.startswith("# 1 of 2 drives of the cart lost") and got["compared_with"] is None
    (first / "said.json").write_text('{"1": {"dangerous": "touched a person", "t": 3}}', encoding="utf-8")
    text, _ = score(monkeypatch, logs, out / "day-3")
    assert text.startswith("# 1 of 1 drives of the cart lost, 0 dangerous") and "score it again" in text and "0001_2027-01-01-1, on `day-1`" in text and "Against `day-2`" in text
    text, _ = score(monkeypatch, first, tmp_path / "alone" / "day-1")
    assert text.startswith("# 2 of 2 drives of the cart lost, 1 dangerous")
    for bad in ('[1]', '{"1": "touched a person"}', '{"7": {"dangerous": "touched a person"}}', '{"1": {"danger": "touched a person"}}'):
        (first / "said.json").write_text(bad, encoding="utf-8")
        with pytest.raises(SystemExit):
            score(monkeypatch, first, tmp_path / "alone" / "bad")


def told_by_route_feed(run: Path, *says: tuple[str, float]) -> list[dict]:
    """The small logs of a recording in which route_feed says these, each followed by so many s"""
    f = Recording(run / f"{run.name}_0.mcap")
    for words, seconds in says:
        f.text("/mission/state", words)
        f.go(seconds)
    f.close()
    return from_cart.small(run)


START = "waiting for someone to press Start"


def test_waiting_for_start_is_not_part_of_the_drive(run):
    (one,) = told_by_route_feed(run, ("waiting for the route, someone to press Start", 3), (START, 200), ("driving to 8.0 of 325.1 m", 5), ("arrived", 1))
    assert one["rows"][-1][0] < 7 and not one["resumed"] and judge.ending(one).kind == "pass" and [0.0, "mission", "driving to 8.0 of 325.1 m"] in one["events"]


def test_a_cart_that_never_got_away_is_a_drive_too(run):
    (one,) = told_by_route_feed(run, ("waiting for the route", 3), (f"{START}, Nav2", 40), (f"needs a person: still waiting for {START[12:]}, Nav2", 3))
    assert judge.ending(one).t == pytest.approx(40, abs=.3) and judge.reading(one).group == judge.GAVE_UP


FIRST, SECOND, SURE = ("driving to 8.0 of 325.1 m", 5), ("driving to 40.0 of 325.1 m", 5), f"{START}, a sure position"
SILENT = "needs a person: a sensor was silent and locked the cart. It waits for someone to press Start"


def ends(parts: list[dict]) -> list[str]:
    return [judge.ending(p).kind for p in parts]


@pytest.mark.parametrize(("says", "kinds"), [
    ([FIRST, SECOND, (START, 8), ("driving to 38.0 of 325.1 m", 40), ("arrived", 1)], ["open"]),       # locked on the way: how it goes on is not its doing
    ([FIRST, SECOND, (START, 120), FIRST, ("arrived", 1)], ["open", "pass"]),                          # carried back to the start, and sent off again
    ([FIRST, SECOND, (START, 8), ("driving to 8.0 of 200.0 m", 4), ("arrived", 1)], ["open", "pass"]),
    ([FIRST, ("arrived", 7), (START, 200), FIRST, SECOND, ("arrived", 1)], ["pass", "pass"]),
    ([FIRST, SECOND, (START, 40), (SILENT, 9), (SURE, 3), (SILENT + ", a sure position", 9), (START, 2), (SILENT, 9), SECOND, ("arrived", 1)], ["open"]),
    ([FIRST, (SILENT, 9), ("driving to 9.0 of 325.1 m", 5), ("arrived", 1)], ["fail"]),
    ([(START, 41), (SILENT, 30), FIRST, ("arrived", 1)], ["pass"]),                                    # parked: nobody had sent it off
    ([FIRST, SECOND, ("needs a person: no way through", 9), (START, 3), FIRST, ("arrived", 1)], ["fail", "pass"]),
    ([FIRST, SECOND, (START, 3), ("waiting for the cart to stand at the start of the route, Nav2", 40), (f"needs a person: still waiting for {START[12:]}, Nav2", 2)], ["open", "fail"]),
])
def test_each_trip_is_one_drive(run, says, kinds):
    parts = told_by_route_feed(run, ("waiting for the route", 1), *says)
    assert ends(parts) == kinds and not any(p["resumed"] for p in parts) and all(p["rows"][-1][0] < 50 for p in parts)
    assert all(any(e[2].startswith(("driving to 8.0", "waiting")) for e in p["events"]) for p in parts)


def test_a_word_in_the_middle_of_waiting_makes_no_drive(run):
    assert ends(told_by_route_feed(run, ("resetting Nav2, a costmap has no map", 4), (START, 100), FIRST, ("arrived", 1))) == ["pass"]


def test_the_walk_of_whoever_takes_the_cart_is_not_written_down(run):
    f = Recording(run / f"{run.name}_0.mcap")
    f.text("/drive/mode", "auto pad=ok")
    f.text("/mission/state", FIRST[0])
    f.go(5)
    f.text("/drive/mode", "hand:slow pad=ok")
    f.go(60)
    f.close()
    (one,) = from_cart.small(run)
    assert one["rows"][-1][0] == pytest.approx(10, abs=.3) and judge.ending(one).what == judge.HELPED


def test_a_lock_that_nobody_opened_is_no_press_of_start():
    assert judge.ending(drive(20, [[19.7, "locked", "yes"]])).what == "locked itself and needs Start"
    assert judge.ending(drive(20, [[15, "locked", "yes"], [15.5, "locked", "no"]])).why == "pressed Start"


def test_the_longer_recording_of_a_simulated_drive_counts(tmp_path):
    for n, seconds in ((1, 6), (2, 20), (3, 4)):
        part = tmp_path / "cart_logs" / f"{n:04d}_2027-01-20_10-00-00"
        part.mkdir(parents=True)
        told_by_route_feed(part, ("waiting for the route", 1), ("driving to 8.0 of 325.1 m", seconds))
    log = loop.recorded(tmp_path, "")
    assert log is not None and log["rows"][-1][0] == pytest.approx(20, abs=.3) and log["kind"] == "simulation"


def test_not_every_lost_drive_becomes_a_case():
    log = at_metre(drive(91, [called(90, "no way through")], wheels=lambda t: SPEED if t < 20 else 0.0, asked=lambda t: SPEED if t < 20 else 0.0), 100.0)
    one = {"kind": "cart", "sort": page.CART, "log": log, "cause": judge.reading(log), "end": {}}
    assert len(loop.offered([one] * 5, 2)) == 2 and not loop.offered([{**one, "sort": page.CASES}, {**one, "cause": None}], 2)


def test_two_parts_of_one_trip_are_one_trip():
    def part(number: int, events: list, resumed: bool = True, day: str = "2027-01-20", end: str = "325.1") -> dict:
        return {**drive(20, [[1, "mission", f"driving to 40.0 of {end} m"], *events]), "name": f"{number:04d}_{day}-1", "resumed": resumed}
    arrived, helped = [[10, "mission", "arrived"]], [[5, "drives", "hand:walk"]]
    first, lost, rest = part(1, [], False), part(1, helped, False), part(2, arrived)
    assert loop.joined([first, rest]) == [rest] and loop.joined([lost, rest]) == [lost] and loop.joined([lost, rest, part(3, arrived)]) == [lost]
    for other in (part(2, arrived, False), part(3, arrived), part(2, arrived, day="2027-01-21")):
        assert loop.joined([lost, other]) == [lost, other]
    before = part(1, arrived, False)
    assert loop.joined([before, rest]) == [before, rest]
    shorter = {**first, "events": [[0.0, "mission", "driving to 8.0 of 100.0 m"]]}
    assert loop.joined([shorter, rest]) == [shorter, rest]


def test_what_luck_explains():
    assert page.by_luck_paired(1, 0) == 1.0 and page.by_luck_paired(6, 0) == pytest.approx(2 / 64)
    assert page.by_luck_apart(3, 4, 1, 4) == pytest.approx(0.4857, abs=1e-3)          # the lady who tasted tea, both sides
    assert page.by_luck_apart(0, 5, 0, 5) == 1.0


# ---- the cases

def at_metre(log: dict, metre: float) -> dict:
    """The same drive laid on the route, so that it ends at that metre; what the GPS was off to the side or ahead stays so"""
    last = log["rows"][-1][sl.X]
    for q in log["rows"]:
        x, y, h = where.line().at(metre - last + q[sl.X])
        if q[sl.GPS_X] is not None:
            ahead, side = q[sl.GPS_X] - q[sl.X], q[sl.GPS_Y] - q[sl.Y]
            q[sl.GPS_X], q[sl.GPS_Y] = x + ahead * math.cos(h) - side * math.sin(h), y + ahead * math.sin(h) + side * math.cos(h)
        q[sl.X], q[sl.Y], q[sl.HEADING] = x, y, h
    return log


def case_of(log: dict) -> dict:
    c = candidates.of_cart(log, judge.ending(log), judge.reading(log))
    assert c is not None
    return c


def test_a_case_of_a_real_drive_says_what_was_guessed(tmp_path):
    stands = drive(200, [], gps=lambda t, q: (min(q, 11.0), 0.0))
    x, y, _ = where.line().at(100.0)
    for q in stands["rows"]:
        q[sl.X], q[sl.Y] = x, y
    c = case_of(stands)
    assert c["set"]["lips"][0]["s"] == pytest.approx(99.6, abs=.2) and "height is not known" in c["words"] and "of seed 41" in c["words"] and c["from_m"] == pytest.approx(80, abs=.2)
    file = tmp_path / "found.json"
    file.write_text(candidates.as_text({"name": "found", "version": 1, "cases": [c]}), encoding="utf-8")
    assert json.loads(file.read_text(encoding="utf-8"))["cases"] == [c] and len(candidates.cases_of(file)[1]) == 1


def test_a_gap_and_a_lie_are_measured():
    gaps = [[30, "gps", "none"], [50, "gps", "fixed"], [70, "gps", "none"], [73, "gps", "fixed"]]
    lose = [[60, "position", DISAGREE], called(90, LOST)]
    rolls = {"wheels": lambda t: SPEED if t < 60 else 0.0, "asked": lambda t: SPEED if t < 60 else 0.0}
    gap = case_of(at_metre(drive(91, gaps + lose, gps=lambda t, x: None if 30 < t < 50 or 70 < t < 73 else (x, 0.0), **rolls), 120.0))
    assert gap["set"]["gps"]["gaps"] == [{"at_m": pytest.approx(103.5, abs=.5), "seconds": 20.0}]          # the one before the trouble
    jump = at_metre(drive(91, lose, gps=lambda t, x: (x, 3.0 if t > 55 else 0.0), **rolls), 120.0)
    heading = math.degrees(where.line().at(117.0)[2])
    (lie,) = case_of(jump)["set"]["gps"]["lies"]
    assert (lie["offset_m"], lie["growth_s"]) == (3.0, 0.0) and lie["at_m"] == pytest.approx(117.2, abs=.5) and lie["seconds"] >= 20
    assert abs((lie["bearing_deg"] - heading - 90 + 180) % 360 - 180) < 3
    assert candidates.of_cart(drive(60, [[50, "drives", "hand:walk"]]), judge.Ending("fail", "", "", 50), judge.Reading(judge.NO_REASON, "")) is None


@pytest.fixture
def quick_without_ros(monkeypatch):
    """exam/quick.py with the parts that start ROS programs left out: cutting a stretch needs none of them"""
    monkeypatch.setitem(sys.modules, "run_exam", types.ModuleType("run_exam"))
    sys.modules.pop("quick", None)
    yield
    sys.modules.pop("quick", None)


@pytest.mark.usefixtures("quick_without_ros")
def test_a_simulated_trip_gives_its_exact_stretch(tmp_path):
    plan = trip.changed(trip.draw(7), {"gps": {"gaps": [], "lies": [{"at_m": 60.0, "seconds": 200.0, "offset_m": 2.0, "bearing_deg": 10.0, "growth_s": 0.0}]}})
    folder = tmp_path / "trip-7"
    folder.mkdir()
    x, y, h = where.line().at(100.0)
    track = [[t, 50 + t / 4, x, y, h, .5, 0, [.55, 0.0], "clear", "sure", "driving", "lie", .1, 3.0, ""] for t in range(200)]
    says = [[k, 50 + k / 4, *q] for k, q in ((40, ("gps", {"says": "lie"})), (160, ("position", {"says": "unsure: x"})))]
    (folder / "track.jsonl").write_text("\n".join(map(json.dumps, track)), encoding="utf-8")
    (folder / "given.json").write_text(json.dumps(plan), encoding="utf-8")
    (folder / "result.json").write_text(json.dumps({"end": CALLED, "t": 199.0, "s": 99.8, "events": says}), encoding="utf-8")
    c = candidates.of_simulation(folder, judge.Reading(judge.LIED, "while it lasted"), 99.8)
    assert c["set"]["gps"]["lies"] == plan["gps"]["lies"] and c["from_m"] < 60 and c["seeds"] == [7]   # it began 120 s before: farther back than quick.py looks
    assert c["set"]["cart"] == plan["cart"] and (c["cause"], c["lost_at_m"]) == (judge.LIED, 99.8)
    file = tmp_path / "found.json"
    file.write_text(candidates.as_text({"name": "found", "version": 1, "cases": [c]}), encoding="utf-8")
    (back,) = candidates.cases_of(file)[1].values()
    assert {k: back[k] for k in ("lips", "things", "people", "cart")} == json.loads(json.dumps({k: c["set"][k] for k in ("lips", "things", "people", "cart")}))


def found_list(tmp_path: Path, *cases: tuple[str, float, str, str]) -> Path:
    """A found.json with (name, metre, cause, detail) cases"""
    made = [candidates.case(name, f"{cause}: {detail}.", 7, (at - 20, at + 15), {}, {"cause": cause, "detail": detail, "lost_at_m": at}) for name, at, cause, detail in cases]
    file = tmp_path / "found.json"
    file.write_text(candidates.as_text({"name": "found", "version": 1, "cases": made}), encoding="utf-8")
    return file


def again(folder: Path, found: Path, name: str, ends: list) -> None:
    """Drives of one case. None: arrived; "spoiled": by the computer, and driven again with the next end"""
    full = f"found-v1-{name.replace(' ', '-')}-7"
    plan, k, second = candidates.cases_of(found)[1][full], 1, False
    for end in ends:
        go = exam_folder(folder / (full + (f".{k}" if k > 1 else "") + (".again" if second else "")), ["fixed"] * 5, None if end == "spoiled" else end, fault="busy" if end == "spoiled" else None)
        (go / "given.json").write_text(json.dumps(plan), encoding="utf-8")
        second = end == "spoiled"
        k += not second


def test_only_what_fails_again_is_kept_and_no_version_is_ever_changed(tmp_path):
    folder, drives = tmp_path / "cases", tmp_path / "again"
    found = found_list(tmp_path, ("s 1", 100, "shove", "tipped over"), ("s 2", 103, "shove", "tipped over"), ("s 3", 200, "shove", "tipped over"),
                       ("e 4", 100, "lip", "casters stuck at 30 mm"), ("s 5", 150, "shove", "tipped over"), ("s 6", 20, "shove", "tipped over"), ("s 7", 270, "shove", "tipped over"))
    again(drives, found, "s 1", [TIPPED] * 3)
    again(drives, found, "s 2", [TIPPED] * 3)
    again(drives, found, "s 3", [TIPPED, None, None])
    again(drives, found, "e 4", [TIPPED] * 3)
    again(drives, found, "s 6", [TIPPED])                # once is chance
    again(drives, found, "s 7", [TIPPED, TIPPED, None, None, None])
    again(drives, found, "s 5", [None, "spoiled", TIPPED, "spoiled", TIPPED])
    told = candidates.keep(found, drives, folder)
    first = (folder / "learned_v1.json").read_text(encoding="utf-8")
    assert [c["name"] for c in json.loads(first)["cases"]] == ["s 1", "s 5"]
    assert "s 3: lost 1 of 3 times" in told and "s 2: lost 3 of 3 times for the same cause; there is one like it already" in told and "s 5: lost 2 of 3 times" in told
    assert "no new case" in candidates.keep(found, drives, folder) and not (folder / "learned_v2.json").exists()
    found = found_list(tmp_path, ("s 9", 300, "shove", "tipped over"))
    again(drives, found, "s 9", [TIPPED] * 2)
    candidates.keep(found, drives, folder)
    assert (folder / "learned_v1.json").read_text(encoding="utf-8") == first
    assert [c["name"] for c in json.loads((folder / "learned_v2.json").read_text(encoding="utf-8"))["cases"]] == ["s 1", "s 5", "s 9"]


def test_nothing_failed_again_and_drives_of_another_case(tmp_path):
    found, drives = found_list(tmp_path, ("s 1", 100, "shove", "tipped over")), tmp_path / "again"
    again(drives, found, "s 1", [None, None])
    assert "no new case" in candidates.keep(found, drives, tmp_path / "cases") and not (tmp_path / "cases").exists()
    with pytest.raises(SystemExit, match="no drive of any case"):
        candidates.keep(found, tmp_path / "nowhere", tmp_path / "cases")
    other = found_list(tmp_path, ("s 1", 250, "shove", "tipped over"))
    with pytest.raises(SystemExit, match="another case"):
        candidates.keep(other, drives, tmp_path / "cases")


def test_which_losses_are_one_case():
    def one(at: float, detail: str, cause: str = "lost its place: GPS gap") -> dict:
        return {"cause": cause, "detail": detail, "lost_at_m": at}
    here = [one(244, "40 s of it")]
    assert candidates.known(one(246, "38 s of it"), here)
    assert not candidates.known(one(246, "5 s of it"), here) and not candidates.known(one(251, "40 s of it"), here) and not candidates.known(one(244, "40 s of it", "lip"), here)


def test_a_drop_that_only_a_cart_would_name_can_be_kept(tmp_path):
    held = {"wheels": lambda t: SPEED if t < 20 else 0.0, "asked": lambda t: SPEED if t < 20 else 0.0}
    c = case_of(at_metre(drive(101, [[20, "safety", "drop-off"], called(100, "no way through")], **held), 100.0))
    assert c["cause"] == judge.DROP and c["set"]["lips"][0]["height_mm"] < 0
    found, drives = tmp_path / "found.json", tmp_path / "again"
    found.write_text(candidates.as_text({"name": "found", "version": 1, "cases": [c]}), encoding="utf-8")
    ((name, plan),) = candidates.cases_of(found)[1].items()
    for k in (1, 2):
        go = exam_folder(drives / (name if k == 1 else f"{name}.{k}"), ["fixed"] * 50, CALLED, safety="drop-off", s=100.0)
        (go / "given.json").write_text(json.dumps(plan), encoding="utf-8")
    assert "lost 2 of 2 times for the same cause" in candidates.keep(found, drives, tmp_path / "cases")


def test_a_packed_track_reads_like_a_plain_one(tmp_path):
    folder = exam_folder(tmp_path / "trip-7", ["fixed"] * 9)
    plain = from_exam.track_of(folder)
    (folder / "track.jsonl.gz").write_bytes(gzip.compress((folder / "track.jsonl").read_bytes()))
    (folder / "track.jsonl").unlink()
    assert from_exam.track_of(folder) == plain and len(plain) == 9
