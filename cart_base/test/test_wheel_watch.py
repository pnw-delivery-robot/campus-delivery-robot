"""WheelWatch on wheel signals recorded in a simulator (MuJoCo, 20 Hz, no check acting), then the whole chain down to the stop loop.
recorded_wheels.json.gz: per row t (ms), battery (0.01 V), then for the left and the right wheel: command and encoder speed (mm/s), signed
current (0.01 A), duty (0.001). Healthy pieces come from trips that ended well, around the moment the wheel was furthest from its command."""
import gzip
import json
import random
from pathlib import Path

import pytest
from cart_perception.core import WheelFault
from cart_base.heartbeat import Heartbeat
from cart_base.roboclaw_core import Config, Driver
from cart_base.wheel_watch import WheelWatch
from conftest import CART
from fake_roboclaw import FakeRoboClaw
from test_heartbeat import Loop

PIECES = json.loads(gzip.decompress((Path(__file__).parent / "recorded_wheels.json.gz").read_bytes()))


def caught(piece, rule=WheelWatch, sensor=""):
    """Seconds from the fault (0 = start of the piece) to the first alarm of either wheel, None = never."""
    rng, f, first = random.Random(piece["seed"]), piece["fault"], None
    for w in (0, 1):
        watch, held = rule(), None
        gain, zero = rng.uniform(0.9, 1.1), rng.uniform(-0.1, 0.1)                      # what the current reading may be off, assumed
        for row in piece["rows"]:
            t, volts, (cmd, v, a, duty) = row[0] / 1000, row[1] / 100, row[2 + 4 * w:6 + 4 * w]
            amps = round(a / 100 * gain + zero + rng.gauss(0, 0.2), 2)
            if sensor and f and w == f["wheel"] and row[0] >= f["at_ms"]:
                held = (0.0 if sensor == "zero" else amps) if held is None else held
                amps = held
            extra = () if rule is WheelFault else (amps, duty / 1000, volts)
            if watch.update(cmd / 1000, v / 1000, t, *extra):
                since = t - (f["at_ms"] if f else piece["rows"][0][0]) / 1000
                first = since if first is None else min(first, since)
                break
    return first


def of(*kinds):
    return [p for p in PIECES if p["kind"] in kinds]


def test_no_false_alarm_in_pushes_gusts_climbs_and_lips():
    healthy = of("push", "gust", "climb", "lip", "trip")
    assert max(p["push_N"] for p in healthy) > 140 and max(p["gust"] for p in healthy) > 20 and max(p["climb"] for p in healthy) > 0.075 and max(p["lip_mm"] for p in healthy) > 20
    assert [p["seed"] for p in healthy if caught(p) is not None] == []
    assert any(caught(p, WheelFault) is not None for p in healthy), "the older rule alone does alarm here, so the pieces are not too easy"


@pytest.mark.parametrize("sensor", ["", "zero", "last"])
@pytest.mark.parametrize("kind,share", [("rev", 1.0), ("dead", 1.0), ("still", 1.0), ("run", 0.7)])
def test_faults_are_caught(kind, share, sensor):
    """rev: encoder reversed. dead: encoder frozen. run: shorted transistor while driving, still: the same at rest. sensor: current reading stuck as well."""
    d = [caught(p, sensor=sensor) for p in of(kind)]
    quick = sum(x is not None and 0 <= x <= 0.35 for x in d)
    assert quick >= share * len(d), d


def test_a_shorted_transistor_is_only_late_while_full_voltage_is_asked_anyway():
    for p in of("run"):
        t = caught(p)
        if t is None or t > 0.35:
            w = p["fault"]["wheel"]
            duties = [r[5 + 4 * w] / 1000 * p["fault"]["duty"] for r in p["rows"] if p["fault"]["at_ms"] <= r[0] <= p["fault"]["at_ms"] + 350]
            assert max(duties) > 0.9, p["seed"]


def test_without_current_and_duty_it_is_the_older_rule():
    for p in PIECES:
        new, old = WheelWatch(), WheelFault()
        for r in p["rows"]:
            now = r[2] / 1000, r[3] / 1000, r[0] / 1000
            assert bool(new.update(*now)) == old.update(*now)


def test_a_healthy_wheel_with_a_frozen_current_sensor():
    w = WheelWatch(); r = [w.update(0.5, 0.5, k * 0.05, 0.9, 0.62, 13.0) for k in range(45)]
    assert "frozen" in r[-1] and not r[15]


@pytest.mark.parametrize("way", [1, -1])
def test_an_encoder_that_skips_a_third_of_its_counts_and_a_healthy_one(way):
    for share, stops in ((.67, True), (1.0, False), (1.15, False)):         # 1.15: a motor that makes less volts than the maker says
        w = WheelWatch()
        r = [w.update(way * .4, way * .4 * share, k * .05, way * (1.5 + k % 2 / 50), way * (1.5 * 1.3 + 13.9 * .4) / 13.0, 13.0) for k in range(80)]
        assert ("skips" in r[-1]) == stops and not r[10], (share, r[-1])


def test_one_missing_reading_does_not_end_the_excuse_of_a_push():
    w = WheelWatch(); v = 0.75     # 0.25 m/s too fast, the motor brakes
    for k in range(40):
        w.update(0.5, 0.5, k * 0.05, 1.0 + k % 2 / 50, 0.63, 13.0)
    for k in range(40, 70):
        assert not w.update(0.5, v if k > 41 else 0.6, k * 0.05, None if k == 60 else -2.0 - k % 2 / 50, (-2.0 * 1.3 + 13.9 * (v if k > 41 else 0.6)) / 13.0, 13.0), k
    w = WheelWatch(); r = [w.update(0.5, 0.75, k * 0.05, float("nan"), 0.6, 13.0) for k in range(40)]
    assert r[-1], "NaN is no reading: the older rule is left"


# ---- the whole chain: motors -> driver -> heartbeat -> stop loop
def chain(break_it, v=0.55, rest=False):
    """Returns (s from the fault to the last pulse, driver state, still running?, commands sent after the fault)."""
    f, loop, beat = FakeRoboClaw(), Loop(), Heartbeat()
    d = Driver(f, Config.from_params(CART))
    f.status = 1
    d.start()

    def turn(speed):
        d.command(speed, 0, f.now)
        s = d.tick(f.now)
        loop.go_once(beat, s.beat_ok)
        f.status = 0 if loop.running else 1
        f.step(0.05)
        return s
    for _ in range(160):
        turn(0)
    loop.green = True
    for _ in range(6):
        turn(0)
    loop.green = False
    assert d.reset() == []
    for _ in range(40):
        s = turn(0 if rest else v)
    assert beat.state == "running" and loop.running and not s.fault
    break_it(f)
    t0, stopped = f.now, None
    f.log.clear()
    for _ in range(30):
        s = turn(0 if rest else v)
        if stopped is None and not s.beat_ok:
            stopped = f.now - 0.05 - t0
    return stopped, s, loop.running, f.log


def reverse(f): f.enc_reversed[0], f.bridge[0] = True, -1
def freeze(f): f.enc_dead[0], f.bridge[0] = True, -1
def short(f): f.bridge[0] = "short"
def short_and_zero(f): f.bridge[0], f.stuck_amps[0] = "short", 0.0
def short_and_last(f): f.bridge[0], f.stuck_amps[0] = "short", 0.6


@pytest.mark.parametrize("break_it,rest", [(reverse, False), (freeze, False), (short, False), (short, True), (short_and_zero, False), (short_and_last, True)])
def test_the_pulses_stop_the_loop_opens_and_stays_open(break_it, rest):
    stopped, s, running, _ = chain(break_it, rest=rest)
    assert stopped is not None and stopped <= 0.35 + 1e-9
    assert s.fault.startswith("left") and not s.beat_ok and not running


def test_after_a_wheel_fault_it_sends_duty_zero_not_speed_zero():
    _, _, _, log = chain(reverse)
    sent = [c for _, c, _ in log if c in (34, 40)]
    assert 34 in sent and 40 not in sent[sent.index(34):]
