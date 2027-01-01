"""Never onto something (around.py inside safety_monitor.py), through the messages: the 3D lidar's cloud, front_clearance, the 2D scan, /odom, the command.
A made-up cart that rolls as it is told, on the fake ROS of test_silence.py. Most of these are failures that somebody who did not write the guard
found on 31 Dec 2026 (docs/reports/2026-12-31-never-onto-things). SIMULATION ONLY."""
import math

import pytest
from rolling_rig import LOW, POST

# boxes that the cart passes on its left and that it cannot see once it has: the 3D lidar alone saw the first one
CRATE, PILLAR = (1.0, 1.4, 0.45, 0.85, LOW), (1.0, 1.4, 0.45, 0.85, POST)


def passed(rolling, box, on=1.25, **k):
    r = rolling([box], **k)
    r.go(12.0, 0.4, until=lambda s: s.at[0] > box[1] + on)
    r.go(1.0)
    assert r.at[0] > box[1] + on - 0.1, r.word
    return r


@pytest.mark.parametrize("box", [CRATE, PILLAR])
def test_a_turn_on_the_spot_stops_before_what_stands_beside_the_tail(rolling, box):
    r = passed(rolling, box, on=0.05)
    r.go(6.0, w=-0.4)                                   # the tail swings to the left, where the box is
    assert r.told == (0.0, 0.0) and r.word == "too-close-to-turn" and 0.0 < r.closest < 0.20
    assert r.go(2.0, w=0.4)[1] > 0.1 and r.closest > 0  # and away from it stays free


def behind(rolling, box=(0.9, 1.3, -0.25, 0.25, LOW), **k):
    """It has seen the box ahead, turned its back to it, and nobody looks there any more"""
    r = rolling([box], **k)
    r.go(15.0, w=0.4, until=lambda s: s.at[2] > math.pi - 0.03)
    r.go(1.0)
    return r


def backs_until_it_stops(r, most=20.0):
    speeds = []
    r.go(most, v=-0.3, until=lambda s: speeds.append(-s.told[0]) or len(speeds) > 40 and s.told == (0.0, 0.0))
    assert r.told == (0.0, 0.0) and 0.0 < r.closest, (r.word, r.closest)
    return speeds


def test_backing_slows_down_and_stops_before_what_it_saw_minutes_ago(rolling):
    r = behind(rolling)
    speeds = backs_until_it_stops(r)
    assert r.word == "too-close-behind" and r.closest < 0.30
    assert max(speeds) == 0.3 and len({round(q, 2) for q in speeds if 0.0 < q < 0.29}) >= 3         # in steps, not at once
    assert r.go(2.0, v=0.4)[0] > 0.2                    # forward is free


def test_an_edge_beside_the_way_is_never_crossed_backwards_or_by_the_tail(rolling):
    r = rolling(edge=0.60)
    r.go(6.0, v=0.4)
    r.go(6.0, w=-0.4)
    assert r.told == (0.0, 0.0) and r.closest > 0.0
    r.go(4.0, v=0.4, w=0.0)
    r.go(12.0, v=-0.3, w=0.12)
    r.go(6.0, v=-0.3)
    assert r.closest > 0.0, r.word


# Every one of these made the first version forget, and back into the box (31 Dec 2026)
@pytest.mark.parametrize("trouble", ["wheels silent for half a second", "wheels counted anew", "3D lidar silent for a second"])
def test_a_hiccup_does_not_make_it_forget(rolling, trouble):
    r = behind(rolling)
    r.go(1.0, v=-0.3)
    if trouble.startswith("3D"):
        r.inch, r.sees_3d = True, False
        r.go(4.0, v=-0.3)                               # the person keeps pulling and holds the inch button: the stop is the monitor's, not theirs
        r.sees_3d = True
    elif trouble.endswith("anew"):
        r.count = (4.0, -7.0, 1.3)
    else:
        r.wheels_count = False
        r.go(0.5, v=-0.3)
        r.wheels_count = True
    backs_until_it_stops(r)
    assert r.word == "too-close-behind"


def test_the_way_out_of_a_wrong_memory(rolling):
    r = behind(rolling, (0.9, 1.1, -0.1, 0.1, LOW))
    backs_until_it_stops(r)
    r.boxes.clear()                                     # somebody took it away behind the cart's back
    assert r.go(3.0, v=-0.3) == (0.0, 0.0)
    r.go(0.2)
    r.inch = True
    r.go(3.3)                                           # the button, and the stick in the middle
    r.go(1.5, v=-0.3)
    assert -0.16 < r.told[0] < -0.1


def test_it_does_not_forget_what_it_backed_off_from(rolling):
    """The second attack, 31 Dec: drive up to it, back off, turn round, back up. From 2 m off nothing was found any more, and that was taken for empty"""
    r = rolling([(2.2, 2.6, -0.3, 0.3, LOW)], edge=5.0)
    r.go(8.0, v=0.4)
    assert r.at[0] > 0.3 and r.told[0] < 0.1
    r.go(7.0, v=-0.3)
    r.go(15.0, w=0.4, until=lambda s: s.at[2] > math.pi - 0.03)
    r.go(1.0)
    backs_until_it_stops(r, most=30.0)


def test_a_wall_seen_from_four_metres_is_remembered(rolling):
    r = behind(rolling, (4.0, 4.1, -1.0, 1.0, POST))
    backs_until_it_stops(r, most=30.0)
    assert r.word == "too-close-behind"


@pytest.mark.parametrize("pause", ["thumb stays on the button", "said somewhere else"])
def test_a_pause_is_no_word_that_the_place_is_empty(rolling, pause):
    """The second attack: 7 of 12 and 4 of 12 hit"""
    r = behind(rolling)
    r.inch = pause.startswith("thumb")
    backs_until_it_stops(r)
    if r.inch:
        r.go(4.0)
    else:
        r.go(4.0, v=0.4)
        r.inch = True
        r.go(4.0)
        r.inch = False
    backs_until_it_stops(r, most=30.0)
    assert r.word == "too-close-behind"


def test_the_ultrasonic_sensors_stop_it_before_what_no_lidar_ever_saw(rolling):
    r = rolling([(-1.8, -1.5, -0.25, 0.25, POST)], ears=True)
    assert "behind=heard" in r.c.last("/perception/safety")
    speeds = backs_until_it_stops(r)
    assert max(speeds) == 0.3 and r.word == "too-close-behind"


def test_without_them_it_does_not_know_and_says_so(rolling):
    r = rolling()
    assert "behind=nobody-looks" in r.c.last("/perception/safety") and r.go(2.0, v=-0.3)[0] == -0.3


def test_one_that_falls_silent_is_nobody_looking_and_backing_goes_on_slowly(rolling):
    r = rolling(ears=True)
    assert r.go(1.0, v=-0.3)[0] == -0.3
    r.ears = False
    assert r.go(3.0, v=-0.3)[0] == pytest.approx(-0.2, abs=0.01) and "behind=nobody-looks" in r.c.last("/perception/safety")
