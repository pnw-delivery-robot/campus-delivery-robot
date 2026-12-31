"""The curb sensors' program without ROS and without a sensor: made-up chips on a made-up bus. Everything is seeded."""
from __future__ import annotations

import math
import random
import struct
import sys
from pathlib import Path

import pytest
import yaml
from cart_sensors import tof_core as core
from cart_sensors import vl53l1x
from cart_sensors.reset_pins import REQUEST
from edge_at_an_angle import OUTWARD, worst
from fake_tof import OFFSET, PITCH, TURN, Z, Clock, FakeBus, FakeChip, FakePins, beam

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "cart_perception"))
from cart_perception import core as stop  # noqa: E402 - what the stop program makes of our two numbers

SEAT = Z, PITCH, OFFSET
SHOULD = core.expected(*SEAT)
FLAT = core.Flat("top", *SHOULD)


def rules(flat: core.Flat = FLAT) -> core.Rules:
    return core.Rules(core.Mount(flat, *SEAT))


class Rig:
    """Both sides on one bus, run in order of time, as the node does it"""

    def __init__(self, zones=("top", "bottom"), **chips):
        self.clock = Clock()
        self.chips = {side: chips.get(side) or FakeChip(i, per_pad=1.2) for i, side in enumerate(core.OWN)}
        self.bus = FakeBus(self.chips, self.clock, self.clock.sleep)
        door, pins = core.Door(), FakePins(self.chips, self.clock)
        self.sides = {s: core.Side(s, self.bus, pins, door, tuple(zones), self.clock) for s in core.OWN}
        self.next = {s: (0.0, side.run()) for s, side in self.sides.items()}

    def run(self, seconds: float) -> dict[str, list]:
        """What each side gave in the next so many seconds"""
        until = self.clock() + seconds
        for side in self.sides.values():
            side.rounds.clear()
        while (first := min(self.next, key=lambda s: self.next[s][0])) and self.next[first][0] < until:
            due, run = self.next[first]
            self.clock.sleep(due - self.clock())
            self.next[first] = self.clock() + next(run), run
        self.clock.sleep(until - self.clock())
        return {s: list(side.rounds) for s, side in self.sides.items()}


@pytest.fixture
def rig():
    r = Rig()
    r.run(1.5)
    return r


def spots(rounds: list) -> list[list[float | None]]:
    return [[e.distance for e in echoes] for _, echoes in rounds]


def test_the_made_up_cart_is_the_one_in_the_drawing():
    tof = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["sensors"]["tof"]
    assert (tof["poses"][0][2], tof["poses"][0][4], math.radians(tof["zone_offset_deg"])) == (Z, PITCH, OFFSET)
    assert [p[5] for p in tof["poses"]] == [TURN, -TURN]
    assert vl53l1x.FARTHEST == tof["range_max"]


def test_the_settings_and_the_zones_are_whole():
    assert len(vl53l1x.SETTINGS) == 0x87 - 0x2D + 1
    assert (vl53l1x.pad(7, 8), vl53l1x.pad(0, 0), vl53l1x.pad(8, 0), vl53l1x.pad(15, 15)) == (199, 128, 127, 0)      # corners of ST's table
    assert REQUEST.size == 592                         # what the kernel's gpio_v2_line_request measures


def test_flat_ground_comes_out_seventeen_times_a_second_on_both_sides(rig):
    got = rig.run(5.0)
    for rounds in got.values():
        assert 16 < len(rounds) / 5 < 22
        assert max(b[0] - a[0] for a, b in zip(rounds, rounds[1:])) < .08
        for near, far in spots(rounds):
            assert near == pytest.approx(SHOULD[0], abs=.02) and far == pytest.approx(SHOULD[1], abs=.02)


def test_the_first_reading_comes_within_a_second_and_a_bit_of_the_start():
    got = Rig().run(1.5)
    assert all(len(r) > 5 for r in got.values())


# ---- trouble: from the moment it begins nothing goes out for that side, and the other goes on
@pytest.mark.parametrize(("fault", "says", "within"), [
    ("dead", "does not answer", .07), ("mute", "does not measure", .25), ("frozen", "same numbers", .30), ("ready", "before it was asked", .07),
    ("ones", "", .07), ("zeros", "", .07), ("zone", "which way to look", .07)])
def test_a_sick_sensor_says_no_ground_then_goes_silent_and_the_other_side_goes_on(rig, fault, says, within):
    began = rig.clock()
    rig.chips["left"].faults.add(fault)
    got = rig.run(3.0)
    assert spots(got["left"])[-2:] == [[None, None]] * 2 and got["left"][-1][0] < began + within + .06
    assert says in rig.sides["left"].why
    assert len(got["right"]) > 45 and max(b[0] - a[0] for a, b in zip(got["right"], got["right"][1:])) < .2
    rig.chips["left"].faults.clear()
    assert len(rig.run(3.0)["left"]) > 20              # it comes back by itself


def test_one_failure_on_the_wires_costs_one_reading_and_no_stop(rig):
    whole, count = rig.bus._who, [0]

    def now_and_then(address, n):
        count[0] += 1
        if count[0] % 97 == 0:
            raise OSError(121, "Remote I/O error")
        return whole(address, n)
    rig.bus._who = now_and_then
    for rounds in rig.run(20.0).values():
        assert len(rounds) > 280 and not any(None in pair for pair in spots(rounds)) and max(b[0] - a[0] for a, b in zip(rounds, rounds[1:])) < .3


def test_a_computer_that_is_often_late_loses_rounds_but_never_calls_a_healthy_sensor_dead(rig):
    """Ten times a second everything stands still for 20 to 60 ms, wherever the program just is"""
    seeded, plain, sleep = random.Random(4), rig.clock.sleep, [rig.clock() + .1]

    def late(seconds):
        plain(seconds)
        if rig.clock() > sleep[0]:
            plain(seeded.uniform(.02, .06))
            sleep[0] = rig.clock() + seeded.expovariate(10)
    rig.clock.sleep = rig.bus.sleep = late
    off = []
    for side in rig.sides.values():
        side._off = lambda s=side: off.append(s.why)
    assert all(len(r) > 200 for r in rig.run(60.0).values()) and not off
    assert {side.why for side in rig.sides.values()} == {core.LATE}              # and if it stays silent the state says whose fault it is


def test_wires_that_hang_silence_both_and_both_come_back(rig):
    rig.bus.hangs = True
    assert all(spots(r) == [[None, None]] * 2 for r in rig.run(3.0).values())
    rig.bus.hangs = False
    assert all(len(r) > 20 for r in rig.run(3.0).values())


@pytest.mark.parametrize("register", sorted(vl53l1x.LIMITS))
def test_one_wrong_bit_in_the_chips_own_limits_is_found_at_the_start(register):
    """They say when the chip itself calls an answer good, and they hold until the next start: 0 for the least light would let through everything"""
    chip, clock = FakeChip(1), Clock()
    chip.address, bus = core.OWN["left"], FakeBus({"left": chip}, clock, clock.sleep)
    clock.sleep(1)
    mine = vl53l1x.Chip(bus, core.OWN["left"])
    mine.settle()
    mine.tune()
    store = chip._store
    chip._store = lambda at, value, now: store(at, value ^ (at == register), now)
    mine.settle()
    with pytest.raises(vl53l1x.Fault, match="settings"):
        mine.tune()


def test_no_light_is_no_ground_and_not_silence(rig):
    rig.chips["left"].faults.add("dark")
    assert all(s == [None, None] for s in spots(rig.run(1.0)["left"])[1:])
    assert rules().pair(0, rig.sides["left"].rounds[-1][1], 0) == core.Pair(0, math.inf, math.inf)


@pytest.mark.parametrize("at", [0.0, .006, .013, .021, .030, .041, .052])
def test_a_sensor_that_loses_power_for_a_moment_starts_anew(rig, at):
    """It is back at the first address, with the other one still at work"""
    rig.run(at)
    began = rig.clock()
    rig.chips["left"].reset(began)
    got = rig.run(4.0)
    late = [when for when, echoes in got["left"] if when > began + .1]
    assert late and late[0] - began > .5 and len(got["right"]) > 60
    assert {c.address for c in rig.chips.values()} == set(core.OWN.values())


@pytest.mark.parametrize("at", [i * .007 for i in range(12)])
def test_both_losing_power_at_once_never_share_an_address(rig, at):
    rig.run(at)
    for chip in rig.chips.values():
        chip.reset(rig.clock())
    rig.chips["right"].ground = lambda _: -.15         # so that a mix-up would show
    rig.run(3.5)
    got = rig.run(1.0)
    assert {rig.chips[s].address for s in core.OWN} == set(core.OWN.values()) and all(len(r) > 12 for r in got.values())
    assert all(s[0] < .5 for s in spots(got["left"])) and all(s[0] > .65 for s in spots(got["right"]))


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_loose_reset_wire_is_named_and_that_side_is_silent(side):
    rig = Rig(**{side: FakeChip(5)})
    rig.chips[side].faults.add("loose")
    rig.chips[side].on = True
    got = rig.run(6.0)
    assert not got[side] or not got["right" if side == "left" else "left"]
    assert any("reset wire is loose" in s.why for s in rig.sides.values())


def test_the_program_starts_anew_while_the_sensors_were_left_running(rig):
    door, pins = core.Door(), FakePins(rig.chips, rig.clock)
    rig.sides = {s: core.Side(s, rig.bus, pins, door, ("top", "bottom"), rig.clock) for s in core.OWN}
    rig.next = {s: (rig.clock(), side.run()) for s, side in rig.sides.items()}
    assert all(len(r) > 5 for r in rig.run(1.5).values())


@pytest.mark.parametrize("stood", [.02, .05, .1, .3, .7, 5.0])
def test_after_the_computer_stood_still_nothing_old_comes_out(rig, stood):
    """The ground falls away while nobody looks. Whatever moment it is, a pair never mixes before and after by more than its own time"""
    for i in range(30):
        rig.run(.0037)
        rig.clock.sleep(stood)
        edge = rig.clock()
        for chip in rig.chips.values():
            chip.ground = lambda _, low=-.15 * (i % 2): low
        for rounds in rig.run(.4).values():
            for when, echoes in rounds:
                assert edge - when < core.TOGETHER
                if when > edge:
                    assert echoes[0].distance == pytest.approx((Z + .15 * (i % 2)) / math.sin(PITCH + OFFSET), abs=.03)


def test_two_spots_with_a_long_pause_between_them_are_no_pair(rig):
    """The computer stands still in the middle of a call, after the near spot's answer was fetched and before the far one is asked for"""
    left, whole = rig.sides["left"], rig.sides["left"].chip.start

    def slow(zone):
        if zone == vl53l1x.ZONES["bottom"]:
            rig.clock.sleep(core.TOGETHER)
        whole(zone)
    left.chip.start = slow
    rig.run(.3)                                        # the round it was in
    assert not rig.run(2.0)["left"] and left.why == core.LATE


# ---- the flat floor
@pytest.mark.parametrize("turned", range(4))
@pytest.mark.parametrize("tilt", [-3, 0, 3])
def test_measuring_a_flat_floor_finds_how_the_board_sits(turned, tilt):
    chips = {s: FakeChip(i, turned, math.radians(tilt), per_pad=1.45) for i, s in enumerate(core.OWN)}
    rig = Rig(vl53l1x.ZONES, **chips)
    flat = core.judge([echoes for _, echoes in rig.run(10.0)["left"]], *SEAT)
    chip = chips["left"]
    down = {zone: looks(chip, zone) for zone in vl53l1x.ZONES}
    assert down[flat.zone] == max(down.values())
    assert flat.near == pytest.approx(beam(max(down.values()), lambda _: 0.0), abs=.004) and flat.far == pytest.approx(beam(min(down.values()), lambda _: 0.0), abs=.004)
    assert core.Flat.from_text(str(flat))[1:] == pytest.approx(flat[1:], abs=.001)


def looks(chip: FakeChip, zone: str) -> float:
    chip.zone, chip.size = vl53l1x.ZONES[zone]
    return chip.looks()


@pytest.mark.parametrize(("spoil", "says"), [
    (lambda c: c.faults.add("dark"), "came back"), (lambda c: setattr(c, "tilt", math.radians(12)), "does not fit"), (lambda c: setattr(c, "per_pad", 0.0), "fit|askew"),
    (lambda c: setattr(c, "ground", lambda _: -.12), "does not fit|came back")])
def test_a_floor_that_is_none_is_refused(spoil, says):
    rig = Rig(vl53l1x.ZONES)
    spoil(rig.chips["left"])
    with pytest.raises(ValueError, match=says):
        core.judge([echoes for _, echoes in rig.run(10.0)["left"]], *SEAT)


@pytest.mark.parametrize(("ground", "says"), [
    (lambda _: -.05, "lower than the wheels"), (lambda _: -.08, "lower than the wheels"), (lambda x: -x / 12 - .0125, "lower than the wheels"),
    (lambda x: 0.0 if x < .5 else -.05, "not flat"), (lambda x: 0.0 if x < .5 else -.07, "not flat")])
def test_a_floor_that_would_hide_an_edge_afterwards_is_refused(ground, says):
    """The cart stood before a kerb or at the top of a ramp. Taken for flat, a 10 cm edge would be seen 24 cm later or not at all"""
    rig = Rig(vl53l1x.ZONES)
    rig.chips["left"].ground = ground
    with pytest.raises(ValueError, match=says):
        core.judge([echoes for _, echoes in rig.run(10.0)["left"]], *SEAT)


@pytest.mark.parametrize(("sides", "shake", "says"), [((.533, .533), 0, ""), ((.47, .60), 0, "askew"), ((.533, .533), .04, "jump about")])
def test_a_board_turned_by_an_eighth_and_a_floor_that_moves_are_refused(sides, shake, says):
    rounds = [[echo(d + shake * (-1)**i) for d in (SHOULD[0], sides[0], SHOULD[1], sides[1])] for i in range(40)]
    if not says:
        assert core.judge(rounds, *SEAT).zone == "top"
        return
    with pytest.raises(ValueError, match=says):
        core.judge(rounds, *SEAT)


def test_how_well_a_spot_sees_is_counted():
    rounds = [[echo(None if i % 100 == 0 else .447 + .02 * (i % 2)), echo(.5), echo(.667), echo(.5)] for i in range(1000)]
    top, bottom = (core.sight(rounds, zone) for zone in ("top", "bottom"))
    assert top.lost == pytest.approx(.01) and top.tremble == pytest.approx(.01, abs=1e-4) and not top.enough and bottom.enough
    assert not core.sight([[echo(None)] * 4] * 20, "top").enough


@pytest.mark.parametrize(("lost", "tremble", "fall", "stops"), [(2 * core.LOST, .003, 0.0, (.6, 1.6)), (0.0, core.TREMBLE, 1 / 12, (0.0, .2)), (.02, .003, 0.0, (13, 21)), (0.0, .02, 1 / 12, (4, 12))])
def test_what_a_spot_may_lose_and_tremble_before_the_cart_stops_for_nothing(lost, tremble, fall, stops):
    """Stops for nothing in a trip of ten minutes, both sides, chance losses, through curb_detector's rules: level ground, or ten seconds of it on a legal ramp down.
    lost: share of the pairs"""
    rng, trips, bad, was = random.Random(4), 40, [], False
    down, count = (PITCH + OFFSET, PITCH - OFFSET), 0
    looks = trips * 600 * 18 * 2 // (60 if fall else 1)
    for _ in range(looks):
        near, far = (Z / (math.sin(a) - fall * math.cos(a)) + rng.gauss(0, tremble) for a in down)
        slope = None if rng.random() < lost else stop.tof_slope(near, far, Z, PITCH, OFFSET)
        bad = [*bad[-2:], stop.classify_slope(slope) == "drop"]
        count += (now := sum(bad) > 1) and not was
        was = now
    assert stops[0] <= count / trips <= stops[1]


@pytest.mark.parametrize("text", ["", "top", "top 0.4", "up 0.447 0.667", "top 0.667 0.447", "top nan 0.667", "top 0 0.667", "top 0.447 inf", "top 0.2 0.667", "top 0.590 0.882"])
def test_a_wrong_line_in_the_cart_file_is_refused(text):
    with pytest.raises((ValueError, ZeroDivisionError)):
        rules(core.Flat.from_text(text))


# ---- what the stop program makes of it
def verdict(pair: core.Pair) -> str:
    """curb_detector's own rules for one pair, without its median"""
    slope = stop.tof_slope(pair.near, pair.far, Z, PITCH, OFFSET)
    low = stop.tof_near_height(pair.near, Z, PITCH, OFFSET) < -.08 or pair.near < .10
    return "drop" if low else stop.classify_slope(slope)


def seen(ground, tilt=0.0, per_pad=1.2) -> core.Pair:
    """The pair from a sensor that sits a little off, after its flat floor was measured"""
    near, far = PITCH + tilt + math.radians(5 * per_pad), PITCH + tilt - math.radians(5 * per_pad)
    flat = core.Flat("top", beam(near, lambda _: 0.0), beam(far, lambda _: 0.0))
    echoes = [vl53l1x.Echo(r if r < vl53l1x.FARTHEST else None, b"") for r in (beam(a, ground) for a in (near, far))]
    return rules(flat).pair(0, echoes, 0)


OFF = [(t, p) for t in (-3, 0, 3) for p in (.9, 1.2, 1.6)]


@pytest.mark.parametrize(("tilt", "per_pad"), OFF)
def test_a_sensor_that_sits_a_little_off_still_tells_edge_from_ramp(tilt, per_pad):
    view = lambda ground: verdict(seen(ground, math.radians(tilt), per_pad))
    assert view(lambda _: 0.0) == "ok"
    for down in (1, -1):                               # a legal ramp, down and up, wherever it begins
        assert {view(lambda x, a=a, d=down: -d * max(0.0, x - a) / 12) for a in (.05, .2, .35, .5)} == {"ok"}
    for edge in (.10, .12, .15, .30, 1.0):             # an edge that is .05 to .30 m ahead: the near spot lies below it
        assert {view(lambda x, a=a, e=edge: 0.0 if x < a else -e) for a in (.05, .15, .25, .30)} == {"drop"}


def test_without_the_correction_the_same_sensor_would_miss_an_edge():
    """Why nobody drives before the flat floor was measured"""
    ground = lambda x: 0.0 if x < .1 else -.095
    raw = core.Pair(0, *(beam(PITCH + math.radians(3 + s * 6), ground) for s in (1, -1)))
    assert verdict(raw) == "ok" and verdict(seen(ground, math.radians(3))) == "drop"


def test_an_echo_of_the_pulse_before_looks_like_level_ground_only_from_beyond_four_metres():
    """Any lower ground from 9 cm to 8 m, any distance from which the chip may begin to count anew. ST reaches 1.19 m on grey and 3.08 m on white with a third fewer pads"""
    fooled = []
    for cm in range(9, 800):
        near, far = ((Z + cm / 100) / math.sin(PITCH + s * OFFSET) for s in (1, -1))
        for wrap in (2.2, 2.3, 2.4, 2.6, 2.8, 3.0, 3.1, 3.2):
            a, b = (r if r < wrap else r % wrap for r in (near, far))
            pair = core.Pair(0, *(r if r <= vl53l1x.FARTHEST else math.inf for r in (a, b)))
            if verdict(pair) != "drop" and stop.tof_near_height(pair.near, Z, PITCH, OFFSET) < core.RAISED:
                fooled.append((near, far))
    assert fooled and min(far for _, far in fooled) > 6.5 and min(near for near, _ in fooled) > 4.5


@pytest.mark.parametrize("drop", [.10, .12, .15])
def test_the_cart_stands_before_an_edge_it_meets_up_to_seventy_degrees_off_square(drop):
    assert min(worst(angle, drop) for angle in (0, 30, 45, 60, 70)) > .1
    assert worst(80, drop) < 0                         # nearly along the edge a tyre goes over before any sensor sees it: docs/curb-sensors.md
    assert min(worst(angle, drop, turn=OUTWARD) for angle in (0, 30, 45, 60, 70, 75, 80, 85, 87)) > .4      # turned outward none does


# ---- dirt
def echo(distance: float | None) -> vl53l1x.Echo:
    return vl53l1x.Echo(distance, b"")


@pytest.mark.parametrize("spot", [0, 1])
def test_dirt_that_reads_too_high_goes_silent_after_a_metre(spot):
    mine, dirty = rules(), list(SHOULD)
    dirty[spot] = .2
    out = [mine.pair(i / 20, [echo(d) for d in dirty], i * .0275) for i in range(60)]
    assert out[36] is not None and out[38] is None and "dirt" in mine.why
    assert mine.pair(9, [echo(d) for d in SHOULD], 2.0) and not mine.why


def test_dirt_that_lets_no_light_through_now_and_then_is_still_dirt():
    """One lost reading in five: curb_detector's median hides it, and it must not start our metre anew"""
    mine, seeded = rules(), random.Random(1)
    out = [mine.pair(i / 20, [echo(SHOULD[0]), echo(None if seeded.random() < .2 else .2)], i * .0275) for i in range(60)]
    assert None not in out[:36] and None in out[36:42]


def test_a_wall_while_the_cart_stands_or_turns_is_no_dirt():
    mine = rules()
    assert all(mine.pair(i / 20, [echo(.2), echo(.2)], .4) for i in range(2000))


def test_a_legal_ramp_up_is_no_dirt():
    mine, way = rules(), 0.0
    for i in range(300):
        way = i * .0275
        ground = lambda x, w=way: min(1.0, max(0.0, x + w - 1)) / 12       # one metre of ramp, then level again, the cart level all the time
        height = ground(-.15)
        pair = mine.pair(way, [echo(min(r, 1.3)) for r in (beam(PITCH + s * OFFSET, lambda x, h=height, g=ground: g(x) - h) for s in (1, -1))], way)
        assert pair, way


def test_impossible_numbers_from_the_chip_are_no_reading():
    chip = vl53l1x.Chip(None, 0x2A)
    for status, mm, good in ((9, 447, True), (19, 447, True), (9, 0, False), (9, -4, False), (9, 1400, False), (9, 32767, False), (4, 447, False), (6, 447, False), (0, 447, False), (31, 447, False)):
        raw = bytes([status]) + bytes(12) + struct.pack(">h", mm) + bytes(2)
        chip.read = lambda r, _n, raw=raw: raw if r == vl53l1x.RESULT else vl53l1x.ZONES["top"]
        chip.write = lambda *_: None
        assert (chip.take(vl53l1x.ZONES["top"]).distance is not None) == good, (status, mm)
