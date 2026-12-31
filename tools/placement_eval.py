#!/usr/bin/env python3
"""Does each bought part sit where it can do its job? Geometry only: exact, and it runs in seconds.

    python tools/placement_eval.py                       # prints the tables, writes JSON + a picture
    python tools/placement_eval.py --out docs/reports/2026-12-02-placement

Reads params/cart.yaml (where things are) and params/components.yaml (what was bought). Rules it checks are
in .claude/skills/component-placement/SKILL.md. Four questions:

  tof     can the drop-off sensors tell a legal 1:12 curb ramp from a real drop, far enough ahead to stop?
  lidar   what does the scan plane see and miss at each candidate height and position?
  camera  when is the ground, and a whole person, in the frame?
  layout  do the parts on the deck fit inside the frame without overlapping, and how long are the cables?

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


def tof_candidate(name, x, z, pitch_deg, fov_deg, zones, noise, rate, front_edge, v_service, accel, front_axle, nose, yaw=0.0):
    """zones = 1: one reading. zones = 2: the VL53L1X region of interest moved to a near and a far zone
    (+/- 6 deg), two readings per sensor; the slope between the two ground points is the test. `yaw`: how far the sensor
    is turned outward, radians; what it sees lies that much less far ahead."""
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
        # level cart at the top of a ramp reads less than 1:12 (the near zone is still on the flat), but once the
        # body pitches on a ramp, level ground ahead reads a full 1:12 the other way: allow the whole 1:12
        ramp = max(max(stat("ramp", s) for s in starts), RAMP)
        dx = z / math.tan(p - off) - z / math.tan(p + off)
        sigma = math.sqrt(2) * noise * math.sin(p) / dx
    threshold = ramp + 3 * sigma
    smallest = None
    for h in np.arange(0.01, 0.31, 0.005):                                       # smallest drop that beats a ramp
        if max(stat("drop", s, h) for s in starts) > threshold:
            smallest = round(float(h), 3)
            break
    lookahead = x + hit * math.cos(yaw) - front_edge                                             # ahead of the front tyre
    # fastest speed at which the cart still stops before the tyre reaches what the sensor just saw
    t = 1 / (rate / zones) + LATENCY
    v_max = max(0.0, -accel * t + math.sqrt((accel * t) ** 2 + 2 * accel * max(lookahead, 0)))
    near_hit = x + math.cos(yaw) * z / math.tan(p + f / 2 + (math.radians(6) if zones == 2 else 0))
    return {"name": name, "x_m": x, "z_m": z, "pitch_deg": pitch_deg, "fov_deg": fov_deg, "zones": zones,
            "flat_range_m": round(flat, 3), "lookahead_past_front_tyre_m": round(lookahead, 3),
            "legal_ramp_reads_as": round(ramp, 3), "unit": "m of extra range" if zones == 1 else "slope",
            "smallest_drop_told_from_a_ramp_m": smallest, "sees_15cm_curb": smallest is not None and smallest <= CURB,
            "max_speed_to_stop_in_time_mps": round(v_max, 2), "stops_at_service_speed": v_max >= v_service,
            "cone_clears_bumper": near_hit > nose,          # nose: the cart's front, params footprint.x_max (the foam bumper on the anti-tip arms)
            "beam_meets_the_ground_ahead_of_the_nose_m": round(near_hit - nose, 3), "range_ok_in_sun_short_mode": flat * 1.6 < 1.3}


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
    """Do the parts on the deck fit inside the frame without overlapping, and how long are the cables?"""
    F, B = cart["body"]["frame"], cart["body"]
    rail = 0.020
    inside = (np.array([F["x_min"] + rail, -F["y"] / 2 + rail, B["deck_z"]]) * 1000,
              np.array([F["x_max"] - 0.005, F["y"] / 2 - rail, F["z_max"] - rail]) * 1000)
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
            problems.append(f"{key} sticks out of the frame by {max((inside[0] - lo).max(), (hi - inside[1]).max()):.0f} mm")
    S = cart["sensors"]
    mm = lambda pose: np.array(pose[:3]) * 1000  # noqa: E731
    # keep-out boxes: the LiDAR on its riser, the front uprights and the rear mast
    keep_out = {"the LiDAR": (mm(S["lidar"]["pose"]) - [40, 40, 60], mm(S["lidar"]["pose"]) + [40, 40, 30])}
    for ux in B["uprights_x"]:
        for sy in (1, -1):
            c = np.array([ux * 1000, sy * (F["y"] / 2 - rail / 2) * 1000, 0])
            keep_out[f"an upright at x = {ux}"] = (c - [10, 10, 0], c + [10, 10, 1000])
    m_ = B["mast"]
    keep_out["the rear mast"] = (np.array([m_["x"] * 1000 - 10, m_["y"] * 1000 - 20, 0]), np.array([m_["x"] * 1000 + 10, m_["y"] * 1000 + 20, 1000]))     # 20 x 40
    for key, (lo, hi, _) in boxes.items():
        for what, (klo, khi) in keep_out.items():
            if (lo < khi).all() and (hi > klo).all():
                problems.append(f"{key} is where {what} is")
    for (a, (alo, ahi, _)), (b, (blo, bhi, _)) in itertools.combinations(boxes.items(), 2):
        if (alo < bhi - 0.5).all() and (blo < ahi - 0.5).all():
            problems.append(f"{a} overlaps {b}")
    m = sum(b[2] for b in boxes.values())
    com = sum((b[0] + b[1]) / 2 * b[2] for b in boxes.values()) / m
    room = inside[1] - inside[0]

    def run(a, b, slack=1.25):                                                           # routed along the axes
        return round(float(np.abs(np.array(a) - np.array(b)).sum()) * slack / 1000, 2)
    at = {k: (np.array(v["at"], float)) for k, v in comp["layout"].items()}
    half, r = cart["drivetrain"]["track_width"] / 2 * 1000, cart["wheel"]["radius"] * 1000
    motor = {"left": np.array([0, half - 60, r]), "right": np.array([0, -half + 60, r])}
    sx, sz = comp["switch_panel"]["main_switch"]
    switch = np.array([sx, -F["y"] / 2 * 1000 + 30, sz])
    # Who talks to whom (decision D-015): the Raspberry Pi drives and reads the sensors; the Jetson only gets the camera.
    cables = [
        ("OAK-D Lite -> Jetson", "USB 3", run(mm(S["camera"]["pose"]), at["jetson"]), 2.0),
        ("RPLIDAR C1 -> Pi", "USB 2", run(mm(S["lidar"]["pose"]), at["pi5"]), 5.0),
        ("ToF left -> Pi", "I2C", run(mm(S["tof"]["poses"][0]), at["pi5"]), 0.5),
        ("ToF right -> Pi", "I2C", run(mm(S["tof"]["poses"][1]), at["pi5"]), 0.5),
        ("ToF middle -> Pi", "I2C", run(mm(S["tof"]["middle"]), at["pi5"]), 0.5),
        ("near sensors at the back -> Pi", "RS485", run(mm(S["near"]["poses"][0]), at["near_link"]), 10.0),
        ("IMU -> Pi", "I2C", run(mm(S["imu"]["pose"]), at["pi5"]), 0.5),
        ("RoboClaw -> Pi", "USB 2", run(at["roboclaw"], at["pi5"]), 1.0),
        ("Pi <-> Jetson (its USB-C network link, not tried)", "USB 2", run(at["pi5"], at["jetson"]), 2.0),
        ("GPS -> Pi", "USB 2", run(at["gnss"], at["pi5"]), 2.0),
        *([("3D LiDAR -> Pi", "Ethernet", run(mm(S["lidar3d"]["pose"]), at["pi5"]), 5.0)]
          if S.get("lidar3d") else []),
        ("RoboClaw -> left motor and encoder", "motor + 5 V encoder", run(at["roboclaw"], motor["left"]), 1.5),
        ("RoboClaw -> right motor and encoder", "motor + 5 V encoder", run(at["roboclaw"], motor["right"]), 1.5),
        ("battery -> main switch", "power", run(at["battery"], switch), 0.6),
        ("main switch -> fuse block", "power", run(switch, at["fuse_disconnect"]), 0.6),
        ("fuse block -> contactor", "power", run(at["fuse_disconnect"], at["estop_contactor"]), 0.6),
        ("contactor -> RoboClaw", "power", run(at["estop_contactor"], at["roboclaw"]), 0.6),
    ]
    problems += [f"{n} is {L} m, over the {lim} m limit for {k}" for n, k, L, lim in cables if L > lim]
    return {"room_on_the_deck_mm": [round(float(v)) for v in room], "parts": len(boxes), "problems": problems,
            "deck_parts_mass_kg": round(m, 2), "deck_parts_com_mm": [round(float(v)) for v in com],
            "cables": [{"run": n, "kind": k, "length_m": L, "limit_m": lim, "ok": L <= lim} for n, k, L, lim in cables]}


def scan_plane_check(cart):
    """Does anything on the cart cross the LiDAR's scan plane inside its clear arc? At 0.26 m the curb sensors'
    brackets did, and the cart took its own front corners for obstacles (tests/furniture_detection_test.py, tag gazebo-final)."""
    S, w = cart["sensors"], cart["wheel"]
    plane = S["lidar"]["pose"][2]
    tyre_top = 2 * w["radius"]
    bracket_top = max(p[2] for p in S["tof"]["poses"]) + 0.012          # the bracket ends 12 mm above the sensor
    gaps = {"above_the_tyres_m": round(plane - tyre_top, 3), "above_the_curb_sensor_brackets_m": round(plane - bracket_top, 3)}
    return dict(gaps, plane_m=plane, need_m=0.03, ok=all(v >= 0.03 for v in gaps.values()))


def rear_view_check(cart):
    """What the cart cannot see: the arc behind the LiDAR, and how fast the tail moves through it in a pivot."""
    S, fp = cart["sensors"], cart["footprint"]
    blind = 360 - S["lidar"]["fov_deg"]
    tail = math.hypot(fp["x_min"], fp["half_width"])
    return {"lidar_blind_arc_deg": blind, "tail_radius_m": round(tail, 2),
            "tail_speed_at_0p8_rad_s_mps": round(0.8 * tail, 2),
            "note": "nothing looks behind (D-013 removed the rear camera and the ultrasonics); it backs up "
                    "only by hand, slowly, and a pivot swings the tail sideways through this arc"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    d, w, S = cart["drivetrain"], cart["wheel"], cart["sensors"]
    front_edge = cart["footprint"]["x_max"]   # the cart's front: the foam bumper, ahead of the frame and the tyres
    v, acc = d["service_speed"], d["max_accel"]
    brake = d.get("max_decel", acc)
    stop = v * v / (2 * brake) + v * (0.1 + LATENCY)
    tx, tz = S["tof"]["poses"][0][0], S["tof"]["poses"][0][2]
    tp = math.degrees(S["tof"]["poses"][0][4])
    vl = comp["sensors"]["tof"]
    # look-ahead is measured from the front of the driven tyres: they are the first wheels to reach a drop
    K = dict(front_edge=w["radius"], v_service=v, accel=S["tof"].get("brake", d.get("max_decel", acc)), front_axle=0.0, nose=front_edge, yaw=S["tof"]["poses"][0][5])
    tof = [tof_candidate("B  VL53L1X, full 27 deg cone, one reading", tx, tz, round(tp), vl["fov_deg"], 1, 0.005, 50, **K),
           tof_candidate("D  in the sim now (params/cart.yaml): VL53L1X, two zones", tx, tz, round(tp), vl["roi_fov_deg"], 2, 0.005, 50, **K)]
    best = tof[-1]
    lx, _, lz = S["lidar"]["pose"][:3]
    top = cart["body"]["bucket"]["z_max"]
    lidar = [
        lidar_candidate("current: on the sensor shelf at the front of the deck", lx, 0, lz, S["lidar"]["fov_deg"],
                        "rear 130 deg blocked by the uprights, battery and bucket; nothing covers it (see rear_view)", top, stop),
        lidar_candidate("high: on a mast above the bucket", lx, 0, top + 0.05, 360,
                        "full circle, but looks over children, benches, bollards and curbs", top, stop),
        lidar_candidate("low: under the deck", 0.12, 0, 0.12, 170,
                        "the driven wheels cut the arc; sees curbs but every ramp looks like a wall", top, stop)]
    cam = comp["sensors"]["stereo_camera"]
    cx, _, cz = S["camera"]["pose"][:3]
    cams = [camera_candidate("current: on the front top rail, level", cx, cz, 0, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0]),
            camera_candidate("top rail, 10 deg down", cx, cz, 10, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0]),
            camera_candidate("on the rear mast, 0.80 m, 10 deg down", -0.44, 0.80, 10, cam["colour_fov_deg"]["v"], cam["stereo_fov_deg"]["v"], cam["depth_range_m"][0])]
    res = {"note": "geometry on paper, not measured on a robot", "stopping_distance_at_service_speed_m": round(stop, 2),
           "service_speed_mps": v, "cart_front_m": front_edge, "tof": tof, "lidar": lidar, "camera": cams,
           "scan_plane": scan_plane_check(cart), "rear_view": rear_view_check(cart), "layout": layout_check(cart, comp)}
    if not res["scan_plane"]["ok"]:
        res["layout"]["problems"].append(f"something on the cart is within 3 cm of the LiDAR's scan plane: {res['scan_plane']}")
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
        F, K, C = B["frame"], B["bucket"], cart["caster"]
        ax.add_patch(plt.Rectangle((F["x_min"], F["z_min"]), F["x_max"] - F["x_min"], F["z_max"] - F["z_min"], fill=False, ec="#555", lw=2))
        ax.add_patch(plt.Rectangle((K["x_min"], K["z_min"]), K["x_max"] - K["x_min"], K["z_max"] - K["z_min"], color="#e0a060"))
        ax.plot([B["mast"]["x"]] * 2, [F["z_max"], B["mast"]["z_max"]], color="#555", lw=2)
        ax.add_patch(plt.Circle((0, cart["wheel"]["radius"]), cart["wheel"]["radius"], color="#444"))
        ax.add_patch(plt.Circle((C["pin_x"] - C["trail"], C["radius"]), C["radius"], color="#666"))
        A = cart.get("anti_tip")
        if A:
            ax.add_patch(plt.Circle((A["axle_x"], A["clearance"] + A["wheel"]["radius"]), A["wheel"]["radius"], color="#666"))
            ax.plot([F["x_max"], A["axle_x"]], [F["z_min"], A["clearance"] + A["wheel"]["radius"]], color="#555", lw=2)
        lx, _, lz = S["lidar"]["pose"][:3]
        ax.plot([lx, 3.4], [lz, lz], color="#e63946", lw=1.2, label=f"LiDAR scan plane ({lz:.2f} m): passes over a 15 cm curb")
        cx, _, cz = S["camera"]["pose"][:3]
        for sgn in (-1, 1):
            ax.plot([cx, cx + 3.2], [cz, cz + sgn * 3.2 * math.tan(math.radians(29))], color="#1d7fbf", lw=1, ls="--",
                    label="OAK-D Lite stereo field of view (58 deg)" if sgn < 0 else None)
        tx, tz = S["tof"]["poses"][0][0], S["tof"]["poses"][0][2]
        if best:
            p = math.radians(best["pitch_deg"])
            for off, lab in ((math.radians(6), "ToF: VL53L1X near zone"), (-math.radians(6), "ToF: VL53L1X far zone")):
                for e in (-1, 1):
                    ang = p + off + e * math.radians(7.5)
                    rr = 1.9
                    ax.plot([tx, tx + rr * math.cos(ang)], [best["z_m"], best["z_m"] - rr * math.sin(ang)], color="#2a9d8f" if off > 0 else "#264653", lw=0.9,
                            label=lab if e < 0 else None)
        ax.set_ylim(-0.25, 0.9)
        ax.set_xlim(-0.6, 2.6)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_ylabel("height (m)")
    axs[0].legend(fontsize=7, loc="upper right", ncol=2)
    axs[1].set_xlabel("distance ahead of the drive axle (m)")
    for ax in axs:
        ax.set_ylim(-0.25, 0.9)
    fig.suptitle("What each sensor sees at a curb ramp and at a curb (side view, geometry only, not measured)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    main()
