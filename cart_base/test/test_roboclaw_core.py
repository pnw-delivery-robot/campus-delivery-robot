"""The driver against a fake RoboClaw that behaves as WE read the manual. A pass says nothing about the real one."""
import math
import random

import pytest
from cart_base.roboclaw_core import Config, Driver, crc16
from conftest import CART
from fake_roboclaw import FakeRoboClaw


def cart(**k):
    f = FakeRoboClaw(**k); return f, Driver(f, Config.from_params(CART))

def run(f, d, secs, v=None, w=0.0, before=None):
    s = None
    for _ in range(round(secs / 0.05)):
        t = f.now
        if before: before(t)
        if v is not None: d.command(v, w, t)
        s = d.tick(t); f.step(0.05)
    return s

def moving(f): return max(map(abs, f.speed)) / 3305      # m/s

def test_the_top_speed_comes_from_the_params_and_has_no_default():
    with pytest.raises(TypeError): Config()
    c = Config.from_params(CART); d = CART["drivetrain"]
    assert (c.v_max, c.track, c.radius, c.decel) == (d["max_speed"], d["track_width"], CART["wheel"]["radius"], d["max_decel"])
    f, dr = cart(); dr.start(); run(f, dr, 3, 5.0); assert moving(f) == pytest.approx(c.v_max, abs=.02)      # asked for 5 m/s

def test_crc_known_value(): assert crc16(b"123456789") == 0x31C3          # CRC-16/XMODEM check value

def test_start_sets_and_reads_back():
    f, d = cart(); assert d.start() == [] and f.timeout == 3 and f.limit == [600, 600]

@pytest.mark.parametrize("cmd", [14, 133, 134])
def test_refuses_when_a_setting_does_not_stick(cmd):
    f, d = cart(); f.ignore = {cmd}; assert d.start(); assert run(f, d, 1, .5).target == (0, 0) and moving(f) == 0

@pytest.mark.parametrize("n,bit", [(4, 0x1), (2, 0x4)])
def test_estop_bit_in_both_status_formats(n, bit):
    f, d = cart(status_bytes=n); assert d.start() == []
    run(f, d, 2, .5); f.status = bit; s = run(f, d, 1, .5)
    assert "E-stop" in s.fault and not s.ready and s.beat_ok and moving(f) == 0
    f.status = 0; assert run(f, d, 1, .5).fault and moving(f) == 0            # does not restart by itself
    assert d.reset() == []; run(f, d, 2, .5); assert moving(f) > .4

def test_drives_and_odometry():
    f, d = cart(); d.start(); s = run(f, d, 10, .5)
    assert s.odom[0] == pytest.approx(sum(f.enc) / 2 / d.per_m, abs=.03) and abs(s.odom[1]) < 1e-6 and not s.fault
    s = run(f, d, math.pi / .4, 0, .4); assert abs(abs(s.odom[2]) - math.pi) < .1 and not s.fault

def test_encoder_wraps():
    f, d = cart(); f.enc = [2 ** 32 - 200, 2 ** 31 - 200]; d.start(); s = run(f, d, 4, .5)
    assert not s.fault and s.odom[0] > 1.5

@pytest.mark.parametrize("v,w", [(float("nan"), 0), (.5, float("inf")), (None, 0)])
def test_nonsense_command_is_a_stop(v, w):
    f, d = cart(); d.start(); run(f, d, 2, .5)
    d.command(v, w, f.now); run(f, d, 1); assert moving(f) == 0

def test_silent_commander_stops():
    f, d = cart(); d.start(); run(f, d, 2, .5); s = run(f, d, .7); assert moving(f) == 0 and not s.fault

def test_driver_process_dies_hardware_timeout():
    f, d = cart(); d.start(); run(f, d, 2, .5)
    for _ in range(14): f.step(.05)
    assert f.timed_out and moving(f) == 0

def test_stop_command_is_sent_first_even_when_reads_fail():
    f, d = cart(); d.start(); run(f, d, 2, .5); f.log.clear(); d.link.read = lambda *a: None; d.link.read_status = lambda: None
    run(f, d, 1, .5); sent = [p for _, c, p in f.log if c == 40]
    assert d.fault and len(sent) == 20 and sent[-1][4:] == bytes(8) and moving(f) == 0

@pytest.mark.parametrize("kind", ["unplugged", "mute", "no_ack"])
def test_link_lost(kind):
    f, d = cart(); d.start(); run(f, d, 2, .5); setattr(f, kind, True); s = run(f, d, .2, .5)
    assert s.fault and not s.ready and not s.beat_ok; run(f, d, .8, .5); assert moving(f) == 0
    setattr(f, kind, False); f.log.clear(); run(f, d, 1, .5); assert moving(f) == 0 and any(c == 40 for _, c, _ in f.log)

def test_a_few_damaged_packets_do_not_stop_it():
    f, d = cart(); d.start(); f.rng, f.corrupt = random.Random(1), .003; s = run(f, d, 400, .5); assert not s.fault

@pytest.mark.parametrize("bit", [0x2, 0x8, 0x20, 0x40, 0x80, 0x100, 0x4000, 0x8000])
def test_roboclaw_errors_latch(bit):
    f, d = cart(); d.start(); run(f, d, 1, .5); f.status = bit; s = run(f, d, .1, .5); assert s.fault and not s.ready and not s.beat_ok

def test_restart_that_loses_the_timeout_is_seen():
    f, d = cart(); d.start(); run(f, d, 2, .5); f.power_cycle(); s = run(f, d, 1.2, .5); assert "timeout" in s.fault
    f, d = cart(); d.start(); d.save_settings(); f.power_cycle(); assert f.timeout == 3

@pytest.mark.parametrize("volts", [9.5, 15.9])
def test_battery_window(volts):
    f, d = cart(); d.start(); run(f, d, 1, .5); f.volts = volts; assert "battery" in run(f, d, .1, .5).fault

def test_dead_motor_at_speed_and_turning_slowly():
    for v, w in ((.5, 0), (0, .4)):
        f, d = cart(); d.start(); f.dead[0] = True; s = run(f, d, 2.5, v, w); assert "left" in s.fault and moving(f) == 0

def test_encoder_unplugged():
    f, d = cart(); d.start(); run(f, d, 2, .5); f.enc_dead[1] = True; assert "right" in run(f, d, 1, .5).fault

def test_brake_clamped_says_so():
    f, d = cart(); d.start(); f.dead[0] = True; f.amps[0] = 5.0; assert "brake" in run(f, d, 2.5, .1).fault

def test_steering_before_speed_at_the_limit():
    f, d = cart(); d.start(); run(f, d, 2, .55, .3); f.amps = [1.0, 5.8]; s = run(f, d, 1, .55, .3)
    assert s.slowed and (s.target[1] - s.target[0]) / .482 == pytest.approx(.3) and sum(s.target) / 2 < .2 and not s.fault

def test_healthy_trips_do_not_trip_the_wheel_watch():
    r = random.Random(2)
    for _ in range(20):
        f, d = cart(); d.start()
        for _ in range(20):
            f.amps = [r.uniform(.3, 5.9), r.uniform(.3, 5.9)]; f.volts = r.uniform(11.5, 14)
            s = run(f, d, r.uniform(.3, 3), r.uniform(-.2, .6), r.uniform(-.4, .4)); assert not s.fault

def test_tick_gap_is_a_stop_not_a_jump():
    f, d = cart(); d.start(); run(f, d, 2, .5)
    for _ in range(20): f.step(.05)
    d.command(.5, 0, f.now); assert abs(d.tick(f.now).target[0]) < .5

def test_no_restart_after_stop_until_brakes_may_clamp():
    f, d = cart(); d.start(); run(f, d, 2, .5); s = run(f, d, 1.5); assert s.standstill

@pytest.mark.parametrize("feeds", [True, False])
def test_reads_that_feed_the_timeout_do_not_matter(feeds):
    """Unknown on the real unit. The driver never reads without sending a speed first, so both kinds stop."""
    f, d = cart(reads_feed_timeout=feeds); d.start(); run(f, d, 2, .5); run(f, d, .7); assert moving(f) == 0

def test_wild_encoder_counts():
    f, d = cart(); d.start(); run(f, d, 2, .5); r = random.Random(3)
    def wild(_t): f.enc[0] += r.choice((-1, 1)) * 5000
    s = run(f, d, .5, .5, before=wild); assert "encoder" in s.fault and abs(s.odom[0]) < 2

def test_beats_before_start_so_that_the_loop_can_close_at_all():
    """Before the green button the RoboClaw's E-stop input is active, so start() refuses. The heartbeat must not wait for start()."""
    f, d = cart(); f.status = 0x1; assert any("E-stop" in w for w in d.start())
    s = run(f, d, .5); assert s.beat_ok and not s.ready
    f.mute = True; assert not run(f, d, .3).beat_ok
    f.mute, f.status = False, 0; assert d.start() == [] and run(f, d, 1, .5).ready

def test_one_lost_current_reading_does_not_lift_the_limit():
    f, d = cart(); d.start(); run(f, d, 2, .55); f.amps = [5.9, 5.9]; run(f, d, 1, .55); room = d.v_room; assert room < .3
    read = d.link.read; d.link.read = lambda cmd, n: None if cmd == 49 else read(cmd, n)
    run(f, d, .05, .55); assert d.v_room == room

def green(d, f):
    """The loop closes: the E-stop input goes quiet, nobody has called reset() yet."""
    f.status = 0x1; run(f, d, .5); f.status = 0

@pytest.mark.parametrize("started", [False, True])
@pytest.mark.parametrize("wrong", ["short", -1])
def test_runaway_between_the_green_button_and_reset_is_seen(started, wrong):
    f, d = cart()
    if started: assert d.start() == []; run(f, d, 1, .3)
    green(d, f); assert run(f, d, 1).beat_ok
    f.bridge[0] = wrong; f.enc_reversed[0] = wrong == -1; f.speed[0] = 300; s = run(f, d, .5)
    assert "current" in s.fault and not s.beat_ok
    f.bridge[0], f.enc_reversed[0] = 1, False; run(f, d, 2); assert d.start() and not run(f, d, 1).beat_ok        # only a person clears it
    assert d.reset() == [] and run(f, d, 1, .3).ready

def test_pushed_by_hand_while_the_loop_is_open_is_no_wheel_fault():
    f, d = cart(); d.start(); run(f, d, 1, .3); f.status = 0x1; f.step = lambda dt: (setattr(f, "now", f.now + dt), f.enc.__setitem__(0, f.enc[0] + 60))
    s = run(f, d, 3); assert "E-stop" in s.fault and s.beat_ok

def test_a_check_that_crashes_stops_the_cart():
    f, d = cart(); d.start(); run(f, d, 2, .5); d.watch[1].update = lambda *a: 1 / 0
    s = run(f, d, 1, .5); assert "check itself" in s.fault and not s.beat_ok and moving(f) == 0

def test_a_port_error_that_is_no_oserror_is_a_lost_link():
    """pyserial's flush raises termios.error when the cable is pulled."""
    f, d = cart(); d.start(); run(f, d, 2, .5)
    def gone(): raise RuntimeError("Input/output error")
    f.flush_input = gone; assert not run(f, d, .2, .5).beat_ok

def test_a_dead_wheel_whose_encoder_trembles_by_one_count_is_seen():
    f, d = cart(); d.start(); f.dead[0] = True
    def tremble(t): f.enc[0] = round(t / .05) % 2
    assert "stands still" in run(f, d, 2, .1, before=tremble).fault


def test_a_board_that_takes_no_more_speeds_is_left_alone_so_that_its_own_timeout_strikes():
    """Reads may keep it awake (nobody knows): it held 0.5 m/s for good while every tick asked for its counts"""
    f, d = cart(); d.start(); run(f, d, 2, .5); write = f.write
    f.write = lambda b: setattr(f, "out", b"") if b[1] in (34, 40) else write(b)
    s = run(f, d, 1, .5); assert "link" in s.fault and moving(f) == 0
