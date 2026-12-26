import math
import types

import pytest

from cart_perception import core


def test_two_legs_are_one_cluster_and_a_wall_is_structure():
    # a person (two legs 0.2 m apart) 2 m ahead, a 5 m wall 6 m ahead on the left
    pts = []
    for i, y in enumerate([0.12, 0.08, -0.08, -0.12]):
        pts.append((2.0, y, i))
    for k in range(40):
        pts.append((6.0, 1.0 + k * 0.12, 10 + k))
    clusters = core.segment(pts, gap=0.35)
    obs, structure = core.split_obstacles(clusters)
    assert len(obs) == 1 and abs(obs[0].x - 2.0) < 1e-6
    assert len(structure) == 1


def test_tracker_follows_a_walker_and_estimates_speed():
    tr = core.Tracker()
    out = []
    for k in range(20):
        t = k * 0.1
        out = tr.update([(1.0 + 1.2 * t, 0.5, 0.3)], t)
    assert len(out) == 1
    assert abs(out[0].vx - 1.2) < 0.15 and out[0].id == 1


def _fan(z, pitch, ground, n=19, fov=math.radians(27)):
    """What the simulated VL53L1X sends: ranges of n rays in the vertical plane over ground(x) -> height."""
    out = []
    for i in range(n):
        down = pitch - (-fov / 2 + i * fov / (n - 1))          # ray i points this far below level
        lo, hi = 0.0, 1.3
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if z - mid * math.sin(down) > ground(mid * math.cos(down)) else (lo, mid)
        out.append(hi if hi < 1.29 else math.inf)
    return out


def _state(ground, z=0.25, pitch=math.radians(28)):
    fov, off, half = math.radians(27), math.radians(6), math.radians(7.5)
    near, far = core.tof_zone_ranges(_fan(z, pitch, ground), -fov / 2, fov / 18, half, off)
    flat = core.tof_slope(*core.tof_zone_ranges(_fan(z, pitch, lambda x: 0.0), -fov / 2, fov / 18, half, off), z, pitch, off)
    return core.classify_slope(core.tof_slope(near, far, z, pitch, off), zero=flat)


def test_tof_two_zones_tell_a_ramp_from_a_drop():
    assert abs(core.tof_expected_range(0.2, math.radians(30)) - 0.4) < 1e-9
    assert abs(core.tof_lookahead(0.2, math.radians(30), 0.292) - 0.638) < 0.01
    assert core.tof_zone_ranges([0.4, 0.7], 0, 0, 0, 0) == (0.4, 0.7)          # a real driver's two ranges
    assert _state(lambda x: 0.0) == "ok"
    for start in (0.0, 0.2, 0.4, 0.6, 0.8):                                    # a legal 1:12 ramp, down and up
        assert _state(lambda x, s=start: -min(max(x - s, 0) / 12, 0.15)) == "ok", start
        assert _state(lambda x, s=start: min(max(x - s, 0) / 12, 0.15)) == "ok", start
    assert any(_state(lambda x, s=s_: -0.15 if x > s else 0.0) == "drop" for s_ in (0.45, 0.5, 0.55, 0.6, 0.65))   # a curb
    assert any(_state(lambda x, s=s_: -0.08 if x > s else 0.0) == "drop" for s_ in (0.45, 0.5, 0.55, 0.6, 0.65))   # half a curb
    assert all(_state(lambda x, s=s_: -0.02 if x > s else 0.0) == "ok" for s_ in (0.3, 0.45, 0.6, 0.75))           # a 2 cm lip
    assert _state(lambda x: 0.15 if x > 0.5 else 0.0) == "rise"                                                   # a curb, from below
    assert core.classify_slope(None) == "drop"                                                                    # nothing came back

def test_corridor_and_speed_scale():
    pts = [(3.0, 0.1), (1.5, 2.0)]                  # one ahead in the lane, one off to the side
    d = core.corridor_min_distance(pts, front_x=0.325, half_width=0.42)
    assert abs(d - 2.675) < 1e-9
    s = core.stopping_distance(1.0)
    assert 1.4 < s < 1.7
    assert core.speed_scale(0.5, s, 2 * s) == 0.0 and core.speed_scale(10, s, 2 * s) == 1.0


def test_projection_centres_an_object_straight_ahead():
    K = core.intrinsics(640, 360, math.radians(69))
    u0, v0, u1, v1 = core.project_box(5.0, 0.0, 0.5, (0.312, 0.0, 0.44), K)
    assert abs((u0 + u1) / 2 - 320) < 1e-6 and v0 < 180 < v1


def test_scan_ignores_the_carts_own_parts():
    # LiDAR at x = 0.09; a return 0.155 m away at 76 deg is the cart's own front corner (a sensor bracket)
    import math
    ranges = [0.155, 3.0]
    a0, inc = math.radians(76), math.radians(-76)          # second ray straight ahead
    plain = core.scan_to_points(ranges, a0, inc, (0.09, 0.0, 0.0))
    kept = core.scan_to_points(ranges, a0, inc, (0.09, 0.0, 0.0), body=(-0.505, 0.13, 0.27))
    assert len(plain) == 2 and len(kept) == 1
    assert abs(kept[0][0] - 3.09) < 1e-6 and abs(kept[0][1]) < 1e-6


def test_possible_ground_only_labels_returns_where_a_tilted_scan_meets_the_ground():
    import math
    ramp = math.atan(1 / 12)                    # nose down on a 1:12 curb ramp
    lidar = (0.09, 0.30)
    # level cart: nothing is ground, however far
    assert not core.possible_ground(8.0, 0.0, 0.0, 0.0, *lidar)
    # nose down: the scan plane reaches the ground about 3.7 m ahead
    assert abs(core.height_above_wheel_plane(3.70, 0.0, ramp, 0.0, *lidar)) < 0.01
    assert core.possible_ground(5.0, 0.0, ramp, 0.0, *lidar)
    assert not core.possible_ground(0.8, 0.0, ramp, 0.0, *lidar)      # close: still 0.24 m up, a shin
    assert not core.possible_ground(-3.0, 0.0, ramp, 0.0, *lidar)     # behind: the plane rises
    # the returns logged on the campus run: 7.5 m to the right while pitched 4.76 deg, lawn 0.15 m higher
    assert core.possible_ground(2.04, -7.18, math.radians(4.76), 0.0, *lidar)


def test_silent_inputs_names_what_never_spoke_or_is_too_old():
    limits = {"a": 0.4, "b": 0.4, "c": 0.4}
    assert core.silent_inputs({"a": 10.0, "b": 9.5}, limits, 10.1) == ["b", "c"]
    assert core.silent_inputs({"a": 0.0, "b": 0.0, "c": 0.0}, limits, 0.0) == []       # a clock at 0 is a time like any other


def test_clock_check_wants_to_see_time_move():
    c = core.ClockCheck()
    assert not c.update(5.0, 100.0)                      # one look proves nothing
    assert c.update(5.1, 100.1)
    assert c.update(5.1, 100.5) and not c.update(5.1, 100.7)


def test_stop_hold_starts_stopped_and_waits_for_a_clear_stretch():
    h = core.StopHold()
    assert h.update(False, 0.0, 1.0) and h.update(False, 0.9, 1.0) and not h.update(False, 1.0, 1.0)
    assert h.update(True, 2.0, 1.0) and h.update(False, 2.5, 1.0) and h.update(True, 3.4, 1.0)
    assert h.update(False, 3.5, 1.0) and h.update(False, 4.4, 1.0) and not h.update(False, 4.6, 1.0)
    assert h.stops == 1


def test_limit_command_keeps_the_curve():
    assert core.limit_command(0.8, 0.2, 0.3, 0.4) == (0.8, 0.2)
    assert core.limit_command(0.8, -0.8, 0.3, 0.4) == (0.4, -0.4)
    v, w = core.limit_command(-0.6, 0.4, 0.3, 0.4)
    assert abs(v + 0.3) < 1e-9 and abs(w - 0.2) < 1e-9


def _wheel(measure, commanded=lambda t: 0.8, seconds=6.0, dt=0.05):
    """First time a fault shows, or None. measure(t, true) is the encoder, true a wheel that follows at 1 m/s2."""
    f, true = core.WheelFault(), 0.0
    for i in range(round(seconds / dt)):
        t = i * dt
        true += max(-dt, min(dt, commanded(t) - true))
        if f.update(commanded(t), measure(t, true), t):
            return t
    return None


def test_wheel_fault_leaves_a_healthy_wheel_alone():
    noise = lambda t, true: true + 0.05 * math.sin(40 * t)
    assert _wheel(noise) is None
    assert _wheel(noise, lambda t: 0.8 if t < 3 else 0.0) is None                      # start and stop
    assert _wheel(noise, lambda t: 0.3 if t % 2 < 1 else -0.3) is None                 # back and forth
    assert _wheel(lambda t, true: 0.0 if 3 < t < 3.12 else true) is None               # a glitch shorter than 0.2 s


def test_wheel_fault_finds_a_jam_a_dead_encoder_and_a_runaway():
    for measure in (lambda t, true: true if t < 3 else 0.0,                            # jam, or encoder unplugged
                    lambda t, true: true if t < 3 else None, lambda t, true: true if t < 3 else math.nan,
                    lambda t, true: true if t < 3 else 1.1):                           # driver transistor stuck on
        assert 3.15 <= _wheel(measure) <= 3.35
    assert _wheel(lambda t, true: 0.0) < 0.6                                           # dead from the start
    assert 3.0 < _wheel(lambda t, true: 0.8 if t > 1 else true, lambda t: 0.8 if t < 3 else 0.0) < 3.7     # ignores the stop


def test_wheel_fault_stays_until_a_person_resets_it():
    f = core.WheelFault()
    for i in range(20):
        f.update(0.8, 0.0, i * 0.05)
    assert f.update(0.0, 0.0, 10.0) and f.update(0.0, 0.0, 20.0)
    f.reset()
    assert not f.update(0.0, 0.0, 21.0)


def test_wheel_speeds_in_a_left_turn():
    left, right = core.wheel_speeds(0.5, 0.4, 0.48)
    assert abs(left - 0.404) < 1e-9 and abs(right - 0.596) < 1e-9


# ---------------------------------------------------------------- the near spot's height (curb closer than 0.5 m)
BODY = (-0.5, 0.13, 0.27)
Z, PITCH, OFF = 0.25, math.radians(28), math.radians(6)


def _near(ground, nose_down=0.0, zero=0.0):
    """Height the near spot is given, for a cart with its nose `nose_down` rad down over ground(x), x from the axle."""
    x, z = 0.122 * math.cos(nose_down) + Z * math.sin(nose_down), Z * math.cos(nose_down) - 0.122 * math.sin(nose_down)
    down, r = PITCH + OFF + nose_down, 0.0
    while r < 1.3 and z - r * math.sin(down) > ground(x + r * math.cos(down)):
        r += 0.001
    return core.tof_near_height(r if r < 1.3 else math.inf, Z, PITCH, OFF, zero)


def test_a_curb_too_close_for_the_slope_is_found_by_the_near_spots_height():
    for drop in (0.10, 0.15, 0.20, 0.30, 5.0):                  # 0.15 is every curb of the campus model
        for edge in (0.0, 0.1, 0.2, 0.3, 0.4, 0.48):
            ground = lambda x, d=drop, e=edge: -d if x > e else 0.0
            if drop <= 0.15 and edge <= 0.3:
                assert _state(ground) == "ok"                   # what the slope alone says, wrongly
            assert _near(ground) < -0.08
            if drop >= 0.12 and edge <= 0.4:
                assert _near(ground, math.radians(2)) < -0.08


def test_a_legal_ramp_is_no_drop_even_with_the_nose_up():
    deepest = [min(_near(lambda x, e=e / 50: -max(0.0, x - e) / 12, math.radians(-p)) for e in range(25)) for p in (0, 1, 2)]
    assert deepest == pytest.approx([-0.047, -0.059, -0.071], abs=0.002)
    assert min(deepest) > -0.08


def test_the_near_height_allows_for_a_sensor_mounted_a_little_off():
    off = math.radians(2)
    for sign in (1, -1):
        r = Z / math.sin(PITCH + OFF + sign * off)              # flat ground, sensor tilted
        assert abs(core.tof_near_height(r, Z, PITCH, OFF)) > 0.01
        assert abs(core.tof_near_height(r, Z, PITCH, OFF, zero=-sign * math.tan(off))) < 0.002


def test_an_empty_scan_is_alive_only_when_the_whole_open_arc_and_the_carts_own_parts_arrive():
    def alive(first_deg, last_deg, ranges=lambda deg: math.inf if abs(math.remainder(deg, 360)) <= 115 else 0.15, yaw=0.0):
        degs = [first_deg + 0.72 * i for i in range(round((last_deg - first_deg) / 0.72) + 1)]
        return core.empty_scan_alive([ranges(d + yaw) for d in degs], math.radians(first_deg), math.radians(0.72),
                                     (0.09, 0.0, math.radians(yaw)), BODY, math.radians(230))
    assert alive(-180, 180) and alive(0, 359.3) and alive(-180, 180, yaw=90)
    assert not alive(-115, 115)                                 # the cart's own parts were not looked at
    assert not alive(-60, 245)                                  # part of the view ahead never arrived
    assert not alive(-180, 180, lambda d: math.inf)
    assert not alive(-180, 180, lambda d: 0.05)
    lawn = lambda d: math.inf if abs(d) <= 115 else 0.15
    for middle in (0, 40, -110):                                # 20 deg taped over: under a tenth of the arc
        assert not alive(-180, 180, lambda d, m=middle: math.nan if abs(d - m) <= 10 else lawn(d))
    assert alive(-180, 180, lambda d: math.nan if round(d / 0.72) % 20 == 0 else lawn(d))       # single rays lost


# ---------------------------------------------------------------- age, movers
def _stamp(t):
    return types.SimpleNamespace(sec=int(t), nanosec=int(round(t % 1 * 1e9)))


def test_data_age_trusts_the_stamp_once_the_clocks_agreed():
    a = core.DataAge()
    assert a.update(_stamp(0), 100.0) == 0.0                    # never set
    assert a.update(_stamp(20.0), 100.0) == 0.0                 # another clock: count from arrival
    assert a.update(_stamp(100.5), 100.0) == 0.0                # from the future
    assert abs(a.update(_stamp(99.75), 100.0) - 0.25) < 1e-6
    assert abs(a.update(_stamp(20.0), 100.0) - 80.0) < 1e-6     # they agreed before, so this is old data


def test_data_age_with_a_sensor_clock_a_little_ahead_still_finds_a_backlog():
    a = core.DataAge()
    for t in range(100, 105):
        assert a.update(_stamp(t + 0.03), float(t)) == 0.0
    assert a.update(_stamp(103.5), 105.0) == pytest.approx(1.5)


@pytest.mark.parametrize("offset", [-900.0, 900.0])
def test_data_age_of_one_message_sent_again_and_again_grows_whatever_its_clock(offset):
    a = core.DataAge()
    assert [a.update(_stamp(1000.0 + offset), 1000.0 + k) for k in range(3)] == [0.0, 1.0, 2.0]
    assert a.update(_stamp(1003.0 + offset), 1003.0) == 0.0


def _touch(thing, v=0.5, w=0.0, **kw):
    return core.time_to_touch([thing], v, w, BODY, **kw)


def test_time_to_touch():
    # crossing from the left: 1.5 m to go less 0.27 half width, 0.15 its radius, 0.12 margin, at 1 m/s
    assert abs(_touch((0.6, 1.5, 0.0, -1.0, 0.15)) - 1.0) < 0.11
    assert _touch((3.0, 1.5, 0.0, -1.0, 0.15)) == math.inf      # across long before the cart is there
    assert _touch((0.6, 1.5, 0.0, 1.0, 0.15)) == math.inf       # walking away
    assert _touch((0.6, 4.5, 0.0, -1.0, 0.15)) == math.inf      # not within the horizon
    assert _touch((0.0, 0.48, 0.5, 0.0, 0.15)) == math.inf      # inside the margin, but walking beside the cart
    assert _touch((0.0, 0.48, 0.5, -0.5, 0.15)) < 0.3           # the same, closing in
    assert _touch((1.2, 0.7, 0.0, 0.0, 0.1), w=0.0) == math.inf
    assert _touch((1.2, 0.7, 0.0, 0.0, 0.1), v=0.6, w=0.4, horizon=2.2) < 2.2   # but on the curve it would
    assert core.time_to_touch([], 0.5, 0.0, BODY) == math.inf


def test_moving_things_are_told_in_the_carts_frame_and_brought_up_to_now():
    walker = core.Track(1, x=2.0, y=5.0, vx=0.0, vy=-1.0, width=0.4)
    others = [core.Track(2, 0, 0, 0.1, 0.0, 0.4), core.Track(3, 0, 0, 1.0, 0.0, 2.5), core.Track(4, 0, 0, 20.0, 0.0, 0.4)]
    (x, y, vx, vy, r), = core.moving_things([walker, *others], (2.0, 1.0, math.pi / 2), 0.5)
    assert max(abs(x - 3.5), abs(y), abs(vx + 1.0), abs(vy), abs(r - 0.2)) < 1e-9


# ---------------------------------------------------------------- turning beside something
CART = (-0.505, 0.13, 0.27)
VIEW = (0.09, 0.0, math.radians(230))
SPOT = 0.4 * (0.3 + 0.4 * 0.27 / 1.6) / 0.4         # reaction and stopping time at 0.4 rad/s: 0.37 s, 8.4 degrees


def turn(x, y, w, v=0.0, view=VIEW):
    return core.turn_touches([(x, y, 0)], v, w, CART, 0.05, SPOT, view)


def test_a_turn_is_refused_only_in_the_direction_that_brings_the_cart_to_the_point():
    assert turn(0.20, -0.15, 0.4) and not turn(0.20, -0.15, -0.4)       # the front edge, right half
    assert turn(0.0, -0.45, 0.4) and not turn(0.0, -0.45, -0.4)         # the rear right corner comes round
    assert turn(0.0, 0.45, -0.4) and not turn(0.0, 0.45, 0.4)
    assert not turn(0.0, -0.66, 0.4) and not turn(1.0, 0.0, 0.4)        # out of reach
    assert not turn(0.0, -0.45, 0.0)


def test_a_point_already_inside_the_margin_blocks_only_what_brings_it_closer():
    assert turn(0.17, -0.25, 0.4) and not turn(0.17, -0.25, -0.4)
    assert not turn(0.0, -0.30, 0.0, v=-0.3)


def test_the_rear_corner_is_looked_after_before_the_point_drops_out_of_sight():
    x, y = 0.0, -0.45
    assert turn(x, y, 0.4)
    everywhere = (*VIEW[:2], math.tau)
    assert not turn(x, y, 0.4, view=everywhere)                         # it would be seen all the way: time enough later


def test_driving_past_something_close_is_not_a_turn_into_it():
    assert not turn(0.20, -0.31, 0.001, v=0.55)
    assert not turn(0.0, -0.45, 0.05, v=0.55)


def test_tracks_keep_their_place_beside_the_cart_when_the_odometry_jumps():
    tr = core.Track(1, *core.to_fixed(2.0, 1.0, (1.0, 0.0, 0.5)), vx=math.cos(0.5), vy=math.sin(0.5))
    core.move_tracks([tr], (1.0, 0.0, 0.5), (-4.0, 3.0, 2.0))
    assert core.to_base(tr.x, tr.y, (-4.0, 3.0, 2.0)) == pytest.approx((2.0, 1.0))
    assert core.to_base(tr.vx, tr.vy, (0.0, 0.0, 2.0)) == pytest.approx((1.0, 0.0))
