"""The tilt sensor's readings, from bytes to what may go out, with made-up chips. No hardware."""
import math
import os
import random
import time
from collections.abc import Callable

import pytest
from fake_bno import GREETING, Cart, Clock, Hub, attitude, rvc

from cart_sensors.imu_core import G, Gate, Reading, about, back, from_rpy, mounting, product, to_rpy, turn
from cart_sensors.imu_i2c import I2cReader
from cart_sensors.imu_rvc import Parser, RvcReader

LEVEL_POSE = [.05, 0.0, .215, 0.0, 0.0, 0.0]
# BNO08X data sheet v1.17, 1.2.5.2: counter 222, yaw 0.01, pitch -1.10, roll 20.85 degrees, acceleration -371, -20, 977 thousandths of g
EXAMPLE = bytes.fromhex("AAAA DE 0100 92FF 2508 8DFE ECFF D103 000000 E7")


def drive(readings, delay: float = .008, base=None):
    """Through a Gate, `delay` s after each was measured. Returns the gate, the times that something went out, and what"""
    gate, sent = Gate(base or mounting(LEVEL_POSE), readings[0].when), []
    for r in readings:
        good = gate.take(r, r.when + delay)
        if good:
            sent.append(good)
    return gate, sent


def ride(n: int, change: Callable[[int, Reading], Reading] = lambda i, r: r, moving: bool = True):
    cart = Cart(7, moving)
    return [change(i, cart.reading(i, 50.0)) for i in range(n)]


def gaps(sent) -> list[tuple[float, float]]:
    """(when it stopped, for how long) of every silence over 0.05 s"""
    return [(round(a.when, 2), round(b.when - a.when, 2)) for a, b in zip(sent, sent[1:]) if b.when - a.when > .05]


# ---- the serial message
def test_the_data_sheets_own_example_and_gravity_agree_on_which_way_pitch_and_roll_turn():
    (count, q, accel), = Parser(1).feed(EXAMPLE)
    assert count == 222
    assert accel == pytest.approx((-3.638, -.196, 9.581), abs=.001)
    want = attitude(math.radians(.01), math.radians(-1.10), math.radians(20.85))
    assert q == pytest.approx(want)
    gate = Gate(mounting(LEVEL_POSE), 0.0)
    assert math.dist(gate._up(Reading(0.0, 1, q, None, accel)), (0, 0, math.hypot(*accel))) < .1
    said_in_words = product(product(about(2, 0.0), about(1, math.radians(-1.10))), about(0, math.radians(20.85)))
    assert math.dist(gate._up(Reading(0.0, 1, said_in_words, None, accel)), (0, 0, math.hypot(*accel))) > 5


def test_the_makers_own_program_agrees_on_pitch_and_roll_and_not_on_the_way_yaw_counts():
    """euler.c of github.com/ceva-dsp/sh2, from orientation to the three angles. Until the bench nobody knows which way the chip's own yaw counts"""
    def euler_c(w, x, y, z):
        return (math.atan2(2 * x * y - 2 * w * z, 2 * w * w + 2 * y * y - 1), math.asin(2 * y * z + 2 * w * x),
                math.atan2(-2 * x * z + 2 * w * y, 2 * w * w + 2 * z * z - 1))
    angles = math.radians(30), math.radians(-1.1), math.radians(20.85)
    for way in (1, -1):
        (_, q, _), = Parser(way).feed(rvc(1, angles, (0, 0, G)))
        assert euler_c(*q) == pytest.approx((-way * angles[0], *angles[1:]), abs=1e-3)
        flat, = Parser(way).feed(rvc(1, (angles[0], 0, 0), (0, 0, G)))
        assert to_rpy(flat[1]) == pytest.approx((0, 0, way * angles[0]), abs=1e-3)


def test_the_serial_wire_is_refused_until_somebody_has_looked_which_way_yaw_counts():
    for way in (0, 2):
        with pytest.raises(ValueError, match="turn the board left by hand"):
            Parser(way)


def test_a_stream_cut_anywhere_gives_the_same_messages():
    cart = Cart(1)
    stream = b"".join(rvc(i, cart.angles(i / 100), cart.accel(i / 100)) for i in range(300))
    whole = Parser(1).feed(stream[5:])
    for size in (1, 7, 19, 64):
        p = Parser(1)
        assert [m for i in range(5, len(stream), size) for m in p.feed(stream[i:i + size])] == whole
    assert [m[0] for m in whole] == [i % 256 for i in range(1, 300)]


def test_broken_messages_are_left_out_and_the_next_one_counts():
    good = [rvc(i, (0, 0, 0), (0, 0, G)) for i in range(4)]
    spoiled = bytearray(good[1])
    spoiled[5] ^= 1
    p = Parser(1)
    assert [m[0] for m in p.feed(good[0] + bytes(spoiled) + good[2][:11] + good[3])] == [0, 3]
    assert p.bad > 0
    impossible = bytearray(rvc(5, (0, 0, 0), (0, 0, G)))
    impossible[3:5] = (30000).to_bytes(2, "little")            # 300 degrees of yaw, with a right sum
    impossible[18] = sum(impossible[2:18]) & 255
    assert p.feed(bytes(impossible)) == []


def test_noise_on_the_wire_hardly_ever_makes_a_message_and_never_an_error():
    noise = random.Random(3).randbytes(400_000)
    assert len(Parser(1).feed(noise)) <= 1
    assert not any(isinstance(m, tuple) for m in Parser(1).feed(bytes(1000) + b"\xff" * 1000 + b"\xaa" * 1000))


def test_the_chips_greeting_is_a_restart():
    message = rvc(0, (0, 0, 0), (0, 0, G))
    for size in (1, 13, 500):
        p, stream = Parser(1), message + GREETING + message
        said = [m for i in range(0, len(stream), size) for m in p.feed(stream[i:i + size])]
        assert [type(m) for m in said] == [tuple, str, str, tuple] or [type(m) for m in said] == [tuple, str, tuple]


# ---- what may go out
def test_a_normal_drive_goes_out_whole_after_the_first_silence():
    gate, sent = drive(ride(1000))
    assert sent[0].when - 50 == pytest.approx(.6, abs=.02)
    assert len(sent) == pytest.approx(940, abs=3)
    assert gate.why == ""


def test_standing_still_for_a_minute_goes_out_whole():
    """Orientation and turning rate repeat exactly; only the acceleration trembles, by one step of 0.001 g"""
    p, cart = Parser(1), Cart(5, moving=False)
    stream = b"".join(rvc(i, cart.angles(i / 100), cart.accel(i / 100)) for i in range(6000))
    readings = [Reading(50 + i / 100, c, q, None, a) for i, (c, q, a) in enumerate(p.feed(stream))]
    assert len({r.q for r in readings}) == 1
    _, sent = drive(readings)
    assert len(sent) == pytest.approx(5940, abs=3)


@pytest.mark.parametrize(("name", "change", "word"), [
    ("frozen message", lambda i, r: r if i < 300 else r._replace(count=ride(300)[299].count), "same reading"),
    ("not a number", lambda i, r: r if i < 300 else r._replace(q=(math.nan, 0, 0, 0)), "not a number"),
    ("not a number in the acceleration", lambda i, r: r if i < 300 else r._replace(accel=(0, math.inf, 0)), "not a number"),
    ("zeros", lambda i, r: r if i < 300 else r._replace(q=(0, 0, 0, 0)), "wrong length"),
    ("too long", lambda i, r: r if i < 300 else r._replace(q=tuple(1.1 * v for v in r.q)), "wrong length"),
    ("no gravity", lambda i, r: r if i < 300 else r._replace(accel=(0.0, 0.0, 0.0)), "gravity"),
])
def test_from_the_moment_it_goes_wrong_nothing_goes_out(name, change, word):
    gate, sent = drive(ride(600, change))
    assert sent[-1].when < 53.45, name                           # gravity is averaged; the others stop at once
    assert word in gate.why


def test_an_old_reading_or_one_from_the_future_stays_in():
    readings, gate = ride(200), Gate(mounting(LEVEL_POSE), 50.0)
    for r in readings[:100]:
        last = gate.take(r, r.when + .008)
    assert last
    assert gate.take(readings[100], readings[100].when + .06) is None
    assert "too old" in gate.why
    assert gate.take(readings[101], readings[101].when - .02) is None
    assert gate.take(readings[102], readings[102].when + .008)


def test_every_number_frozen_with_the_counter_running_stops_within_a_second_and_a_bit():
    stuck = ride(300)[299]
    gate, sent = drive(ride(900, lambda i, r: r if i < 300 else stuck._replace(when=r.when, count=r.count)))
    assert 53.9 < sent[-1].when < 54.05
    assert "again and again" in gate.why


def test_an_orientation_that_stands_while_the_gyro_turns_stops():
    stuck = ride(300)[299]
    gate, sent = drive(ride(900, lambda i, r: r._replace(gyro=(0, 0, .5 + i % 3 / 512), q=r.q if i < 300 else stuck.q)))
    assert 53.4 < sent[-1].when < 53.55
    assert "orientation does not" in gate.why
    still = ride(900, lambda i, r: r._replace(gyro=(0, 0, i % 3 / 512)), moving=False)
    assert len(drive(still)[1]) == pytest.approx(840, abs=3)


@pytest.mark.parametrize("away", [.094, .15, .24, .5, 3.0])
def test_a_restart_of_the_chip_is_a_gap_of_at_least_600_ms(away):
    """Its counter and its yaw begin at 0 again, `away` s after the last message"""
    first, missing = 330, round(away * 100)
    cart = Cart(9)
    before = [cart.reading(i, 50.0) for i in range(first)]
    after = [Reading(50 + (first + missing + i) / 100, i % 256, attitude(.005 * i, .03, -.02), None, cart.accel(0)) for i in range(300)]
    _, sent = drive(before + after)
    assert len(gaps(sent)) == 1
    assert gaps(sent)[0][1] >= .6


def test_a_restart_shows_in_the_counter_even_when_the_cart_points_where_it_began():
    still = lambda i, count: Reading(50 + i / 100, count % 256, attitude(0, 0, 0), None, (0, .01 * (i % 2), G))
    _, sent = drive([still(i, i) for i in range(330)] + [still(i, i - 340) for i in range(340, 600)])
    assert gaps(sent)[0][1] >= .6


def test_a_short_loss_without_a_restart_goes_on_at_once():
    _, sent = drive([r for i, r in enumerate(ride(600)) if not 300 <= i < 312 and i % 17])
    assert gaps(sent) == [(pytest.approx(52.99, abs=.02), pytest.approx(.13, abs=.021))]


def test_a_turn_that_no_cart_can_make_is_a_restart_and_a_hard_push_is_not():
    turned = lambda by: ride(600, lambda i, r: r if i < 300 else r._replace(q=product(about(2, by), r.q)))
    assert gaps(drive(turned(math.radians(20)))[1])[0][1] >= .6
    push = [(.02 * min(max(i - 300, 0), 20)) for i in range(600)]        # 23 degrees in 0.2 s, 2 rad/s
    assert gaps(drive(ride(600, lambda i, r: r._replace(q=product(r.q, about(1, push[i])), accel=None)))[1]) == []


def test_bumps_do_not_stop_it():
    """A lip: 3 g up and down for 0.05 s, every second"""
    hit = lambda i, r: r._replace(accel=(r.accel[0], r.accel[1], r.accel[2] + 30 * (-1)**i)) if i % 100 < 5 else r
    _, sent = drive(ride(1000, hit))
    assert gaps(sent) == []


@pytest.mark.parametrize("shake", [10, 20, 40])
def test_a_rough_walk_does_not_stop_it(shake):
    """Shaken up and down 13 times a second. What is cut off must be cut off both ways, or gravity seems to shrink"""
    rough = lambda i, r: r._replace(accel=(*r.accel[:2], r.accel[2] + shake * math.sin(2 * math.pi * 13 * i / 100)))
    assert gaps(drive(ride(1000, rough))[1]) == []


@pytest.mark.parametrize("way", [(180, 0, 0), (0, 180, 0), (90, 0, 0), (0, -60, 0)])
def test_a_board_that_sits_upside_down_or_a_cart_that_lies_on_its_side_is_silent(way):
    """Gravity and orientation agree with each other then, so that rule sees nothing"""
    seen, noise = from_rpy(*map(math.radians, way)), random.Random(4)
    flat = turn(back(seen), (0, 0, G))
    readings = [Reading(50 + i / 100, i % 256, seen, None, tuple(v + noise.gauss(0, .01) for v in flat)) for i in range(300)]
    gate, sent = drive(readings)
    assert sent == []
    assert "leans over 45 degrees" in gate.why
    assert len(drive(readings, base=mounting(LEVEL_POSE, [math.radians(v) for v in way]))[1]) > 200      # chip_deg says so: all is well


# ---- axes and the tilt zero
def test_a_chip_mounted_any_way_round_gives_the_carts_own_angles():
    want = from_rpy(math.radians(3), math.radians(-5), 1.0)
    for chip in ((0, 0, 0), (0, 0, 90), (180, 0, 0), (0, 0, -90), (10, 20, 30)):
        rad = [math.radians(v) for v in chip]
        seen = product(want, from_rpy(*rad))                    # what the chip says of itself
        gate = Gate(mounting(LEVEL_POSE, rad), 0.0)
        r = gate._on_the_cart(Reading(0.0, 0, seen, None, None))
        assert to_rpy(r.q) == pytest.approx((math.radians(3), math.radians(-5), 1.0), abs=1e-9)
        felt = turn(back(from_rpy(*rad)), (.1, .2, .5))         # turning and pushed in the cart's axes, told in the chip's
        r = gate._on_the_cart(Reading(0.0, 0, seen, felt, felt))
        assert r.gyro == pytest.approx((.1, .2, .5))
        assert r.accel == pytest.approx((.1, .2, .5))


def test_after_measuring_the_level_a_flat_floor_is_flat_whichever_way_the_cart_stands():
    crooked = from_rpy(math.radians(1.5), math.radians(-2.0), 0.0)
    for yaw in (0.0, 2.0, -3.0):
        seen = product(about(2, yaw), crooked)
        level = to_rpy(seen)[:2]
        gate = Gate(mounting(LEVEL_POSE, level=level), 0.0)
        r = gate._on_the_cart(Reading(0.0, 0, seen, (0, 0, 0), (0, 0, 0)))
        assert to_rpy(r.q) == pytest.approx((0, 0, yaw), abs=1e-9)
        up_the_ramp = product(product(about(2, yaw), about(1, -.083)), crooked)
        assert to_rpy(gate._on_the_cart(r._replace(q=up_the_ramp)).q)[1] == pytest.approx(-.083, abs=1e-9)


def test_a_level_over_five_degrees_is_refused():
    with pytest.raises(ValueError, match="over 5 degrees"):
        mounting(LEVEL_POSE, level=(math.radians(5.1), 0.0))
    with pytest.raises(ValueError, match="not a number"):
        mounting(LEVEL_POSE, level=(math.nan, 0.0))
    mounting(LEVEL_POSE, level=(0.0, math.radians(-4.9)))


# ---- the serial port
@pytest.fixture
def wire():
    chip, program = os.openpty()
    reader = RvcReader(os.ttyname(program), 1)
    os.close(program)
    yield chip, reader
    reader.close()


def messages(first: int, n: int) -> bytes:
    return b"".join(rvc(i, (.01 * i, 0, 0), (0, 0, G)) for i in range(first, first + n))


def test_waiting_messages_are_dated_back_from_the_last(wire):
    chip, reader = wire
    os.write(chip, messages(0, 5))
    got = reader.read()
    now = time.monotonic()
    assert [r.count for r in got] == [0, 1, 2, 3, 4]
    assert now - got[-1].when == pytest.approx(.008, abs=.005)
    assert got[-1].when - got[0].when == pytest.approx(.04)


def test_after_the_computer_stood_still_nothing_old_comes_out(wire):
    chip, reader = wire
    os.write(chip, messages(0, 1))
    assert len(reader.read()) == 1
    os.write(chip, messages(1, 50))
    time.sleep(.5)
    assert reader.read() == []
    os.write(chip, messages(51, 1))
    assert [r.count for r in reader.read()] == [51]


def test_after_a_long_stand_the_whole_store_is_thrown_away(wire):
    """More waits than one look takes: the rest would come out next time, seconds old and dated as new"""
    chip, reader = wire
    for first in range(0, 600, 100):
        os.write(chip, messages(first, 100))
    time.sleep(.15)
    assert reader.read() == []
    assert reader.read() == []
    os.write(chip, messages(601, 1))
    assert [r.count for r in reader.read()] == [601 % 256]


def test_a_quiet_wire_waits_little_and_a_pulled_one_is_an_error(wire):
    chip, reader = wire
    began = time.monotonic()
    assert reader.read() == []
    assert time.monotonic() - began < .1
    os.close(chip)
    with pytest.raises(OSError):
        reader.read()
    os.openpty()                                               # takes the number that the fixture closes


# ---- I2C
@pytest.fixture(params=[True, False], ids=["stretches", "says nothing"])
def bus(request):
    clock = Clock()
    hub = Hub(Cart(11), clock, clock.sleep, stretches=request.param)
    return clock, hub, I2cReader(hub, clock, clock.sleep)


def listen(clock, reader, seconds: float, gate: Gate):
    sent, until = [], clock() + seconds
    while clock() < until:
        for item in reader.read():
            if isinstance(item, str):
                gate.restart(item, clock())
            elif good := gate.take(item, clock()):
                sent.append(good)
    return sent


@pytest.mark.parametrize("speed", [100000, 400000])
def test_over_i2c_everything_arrives_fresh(bus, speed):
    clock, hub, reader = bus
    hub.speed = speed
    sent = listen(clock, reader, 5.0, Gate(mounting(LEVEL_POSE), clock()))
    assert len(sent) == pytest.approx(436, abs=8)
    assert gaps(sent) == []
    for r in sent[::20]:
        assert to_rpy(r.q)[2] == pytest.approx(math.remainder(.5 * (r.when + .0066), 2 * math.pi), abs=.006)
        assert r.gyro == pytest.approx((0, 0, .5), abs=.03)
    assert hub.held < 5.0 * (.45 if hub.stretches else .01)     # the curb sensors have the bus for the rest


def test_over_i2c_a_restart_is_a_gap_and_the_reports_are_ordered_again(bus):
    clock, hub, reader = bus
    gate = Gate(mounting(LEVEL_POSE), clock())
    listen(clock, reader, 2.0, gate)
    hub.reset()
    sent = listen(clock, reader, 2.0, gate)
    assert sent[0].when - clock() + 2.0 >= .59
    assert hub.wanted == {1, 2, 8}


def test_over_i2c_after_a_stall_only_new_readings_come_out(bus):
    clock, _, reader = bus
    gate = Gate(mounting(LEVEL_POSE), clock())
    listen(clock, reader, 2.0, gate)
    clock.sleep(.2)
    back_at, got = clock(), []
    while clock() < back_at + .3:
        got += [(r, clock()) for r in reader.read()]
    assert got
    for r, now in got:
        assert now - r.when < .02
        assert to_rpy(r.q)[2] == pytest.approx(math.remainder(.5 * r.when, 2 * math.pi), abs=.01)


def test_over_i2c_half_parcels_give_nothing_and_a_dead_chip_is_an_error(bus):
    clock, hub, reader = bus
    gate = Gate(mounting(LEVEL_POSE), clock())
    listen(clock, reader, 2.0, gate)
    hub.half = True
    assert listen(clock, reader, 1.0, gate) == []
    assert reader.bad > 50
    hub.half, hub.dead = False, True
    with pytest.raises(OSError):
        listen(clock, reader, 1.0, gate)


def test_over_i2c_a_single_failed_question_is_not_the_end(bus):
    clock, hub, reader = bus
    gate, real, asked = Gate(mounting(LEVEL_POSE), clock()), hub.read, [0]

    def now_and_then(n):
        asked[0] += 1
        if asked[0] % 40 == 0:
            raise OSError(121, "Remote I/O error")
        return real(n)
    hub.read = now_and_then
    assert gaps(listen(clock, reader, 5.0, gate)) == []


def test_over_i2c_a_bus_of_ones_is_an_error(bus):
    _, hub, reader = bus
    hub.read = lambda n: b"\xff" * n
    with pytest.raises(OSError, match="only ones"):
        for _ in range(9):
            reader.read()
