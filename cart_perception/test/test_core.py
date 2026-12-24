import math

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
    noise = lambda t, true: true + 0.05 * math.sin(40 * t)                             # noqa: E731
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
