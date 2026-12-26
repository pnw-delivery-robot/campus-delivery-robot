"""Tests for the forward 3D LiDAR logic (cart_perception/sweep3d.py). Synthetic clouds, simulation only."""
import math

import numpy as np

from cart_perception import sweep3d

FRONT, HALF = 0.13, 0.27
BODY = (-0.505, 0.13, 0.27)
RNG = np.random.default_rng(7)


def ground(x0=0.2, x1=5.0, n=4000, slope=0.0, start=0.0, noise=0.02, z0=0.0):
    """Ground points across the corridor: flat, or rising with `slope` from x = start (in the cart's frame)."""
    x = RNG.uniform(x0, x1, n)
    y = RNG.uniform(-0.42, 0.42, n)
    z = z0 + slope * np.clip(x - start, 0, None) + RNG.normal(0, noise, n)
    return np.stack([x, y, z], 1)


def box(x0, x1, y0, y1, z0, z1, n=60, noise=0.02):
    """Returns from the front face and the top of a box, as a sensor above it would give."""
    front = np.stack([np.full(n // 2, x0), RNG.uniform(y0, y1, n // 2), RNG.uniform(z0, z1, n // 2)], 1)
    top = np.stack([RNG.uniform(x0, x1, n - n // 2), RNG.uniform(y0, y1, n - n // 2), np.full(n - n // 2, z1)], 1)
    return np.vstack([front, top]) + RNG.normal(0, noise, (n, 3))


def clear(pts, **kw):
    return sweep3d.sweep_clearance(pts, FRONT, HALF, body=BODY, **kw)


def test_mount_puts_the_axis_forward_and_down():
    # pitch 105 deg: the sensor's z axis (the unit's axis) points forward and 15 deg below level
    axis = sweep3d.to_base(np.array([[0.0, 0.0, 1.0]]), (0.0, 0.0, 0.8, 0.0, math.radians(105), 0.0))[0] - np.array([0, 0, 0.8])
    assert abs(axis[0] - math.cos(math.radians(15))) < 1e-6 and abs(axis[2] + math.sin(math.radians(15))) < 1e-6
    # non-returns (inf) are dropped
    assert len(sweep3d.to_base(np.array([[np.inf, 0, 0], [1.0, 0, 0]]), (0, 0, 0, 0, 0, 0))) == 1


def test_flat_ground_is_clear_even_with_2cm_noise():
    for _ in range(20):
        assert math.isinf(clear(ground())["clear_m"])


def test_bench_seat_with_the_ground_visible_in_front_of_it():
    seat = box(2.0, 2.45, -0.42, 0.42, 0.405, 0.455)
    r = clear(np.vstack([ground(x1=2.0), seat]))
    assert r["kind"] in ("thing", "step") and abs(r["clear_m"] - (2.0 - FRONT)) < 0.12


def test_ramp_up_ahead_is_not_an_obstacle():
    # flat, then a 1:12 ramp from 1.0 m, then the raised level from 2.8 m: 0.15 m higher, no step anywhere
    x = RNG.uniform(0.2, 5.0, 5000)
    z = np.clip((x - 1.0) / 12, 0, 0.15) + RNG.normal(0, 0.02, len(x))
    pts = np.stack([x, RNG.uniform(-0.42, 0.42, len(x)), z], 1)
    assert math.isinf(clear(pts)["clear_m"])


def test_flat_ground_seen_from_a_cart_coming_down_a_ramp_is_not_an_obstacle():
    # nose down 4.76 deg: the flat ground beyond the ramp's foot (0.6 m ahead) rises 8.3 cm per metre in the cart's frame
    assert math.isinf(clear(ground(slope=1 / 12, start=0.6))["clear_m"])
    # and the ground falling away beyond the top of a ramp is not one either
    assert math.isinf(clear(ground(slope=-1 / 12, start=0.6))["clear_m"])


def test_curb_up_is_a_step_and_stops_the_cart_there():
    x = RNG.uniform(0.2, 5.0, 5000)
    z = np.where(x > 1.5, 0.15, 0.0) + RNG.normal(0, 0.02, len(x))
    r = clear(np.stack([x, RNG.uniform(-0.42, 0.42, len(x)), z], 1))
    assert r["kind"] in ("step", "thing") and abs(r["clear_m"] - (1.5 - FRONT)) < 0.12


def test_low_things_and_what_is_too_low_to_see():
    wheel_stop = box(1.5, 1.65, -0.42, 0.42, 0.0, 0.12)
    assert abs(clear(np.vstack([ground(), wheel_stop]))["clear_m"] - (1.5 - FRONT)) < 0.15
    # the stated cost: a 5 cm thing in the path is NOT reported (below h_min = 8 cm and not a full-width step)
    plank = box(1.5, 1.6, -0.15, 0.15, 0.0, 0.05, n=40)
    assert math.isinf(clear(np.vstack([ground(), plank]))["clear_m"])


def test_width_of_the_swept_volume():
    g = ground()
    # a post 0.50 m to the side is outside (0.27 + 0.15 = 0.42 m), one at 0.35 m is inside
    assert math.isinf(clear(np.vstack([g, box(1.5, 1.6, 0.50, 0.60, 0.0, 0.9)]))["clear_m"])
    assert math.isfinite(clear(np.vstack([g, box(1.5, 1.6, 0.35, 0.41, 0.0, 0.9)]))["clear_m"])
    # a curb edge 0.15 m high, 0.36 m to the side: beside the tyres and below the frame, not in the way
    assert math.isinf(clear(np.vstack([ground(n=3000), box(0.3, 4.0, 0.36, 0.42, 0.0, 0.15, n=300)]))["clear_m"])


def test_height_of_the_swept_volume_and_the_carts_own_body():
    g = ground()
    bar_low, bar_high = box(1.5, 1.55, -0.42, 0.42, 0.775, 0.825), box(1.5, 1.55, -0.42, 0.42, 1.00, 1.05)
    assert math.isfinite(clear(np.vstack([g, bar_low]))["clear_m"])       # a bar at 0.80 m hits the mast and the LiDAR
    assert math.isinf(clear(np.vstack([g, bar_high]))["clear_m"])         # one at 1.0 m passes over a 0.85 m cart
    own = box(-0.45, -0.05, -0.15, 0.15, 0.385, 0.635, n=200)             # the bucket, seen by a sensor above it
    assert math.isinf(clear(np.vstack([g, own]))["clear_m"])


def test_needs_three_returns_close_together():
    g = ground(noise=0.0)
    lone = np.array([[1.5, 0.0, 0.5], [3.5, 0.1, 0.5]])
    assert math.isinf(clear(np.vstack([g, lone]))["clear_m"])
    assert math.isfinite(clear(np.vstack([g, [[1.5, 0.0, 0.5], [1.52, 0.05, 0.5], [1.55, 0.0, 0.45]]]))["clear_m"])


def test_cloud_xyz_reads_float32_fields():
    raw = np.zeros(2, dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("i", "<f4")])
    raw["x"], raw["y"], raw["z"] = [1.0, 2.0], [0.5, -0.5], [0.1, np.inf]
    xyz = sweep3d.cloud_xyz(raw.tobytes(), 16, (0, 4, 8), 2)
    assert xyz.shape == (2, 3) and xyz[0, 1] == 0.5 and np.isinf(xyz[1, 2])


def test_an_empty_or_almost_empty_cloud_is_no_data_not_clear():
    for pts in (np.zeros((0, 3)), ground(n=40), box(-0.45, -0.05, -0.15, 0.15, 0.385, 0.635, n=2000)):    # the last: only the cart itself
        r = clear(pts)
        assert r["kind"] == "no-data" and r["clear_m"] == 0.0
