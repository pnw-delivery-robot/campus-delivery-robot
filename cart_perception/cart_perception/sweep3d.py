"""What is in the space the cart is about to drive through? ROS-free, numpy only, unit-tested in test/test_sweep3d.py.

Input: one cloud from a forward-looking 3D LiDAR, as points in base_link (x forward, y left, z up from the plane
the wheels stand on). Output: the distance from the cart's front to the nearest thing inside the swept volume:
the cart's width plus a margin, from just above the ground up to the top of the cart.

The hard part is the ground. On a curb ramp the ground ahead rises or falls relative to the wheel plane (a
1:12 ramp seen from flat ground is 0.25 m high 3 m away), so "everything above 6 cm is an obstacle" would stop
the cart at every ramp. Instead the ground is followed outward from the cart in 10 cm steps: in each step the
ground is the median height of the points there, but it may not rise faster than a ramp does. Whatever stands
more than `h_min` above that ground is an obstacle, and so is a step: ground that jumps up by more than the
cart can climb.

What this costs: nothing lower than `h_min` (8 cm) is seen as an obstacle unless it is a full-width step of
`step_min` (4 cm) or more, and a thing needs `min_points` returns close together, so small or thin things are
seen late. Drops are not this module's job: the curb sensors look for them.
"""
from __future__ import annotations

import math

import numpy as np

BIN = 0.10                 # m, one bin of the ground profile
WINDOW = 0.20              # m along the path in which the returns of one thing have to lie
RAMP_SLOPE_MAX = 0.12      # rise per metre the ground may have: a legal ramp is 1:12 = 0.083, plus the cart's own pitching


def rpy_matrix(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """Rotation of a frame with the given roll, pitch, yaw (the SDF / ROS fixed-axis convention)."""
    cr, sr, cp, sp, cy, sy = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


def to_base(points: np.ndarray, mount) -> np.ndarray:
    """Points in the sensor's frame -> base_link. mount = (x, y, z, roll, pitch, yaw) of the sensor."""
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    pts = pts[np.isfinite(pts).all(axis=1)]
    return pts @ rpy_matrix(*mount[3:6]).T + np.asarray(mount[:3], dtype=float)


def drop_own_body(pts: np.ndarray, body, margin: float = 0.03) -> np.ndarray:
    """Remove returns from the cart itself. body = (x_min, x_max, half_width): the footprint, at any height."""
    x_min, x_max, half = body
    own = (pts[:, 0] >= x_min - margin) & (pts[:, 0] <= x_max + margin) & (np.abs(pts[:, 1]) <= half + margin)
    return pts[~own]


def ground_profile(x: np.ndarray, z: np.ndarray, x0: float, x_far: float, bin_m: float = 0.10,
                   slope_max: float = RAMP_SLOPE_MAX, step_min: float = 0.04, min_bin_points: int = 3):
    """Follow the ground outward from the cart. Returns (edges, ground, step_at).

    ground[i] is the ground height in bin i (nan where nothing is known yet), step_at is the x of the first
    place where the ground jumps up by more than a ramp could and more than `step_min`, or None.
    """
    edges = np.arange(x0, x_far + bin_m, bin_m)
    n = len(edges) - 1
    ground = np.full(n, np.nan)
    idx = np.floor((x - x0) / bin_m).astype(int)
    g_prev, x_prev, step_at = 0.0, x0, None       # the cart stands on z = 0 at its own front
    for i in range(n):
        zi = z[idx == i]
        if len(zi) < min_bin_points:
            continue                              # nothing known here: the next bin may differ by more
        xc = edges[i] + bin_m / 2
        reach = slope_max * (xc - x_prev)
        med = float(np.median(zi))
        if med > g_prev + reach + step_min:
            if step_at is None:
                step_at = float(edges[i])
            g = g_prev + reach                    # do not follow a step: what stands on it stays an obstacle
        else:
            g = max(med, g_prev - reach - step_min) if med < g_prev else min(med, g_prev + reach)
        ground[i], g_prev, x_prev = g, g, xc
    return edges, ground, step_at


def ground_noise(x: np.ndarray, over: np.ndarray, bins: np.ndarray, count: int, eye: tuple[float, float], known: float = math.inf,
                 most: float = 0.045) -> tuple[np.ndarray, float]:
    """How much of the height over the ground is the lidar's own noise -> (one sigma for each point, one for the cloud along the beam), metres.

    The noise is the sensor's and not the place's: one number for the whole cloud, the lower quarter of what the bins say, so that a hole or a
    patch of grass excuses nothing. Seen from `eye` (x, z of the lidar) far ground moves less in height than near ground. A bin quieter than that
    counts as it is. over: heights over the followed ground; only what lies under it is looked at, since a thing adds points above and must not
    make the ground look noisy. `known`: what earlier clouds said at most. `most` is the noisiest that is believed."""
    under, sigma, mid = over < 0, np.zeros(count), np.ones(count)
    slant = np.hypot(np.maximum(x - eye[0], 0.05), eye[1]) / eye[1]     # one metre along the beam is 1 / slant metres of height
    for i in range(count):
        near = under & (np.abs(bins - i) <= 1)
        if near.any():
            sigma[i], mid[i] = np.median(-over[near]) / 0.6745, np.median(slant[near])
    filled = np.bincount(bins, minlength=count) >= 10
    beam = float(np.quantile((sigma * mid)[filled], 0.25)) if filled.any() else 0.0
    return np.minimum(np.minimum(sigma[bins], 1.15 * min(beam, known) / slant), most), beam


def more_than_noise(pts: np.ndarray, over: np.ndarray, sigma: np.ndarray, h_min: float, unsure: np.ndarray, reach: float = 0.08,
                    chance: float = 1e-3) -> np.ndarray:
    """Which of the `unsure` points, a little over h_min on noisy ground, belong to a real thing?

    Around each one (within `reach`) the returns over h_min are counted. The ground's own noise lifts a known share of them that high: they
    are a thing if that many would come up by noise less than once in 1 / chance times. A brick lifts half of the returns around it."""
    real = np.zeros(len(pts), bool)
    for i in np.nonzero(unsure)[0]:
        around = (np.abs(pts[:, 0] - pts[i, 0]) <= reach) & (np.abs(pts[:, 1] - pts[i, 1]) <= reach)
        high = int((around & (over > h_min)).sum())
        expected = float(around.sum()) * 0.5 * math.erfc(h_min / sigma[i] / math.sqrt(2))
        p = term = math.exp(-expected)                 # Poisson: how likely are fewer than `high`?
        for k in range(1, high):
            term *= expected / k
            p += term
        real[i] = 1 - p < chance
    return real


def sweep_clearance(pts: np.ndarray, front_x: float, half_width: float, margin: float = 0.15, top: float = 0.90,
                    body=None, x_far: float = 6.0, h_min: float = 0.08, step_min: float = 0.04,
                    min_points: int = 3, underside: float = 0.185, low_margin: float = 0.05,
                    min_cloud: int = 100, sure_sigmas: float = 4.0, eye: tuple[float, float] = (0.03, 0.80),
                    known_noise: float = math.inf) -> dict:
    """Distance from the cart's front to the nearest thing in the volume it is about to sweep.

    pts: (N, 3) in base_link. Returns {"clear_m": float (inf if clear), "kind": "clear" | "thing" | "step" | "no-data",
    "points": points used, "obstacle_points": points above the ground}.

    The ground in front is always there to be seen: about 2,000 returns a turn within 3 m, by the geometry of
    tools/lidar3d_mount.py. Under `min_cloud` points the sensor is blocked, dirty or off: "no-data" with
    clear_m 0, never "clear".

    The volume is the cart's width plus `margin` each side for anything that reaches the height of the frame's
    underside, and the width plus `low_margin` for lower things: a curb edge 10 cm beside the tyres is not in
    the way, a bench seat 10 cm beside the bucket nearly is.

    A noisy sensor lifts ground points over h_min. Its noise is measured on the ground of the same cloud (ground_noise; `eye` is where the lidar
    sits, x and z): points within `sure_sigmas` of it count only where more of them stand together than that noise explains (more_than_noise).
    With less than 2 cm of noise nothing is unsure and this changes nothing. `known_noise`: what earlier clouds said, see front_clearance.
    sure_sigmas 0 switches all of it off. "noise_m" in the answer is this cloud's noise along the beam.
    """
    pts = np.asarray(pts, dtype=float).reshape(-1, 3)
    if body is not None and len(pts):
        pts = drop_own_body(pts, body)
    keep = (pts[:, 0] > front_x) & (pts[:, 0] < x_far) & (np.abs(pts[:, 1]) <= half_width + margin) & (pts[:, 2] <= top)
    pts = pts[keep]
    out = {"clear_m": math.inf, "kind": "clear", "points": int(len(pts)), "obstacle_points": 0}
    if len(pts) < max(min_cloud, 1):
        out.update(clear_m=0.0, kind="no-data")
        return out
    x, z = pts[:, 0], pts[:, 2]
    edges, ground, step_at = ground_profile(x, z, front_x, x_far, BIN, RAMP_SLOPE_MAX, step_min)
    # ground under each point: its bin's value, or the last known one raised as far as a ramp could have risen
    idx = np.clip(np.floor((x - front_x) / BIN).astype(int), 0, len(ground) - 1)
    known = np.where(~np.isnan(ground))[0]
    g = np.zeros(len(pts))
    if len(known):
        last = np.searchsorted(known, idx, side="right") - 1            # index into `known` of the nearest known bin at or before
        has = last >= 0
        k = known[np.clip(last, 0, None)]
        g = np.where(has, ground[k] + RAMP_SLOPE_MAX * BIN * (idx - k), RAMP_SLOPE_MAX * (x - front_x))
    else:
        g = RAMP_SLOPE_MAX * (x - front_x)
    high = (z > g + h_min) & ((z > g + underside) | (np.abs(pts[:, 1]) <= half_width + low_margin))
    if sure_sigmas:
        sigma, out["noise_m"] = ground_noise(x, z - g, idx, len(ground), eye, known_noise)
        unsure = high & (z - g < sure_sigmas * sigma)
        high &= ~unsure | more_than_noise(pts, z - g, sigma, h_min, unsure)
    out["obstacle_points"] = int(high.sum())
    nearest = math.inf
    xs = np.sort(x[high])
    if len(xs) >= min_points:
        close = xs[min_points - 1:] - xs[:len(xs) - min_points + 1] <= WINDOW        # min_points returns within WINDOW
        if close.any():
            nearest = float(xs[np.argmax(close)])
    kind = "thing" if math.isfinite(nearest) else "clear"
    if step_at is not None and step_at < nearest:
        nearest, kind = step_at, "step"
    if math.isfinite(nearest):
        out.update(clear_m=max(nearest - front_x, 0.0), kind=kind)
    return out


def cloud_xyz(data: bytes, point_step: int, offsets: tuple[int, int, int], count: int) -> np.ndarray:
    """x, y, z columns of a PointCloud2's data (little-endian float32 fields at the given byte offsets)."""
    raw = np.frombuffer(data, dtype=np.uint8, count=count * point_step).reshape(count, point_step)
    cols = [raw[:, o:o + 4].copy().view("<f4").reshape(-1) for o in offsets]
    return np.stack(cols, axis=1).astype(float)
