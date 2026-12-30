"""/odom from a pretend board and a pretend tilt sensor. A pass says nothing about real wheels."""
import math
import random

import pytest
from cart_base.odometry import SPIN, SHOW
from conftest import CART
from pretend_cart import EPOCH, PretendCart

TOP, SERVICE, TRACK = CART["drivetrain"]["max_speed"], CART["drivetrain"]["service_speed"], CART["drivetrain"]["track_width"]


@pytest.fixture
def cart():
    return PretendCart().ready()


def assert_silent_then_a_gap(cart, since, reason):
    """It said nothing after `since` + a moment, gave the reason, and the next stamp is a visible gap away"""
    assert cart.longest_gap(since) >= SHOW, f"gap of only {cart.longest_gap(since):.2f} s"
    assert reason in " ".join(cart.heard)


@pytest.fixture(autouse=True)
def every_word(monkeypatch):
    """Collect all that /wheels/state said"""
    tick = PretendCart.drive

    def drive(self, seconds, *a, **k):
        self.heard = getattr(self, "heard", [])
        for _ in range(round(seconds / .05)):
            tick(self, .05, *a, **k)
            self.heard.append(self.words())
        return self
    monkeypatch.setattr(PretendCart, "drive", drive)


# ---- good days
def test_a_trip_of_curves_ends_where_the_cart_is(cart):
    for i in range(30):
        cart.drive(4, SERVICE, .35 * math.sin(i))
    way, turn = cart.error()
    assert way < .15 and turn < math.radians(1) and cart.longest_gap(0) < .06
    assert len(cart.places) == pytest.approx(cart.board.now * 20, abs=20)


def test_heading_follows_the_gyro_and_not_the_wheels(cart):
    cart.twist = .05                                    # the ground turns it and the wheels do not know
    cart.drive(20, .4)
    assert cart.yaw > .9 and cart.error()[1] < .01


def test_the_turn_is_taken_at_the_time_of_the_wheel_counts():
    cart = PretendCart(); cart.imu_late = .04; cart.ready()
    cart.drive(5, .3, .4)
    assert cart.error()[1] < .003


def test_a_sensor_without_a_yaw_rate_does_too_and_its_restart_is_still_seen(cart):
    turn = cart.w.turn; cart.w.turn = lambda t, q, _: turn(t, q, None); start = cart.board.now
    cart.drive(10, .4, .4); assert cart.longest_gap(start) < .06 and cart.error()[1] < .01 and cart.places[-1][1].w == pytest.approx(.4, abs=.06)
    start = cart.board.now; cart.chip_yaw = -cart.yaw; cart.drive(2, .4, .4); assert cart.longest_gap(start) >= SHOW


def test_after_a_gap_it_is_less_sure_of_its_place(cart):
    cart.drive(1, .4); before = cart.places[-1][1]; cart.imu_on = False; cart.drive(1, .4); cart.imu_on = True; start = cart.board.now; cart.drive(1, .4)
    after = cart.spoke(start)[0]; gap = after.stamp - before.stamp
    assert after.sd_way > before.sd_way + .5 * gap and after.sd_heading > before.sd_heading + .25 * gap


def test_a_lost_tilt_message_and_a_missed_board_reply_lose_nothing(cart):
    start = cart.board.now
    for _ in range(20):
        cart.drive(.5, .5, .3)
        cart.imu_on = False; cart.drive(.05, .5, .3); cart.imu_on = True
        cart.board.mute = True; cart.drive(.05, .5, .3); cart.board.mute = False
    cart.drive(1, .5, .3)
    assert cart.longest_gap(start) < .3 and cart.error()[1] < .012 and cart.error()[0] < .05


def test_the_yaw_of_the_chip_runs_through_half_a_turn_and_counts_wrap():
    cart = PretendCart(); cart.chip_yaw = 3.1; cart.board.enc = [2 ** 32 - 500.0, 2 ** 31 - 500.0]; cart.ready()
    cart.drive(10, .4, .4)
    assert cart.longest_gap(0) < .06 and cart.error()[1] < .01 and cart.error()[0] < .05


# ---- no false alarms
@pytest.mark.parametrize("seed", range(6))
def test_slip_in_curves_and_a_wheel_in_the_air_for_a_moment_are_not_a_fault(seed):
    cart = PretendCart(seed=seed).ready(); start = cart.board.now
    for i in range(12):
        side = 1 if i % 2 else -1
        cart.twist = -.2 * .4 * side                    # a fifth of the turn slips away
        cart.drive(4, SERVICE, .4 * side)
        cart.twist = side * SERVICE / TRACK             # one wheel in the air: the other turns the cart round it
        cart.drive(.35, SERVICE)
        cart.twist = 0.0
        cart.drive(3.2, SERVICE)
    assert cart.longest_gap(start) < .06 and cart.error()[1] < .02


@pytest.mark.parametrize("rate,seconds", [(3, .7), (-2, .8)])
def test_a_shove_that_turns_the_cart_round_is_no_fault(cart, rate, seconds):
    start = cart.board.now; cart.drive(1, .5); cart.twist = rate; cart.drive(seconds, .5); cart.twist = 0.0; cart.drive(3, .4, -.4 * rate / abs(rate))
    assert cart.longest_gap(start) < .06 and cart.error()[1] < .02


@pytest.mark.parametrize("rate,seconds", [(-2, 1.5), (.8, 5)])
def test_a_person_who_turns_it_round_while_it_stands_is_no_fault_and_while_it_drives_stops_it(cart, rate, seconds):
    start = cart.board.now; cart.drive(2); cart.twist = rate; cart.drive(seconds); cart.twist = 0.0; cart.drive(3, .4, -.4 * rate / abs(rate))
    assert cart.longest_gap(start) < .06 and cart.error()[1] < .02
    cart.twist = rate; cart.drive(seconds, .5)
    assert "disagree about a turn" in cart.words()      # the same looks like a wheel's encoder that loses counts


def test_standing_still_for_long_with_a_sensor_that_repeats_itself_is_fine(cart):
    cart.imu_frozen = True; start = cart.board.now; cart.drive(60)
    assert cart.longest_gap(start) < .06


# ---- the tilt sensor
def test_no_imu_ever_means_no_odom():
    cart = PretendCart(); cart.imu_on = False; cart.drive(5, .3)
    assert not cart.places and "nothing heard on /imu yet" in cart.words()


def test_imu_dies_while_driving(cart):
    cart.drive(2, .5); cart.imu_on = False; start = cart.board.now; cart.drive(3, .5)
    assert not cart.spoke(start + .02) and "/imu has been silent for" in cart.words()
    cart.imu_on = True; back = cart.board.now; cart.drive(2, .5)
    assert cart.spoke(back) and cart.longest_gap(start) >= 3


@pytest.mark.parametrize("late,ok", [(.1, True), (.2, False), (5, False), (-.2, False)])
def test_imu_with_old_stamps_or_stamps_from_the_future(cart, late, ok):
    cart.drive(1, .4); turn = cart.w.turn; cart.w.turn = lambda t, q, w: turn(t - late, q, w)
    cart.drive(1, .4); start = cart.board.now; cart.drive(2, .4)
    assert bool(cart.spoke(start)) is ok and (ok or "/imu carries a time" in cart.words())


@pytest.mark.parametrize("q,rate", [([0.0] * 4, 0.0), ([math.nan] * 4, 0.0), ([9.0, 1, 1, 1], 0.0), ([0.0, 0, 0, 1], math.inf), ([0.0, 0, 0, 1], math.nan)])
def test_a_tilt_message_that_makes_no_sense(cart, q, rate):
    turn = cart.w.turn; cart.w.turn = lambda t, *_: turn(t, q, rate)
    start = cart.board.now; cart.drive(2, .4)
    assert not cart.spoke(start + .1) and "make no sense" in cart.words()


@pytest.mark.parametrize("w,soon", [(.3, .4), (0.0, 1.1)])
def test_the_same_reading_again_and_again_while_the_cart_rolls(cart, w, soon):
    cart.drive(2, .5, w); cart.imu_frozen = True; start = cart.board.now; cart.drive(4, .5, w)
    assert not cart.spoke(start + soon) and "repeats the same reading" in cart.words()
    cart.imu_frozen = False; cart.drive(2, .5)
    assert cart.spoke(start + 4)
    assert_silent_then_a_gap(cart, start, "repeats the same reading")


@pytest.mark.parametrize("hole", [0, .1, .2, 1.0])
@pytest.mark.parametrize("turning", [0.0, .4])
def test_the_chip_starts_again_and_its_yaw_begins_at_zero(cart, hole, turning):
    cart.drive(4, .3, .4)                               # the chip stands at some 90 degrees
    before = cart.places[-1][1].heading; cart.imu_on = not hole; start = cart.board.now
    cart.drive(hole, .3, turning); cart.imu_on = True; cart.chip_yaw = -cart.yaw
    cart.drive(3, .3, turning)
    assert_silent_then_a_gap(cart, start, "tilt sensor")
    assert abs(math.remainder(cart.spoke(start + .05)[0].heading - before, 2 * math.pi)) < 1.2      # no turn of 90 degrees that never was
    assert cart.words().startswith("/odom ok")


def test_wheels_and_gyro_that_tell_different_stories(cart):
    cart.gyro_scale = -1.0; cart.chip_yaw = 2 * cart.yaw                # mounted upside down
    start = cart.board.now; cart.drive(2, .4, .4)
    assert "disagree" in " ".join(cart.heard)
    said = cart.places[-1][0] - start
    assert said < 1.6, f"{said:.2f} s of wrong turning"


def test_a_gyro_whose_yaw_is_dead(cart):
    cart.gyro_scale = 0.0; cart.chip_yaw = cart.yaw; start = cart.board.now; cart.drive(4, .5, .4)
    assert "disagree" in " ".join(cart.heard) and cart.places[-1][0] - start < 2.6


def test_the_limit_of_disagreeing_comes_from_the_cart(cart):
    assert cart.w.odometry.limit == pytest.approx(SPIN * TOP / TRACK)


# ---- the board
def test_board_dies(cart):
    cart.drive(2, .5); cart.board.mute = True; start = cart.board.now; cart.drive(2, .5)
    assert not cart.spoke(start + .02) and "no wheel counts" in cart.words() and "link to the RoboClaw" in cart.words()
    cart.board.mute = False; cart.drive(2, .5)
    assert cart.spoke(start + 2) and cart.board.speed == [0, 0]                                      # it tells its place again, but drives only
    assert cart.w.reset()[0]; cart.drive(1, .5); assert cart.board.speed == [0, 0]                   # after a person's reset
    assert "said zero once" in cart.words(); cart.drive(.2); cart.drive(1, .5); assert cart.board.speed[0] > 1000        # and a stop command


def test_the_cable_is_pulled_and_put_back(cart):
    cart.drive(2, .5); cart.unplug(); start = cart.board.now; cart.drive(3.3, .5)
    assert not cart.spoke(start + .02) and "no port (no such device)" in cart.words()
    cart.plugged = True; cart.drive(2, .5)
    assert cart.spoke(start + 3.3) and "/wheels/reset" in cart.words() and cart.board.speed == [0, 0]


def test_no_cable_at_the_start_then_one():
    cart = PretendCart(); cart.unplug(); cart.drive(2)
    assert "no port" in cart.words() and not cart.places
    cart.plugged = True; cart.drive(3); cart.drive(1, .5)
    assert cart.board.speed[0] > 1000 and cart.words() == "/odom ok | motors: ready"                 # nothing had been latched


def test_the_board_starts_again_and_counts_from_zero(cart):
    cart.drive(4, .5); start = cart.board.now; cart.board.enc = [0.0, 0.0]; cart.board.status = 0x20000000; cart.drive(.2, .5); cart.board.status = 0
    x = cart.places[-1][1].x; cart.drive(2, .5)
    assert_silent_then_a_gap(cart, start, "counts jumped")
    assert abs(cart.places[-1][1].x - x) < .5 and "restarted" in cart.words()


def test_a_frozen_encoder_while_driving(cart):
    cart.drive(2, .5); cart.board.enc_dead = [True, False]; start = cart.board.now; cart.drive(3, .5)
    assert not cart.spoke(start + .5) and "can't be trusted" in cart.words()
    cart.board.enc_dead = [False, False]; assert cart.w.reset()[0]; cart.drive(1.5)
    assert cart.words().startswith("/odom ok")


def test_an_encoder_that_counts_half_is_noticed_when_the_driver_is_blind(cart):
    cart.drive(1); wheels = cart.w.odometry.wheels
    cart.w.odometry.wheels = lambda t, now, left, right: wheels(t, now, left / 2, right)
    cart.drive(6, .3)
    assert "disagree" in " ".join(cart.heard)


@pytest.mark.parametrize("nonsense", [math.nan, math.inf])
def test_counts_that_are_no_number(cart, nonsense):
    wheels = cart.w.odometry.wheels; cart.w.odometry.wheels = lambda t, now, left, right: wheels(t, now, nonsense, right)
    start = cart.board.now; cart.drive(1, .3); assert not cart.spoke(start + .1)
    cart.w.odometry.wheels = wheels; cart.drive(1.5, .3)
    assert all(math.isfinite(p.x + p.y + p.heading) for _, p in cart.places) and cart.words().startswith("/odom ok")


def test_after_the_red_button_it_still_tells_its_place(cart):
    cart.drive(2, .5); cart.board.status = 1; start = cart.board.now; cart.drive(2, .5)
    assert cart.longest_gap(start) < .06 and "E-stop" in cart.words() and cart.board.speed == [0, 0]


def test_pushed_by_hand_it_tells_its_place_with_the_red_button_in_and_without_it_that_is_a_fault():
    for button in (1, 0):
        cart = PretendCart(drive=False); cart.board.status = button; cart.drive(2)
        cart.board.ignore, cart.board.amps, cart.board.target = {40}, [0.0, 0.0], [990.0, 990.0]; cart.drive(3)     # 0.3 m/s from a hand, no current
        assert cart.words().startswith("/odom ok") is bool(button), cart.words()
        assert not button or cart.error()[0] < .02 and cart.x > .8


# ---- clocks and our own restart
@pytest.mark.parametrize("jump", [3600.0, .3, -.3, -3600.0])
def test_the_computers_clock_jumps(cart, jump):
    cart.drive(2, .5, .2); start = cart.board.now; last = cart.places[-1][1].stamp; cart.clock += jump; cart.drive(4, .5, .2)
    after = [p.stamp for p in cart.spoke(start) if "clock jumped" in " ".join(cart.heard)]
    after = [t for t in after if t > last + .1 or t < last - .1]
    assert after and min(abs(t - last) for t in after) >= SHOW and cart.words().startswith("/odom ok")


def test_our_own_restart_leaves_a_gap_and_does_not_drive_by_itself(cart):
    from cart_base.wheels import Wheels
    cart.drive(2, .5); last = cart.places[-1][1].stamp; start = cart.board.now
    cart.w = Wheels(cart.open, cart.w.cfg, cart.clocks, True); cart.drive(3, .5)
    assert cart.spoke(start)[0].stamp - last >= SHOW - .01 and cart.board.speed == [0, 0] and "said zero once" in cart.words()


def test_a_loop_that_hangs_for_a_second_says_so_with_a_gap(cart):
    cart.drive(2, .5); start = cart.board.now
    for _ in range(100): cart.board.step(.01); cart.imu(0.0)
    cart.drive(2, .5)
    assert cart.longest_gap(start) >= 1


@pytest.mark.parametrize("seconds", [.05, .15, .2, .25, .5])
def test_a_loop_that_hangs_inside_a_tick_is_no_fault_of_a_wheel(cart, seconds):
    """Between the start of the tick and the question for the counts: the wheels seemed to race and then to stand, and a person had to come"""
    cart.drive(2, .5); send, cart.board.write, start = cart.board.write, None, cart.board.now

    def hangs_first(data):
        cart.board.write = send
        for _ in range(round(seconds * 100)): cart.board.step(.01); cart.imu(0.0)
        return send(data)
    cart.board.write = hangs_first; cart.drive(2, .5)
    assert cart.words() == "/odom ok | motors: ready" and max(p.v for p in cart.spoke(start)) < .52
    assert seconds > .3 or cart.places[-1][1].x == pytest.approx(cart.board.enc[0] / 3305.17, abs=.03)       # and none of the way is missing


def test_the_stamp_is_the_time_of_the_question_and_not_of_the_answer(cart):
    read, asked = cart.board.read, []

    def slow(n):
        if cart.board.log[-1][1] == 78: asked.append(cart.board.now); cart.board.now += .03
        return read(n)
    cart.board.read = slow; start = cart.board.now; cart.drive(1, .3)
    stamps = [p.stamp - EPOCH for p in cart.spoke(start + .1)]
    assert len(stamps) > 5 and all(min(abs(t - a) for a in asked) < 1e-3 for t in stamps)


def test_a_program_that_ends_brings_the_wheels_to_rest_itself(cart):
    cart.drive(2, .5)
    for _ in range(5): cart.w.stop(); cart.board.step(.05)              # 0.25 s: the board's own timeout has not struck yet
    assert cart.board.speed == [0, 0] and not cart.board.timed_out


def test_a_missing_port_is_tried_once_a_second():
    cart = PretendCart(); cart.unplug(); tries = []; cart.w.port.open_port = lambda: tries.append(1) or cart.open(); cart.drive(5)
    assert 4 <= len(tries) <= 6


# ---- who may drive
def test_without_drive_no_command_moves_it():
    cart = PretendCart(drive=False).ready(); cart.drive(3, .5, .3)
    assert cart.board.speed == [0, 0] and cart.words() == "/odom ok | motors: told to stand (drive is false)"


def test_a_program_that_already_asks_for_speed_does_not_start_the_cart():
    cart = PretendCart(); cart.drive(3, .5); assert cart.board.speed == [0, 0]
    cart.drive(.1); cart.drive(1, .5); assert cart.board.speed[0] > 1000


def test_commands_that_stop_coming_and_commands_that_are_no_number(cart):
    cart.drive(2, .5); cart.drive(1, silent=True); assert cart.board.speed == [0, 0]
    cart.drive(1, .5); assert cart.board.speed[0] > 1000
    cart.drive(1, math.nan); assert cart.board.speed == [0, 0]


def test_reset_only_while_it_stands(cart):
    cart.drive(2, .5); ok, words = cart.w.reset()
    assert not ok and "rolls" in words and cart.board.speed[0] > 1000


def test_a_zero_from_before_the_start_does_not_count():
    cart = PretendCart(); cart.board.volts = 9.0; cart.drive(2); cart.drive(1, .5); cart.board.volts = 13.0; cart.drive(2, .5)
    assert cart.board.speed == [0, 0] and "said zero once" in cart.words()


def test_no_reset_while_nobody_knows_whether_it_rolls(cart):
    """A reset with the cable out ended the fault unseen, and the cart drove again by itself when the cable was back"""
    cart.drive(2, .5); cart.board.enc_dead = [True, False]; cart.drive(1, .5); cart.board.enc_dead = [False, False]
    cart.unplug(); cart.drive(.2, .5); ok, words = cart.w.reset(); assert not ok and "no wheel counts" in words
    cart.plugged = True; cart.drive(2); cart.drive(1, .5)
    assert cart.board.speed == [0, 0] and "/wheels/reset" in cart.words()


@pytest.mark.parametrize("drive", [True, False])
def test_a_wheel_that_runs_away_is_seen_although_the_board_refuses_the_start(drive):
    """Every try to start, one a second, made the wheel watch forget what it had seen"""
    cart = PretendCart(drive=drive); cart.board.volts = 9.8; cart.board.bridge = [-1, 1]; cart.drive(4)
    assert cart.board.speed == [0, 0] and "left: wheel does not follow" in cart.words()


def test_a_start_that_the_board_refuses_is_tried_again_and_says_why():
    cart = PretendCart(); cart.board.volts = 9.0; cart.drive(3, .5)
    assert "not started: battery 9.0 V" in cart.words() and cart.spoke(2)
    cart.board.volts = 13.0; cart.drive(1.5); cart.drive(1, .5); assert cart.board.speed[0] > 1000


# ---- anything, any time
@pytest.mark.parametrize("seed", range(25))
def test_whatever_happens_a_turn_or_a_way_it_got_wrong_has_a_gap(seed):
    """Random restarts of the chip, holes, silent boards and clock jumps: between two stamps that a consumer takes as one drive (under 0.5 s), the
    change it reads is the true one."""
    r = random.Random(seed); cart = PretendCart(seed=seed).ready(); cart.pairs = 0
    for _ in range(25):
        cart.drive(r.uniform(.5, 3), r.uniform(-.2, .55), r.uniform(-.4, .4))
        what, v, w = r.choice(["restart", "hole", "mute", "clock", "late"]), r.uniform(0, .5), r.uniform(-.4, .4)
        if what in ("restart", "hole"):
            cart.imu_on = False; cart.drive(r.choice([0, .05, .1, .15, .2, .3, .8]), v, w); cart.imu_on = True
            if what == "restart": cart.chip_yaw = -cart.yaw
        elif what == "mute":
            cart.board.mute = True; cart.drive(r.choice([.05, .1, .3, .6]), v, w); cart.board.mute = False
            cart.drive(1); cart.w.reset(); cart.drive(.1)
        elif what == "clock": cart.clock += r.choice([-5, -.4, -.1, .1, .4, 5])
        else: cart.imu_late = r.choice([0, .03, .1])
    places = [p for _, p in cart.places]
    for a, b in zip(places, places[1:]):
        if not 0 < b.stamp - a.stamp < .5: assert abs(b.stamp - a.stamp) >= SHOW - 1e-3; continue
        (_, xa, ya, ha), (_, xb, yb, hb) = map(cart.truth_at, (a, b))
        assert abs(math.remainder((b.heading - a.heading) - (hb - ha), 2 * math.pi)) < .1
        assert abs(math.hypot(b.x - a.x, b.y - a.y) - math.hypot(xb - xa, yb - ya)) < .03
        cart.pairs += 1
    assert cart.pairs > 300
