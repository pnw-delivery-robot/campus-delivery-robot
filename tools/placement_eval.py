#!/usr/bin/env python3
"""Does each bought part sit where it can do its job? Geometry only: exact, and it runs in seconds.

    python tools/placement_eval.py                       # prints the tables, writes JSON + a picture
    python tools/placement_eval.py --out docs/reports/2026-12-02-placement

Reads params/cart.yaml (where things are) and params/components.yaml (what was bought). Rules it checks are
in .claude/skills/component-placement/SKILL.md. Four questions:

  tof     can the drop-off sensors tell a legal 1:12 curb ramp from a real drop, far enough ahead to stop?
  lidar   what does the scan plane see and miss at each candidate height and position?
  camera  when is the ground, and a whole person, in the frame?
  layout  do the inside parts fit the tray without overlapping, and how long are the cables?

Assumptions, stated because they matter: the ToF cone is treated in the vertical plane only; a cone's reading is
the mean range of its rays weighted by returned signal (1/r^2); VL53L1X noise 5 mm (short mode, close range,
not measured by us), TF-Luna 30 mm (what the sim uses; its datasheet says +/-60 mm). "Best" below means best
of the candidates listed, by these rules, on paper. Nothing here has been mounted on a robot.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAMP = 1 / 12                     # steepest legal curb ramp
CURB = 0.15
LATENCY = 0.05                    # s, sensor to brake command (proposal target is < 150 ms end to end)


def ground(x, kind, start, h=CURB):
    """Ground height at horizontal distance x from the sensor: flat, a 1:12 down ramp or a drop starting at `start`."""
    if kind == "flat":
        return 0.0
    if kind == "ramp":
        return -min(max(x - start, 0.0) * RAMP, CURB)
    return -h if x > start else 0.0


def cone_reading(z, pitch, fov, kind, start, h=CURB, n=31):
    """Range a sensor at height z reports: signal-weighted mean over the rays of its cone (vertical plane)."""
    rs = []
    for a in np.linspace(pitch - fov / 2, pitch + fov / 2, n) if fov > 0 else [pitch]:
        lo, hi = 0.0, 8.0                       # march along the ray to the ground
        for _ in range(40):
            mid = (lo + hi) / 2
            if z - mid * math.sin(a) > ground(mid * math.cos(a), kind, start, h):
                lo = mid
            else:
                hi = mid
        rs.append(hi)
    rs = np.array(rs)
    w = 1 / rs ** 2
    return float((rs * w).sum() / w.sum())


def tof_candidate(name, x, z, pitch_deg, fov_deg, zones, noise, rate, front_edge, v_service, accel, front_axle):
    """zones = 1: one reading. zones = 2: the VL53L1X region of interest moved to a near and a far zone
    (+/- 6 deg), two readings per sensor; the slope between the two ground points is the test."""
    p, f = math.radians(pitch_deg), math.radians(fov_deg)
    # the cart stands level until its front wheels reach the ramp or the edge: nothing starts behind the front axle
    starts = np.arange(front_axle - x, 2.0, 0.02)
    if zones == 1:
        flat = cone_reading(z, p, f, "flat", 0)
        ramp = max(cone_reading(z, p, f, "ramp", s) for s in starts) - flat      # worst a legal ramp can read
        hit = flat * math.cos(p)

        def stat(kind, s, h):
            return cone_reading(z, p, f, kind, s, h) - flat
        sigma = noise
    else:
        off = math.radians(6.0)
        hit = z / math.tan(p - off)                                              # the far zone looks furthest

        def stat(kind, s, h=CURB):
            rn = cone_reading(z, p + off, f, kind, s, h)
            rf = cone_reading(z, p - off, f, kind, s, h)
            xn, zn = rn * math.cos(p + off), z - rn * math.sin(p + off)
            xf, zf = rf * math.cos(p - off), z - rf * math.sin(p - off)
            return -(zf - zn) / (xf - xn)                                        # downhill slope seen, + = falling
        flat = cone_reading(z, p, f, "flat", 0)
        ramp = max(stat("ramp", s) for s in starts)
        dx = z / math.tan(p - off) - z / math.tan(p + off)
        sigma = math.sqrt(2) * noise * math.sin(p) / dx
    threshold = ramp + 3 * sigma
    smallest = None
    for h in np.arange(0.01, 0.31, 0.005):                                       # smallest drop that beats a ramp
        if max(stat("drop", s, h) for s in starts) > threshold:
            smallest = round(float(h), 3)
            break
    lookahead = x + hit - front_edge                                             # ahead of the front tyre
    # fastest speed at which the cart still stops before the tyre reaches what the sensor just saw
    t = 1 / (rate / zones) + LATENCY
    v_max = max(0.0, -accel * t + math.sqrt((accel * t) ** 2 + 2 * accel * max(lookahead, 0)))
    near_hit = x + z / math.tan(p + f / 2 + (math.radians(6) if zones == 2 else 0))
    return {"name": name, "x_m": x, "z_m": z, "pitch_deg": pitch_deg, "fov_deg": fov_deg, "zones": zones,
            "flat_range_m": round(flat, 3), "lookahead_past_front_tyre_m": round(lookahead, 3),
            "legal_ramp_reads_as": round(ramp, 3), "unit": "m of extra range" if zones == 1 else "slope",
            "smallest_drop_told_from_a_ramp_m": smallest, "sees_15cm_curb": smallest is not None and smallest <= CURB,
            "max_speed_to_stop_in_time_mps": round(v_max, 2), "stops_at_service_speed": v_max >= v_service,
            "cone_clears_bumper": near_hit > front_edge - 0.02, "range_ok_in_sun_short_mode": flat * 1.6 < 1.3}


def lidar_candidate(name, x, y, z, arc_deg, note, lid_top, v_stop):
    slope_angle = math.atan(RAMP)
    return {"name": name, "pose_m": [x, y, z], "clear_arc_deg": arc_deg,
            "lowest_thing_it_sees_m": z, "sees_15cm_curb": z < CURB,
            "sees_shins": 0.1 <= z <= 0.45,
            "ground_hit_when_on_a_ramp_m": round(z / math.tan(slope_angle), 2),
            "ground_looks_like_an_obstacle_inside_2m_on_a_ramp": z / math.tan(slope_angle) < 2.0,
            "an_up_ramp_looks_like_a_wall": z < CURB,
            "above_envelope_height": z + 0.02 > lid_top, "note": note}


def camera_candidate(name, x, z, pitch_deg, vfov, svfov, min_depth):
    p = math.radians(pitch_deg)
    near = z / math.tan(math.radians(vfov) / 2 + p)
    up = math.radians(vfov) / 2 - p
    person = (1.8 - z) / math.tan(up) if up > 0 else float("inf")
    snear = z / math.tan(math.radians(svfov) / 2 + p)
    return {"name": name, "x_m": x, "z_m": z, "pitch_down_deg": pitch_deg,
            "ground_visible_from_m": round(near, 2), "ground_within_1m": near <= 1.0,
            "whole_1p8m_person_from_m": round(person, 2), "person_by_3m": person <= 3.0,
            "depth_on_ground_from_m": round(max(snear, min_depth), 2),
            "curb_in_depth_before_stopping_distance": max(snear, min_depth) > 0.57}


def layout_check(cart, comp):
    T = cart["body"]["tray"]
    wall = 0.006
    inside = (np.array([-T["x"] / 2 + wall, -T["y"] / 2 + wall, T["z_min"] + wall]) * 1000,
              np.array([T["x"] / 2 - wall, T["y"] / 2 - wall, T["z_max"] - 0.003]) * 1000)
    flat = {k: v for grp in ("sensors", "compute", "power") for k, v in comp[grp].items()}
    boxes, problems = {}, []
    for key, spec in comp["layout"].items():
        part = flat[spec.get("part", key)]
        sx, sy, sz = part["size"]
        if spec.get("rot90"):
            sx, sy = sy, sx
        c = np.array(spec["at"], float)
        lo, hi = c - np.array([sx, sy, sz]) / 2, c + np.array([sx, sy, sz]) / 2
        boxes[key] = (lo, hi, part["mass"])
        if (lo < inside[0] - 0.5).any() or (hi > inside[1] + 0.5).any():
            problems.append(f"{key} sticks out of the tray by {max((inside[0] - lo).max(), (hi - inside[1]).max()):.0f} mm")
    lid = cart["sensors"]["lidar"]
    notch = (np.array([lid["pose"][0] * 1000 - 40, -42, 0]), np.array([400, 42, 400]))     # the LiDAR's notch
    for key, (lo, hi, _) in boxes.items():
        if (lo < notch[1]).all() and (hi > notch[0]).all():
            problems.append(f"{key} is in the LiDAR notch")
    for (a, (alo, ahi, _)), (b, (blo, bhi, _)) in itertools.combinations(boxes.items(), 2):
        if (alo < bhi - 0.5).all() and (blo < ahi - 0.5).all():
            problems.append(f"{a} overlaps {b}")
    m = sum(b[2] for b in boxes.values())
    com = sum((b[0] + b[1]) / 2 * b[2] for b in boxes.values()) / m
    big = flat["battery_50ah"]["size"]
    room = inside[1] - inside[0]

    def run(a, b, slack=1.25):                                                           # routed along the axes
        return round(float(np.abs(np.array(a) - np.array(b)).sum()) * slack / 1000, 2)
    S = cart["sensors"]
    at = {k: (np.array(v["at"], float)) for k, v in comp["layout"].items()}
    mm = lambda pose: np.array(pose[:3]) * 1000
    cables = [
        ("OAK-D Lite -> Jetson", "USB 3", run(mm(S["camera"]["pose"]), at["jetson"]), 2.0),
        ("RPLIDAR C1 -> Jetson", "USB 2", run(mm(S["lidar"]["pose"]), at["jetson"]), 5.0),
        ("ToF left -> Teensy", "I2C", run(mm(S["tof"]["poses"][0]), at["teensy"]), 0.5),
        ("ToF right -> Teensy", "I2C", run(mm(S["tof"]["poses"][1]), at["teensy"]), 0.5),
        ("IMU -> Teensy", "I2C", run(mm(S["imu"]["pose"]), at["teensy"]), 0.5),
        ("Teensy -> RoboClaw", "UART", run(at["teensy"], at["roboclaw"]), 3.0),
        ("Teensy -> Jetson", "USB 2", run(at["teensy"], at["jetson"]), 5.0),
        ("battery -> fuse block", "power", run(at["battery_20ah"], at["fuse_disconnect"]), 0.6),
        ("fuse block -> RoboClaw", "power", run(at["fuse_disconnect"], at["roboclaw"]), 0.6),
    ]
    return {"tray_inside_mm": [round(float(v)) for v in room], "parts": len(boxes), "problems": problems,
            "inside_parts_mass_kg": round(m, 2), "inside_parts_com_mm": [round(float(v)) for v in com],
            "battery_50ah_fits_tray": bool((np.array(big) <= room + 0.5).all()),
            "battery_50ah_too_tall_by_mm": round(float(big[2] - room[2])),
            "cables": [{"run": n, "kind": k, "length_m": L, "limit_m": lim, "ok": L <= lim} for n, k, L, lim in cables]}


def ultrasonic_check(cart, comp):
    half = math.radians(comp["sensors"]["ultrasonic"]["fov_deg"] / 2)
    z = cart["sensors"]["ultrasonic"]["poses"][0][2]
    hit = z / math.tan(half)
    blind = comp["sensors"]["ultrasonic"]["range_m"][0]
    tilt = max(0.0, math.degrees(half - math.atan(z / 2.0)))       # tilt up so the beam edge meets the ground at 2 m
    return {"height_m": z, "beam_edge_meets_ground_at_m": round(hit, 2), "blind_zone_m": blind,
            "ground_echo_inside_useful_range": hit < 2.0, "tilt_up_to_clear_ground_to_2m_deg": round(tilt)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    d, w, S = cart["drivetrain"], cart["wheel"], cart["sensors"]
    front_edge = d["wheel_x"]["front"] + w["radius"]
    v, acc = d["service_speed"], d["max_accel"]
    stop = v * v / (2 * acc) + v * (0.1 + LATENCY)
    tx, tz = S["tof"]["poses"][0][0], S["tof"]["poses"][0][2]
    tp = math.degrees(S["tof"]["poses"][0][4])
    vl = comp["sensors"]["tof"]
    K = dict(front_edge=front_edge, v_service=v, accel=acc, front_axle=d["wheel_x"]["front"])
    tof = [tof_candidate("A  what the sim models: TF-Luna, 2 deg beam", tx, tz, tp, 2, 1, 0.03, 100, **K),
           tof_candidate("B  bought VL53L1X, full 27 deg cone, same pose", tx, tz, tp, vl["fov_deg"], 1, 0.005, 50, **K),
           tof_candidate("C  VL53L1X, 15 deg region of interest, same pose", tx, tz, tp, vl["roi_fov_deg"], 1, 0.005, 50, **K)]
    best = None
    for z in (0.20, 0.25, 0.30, 0.35, 0.40, 0.45):                    # two-zone search: height and pitch
        for pitch in range(24, 61, 2):          # far zone stays 18 deg or more below level: the body pitches +/- 3 deg
            c = tof_candidate(f"VL53L1X two zones, z {z:.2f} m, pitch {pitch} deg", tx, z, pitch, vl["roi_fov_deg"], 2, 0.005, 50, **K)
            ok = (c["smallest_drop_told_from_a_ramp_m"] or 9) <= 0.6 * w["radius"] and c["cone_clears_bumper"] and c["range_ok_in_sun_short_mode"]
            if ok and (best is None or c["max_speed_to_stop_in_time_mps"] > best["max_speed_to_stop_in_time_mps"]):
                best = c
    tof.append(tof_candidate("D  VL53L1X two zones, same pose", tx, tz, tp, vl["roi_fov_deg"], 2, 0.005, 50, **K))
    if best:
        best["name"] = "E  best found: " + best["name"]
        tof.append(best)
    lx, _, lz = S["lidar"]["pose"][:3]
    top = cart["body"]["lid"]["z_max"]
    lidar = [
        lidar_candidate("current: notch at the front of the tray", lx, 0, lz, S["lidar"]["fov_deg"],
                        "rear 120 deg blocked by the body: rear ultrasonics and rear camera cover it", top, stop),
        lidar_candidate("low: under the front bumper", 0.31, 0, 0.12, 172,
                        "front wheels cut the arc; sees curbs but every ramp looks like a wall", top, stop),
        lidar_candidate("high: mast above the lid, rear corner", -0.27, 0.17, 0.62, 360,
                        "full circle, but looks over small obstacles and curbs, shakes, and the lid opens past it", top, stop),
        lidar_candidate("brow: slot under the lid rim, front", 0.29, 0, 0.47, 200,
                        "hip height: misses shins of children, benches' legs, bollards under 0.47 m", top, stop)]
    cam = comp["sensors"]["stereo_camera"]
    cx, _, cz = S["camera"]["pose"][:3]
    cams = [camera_candidate("current: behind the visor, level", cx, cz, 0, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0]),
            camera_candidate("visor, 10 deg down", cx, cz, 10, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0]),
            camera_candidate("visor, 5 deg up", cx, cz, -5, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0]),
            camera_candidate("low: front of the tray, level", 0.30, 0.26, 0, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0])]
    res = {"note": "geometry on paper, not measured on a robot", "stopping_distance_at_service_speed_m": round(stop, 2),
           "service_speed_mps": v, "tof": tof, "lidar": lidar, "camera": cams,
           "ultrasonic": ultrasonic_check(cart, comp), "layout": layout_check(cart, comp)}
    print(json.dumps(res, indent=1))
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "placement.json").write_text(json.dumps(res, indent=1))
        picture(cart, res, best, out / "placement_side_view.png")
    if res["layout"]["problems"]:
        raise SystemExit("layout problems: " + "; ".join(res["layout"]["problems"]))


def picture(cart, res, best, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    S, B = cart["sensors"], cart["body"]
    fig, axs = plt.subplots(2, 1, figsize=(11, 7.4), sharex=True)
    for ax, kind, title in ((axs[0], "ramp", "at the top of a legal 1:12 curb ramp"), (axs[1], "drop", "0.6 m before a 15 cm curb with no ramp")):
        start = 0.33 if kind == "ramp" else 0.925
        xs = np.linspace(-0.5, 3.4, 400)
        ax.fill_between(xs, [ground(x, kind, start) for x in xs], -0.3, color="#c9c4b8")
        for k, col in (("tray", "#222"), ("upper", "#aaa")):
            b = B[k]
            ax.add_patch(plt.Rectangle((-b["x"] / 2, b["z_min"]), b["x"], b["z_max"] - b["z_min"], color=col))
        ax.add_patch(plt.Rectangle((-B["lid"]["x"] / 2, B["upper"]["z_max"]), B["lid"]["x"], B["lid"]["z_max"] - B["upper"]["z_max"], color="#eee", ec="#999"))
        for wx in cart["drivetrain"]["wheel_x"].values():
            ax.add_patch(plt.Circle((wx, cart["wheel"]["radius"]), cart["wheel"]["radius"], color="#444"))
        lx, _, lz = S["lidar"]["pose"][:3]
        ax.plot([lx, 3.4], [lz, lz], color="#e63946", lw=1.2, label="LiDAR scan plane (0.225 m): passes over a 15 cm curb")
        cx, _, cz = S["camera"]["pose"][:3]
        for sgn in (-1, 1):
            ax.plot([cx, cx + 3.2], [cz, cz + sgn * 3.2 * math.tan(math.radians(29))], color="#1d7fbf", lw=1, ls="--",
                    label="OAK-D Lite stereo field of view (58 deg)" if sgn < 0 else None)
        tx, tz = S["tof"]["poses"][0][0], S["tof"]["poses"][0][2]
        sim_p = S["tof"]["poses"][0][4]
        r = tz / math.sin(sim_p) * 1.9
        ax.plot([tx, tx + r * math.cos(sim_p)], [tz, tz - r * math.sin(sim_p)], color="#f4a261", lw=1.6, label="ToF as modelled today (one thin beam, 30 deg down)")
        if best:
            p = math.radians(best["pitch_deg"])
            for off, lab in ((math.radians(6), "ToF proposed: VL53L1X near zone"), (-math.radians(6), "ToF proposed: VL53L1X far zone")):
                for e in (-1, 1):
                    ang = p + off + e * math.radians(7.5)
                    rr = 1.9
                    ax.plot([tx, tx + rr * math.cos(ang)], [best["z_m"], best["z_m"] - rr * math.sin(ang)], color="#2a9d8f" if off > 0 else "#264653", lw=0.9,
                            label=lab if e < 0 else None)
        ax.set_ylim(-0.25, 0.75)
        ax.set_xlim(-0.45, 2.6)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_ylabel("height (m)")
    axs[0].legend(fontsize=7, loc="upper right", ncol=2)
    axs[1].set_xlabel("distance ahead of the middle axle (m)")
    for ax in axs:
        ax.set_ylim(-0.25, 0.75)
    fig.suptitle("What each sensor sees at a curb ramp and at a curb (side view, geometry only, not measured)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    main()
