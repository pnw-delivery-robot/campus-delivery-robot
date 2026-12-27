"""Driving by hand, without ROS and without a pad: the rules alone, then the whole chain of hand_rig.py. SIMULATION ONLY."""
import math
import random

import pytest

from cart_perception import hand
from hand_rig import AUTO, BRAKE, FULL, INCH, SEEDS, SPEED, SPEEDS, WALK, Driver, hold, let_go, make_rig, mode, pad_msg, stop_after
from test_silence import Msg


# ================================================================ the rules alone (hand.HandDrive)
def test_it_starts_held_and_a_stick_without_the_dead_man_moves_nothing():
    d = Driver()
    assert d.run(1, y=1.0) == (None, True, False)
    assert d.d.state == "hold" and d.d.reason == "start"


def test_a_pad_switched_on_with_the_dead_man_already_held_does_not_drive():
    d = Driver()
    assert d.run(2, enable=1, y=1.0)[0] is None
    d.run(0.4)                                              # let go of everything
    assert d.run(0.5, enable=1, y=1.0) == ((WALK, 0.0), True, False)


def test_the_three_speeds_and_that_inch_wins():
    d = Driver()
    d.run(0.4)
    assert d.run(0.5, enable=1, y=1.0, x=0.5) == ((WALK, 0.4), True, False)
    assert d.run(0.5, enable=1, full=1, y=1.0)[0] == (FULL, 0.0)
    assert d.run(0.5, inch=1, y=1.0, x=-1.0) == ((INCH, -0.4), True, True)
    assert d.run(0.5, inch=1, enable=1, full=1, y=1.0) == ((INCH, 0.0), True, True)
    d.run(0.4)
    assert d.run(0.5, full=1, y=1.0)[0] is None             # the full-speed button alone is no dead-man


def test_letting_go_stops_and_holds_and_autonomy_needs_a_resume():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    assert d.run(0.5) == (None, False, False)               # autonomy may drive
    assert d.run(0.5, enable=1, y=1.0) == ((WALK, 0.0), True, False)     # pressing the dead-man always wins
    assert d.run(0.3) == ((0.0, 0.0), True, False)          # zeros at first, so the stop does not wait for a timeout
    assert d.run(1.0) == (None, True, False)                # then quiet, and autonomy stays locked out
    assert d.d.reason == "released"
    assert d.run(0.1, resume=1) == (None, False, False)     # the pad's resume button
    assert d.d.state == "auto"


def test_resume_is_refused_while_the_dead_man_is_held():
    d = Driver()
    d.run(0.4)
    d.run(0.5, enable=1)
    assert d.d.resume(d.t) is False
    assert d.run(0.2, enable=1, resume=1)[1] is True
    assert d.d.state == "hand"


@pytest.mark.parametrize("held", [dict(enable=1, y=1.0), dict(enable=1, full=1, y=1.0), dict(inch=1, x=1.0)])
def test_a_pad_that_goes_quiet_stops_and_coming_back_held_does_not_resume(held):
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    assert d.run(1, **held)[0] != (0.0, 0.0)
    out = d.run(0.25, alive=False, **held)                  # joy_node silent: the pad was removed
    assert out == ((0.0, 0.0), True, False) and d.d.reason == "pad-lost"
    assert d.run(5, alive=False)[:2] == (None, True)        # autonomy does not get the cart
    assert d.run(3, **held)[0] is None                      # back, stick still held: nothing
    d.run(0.4)
    assert d.run(0.5, **held)[0] != (0.0, 0.0)              # let go, press again: drives


def test_a_frozen_pad_stops_within_the_still_timeout_and_needs_a_release():
    d = Driver()
    d.run(0.4)
    d.run(1, enable=1, y=0.8)
    t0 = d.t
    while d.run(0.05, enable=1, y=0.8, still=True)[0] != (0.0, 0.0):    # the link died: joy_node repeats the last state
        assert d.t - t0 < 0.4
    assert d.d.reason == "pad-frozen" and d.t - t0 >= 0.3
    assert d.run(3, enable=1, y=0.8)[0] is None             # the link is back, the thumb never left
    d.run(0.4)
    assert d.run(0.5, enable=1, y=0.8)[0] == (pytest.approx(0.8 * WALK), 0.0)


def test_holding_the_dead_man_with_the_stick_at_rest_is_not_a_frozen_pad():
    d = Driver()
    d.run(0.4)
    assert d.run(5, enable=1, still=True) == ((0.0, 0.0), True, False)
    assert d.d.state == "hand"


def test_on_a_cable_a_still_stick_keeps_driving():
    d = Driver(still_timeout=0.0)
    d.run(0.4)
    assert d.run(5, enable=1, y=1.0, still=True)[0] == (WALK, 0.0)


def test_late_messages_are_thrown_away():
    d = Driver()
    d.run(0.4)
    d.run(1, enable=1, y=1.0)
    assert d.run(0.3, enable=1, y=1.0, age=0.5)[0] == (0.0, 0.0)        # as good as silent
    assert d.d.reason == "pad-lost"
    d.run(0.2, age=0.5)                                     # a late "released" arms nothing
    assert d.run(1, enable=1, y=1.0, age=0.5)[0] is None


@pytest.mark.parametrize("axes,buttons", [([], []), ([0.0] * 8, [1] * 4), ([math.nan] * 8, [1] * 11), ([1.0], [1] * 11)])
def test_a_message_that_is_not_a_whole_pad_is_ignored(axes, buttons):
    d = hand.HandDrive(hand.Pad(**SPEED))
    for t in (0.6, 0.75, 0.9, 1.0):
        d.joy(*pad_msg(), 0.0, t)
    d.joy(*pad_msg(enable=1, y=1.0), 0.0, 1.05)
    assert d.state == "hand"
    out = None
    for k in range(6):
        d.joy(axes, buttons, 0.0, 1.1 + 0.05 * k)
        out = d.tick(1.1 + 0.05 * k)
    assert out and out[0] == (0.0, 0.0) and d.state == "hold"


def test_the_keyboard_and_the_laptop_stop_button_lock_autonomy_out():
    d = Driver()
    d.d.resume(d.t)
    d.d.key(d.t)
    assert d.run(0.1)[1] is True and d.d.reason == "keyboard"
    d.d.resume(d.t)
    d.run(0.4)
    d.run(0.5, enable=1, y=1.0)
    d.d.ask_hold(d.t)
    assert d.run(1, enable=1, y=1.0)[0] is None             # the hand must let go and press again
    assert d.d.reason == "asked"


@pytest.mark.parametrize("before", [0.0, 1.0])
@pytest.mark.parametrize("zeros", [0.05, 0.1, 0.2])
def test_the_empty_state_joy_node_starts_a_pad_with_is_not_a_person_letting_go(before, zeros):
    """joy_node sets every button to 0 when it opens a pad; the pad's first report, with the thumb still on, comes after."""
    d = Driver()
    if before:                                              # it had driven before the link was lost; else the first start
        d.run(1)
        assert d.run(before, enable=1, y=0.8)[0] != (0.0, 0.0)
        d.run(1, alive=False)
    d.run(zeros)
    assert d.run(2, enable=1, y=0.8)[0] is None
    d.run(1, alive=False)
    d.run(zeros)
    d.run(1, resume=1)                                      # a stuck resume button does not start autonomy either
    assert d.d.state == "hold"


def test_the_dead_man_of_a_pad_that_was_not_let_go_first_still_stops_autonomy():
    d = Driver()
    d.d.resume(d.t)
    assert d.run(1, enable=1, y=1.0) == (None, True, False) or d.d.cmd == (0.0, 0.0)
    assert d.d.state == "hold" and d.d.reason == "let-go-first"


@pytest.mark.parametrize("name", ["resume_button", "inch_button", "full_button"])
def test_a_negative_button_number_means_no_such_button_not_the_last_one(name):
    d = Driver(**{name: -1})
    d.run(0.5)
    axes, buttons = pad_msg(y=1.0)
    buttons[-1] = 1
    for _ in range(4):
        d.t += 0.05
        d.d.joy(axes, buttons, 0.0, d.t)
    assert d.d.state == "hold" and d.d.tick(d.t)[0] is None


def test_an_axis_beyond_its_range_asks_for_no_more_than_full_stick():
    d = Driver()
    d.run(0.5)
    assert d.run(0.5, enable=1, y=5.0, x=-9.0)[0] == (WALK, -0.8)


# ================================================================ the whole chain
def test_the_rig_drives_at_the_three_speeds(rig):
    let_go(rig)
    assert hold(rig, 3, enable=1, y=0.9) == (pytest.approx(WALK * 0.8 / 0.9, abs=0.01), 0.0)
    assert mode(rig) == "hand:walk"
    assert hold(rig, 3, full=1, y=0.99) == (pytest.approx(FULL * 0.89 / 0.9, abs=0.01), 0.0)
    let_go(rig)
    assert hold(rig, 2, inch=1, y=0.99) == (pytest.approx(INCH * 0.89 / 0.9, abs=0.01), 0.0)
    assert rig.sent["/perception/safety"][-1].data.split().count("inch=on") == 1


def test_before_this_change_a_dead_bluetooth_pad_drove_on_until_the_radio_gave_up(monkeypatch):
    """The defect, reproduced with the stock chain: 20 s (the Bluetooth default) at walking pace is 8 m."""
    w = make_rig(monkeypatch, stock=True, give_up=20.0)
    hold(w, 3, enable=1, y=0.9)
    _, stood, metres = stop_after(w)
    assert 20.0 <= stood <= 21.0 and metres > 7.0


def test_before_this_change_a_dead_pad_handed_the_cart_to_autonomy(monkeypatch):
    w = make_rig(monkeypatch, stock=True, give_up=1.0)
    w.auto = AUTO
    hold(w, 3, enable=1, y=0.0)                 # a person holds the cart still against autonomy
    assert w.cart.told() == (0.0, 0.0)
    w.pad.set_link(False)
    w.cart.run(3)
    assert w.cart.told() == (AUTO, 0.0) and w.source == "autonomy"


@pytest.mark.parametrize("speed,stick,limit_s,limit_m", [("inch", 0.9, 0.50, 0.12), ("walk", 0.9, 0.50, 0.15),
                                                         ("full", 0.9, 0.70, 0.42)])
@pytest.mark.parametrize("phase", range(5))
def test_link_lost_with_the_stick_held_stops_the_cart(monkeypatch, speed, stick, limit_s, limit_m, phase):
    """Battery dead or out of range, the radio not noticing for 20 s: the frozen-pad rule has to do it."""
    w = make_rig(monkeypatch, seed=phase, give_up=20.0)
    w.auto = AUTO
    let_go(w)
    hold(w, 3, y=stick, **SPEEDS[speed])
    zero, stood, metres = stop_after(w, phase)  # lose the link at every point of the 50 ms cycle
    assert zero <= 0.36 and stood <= limit_s and metres <= limit_m, (zero, stood, metres)
    assert mode(w) == "hold:pad-frozen"
    w.cart.run(25)                              # the radio gives up, the pad disappears: still held, autonomy shut out
    assert w.cart.told() == (0.0, 0.0) and w.speed == 0.0
    w.pad.set_link(True)
    w.cart.run(5)                               # the link is back, the thumb never left the stick
    assert w.cart.told() == (0.0, 0.0) and mode(w).startswith("hold:")
    let_go(w)
    assert hold(w, 2, y=stick, **SPEEDS[speed])[0] > 0.2


def test_a_flickering_link_never_restarts_the_cart(rig):
    let_go(rig)
    hold(rig, 2, enable=1, y=0.8)
    rig.pad.set_link(False)
    rig.cart.run(1)
    for _ in range(20):                         # up for 100 ms, down for 150 ms
        rig.pad.set_link(True)
        rig.cart.run(0.1)
        assert rig.speed == 0.0
        rig.pad.set_link(False)
        rig.cart.run(0.15)
    assert rig.cart.told() == (0.0, 0.0)


@pytest.mark.parametrize("usb", [False, True])
def test_a_pad_that_disappears_stops_the_cart_and_autonomy_does_not_take_it(monkeypatch, usb):
    """A pulled cable, a pad switched off, or a radio that does notice: joy_node goes silent."""
    w = make_rig(monkeypatch, usb=usb, give_up=0.0)
    w.auto = AUTO
    let_go(w)
    hold(w, 3, enable=1, y=1.0 if usb else 0.9)
    zero, stood, metres = stop_after(w)
    assert zero <= 0.30 and stood <= 0.50 and metres <= 0.15, (zero, stood, metres)
    assert mode(w) == "hold:pad-lost"
    w.cart.run(5)
    assert w.cart.told() == (0.0, 0.0)
    w.pad.set_link(True)
    w.cart.run(3)
    assert w.cart.told() == (0.0, 0.0)          # plugged back in with the stick held
    let_go(w)
    w.publish("/drive/resume", Msg())
    w.cart.run(2)
    assert w.cart.told() == (AUTO, 0.0) and w.source == "autonomy"


def test_over_bluetooth_a_stick_against_its_end_stop_stops_too_and_on_a_cable_it_does_not(monkeypatch):
    """The price of the frozen-pad rule, said out loud."""
    w = make_rig(monkeypatch)
    let_go(w)
    assert hold(w, 3, enable=1, y=1.0) == (0.0, 0.0) and mode(w) == "hold:pad-frozen"
    w = make_rig(monkeypatch, usb=True)
    let_go(w)
    assert hold(w, 10, enable=1, y=1.0) == (WALK, 0.0)


def test_messages_that_arrive_late_do_not_drive(monkeypatch):
    w = make_rig(monkeypatch, delay=0.4)
    let_go(w, 1)
    assert hold(w, 3, enable=1, y=0.9) == (0.0, 0.0)
    w = make_rig(monkeypatch)
    let_go(w)
    hold(w, 2, enable=1, y=0.9)
    w.pad.delay = 0.4                           # the link starts to lag
    w.cart.run(1.5)
    assert w.cart.told() == (0.0, 0.0) and w.speed == 0.0
    w.pad.delay = 0.0
    w.cart.run(2)
    assert w.cart.told() == (0.0, 0.0)          # and catching up restarts nothing


def test_hand_over_between_autonomy_and_a_person(rig):
    rig.auto = AUTO
    rig.cart.run(2)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:start"      # autonomy never starts by itself
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0) and mode(rig) == "auto"
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.0) == (0.0, 0.0) and rig.source == "gamepad"   # the dead-man alone takes it
    assert hold(rig, 2, y=-0.5)[0] < 0
    let_go(rig, 3)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:released"   # and letting go does not give it back
    hold(rig, 0.5, enable=1)
    rig.publish("/drive/resume", Msg())
    rig.cart.run(1)
    assert mode(rig) == "hand:walk"                                         # refused while the dead-man is held
    let_go(rig)
    hold(rig, 0.2, resume=1)
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0) and mode(rig) == "auto"


def test_the_keyboard_takes_the_cart_and_autonomy_waits_for_a_resume(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.key = 0.5
    rig.cart.run(2)
    assert rig.cart.told() == (0.5, 0.0) and rig.source == "keyboard"
    rig.key = None
    rig.cart.run(3)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:keyboard"
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3                           # the pad is above the keyboard
    rig.key = 0.5
    rig.cart.run(1)
    assert rig.source == "gamepad"


def test_the_laptop_stop_button_holds_the_cart(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.publish("/drive/hold", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:asked"


def test_if_hand_drive_dies_the_mux_locks_autonomy_out(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)
    rig.kill_hand_drive()
    rig.cart.run(1.5)
    assert rig.cart.told() == (0.0, 0.0)


def test_two_programs_sending_joy_drive_nothing(rig):
    """An idle pad's messages between a dead pad's repeated ones look like a thumb that presses again and again."""
    let_go(rig)
    rig.pad.present, rig.pad.link, rig.pad.down_at = False, False, rig.t
    rig.publishers["/joy"] = 2
    for _ in range(40):
        for held in ({}, dict(enable=1, y=1.0)):
            axes, buttons = pad_msg(**held)
            stamp = Msg(sec=int(rig.ros_t), nanosec=int(rig.ros_t % 1 * 1e9))
            rig.publish("/joy", Msg(axes=axes, buttons=buttons, header=Msg(stamp=stamp)))
        rig.cart.run(0.05)
        assert rig.speed == 0.0
    rig.publishers.clear()
    rig.pad.set_link(True)
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9)[0] > 0.2


def something_happens(w, rng):
    """Thumbs, link, lag or a resume; often nothing."""
    r = rng.random()
    if r < 0.25:
        w.thumbs.held.update(enable=rng.choice([0, 1, 1]), full=rng.choice([0, 0, 1]), inch=rng.choice([0, 0, 1]),
                             x=rng.choice([0.0, 0.0, 0.5, -1.0]), y=rng.choice([0.0, 0.6, 0.9, 1.0, -0.7]))
    elif r < 0.35:
        w.thumbs.held.update(enable=0, full=0, inch=0, x=0.0, y=0.0)
    elif r < 0.45:
        w.pad.set_link(not w.pad.link)
    elif r < 0.50:
        w.pad.delay = rng.choice([0.0, 0.0, 0.1, 0.5])
    elif r < 0.56:
        w.publish("/drive/resume", Msg())


def test_random_pads_links_and_people_never_break_the_rules(monkeypatch):
    """Random thumbs, link drops, lag and resumes. Whenever the pad's command is not zero, a report from the real pad
    changed something within the last 0.36 s; after a pad stop nothing moves until the person was seen to let go;
    autonomy's command reaches the monitor only after a resume that came later than the last person."""
    moved = stops = 0
    for seed in range(SEEDS):
        w = make_rig(monkeypatch, seed=seed, give_up=random.Random(seed).choice([0.0, 0.5, 2.0, 20.0]))
        rng, w.auto = random.Random(1000 + seed), AUTO
        for _ in range(400):
            something_happens(w, rng)
            n0, w.source, t_run = len(w.trace), None, w.t
            w.cart.run(rng.choice([0.05, 0.1, 0.3, 1.0]))
            pad_stops = [t for t, what in w.modes if what.startswith("hold:pad")]
            for t, cmd, _ in w.trace[n0:]:
                if cmd != 0.0:
                    assert t - w.pad.real_change_at <= 0.36, (seed, t)
                    assert not pad_stops or w.pad.let_go_seen_at > pad_stops[-1] or pad_stops[-1] > t - 0.06, (seed, t)
            if w.source == "autonomy":          # hand_drive said "auto" at some point of this run
                said = [what for t, what in w.modes if t <= t_run][-1:] + [what for t, what in w.modes if t > t_run]
                assert "auto" in said, (seed, w.t)
        moved += w.dist > 1.0
        stops += len([1 for _, what in w.modes if what.startswith("hold:pad")])
    assert moved >= 0.7 * SEEDS and stops >= 2 * SEEDS      # the runs did drive, and did lose pads


# ================================================================ go again: a silent sensor ends autonomy
@pytest.mark.parametrize("word", ["no-data:2d-lidar", "no-data:curb-left,curb-right", "clock-stopped", None])
def test_after_a_silent_sensor_autonomy_waits_for_a_press_made_after_it_came_back(word):
    d = Driver()
    d.run(0.4)
    assert d.d.resume(d.t)
    assert d.run(1)[1] is False
    d.run(0.7, safety=word)                                 # None: the safety monitor itself is silent
    assert d.d.state == "hold" and d.d.status(d.t).startswith("hold:sensor-silent")
    d.run(0.2, safety=word, resume=1)                       # pressed too early
    d.run(0.2, safety=word)
    assert d.run(5)[1] is True                              # it is back; nobody pressed since
    assert d.d.status(d.t).startswith("hold:press-start")
    assert d.run(0.1, resume=1)[1] is False                 # now it counts
    assert d.d.state == "auto"


def test_a_button_held_down_while_the_sensor_comes_back_does_not_count():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    d.run(0.3, safety="no-data:3d-lidar")
    d.run(1, safety="no-data:3d-lidar", resume=1)
    assert d.run(5, resume=1)[1] is True                    # still the same press
    d.run(0.2)
    assert d.run(0.1, resume=1)[1] is False                 # let go, pressed anew


def test_an_ordinary_stop_needs_no_press_and_does_not_end_autonomy():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    for word in ("obstacle clear_m=0.4", "walking-in", "drop-off", "resuming", "slow", "no-command"):
        assert d.run(2, safety=word)[1] is False
    assert d.d.state == "auto"


def test_the_r_key_counts_like_start_and_a_key_held_down_like_a_button_held_down():
    d = Driver()
    d.d.resume(d.t)
    d.run(0.3, safety="no-data:2d-lidar")
    assert not d.d.ask_resume(d.t)                          # too early
    d.run(0.5, safety="no-data:2d-lidar")                   # the terminal starts repeating a held key after about half a second
    for _ in range(40):
        assert not d.d.ask_resume(d.t)
        d.run(0.05)                                         # the sensor is back, the key still down
    d.run(1.1)
    assert d.d.ask_resume(d.t) and d.run(0.1)[1] is False
    assert d.d.ask_resume(d.t)                              # once more changes nothing


def test_with_no_word_from_the_safety_monitor_autonomy_never_starts():
    d = hand.HandDrive(hand.Pad(**SPEED))
    assert not d.resume(1.0) and d.tick(1.0)[1] is True


def test_the_whole_chain_after_a_lidar_drop_out(rig):
    """The cart itself: stops, stays, ignores the early and the held press, goes on a new one, and never through a thing."""
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)
    rig.cart.run(1, scan=None)                              # the 2D LiDAR goes silent
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:sensor-silent"
    let_go(rig)
    hold(rig, 1, resume=1)                                  # Start, too early
    assert rig.cart.told() == (0.0, 0.0)
    rig.cart.run(5, scan=[9.0] * 319)                       # back, Start still held
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:press-start"
    let_go(rig)
    rig.cart.run(5)
    assert rig.cart.told() == (0.0, 0.0)
    rig.cart.sensors["scan"] = [0.5] * 319                  # someone stands in front: a press does not move it into them
    hold(rig, 0.2, resume=1)
    let_go(rig, 3)
    assert mode(rig) == "auto" and rig.cart.told() == (0.0, 0.0)
    rig.cart.sensors["scan"] = [9.0] * 319                  # they step aside: an ordinary stop, it goes by itself
    rig.cart.run(3)
    assert rig.cart.told() == (AUTO, 0.0)


def test_driving_by_hand_after_a_drop_out_needs_no_start_and_leaves_autonomy_waiting(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.cart.run(1, scan=None)
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9) == (0.0, 0.0)      # the safety monitor holds a hand-driven cart too while it is blind
    rig.cart.sensors["scan"] = [9.0] * 319
    let_go(rig)
    assert hold(rig, 3, enable=1, y=0.9)[0] > 0.3           # back: the person drives, no Start
    let_go(rig, 3)
    assert rig.cart.told() == (0.0, 0.0)
    hold(rig, 0.2, resume=1)
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)


def test_the_safety_monitor_dying_locks_autonomy_out(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.subs["/perception/safety"].clear()                  # hand_drive hears nothing more from it
    rig.cart.run(1)
    assert mode(rig) == "hold:sensor-silent" and rig.cart.told() == (0.0, 0.0)


# ================================================================ the numbers for docs/drive-by-hand.md
def test_print_time_and_distance_to_stop(monkeypatch, capsys):
    rows = []
    for brake in (BRAKE, 0.8):
        for speed in SPEEDS:
            worst = (0.0, 0.0, 0.0)
            for seed in range(10):
                w = make_rig(monkeypatch, seed=seed, give_up=20.0)
                w.brake = brake
                let_go(w)
                hold(w, 3 + 0.01 * seed, y=0.9, **SPEEDS[speed])
                w.thumbs.held["y"] = 0.999                  # all but pinned: the fastest a moving thumb can ask for
                w.cart.run(1.0)
                worst = max(worst, stop_after(w, seed % 5), key=lambda r: r[1])
            rows.append((brake, speed, *worst))
    with capsys.disabled():
        print("\nlink lost with the stick held, Bluetooth, the radio silent (SIMULATION ONLY)")
        print("brake m/s2  speed  command zero after s  cart stands after s  metres")
        for r in rows:
            print(f"{r[0]:>9}  {r[1]:>5}  {r[2]:>20}  {r[3]:>19}  {r[4]:>6}")
    assert all(r[2] <= 0.36 for r in rows)
