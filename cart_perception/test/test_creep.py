"""Creeping home by hand while a LiDAR is silent (hand.py rule 6, safety_monitor.py), on the made-up cart of hand_rig.py.
SIMULATION ONLY. The point of most tests here: this one exception to "silent means stop" opens nothing else."""
import math
import random
from typing import Any

import numpy as np
import pytest
import yaml

from cart_perception import hand

from hand_rig import AUTO, CONFIG, CREEP, FULL, SEEDS, Driver, hold, let_go, make_rig, mode
from test_silence import EDGE, FLAT, GROUND, PARAMS, Cart, Msg, World, fake_ros

FRONT_X = PARAMS["safety_monitor"]["front_x"]
SCAN = [9.0] * 319
HEARD = {"scan": SCAN, "cloud": GROUND, "left": FLAT, "right": FLAT}
DEAD = {"2d": dict(scan=None), "3d": dict(cloud=None), "both": dict(scan=None, cloud=None)}
STOPPED = (0.0, 0.0)


def person_3d(ahead):
    """The 3D LiDAR's cloud with somebody `ahead` metres before the nose."""
    y, z = np.meshgrid(np.linspace(-0.15, 0.15, 12), np.linspace(0.1, 0.9, 30))
    return np.vstack([GROUND, np.stack([np.full(y.size, FRONT_X + ahead), y.ravel(), z.ravel()], 1)])


def says(w):
    return dict(part.split("=", 1) for part in w.sent["/perception/safety"][-1].data.split()[1:])


def first_word(w):
    return w.sent["/perception/safety"][-1].data.split()[0]


def creeping(w, dead="2d", y=0.9, x=0.0):
    """The LiDAR dies, the person lets go of everything and holds the creep button."""
    w.cart.run(1.5, **DEAD[dead])
    let_go(w)
    return hold(w, 1.5, creep=1, y=y, x=x)


# ================================================================ it works
@pytest.mark.parametrize("dead", DEAD)
def test_with_a_dead_lidar_only_the_creep_button_moves_the_cart(rig, dead):
    let_go(rig)
    rig.cart.run(1, **DEAD[dead])
    for held in (dict(enable=1), dict(enable=1, full=1), dict(inch=1)):
        assert hold(rig, 2, y=0.9, **held) == STOPPED
        let_go(rig)
    v, w = hold(rig, 2, creep=1, y=0.9)
    assert v == pytest.approx(CREEP * 0.8 / 0.9, abs=0.01) and w == 0.0 and mode(rig) == "hand:creep"
    assert first_word(rig).startswith("no-data:") and says(rig)["creep"] == "on"
    assert rig.sent["/perception/stop"][-1].data is False
    assert hold(rig, 1, y=-0.9)[0] == pytest.approx(-CREEP * 0.8 / 0.9, abs=0.01)
    assert hold(rig, 1, y=0.0, x=0.9) == (0.0, pytest.approx(0.3 * 0.8 / 0.9, abs=0.01))
    hold(rig, 1, x=0.0, y=0.9)
    let_go(rig, 0.1)
    assert rig.cart.told() == STOPPED                       # let go: stops


def test_it_never_goes_faster_whatever_else_is_held(rig):
    creeping(rig)
    assert hold(rig, 1, creep=1, enable=1, full=1, inch=1, y=0.9)[0] <= CREEP
    hold(rig, 1, creep=0)                                   # the others still held: a new press is needed
    assert rig.cart.told() == STOPPED and mode(rig) == "hold:released"


def test_the_monitor_itself_holds_the_speed_down(rig):
    """Even if hand_drive asked for more."""
    rig.kill_hand_drive()
    rig.cart.run(1.5, scan=None)
    rig.timers.append((True, lambda: rig.publish("/drive/creep", Msg(data=True))))
    for sign in (1, -1):
        assert rig.cart.run(2, v=sign * FULL) == (sign * CREEP, 0.0)
        assert rig.cart.run(2, v=0.0, w=sign * 1.2) == (0.0, sign * 0.3)


def test_the_word_of_hand_drive_is_needed_all_the_time_and_no_older_command_counts(rig):
    rig.kill_hand_drive()
    rig.cart.run(1.5, v=0.4, scan=None)
    rig.publish("/drive/creep", Msg(data=True))             # the keyboard's command, say, is already there
    assert rig.cart.told() == STOPPED and rig.cart.run(0.05, v=0.4) == STOPPED
    assert rig.cart.run(0.2, v=0.4)[0] == CREEP
    assert rig.cart.run(0.2, v=0.4) == STOPPED              # said once, 0.3 s ago
    rig.publish("/drive/creep", Msg(data=True))
    assert rig.cart.run(0.2, v=0.4)[0] == CREEP
    rig.publish("/drive/creep", Msg(data=False))
    assert rig.cart.run(0.05, v=0.4) == STOPPED             # taken back: at once


@pytest.mark.parametrize("silent", [dict(left=None), dict(scan=None, right=None)])
def test_the_monitor_itself_refuses_without_a_curb_sensor(rig, silent):
    rig.kill_hand_drive()
    rig.cart.run(1.5, **silent)
    rig.timers.append((True, lambda: rig.publish("/drive/creep", Msg(data=True))))
    assert rig.cart.run(2, v=0.2) == STOPPED and rig.cart.run(2, v=-0.2) == STOPPED


# ================================================================ it takes a deliberate press, on a good pad
def test_a_button_held_since_before_the_lidar_died_does_not_count(rig):
    let_go(rig)
    hold(rig, 1, creep=1, y=0.9)
    assert rig.cart.told() == STOPPED and mode(rig).startswith("hold:")     # with every sensor heard it drives nothing
    rig.cart.run(3, scan=None)
    assert rig.cart.told() == STOPPED
    let_go(rig)
    assert hold(rig, 1.5, creep=1, y=0.9)[0] > 0.1


def test_somebody_driving_when_the_lidar_dies_is_stopped_first(rig):
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3
    rig.cart.run(2, scan=None)
    assert rig.cart.told() == STOPPED
    assert hold(rig, 1.5, creep=1)[0] > 0.1                 # the press is the deliberate act, the other button may stay down


def test_a_pad_that_was_not_let_go_or_that_dies_does_not_creep(rig):
    creeping(rig)
    rig.pad.set_link(False)
    rig.cart.run(0.4)
    assert rig.cart.told() == STOPPED and mode(rig) == "hold:pad-frozen"
    rig.pad.set_link(True)
    rig.cart.run(3)
    assert rig.cart.told() == STOPPED                       # back with the button still held
    let_go(rig)
    assert hold(rig, 1.5, creep=1, y=0.9)[0] > 0.1


def test_without_a_checked_creep_button_there_is_no_creeping():
    d = Driver(creep_button=-1)
    d.run(0.5, safety="no-data:2d-lidar")
    assert d.run(1, safety="no-data:2d-lidar", creep=1, y=0.9) == (None, True, False) and not d.d.creeping


# ================================================================ it ends by itself
def test_the_lidar_coming_back_ends_it_and_the_cart_waits_for_a_new_press(rig):
    creeping(rig)
    rig.cart.run(4, scan=SCAN)
    assert rig.cart.told() == STOPPED and mode(rig) == "hold:lidar-back"
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3


@pytest.mark.parametrize("also", [dict(left=None), dict(right=None), dict(left=None, right=None)])
def test_a_silent_curb_sensor_ends_it_and_forbids_it(rig, also):
    creeping(rig)
    rig.cart.run(0.6, **also)
    assert rig.cart.told() == STOPPED
    let_go(rig)
    assert hold(rig, 2, creep=1, y=0.9) == STOPPED and hold(rig, 1, y=-0.9) == STOPPED
    assert hold(rig, 1, y=0.0, x=0.9) == STOPPED


@pytest.mark.parametrize("person", [False, True])
def test_when_the_other_lidar_dies_too_it_takes_a_new_press(rig, person):
    creeping(rig)
    if person:
        rig.cart.run(1, cloud=person_3d(0.2))
        assert rig.cart.told() == STOPPED
    rig.cart.run(0.7, cloud=None)
    where = rig.dist
    rig.cart.run(4)
    assert rig.cart.told() == STOPPED and rig.dist == where and mode(rig) == "hold:lidar-changed"
    let_go(rig)
    assert hold(rig, 1.5, creep=1, y=0.9)[0] > 0.1


def test_the_two_lidars_swapping_ends_it(rig):
    creeping(rig)
    rig.cart.run(0.45, cloud=None)
    rig.cart.run(3, scan=SCAN)
    assert rig.cart.told() == STOPPED and mode(rig) in ("hold:lidar-changed", "hold:lidar-back")


def test_the_monitor_itself_wants_a_new_word_when_the_silent_lidars_change(rig):
    rig.kill_hand_drive()
    rig.cart.run(1.5, scan=None)
    rig.timers.append((True, lambda: rig.publish("/drive/creep", Msg(data=True))))
    assert rig.cart.run(1, v=0.2)[0] == CREEP
    assert rig.cart.run(3, v=0.2, cloud=None) == STOPPED


@pytest.mark.parametrize("word", ["no-data:2d-lidar,curb-left", "no-data:", "clock-stopped", "resuming", "no-data:2d-lidar,", None])
def test_only_the_monitors_fresh_word_that_a_lidar_alone_is_silent_allows_it(word):
    d = Driver()
    d.run(0.5, safety="no-data:2d-lidar")
    d.run(0.6, safety=word)
    d.run(1, safety=word, creep=1, y=0.9)
    assert not d.d.creeping
    d = Driver()
    d.run(0.5, safety="no-data:2d-lidar")
    assert d.run(0.5, safety="no-data:2d-lidar", creep=1, y=0.9)[0][0] > 0.1
    d.run(0.7, safety=word, creep=1, y=0.9)
    assert not d.d.creeping


def test_the_creep_button_counts_as_held_and_needs_an_armed_pad():
    d, silent = Driver(), "no-data:2d-lidar"
    d.run(0.1, safety=silent)
    d.run(1, safety=silent, creep=1, y=0.9)                 # pressed before 0.3 s of nothing held
    assert not d.d.creeping
    d.run(1, safety=silent, creep=1)
    assert not d.d.armed and d.run(0.5, enable=1, creep=1, y=0.9)[0] is None
    assert hand.Pad().creep_button == -1
    d = Driver(creep_button=30)                             # a number this pad does not have
    assert d.run(1, creep=1)[0] is None


def test_the_settings_in_the_repo_have_no_creep_button_until_a_person_checked_it():
    pad = yaml.safe_load((CONFIG / "gamepad.yaml").read_text())["hand_drive"]["ros__parameters"]
    assert pad["pad_checked"] or pad["creep_button"] == -1


def walker(t):
    """Somebody comes in from the left at 1.2 m/s, crossing half a metre ahead."""
    x, y, out = FRONT_X + 0.5 - 0.09, 2.6 - 1.2 * t, list(SCAN)
    for i in range(319):
        a = -math.radians(115) + i * math.radians(230) / 318
        along, across = x * math.cos(a) + y * math.sin(a), abs(-x * math.sin(a) + y * math.cos(a))
        if along > 0 and across <= 0.15:
            out[i] = along - math.sqrt(0.15 ** 2 - across ** 2)
    return out


@pytest.mark.parametrize("late", [0.0, 0.42, 0.48])
def test_people_walking_in_are_still_seen_in_a_late_scan(monkeypatch, late):
    """Not creeping: this must stay as it was."""
    world = World()
    cart: Any = Cart(world, fake_ros(monkeypatch, world, ("curb_detector", "front_clearance", "safety_monitor")))
    cart.pose, cart.late["scan"] = (0.0, 0.0, 0.0), late
    cart.run(3, v=0.3)
    said = len(cart.w.sent["/perception/safety"])
    cart.run(1.6, v=0.3, scan=walker)
    assert any(m.data.startswith("walking-in") for m in cart.w.sent["/perception/safety"][said:])


def test_a_silent_curb_sensor_alone_is_no_reason_to_creep(rig):
    let_go(rig)
    rig.cart.run(1.5, left=None)
    assert hold(rig, 2, creep=1, y=0.9) == STOPPED


def test_silent_wheel_sensors_and_a_standing_clock_forbid_it(rig):
    rig.cart.pose = (0.0, 0.0, 0.0)
    creeping(rig)
    assert rig.cart.told()[0] > 0.1
    rig.cart.pose = None                                    # /odom was heard and goes silent
    rig.cart.run(0.6)
    assert rig.cart.told() == STOPPED
    let_go(rig)
    assert hold(rig, 1.5, creep=1, y=0.9) == STOPPED


def test_a_standing_clock_stops_the_monitor_even_when_told_to_creep(rig):
    rig.kill_hand_drive()
    rig.cart.run(1.5, scan=None)
    rig.timers.append((True, lambda: rig.publish("/drive/creep", Msg(data=True))))
    assert rig.cart.run(1, v=0.2)[0] == CREEP
    rig.ros_runs = False
    rig.cart.run(2, v=0.2)
    assert rig.cart.told() == STOPPED


def test_hand_drive_crashing_ends_it(rig):
    creeping(rig)
    rig.kill_hand_drive()
    rig.cart.run(0.4)
    assert rig.cart.told() == STOPPED


# ================================================================ whatever a working sensor sees still stops it
def test_the_3d_lidar_still_stops_it_for_a_person(rig):
    creeping(rig)
    rig.cart.run(1, cloud=person_3d(0.2))
    assert rig.cart.told() == STOPPED and says(rig)["creep"] == "obstacle"
    assert first_word(rig) == "no-data:2d-lidar" and rig.sent["/perception/stop"][-1].data is True
    assert hold(rig, 1, y=-0.9)[0] < -0.1                   # back out: free, as always
    assert hold(rig, 1, y=0.9) == STOPPED
    rig.cart.run(2, cloud=GROUND)
    assert rig.cart.told()[0] > 0.1


def test_the_2d_lidar_still_stops_it_for_a_person_and_refuses_a_turn(rig):
    creeping(rig, "3d")
    near = list(SCAN)
    near[150:169] = [FRONT_X + 0.2 - 0.09] * 19
    rig.cart.run(1, scan=near)
    assert rig.cart.told() == STOPPED and says(rig)["creep"] == "obstacle"
    beside = [0.45 / abs(math.sin(a)) if a > 0.9 else 9.0 for a in (-math.radians(115) + i * math.radians(230) / 318 for i in range(319))]
    rig.cart.run(2, scan=beside)
    assert hold(rig, 1, y=0.0, x=-0.9) == STOPPED           # a wall 18 cm to the left: turning right swings the tail into it
    assert hold(rig, 1.5, y=0.9, x=0.0)[0] > 0.1


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_drop_still_stops_it(rig, side):
    creeping(rig, "both")
    rig.cart.run(0.5, **{side: EDGE})
    assert rig.cart.told() == STOPPED and says(rig)["creep"] == "drop-off"
    assert hold(rig, 1, x=0.9) == STOPPED                   # nor does it turn a wheel over the edge
    assert hold(rig, 1, y=-0.9, x=0.0)[0] < -0.1            # straight back is the way out


def test_half_a_scan_does_not_count_as_a_lidar_but_what_it_sees_does(rig):
    half = [9.0] * 200 + [math.nan] * 119
    creeping(rig)
    rig.cart.run(1, scan=half)
    assert first_word(rig) == "no-data:2d-lidar" and rig.cart.told()[0] > 0.1
    half[150:169] = [FRONT_X + 0.2 - 0.09] * 19
    rig.cart.run(0.5, scan=half)
    assert rig.cart.told() == STOPPED and says(rig)["creep"] == "obstacle"
    rig.cart.run(3, scan=None)                              # and then nothing: who stood there may still stand there
    assert rig.cart.told() == STOPPED
    let_go(rig)
    assert hold(rig, 2, creep=1, y=0.9)[0] > 0.1            # the person looked, and pressed again


def test_half_a_scan_counts_with_the_short_distances_and_refuses_a_turn(rig):
    creeping(rig)
    half = [9.0] * 319
    half[:40] = [math.nan] * 40                             # the right end is missing
    for i in range(40, 319):
        a = -math.radians(115) + i * math.radians(230) / 318
        if a > 0.9:
            half[i] = 0.36 / math.sin(a)                    # a wall on the left, 9 cm beside the cart: in the wide corridor only
    rig.cart.run(2, scan=half)
    assert rig.cart.told()[0] > 0.1
    assert hold(rig, 1, y=0.0, x=-0.9) == STOPPED


def test_the_short_distances_hold_for_the_other_lidar_too(rig):
    creeping(rig)
    rig.cart.run(2, cloud=person_3d(0.6))
    assert rig.cart.told()[0] > 0.03                        # outdoors it would stop 0.8 m before


def test_what_the_dead_lidar_saw_last_does_not_hold_the_cart(rig):
    near = list(SCAN)
    near[150:169] = [FRONT_X + 0.2 - 0.09] * 19
    rig.cart.run(1, scan=near)
    assert creeping(rig)[0] > 0.1 and says(rig)["clear_m"] == "none"


# ================================================================ nobody else gets it
def test_autonomy_and_the_keyboard_do_not_move_a_cart_with_a_dead_lidar(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told()[0] == AUTO
    rig.cart.run(2, scan=None)
    assert rig.cart.told() == STOPPED
    rig.publish("/drive/resume", Msg())
    rig.key = 0.4
    rig.cart.run(2)
    assert rig.cart.told() == STOPPED
    let_go(rig)
    assert hold(rig, 1.5, creep=1, y=0.0) == STOPPED        # the person holds it still: neither of the two leaks through
    assert rig.source == "gamepad"
    let_go(rig, 2)
    assert rig.cart.told() == STOPPED


def test_the_button_stops_autonomy_like_any_dead_man(rig):
    rig.auto = AUTO
    let_go(rig)
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert hold(rig, 1, creep=1, y=0.9) == STOPPED and mode(rig) == "hold:creep-not-needed"
    hold(rig, 1, resume=1)
    assert mode(rig) != "auto"                              # and Start does nothing while it is held


def something_breaks(w, rng):
    """One sensor or button changes, or nothing."""
    r = rng.random()
    if r < 0.35:
        name = rng.choice(["scan", "scan", "cloud", "cloud", "left", "right"])
        bad = {"scan": [None, None, [math.nan] * 319], "cloud": [None, None, person_3d(0.15)], "left": [None, EDGE], "right": [None, EDGE]}
        w.cart.sensors[name] = rng.choice([HEARD[name], *bad[name]]) if rng.random() < 0.7 else HEARD[name]
    elif r < 0.7:
        w.thumbs.held.update(creep=rng.choice([0, 1, 1]), enable=rng.choice([0, 0, 1]), inch=rng.choice([0, 0, 0, 1]),
                             y=rng.choice([0.9, 0.6, -0.8, 0.0]), x=rng.choice([0.0, 0.0, 0.9]))
    elif r < 0.85:
        w.thumbs.held.update(enable=0, full=0, inch=0, creep=0, x=0.0, y=0.0)
    elif r < 0.9:
        w.pad.set_link(not w.pad.link)
    elif r < 0.95:
        w.publish("/drive/resume", Msg())


def test_random_faults_never_move_the_cart_without_a_lidar_unless_a_person_creeps_it(monkeypatch):
    """The rule from outside, by what the sensors really sent: a sensor counts as dead 0.6 s after its last good message."""
    crept = 0
    for seed in range(SEEDS):
        w = make_rig(monkeypatch, seed=seed, give_up=2.0)
        rng, w.auto = random.Random(7000 + seed), AUTO
        good = dict.fromkeys(HEARD, w.t)
        for _ in range(500):
            something_breaks(w, rng)
            if rng.random() < 0.1:
                w.key = rng.choice([None, 0.4])
            for _ in range(rng.choice([1, 2, 6, 20])):
                w.cart.run(0.05)
                for name, message in w.cart.sensors.items():
                    if message is not None and not (name == "scan" and message[0] != message[0]):
                        good[name] = w.t
                dead = {name for name, at in good.items() if w.t - at > 0.6}
                v, turn = w.cart.told()
                if not dead or (v, turn) == STOPPED:
                    continue
                where = (seed, w.t, dead, v, turn, mode(w))
                assert dead <= {"scan", "cloud"} and abs(v) <= CREEP and abs(turn) <= 0.3, where
                assert w.source == "gamepad" and w.t - w.pad.real_change_at <= 0.5, where
                held = w.thumbs.held["creep"] or not w.pad.link
                assert held or w.t - w.pad.let_go_seen_at < 0.2 or mode(w) != "hand:creep", where
                crept += 1
    assert crept > 30 * SEEDS                               # it did creep
