"""The stop recorder's logic without ROS: a made-up drive goes in, the record of each stop comes out. With real ROS 2: tests/stop_recorder_check.py."""
import json
import math
import os
import time

import pytest

from cart_perception import stops

DT = 0.1


class Drive:
    """A cart that does what it is told, and a watcher that hears the same topics as on the cart."""

    def __init__(self, wheels=True, **settings):
        self.w, self.t, self.wheels, self.at, self.said = stops.Watch(**settings), 100.0, wheels, (5.0, 5.0, 1.0), []
        self.hung = False

    def go(self, seconds, mode="auto", safety="clear", asked=(0.5, 0.0), sent=None, mission="driving to 8.0 of 325.5 m"):
        sent = asked if sent is None else sent
        for _ in range(round(seconds / DT)):
            self.t += DT
            v, w = (0.0, 0.0) if self.hung else sent
            x, y = stops.core.to_fixed(v * DT, 0.0, self.at)
            self.at = (x, y, self.at[2] + w * DT)
            for name, value in (("safety", safety + " clear_m=1.00"), ("mode", mode), ("asked", asked), ("sent", sent), ("mission", mission)):
                self.w.hear(name, value, self.t)
            if self.wheels:
                self.w.wheels(*self.at, v, w, self.t)
            self.said += [x for x in [self.w.tick(self.t)] if x]
        return self

    def stand(self, seconds, **kw):
        return self.go(seconds, **{"safety": "obstacle", "sent": (0.0, 0.0), **kw})


@pytest.fixture(params=[True, False], ids=["wheels", "no wheel sensors"])
def drive(request):
    return Drive(request.param).go(5)


def test_it_waited_and_went_on(drive):
    drive.stand(20).go(8)
    assert drive.said == ["began", "over"]
    r = drive.w.result
    assert r["looks_like"] == "wait" and not r["left_auto"] and r["driven_by_hand_m"] == 0 and 20 < r["after_s"] < 28
    assert [x["safety"] for x in drive.w.log] == ["obstacle", "clear"]


def test_a_short_stop_is_no_stop(drive):
    drive.stand(2.5).go(8)
    assert drive.said == []


def test_a_person_drives_it_round(drive):
    drive.stand(5)
    for turn, seconds in ((0.8, 1), (0, 2), (-0.8, 1), (0, 3), (-0.8, 1), (0, 2), (0.8, 1)):
        drive.go(seconds, mode="hand:walk", sent=(0.37, turn))
    drive.go(1, mode="hold:released", sent=(0.0, 0.0)).go(8)
    r = drive.w.result
    assert r["looks_like"] == "go_round" and r["left_auto"] and r["driven_by_hand_m"] == pytest.approx(11 * 0.37, abs=0.3)
    assert r["widest_aside_m"] > 0.4 and abs(r["turned_deg"]) < 10


def test_it_goes_round_by_itself(drive):
    drive.stand(5).go(2, asked=(0.3, 0.5)).go(2, asked=(0.5, 0.0)).go(2, asked=(0.3, -0.5)).go(8)
    assert drive.w.result["looks_like"] == "go_round" and not drive.w.result["left_auto"]


def test_a_person_turns_it_back(drive):
    drive.stand(5).go(5, mode="hand:walk", sent=(0.2, math.pi / 5)).go(8)
    assert drive.w.result["looks_like"] == "other_way"


def test_someone_pressed_start(drive):
    drive.stand(5, safety="no-data:2d-lidar", mode="hold:sensor-silent").stand(3, safety="clear", mode="hold:press-start").go(8)
    assert drive.w.log[0]["safety"] == "no-data:2d-lidar"
    assert drive.w.result["looks_like"] == "call" and drive.w.result["left_auto"]


def test_a_person_taking_it_early_still_leaves_a_record(drive):
    drive.stand(1.5)
    drive.go(3, mode="hand:walk", sent=(0.37, 0.0))
    assert drive.said == ["began"]
    assert drive.w.stop["why"] == "obstacle"


@pytest.mark.parametrize("mode", ["hand:walk", "hold:keyboard", "hold:asked", "hold:let-go-first"])
def test_a_person_who_stops_it_makes_no_record(drive, mode):
    drive.go(1, mode=mode, sent=(0.3, 0.0) if mode.startswith("hand") else (0.0, 0.0)).go(30, mode=mode, sent=(0.0, 0.0))
    assert drive.said == []


def test_the_end_of_a_trip_and_the_start_of_one_are_no_stops(drive):
    drive.go(20, asked=(0.0, 0.0), mission="arrived")
    drive.go(20, asked=(0.0, 0.0), mission="waiting for the walk map")
    assert drive.said == []


def test_it_never_gets_going(drive):
    d = Drive(drive.wheels).stand(5)
    assert d.said == ["began"] and d.w.stop["why"] == "obstacle"


def test_locked_out_before_start_is_pressed_is_no_stop():
    assert Drive().stand(30, mode="hold:start").said == []


def test_the_planner_stops_and_nobody_says_why(drive):
    drive.go(5, safety="no-command", asked=(0.0, 0.0))
    assert drive.w.stop["why"] == "the planner stood still"


def test_the_reason_is_the_first_one_not_what_comes_later(drive):
    drive.stand(1).stand(1, safety="resuming").stand(3, safety="drop-off")
    assert drive.w.stop["why"] == "obstacle"


def test_wheels_that_do_not_turn():
    d = Drive().go(5)
    d.hung = True
    assert d.go(5).w.stop["why"] == "wheels-still"


def test_nudging_on_is_the_same_stop(drive):
    for _ in range(5):
        drive.stand(4).go(1)
    assert drive.said == ["began"]
    assert drive.go(8).said == ["began", "over"]


def test_given_up_once_not_every_ten_minutes(drive):
    drive.stand(2000)
    assert drive.said == ["began", "over"] and "10 min" in drive.w.result["how"] and drive.w.result["looks_like"] is None
    drive.go(3).stand(5)
    assert drive.said == ["began", "over", "began"]


def test_driven_home_by_hand(drive):
    drive.stand(5).go(120, mode="hand:full", sent=(0.6, 0.0))
    assert drive.said == ["began", "over"] and drive.w.result["how"] == "a person drove it away"


def test_switched_off_in_a_stop(drive):
    assert drive.w.end("off", drive.t) is None
    drive.stand(5)
    assert drive.w.end("off", drive.t) == "over" and drive.w.result["how"] == "off"


def test_the_wheels_program_starts_again_somewhere_else():
    d = Drive().go(5).stand(5)
    before = d.w.travelled
    d.at = (900.0, 900.0, 0.0)
    assert d.stand(1).w.travelled == before


# ---------------------------------------------------------------- the photos
def test_a_photo_has_64_by_36_dots_and_the_right_colours():
    w, h, step = 640, 360, 640 * 3 + 5
    red_top = (b"\xff\x00\x00" * w + b"\0" * 5) * 180 + (b"\x00\x00\xff" * w + b"\0" * 5) * 180
    p = stops.coarse(w, h, step, red_top)
    assert p.size == (64, 36) and p.getpixel((5, 3)) == (255, 0, 0) and p.getpixel((60, 30)) == (0, 0, 255)
    assert stops.coarse(w, h, step, red_top, "BGR").getpixel((5, 3)) == (0, 0, 255)


def test_what_stands_beside_the_thing_in_the_way():
    def wall(x, y0, y1):
        return [(x, y0 + i * 0.05, None) for i in range(round((y1 - y0) / 0.05) + 1)]
    pts = [(x, y, i * 10 if new else i) for i, (x, y, new) in enumerate(
        (x, y, False) for x, y, _ in [*wall(2.0, -2.0, -1.8), *wall(1.5, -0.3, 0.3), *wall(1.6, 1.4, 1.6)])]
    r = stops.in_the_way(pts, 0.13, 0.42)
    assert r == {"ahead_m": 1.37, "wide_m": 0.6, "gap_left_m": 1.1, "gap_right_m": 1.5}
    assert stops.in_the_way([p for p in pts if p[0] > 1.55], 0.13, 0.42) is None


# ---------------------------------------------------------------- the disk
def shelf(tmp_path, **kw):
    return stops.Shelf(tmp_path / "stops", 30, **{"free": lambda: 10**12, **kw})


def picture():
    return stops.coarse(64, 36, 192, bytes(64 * 36 * 3))


def aged(folder, days):
    """The same stop, taken so many days ago."""
    old = time.strftime("%Y-%m-%d_%H-%M-%S", time.localtime(time.time() - days * 86400))
    return folder.rename(folder.with_name(f"{folder.name.split('_')[0]}_{old}"))


def test_a_stop_is_saved_whole_and_only_for_us(tmp_path):
    s = shelf(tmp_path)
    a, b = s.save({"why": "obstacle"}, {"now": picture()}), s.save({"why": "drop-off"}, {})
    assert [p.name[:4] for p in s.stops()] == ["0001", "0002"] and s.stops() == [a, b]
    assert json.loads((a / "stop.json").read_text())["why"] == "obstacle"
    assert sorted(p.name for p in a.iterdir()) == ["now.png", "stop.json"]
    assert (os.stat(s.folder).st_mode & 0o077, os.stat(a).st_mode & 0o077) == (0, 0)


def test_old_photos_go_and_the_measurements_stay(tmp_path):
    s = shelf(tmp_path)
    old, new = aged(s.save({}, {"now": picture(), "before": picture()}), 31), aged(s.save({}, {"now": picture()}), 29)
    s.tidy()
    assert [p.name for p in old.iterdir()] == ["stop.json"] and (new / "now.png").exists()


def test_other_peoples_files_are_never_touched(tmp_path):
    s = shelf(tmp_path, max_stops=1)
    s.save({}, {})
    (s.folder / "holiday").mkdir()
    (s.folder / "holiday/now.png").write_bytes(b"x")
    os.utime(s.folder / "holiday/now.png", (0, 0))
    s.save({}, {})
    s.save({}, {})
    s.tidy()
    assert len(s.stops()) == 1 and s.stops()[0].name.startswith("0003") and (s.folder / "holiday/now.png").exists()


def test_a_full_disk_is_an_error_before_anything_is_written(tmp_path):
    s = shelf(tmp_path, free=lambda: 10**6)
    with pytest.raises(OSError, match="almost full"):
        s.save({}, {"now": picture()})
    assert list(s.folder.iterdir()) == []


def test_half_a_stop_left_by_a_power_cut_is_cleared(tmp_path):
    s = shelf(tmp_path)
    (s.folder / ".half").mkdir(parents=True)
    (s.folder / ".half/before.png").write_bytes(b"half")
    assert [p.name for p in s.save({}, {}).iterdir()] == ["stop.json"]
    assert not (s.folder / ".half").exists()
