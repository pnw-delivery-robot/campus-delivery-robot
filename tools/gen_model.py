#!/usr/bin/env python3
"""Generate the Gazebo (SDF) model of the cart from params/cart.yaml.

Usage:
    python tools/gen_model.py [--params params/cart.yaml] [--out cart_description/models/cart]
                              [--torque-limit NM] [--sensors]

The rocker-bogie has a closed kinematic loop (the differential between the two rockers).
SDF/DART cannot take a link with two parent joints, so the differential is modelled as a
mimic constraint: right_rocker_joint = -1 * left_rocker_joint. The body pitch then equals
the average of the two rocker angles, which is what a real differential bar or gear does.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MESH_DIR = ROOT / "cart_description" / "meshes"   # written by `cad run cad/src/exports.py`


def box_inertia(m, x, y, z):
    return (m * (y * y + z * z) / 12, m * (x * x + z * z) / 12, m * (x * x + y * y) / 12)


def cyl_inertia_y(m, r, w):
    """Cylinder whose axis is the link's y axis."""
    side = m * (3 * r * r + w * w) / 12
    return (side, m * r * r / 2, side)


def inertial(m, ixx, iyy, izz, pose="0 0 0 0 0 0"):
    return (
        f"<inertial><pose>{pose}</pose><mass>{m:.4f}</mass>"
        f"<inertia><ixx>{ixx:.6f}</ixx><iyy>{iyy:.6f}</iyy><izz>{izz:.6f}</izz>"
        f"<ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>"
    )


def material(rgb):
    r, g, b = rgb
    return (
        f"<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse>"
        f"<specular>0.1 0.1 0.1 1</specular></material>"
    )


def bar_visual(name, p0, p1, thick, rgb):
    """A bar in the link's x-z plane from p0 to p1 (each (x, z) in the link frame)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dz)
    pitch = -math.atan2(dz, dx)
    cx, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    return (
        f'<visual name="{name}"><pose>{cx:.4f} 0 {cz:.4f} 0 {pitch:.5f} 0</pose>'
        f"<geometry><box><size>{length + thick:.4f} {thick:.4f} {thick * 2:.4f}</size></box></geometry>"
        f"{material(rgb)}</visual>"
    )


def revolute(name, parent, child, lower, upper, damping, extra_axis="", effort=None, velocity=None):
    limit = ""
    if lower is not None:
        limit += f"<lower>{lower:.5f}</lower><upper>{upper:.5f}</upper>"
    if effort is not None:
        limit += f"<effort>{effort:.4f}</effort>"
    if velocity is not None:
        limit += f"<velocity>{velocity:.4f}</velocity>"
    return (
        f'<joint name="{name}" type="revolute"><parent>{parent}</parent><child>{child}</child>'
        f"<axis><xyz>0 1 0</xyz>{extra_axis}<limit>{limit}</limit>"
        f"<dynamics><damping>{damping}</damping></dynamics></axis></joint>"
    )


def mesh_visual(name: str, link_mesh: str, use_meshes: bool) -> str:
    """A visual from the CAD export, or '' to fall back to primitives.

    cad writes GLBs in metres (root node scale 0.001) and Y-up (root node rotated -90 deg about X,
    the glTF convention). Gazebo Harmonic applies that root transform but does not convert Y-up
    back to Z-up, so the visual is rolled +90 deg to undo it (checked with tools/snapshot.py)."""
    if not use_meshes:
        return ""
    return (f'<visual name="{name}_cad"><pose>0 0 0 1.5708 0 0</pose><geometry><mesh>'
            f'<uri>model://cart/meshes/{link_mesh}.glb</uri></mesh></geometry></visual>')


def build(p: dict, torque_limit: float | None, sensors: bool, use_meshes: bool = False) -> tuple[str, dict]:
    w, d, s, b = p["wheel"], p["drivetrain"], p["suspension"], p["body"]
    r, half_track = w["radius"], d["track_width"] / 2
    motor = d["motor"]
    tq = torque_limit if torque_limit is not None else motor["sim_torque_limit"]
    max_wheel_speed = motor["no_load_rpm"] * 2 * math.pi / 60  # rad/s
    rp, bp, arm_y = s["rocker_pivot"], s["bogie_pivot"], s["arm_y"]
    wx = d["wheel_x"]
    dark, grey, accent, light = (0.12, 0.12, 0.13), (0.35, 0.36, 0.38), (0.95, 0.45, 0.1), (0.82, 0.83, 0.85)

    parts: list[str] = []
    mass_total = 0.0

    # --- body ---------------------------------------------------------------------------
    T, U, L = b["tray"], b["upper"], b["lid"]
    boxes = {  # name: (size x, y, z, centre z)
        "tray": (T["x"], T["y"], T["z_max"] - T["z_min"], (T["z_min"] + T["z_max"]) / 2),
        "upper": (U["x"], U["y"], U["z_max"] - U["z_min"], (U["z_min"] + U["z_max"]) / 2),
        "lid": (L["x"], L["y"], L["z_max"] - U["z_max"], (U["z_max"] + L["z_max"]) / 2),
    }
    hx = max(v[0] for v in boxes.values())
    hy = max(v[1] for v in boxes.values())
    # Domain randomization (tools/dr_batch.py) may add a "randomization" block to a copy of the
    # params. cart.yaml itself never has one.
    rnd = p.get("randomization") or {}
    pay = rnd.get("payload") or {}
    body_m, com = b["mass"], [0.0, 0.0, b["com_z"]]
    if pay.get("mass"):  # payload lumped into the body: combined mass and centre of mass
        pm = pay["mass"]
        pc = [pay.get("x", 0.0), pay.get("y", 0.0), pay.get("z", b["com_z"])]
        com = [(body_m * c + pm * q) / (body_m + pm) for c, q in zip(com, pc)]
        body_m += pm
    ixx, iyy, izz = box_inertia(body_m, hx, hy, L["z_max"] - T["z_min"])
    mass_total += body_m
    body_sensors = ""
    if sensors:
        sp = p["sensors"]
        imu, lid, cam = sp["imu"], sp["lidar"], sp["camera"]
        pose = lambda v: " ".join(str(x) for x in v)  # noqa: E731
        half = math.radians(lid.get("fov_deg", 360)) / 2
        tf = sp.get("tof", {})
        tof_half = math.radians(tf.get("fov_deg", 27)) / 2
        # VL53L1X: a 27 deg cone, modelled as a fan of rays in the VERTICAL plane (the sensor is rolled 90 deg, so
        # the scan's "horizontal" angle is elevation: negative = steeper down). cart_perception turns the fan
        # into the sensor's near and far zone readings. One LaserScan per sensor.
        tof = "".join(f"""
      <sensor name="tof_{i}" type="gpu_lidar"><pose>{tp[0]} {tp[1]} {tp[2]} 1.5708 {tp[4]} {tp[5]}</pose><always_on>1</always_on>
        <update_rate>{tf.get("rate", 25)}</update_rate><topic>tof/{'left' if tp[1] > 0 else 'right'}</topic>
        <gz_frame_id>tof_{'left' if tp[1] > 0 else 'right'}_link</gz_frame_id>
        <lidar><scan><horizontal><samples>{tf.get("rays", 19)}</samples><resolution>1</resolution><min_angle>{-tof_half:.4f}</min_angle><max_angle>{tof_half:.4f}</max_angle></horizontal>
          <vertical><samples>1</samples><resolution>1</resolution><min_angle>0</min_angle><max_angle>0</max_angle></vertical></scan>
          <range><min>{tf.get("range_min", 0.04)}</min><max>{tf.get("range_max", 1.3)}</max><resolution>0.001</resolution></range>
          <noise><type>gaussian</type><mean>0</mean><stddev>{tf.get("noise_std", 0.005)}</stddev></noise></lidar></sensor>""" for i, tp in enumerate(tf.get("poses", [])))
        body_sensors = f"""
      <sensor name="imu" type="imu"><pose>{pose(imu['pose'])}</pose><always_on>1</always_on>
        <update_rate>{imu['rate']}</update_rate><topic>imu</topic><gz_frame_id>imu_link</gz_frame_id></sensor>
      <sensor name="lidar" type="gpu_lidar"><pose>{pose(lid['pose'])}</pose><always_on>1</always_on>
        <update_rate>{lid['rate']}</update_rate><topic>scan</topic><gz_frame_id>lidar_link</gz_frame_id>
        <lidar><scan><horizontal><samples>{lid['samples']}</samples><resolution>1</resolution>
          <min_angle>{-half:.5f}</min_angle><max_angle>{half:.5f}</max_angle></horizontal></scan>
          <range><min>{lid['range_min']}</min><max>{lid['range_max']}</max><resolution>0.015</resolution></range>
          <noise><type>gaussian</type><mean>0</mean><stddev>{lid['noise_std']}</stddev></noise></lidar></sensor>
      <sensor name="camera" type="camera"><pose>{pose(cam['pose'])}</pose><always_on>1</always_on>
        <update_rate>{cam['rate']}</update_rate><topic>camera/image</topic><gz_frame_id>camera_link</gz_frame_id>
        <camera><horizontal_fov>{math.radians(cam['hfov_deg']):.4f}</horizontal_fov>
          <image><width>{cam['width']}</width><height>{cam['height']}</height></image>
          <clip><near>0.05</near><far>50</far></clip></camera></sensor>{tof}"""
    colours = {"tray": dark, "upper": grey, "lid": light}
    collisions = "".join(
        f'<collision name="{n}_collision"><pose>0 0 {cz:.4f} 0 0 0</pose>'
        f'<geometry><box><size>{sx} {sy} {sz:.4f}</size></box></geometry></collision>'
        for n, (sx, sy, sz, cz) in boxes.items())
    visuals = mesh_visual("body", "body", use_meshes) or "".join(
        f'<visual name="{n}_visual"><pose>0 0 {cz:.4f} 0 0 0</pose>'
        f'<geometry><box><size>{sx} {sy} {sz:.4f}</size></box></geometry>{material(colours[n])}</visual>'
        for n, (sx, sy, sz, cz) in boxes.items())
    parts.append(f"""
    <link name="base_link">
      {inertial(body_m, ixx, iyy, izz, f"{com[0]:.4f} {com[1]:.4f} {com[2]:.4f} 0 0 0")}
      {collisions}
      {visuals}{body_sensors}
    </link>""")

    joints: list[str] = []
    wheel_joint_names = {"left": [], "right": []}
    wheel_mass = w["mass"]
    wixx, wiyy, wizz = cyl_inertia_y(wheel_mass, r, w["width"])
    lim_r, lim_b = math.radians(s["rocker_limit_deg"]), math.radians(s["bogie_limit_deg"])

    for side, sign in (("left", 1.0), ("right", -1.0)):
        y_arm, y_wheel = sign * arm_y, sign * half_track
        # --- rocker: origin at the rocker pivot ----------------------------------------------
        m_rocker = s["rocker_mass"] + motor["mass"]  # arm + front motor
        front = (wx["front"] - rp["x"], r - rp["z"])
        to_bogie = (bp["x"] - rp["x"], bp["z"] - rp["z"])
        rx, ry, rz = box_inertia(m_rocker, abs(front[0]) + abs(to_bogie[0]), 0.02, abs(front[1]))
        mass_total += m_rocker
        parts.append(f"""
    <link name="{side}_rocker"><pose>{rp['x']} {y_arm} {rp['z']} 0 0 0</pose>
      {inertial(m_rocker, rx, ry, rz, f"{(front[0] + to_bogie[0]) / 2:.4f} 0 {front[1] / 2:.4f} 0 0 0")}
      {mesh_visual("rocker", f"rocker_{side}", use_meshes) or (bar_visual('arm_front', (0, 0), front, 0.02, dark) + bar_visual('arm_rear', (0, 0), to_bogie, 0.02, dark))}
    </link>""")
        mimic = ""
        if side == "right" and s["differential"]["type"] == "mimic":  # only for engines that support mimic
            mimic = (
                f'<mimic joint="left_rocker_joint" axis="axis"><multiplier>{s["differential"]["multiplier"]}</multiplier>'
                f"<offset>0</offset><reference>0</reference></mimic>"
            )
        joints.append(revolute(f"{side}_rocker_joint", "base_link", f"{side}_rocker", -lim_r, lim_r, s["joint_damping"], mimic))

        # --- bogie: origin at the bogie pivot ------------------------------------------------
        m_bogie = s["bogie_mass"] + 2 * motor["mass"]
        mid = (wx["middle"] - bp["x"], r - bp["z"])
        rear = (wx["rear"] - bp["x"], r - bp["z"])
        bx, by, bz = box_inertia(m_bogie, abs(mid[0]) + abs(rear[0]), 0.02, abs(mid[1]))
        mass_total += m_bogie
        parts.append(f"""
    <link name="{side}_bogie"><pose>{bp['x']} {y_arm} {bp['z']} 0 0 0</pose>
      {inertial(m_bogie, bx, by, bz, f"0 0 {mid[1] / 2:.4f} 0 0 0")}
      {mesh_visual("bogie", f"bogie_{side}", use_meshes) or (bar_visual('arm_mid', (0, 0), mid, 0.02, dark) + bar_visual('arm_rear', (0, 0), rear, 0.02, dark))}
    </link>""")
        joints.append(revolute(f"{side}_bogie_joint", f"{side}_rocker", f"{side}_bogie", -lim_b, lim_b, s["joint_damping"]))

        # --- wheels --------------------------------------------------------------------------
        for pos, parent in (("front", f"{side}_rocker"), ("middle", f"{side}_bogie"), ("rear", f"{side}_bogie")):
            name = f"{side}_{pos}_wheel"
            mass_total += wheel_mass
            mu = (rnd.get("wheel_friction") or {}).get(f"{side}_{pos}", w["friction"])
            wtq = tq * (rnd.get("wheel_torque_scale") or {}).get(f"{side}_{pos}", 1.0)
            parts.append(f"""
    <link name="{name}"><pose>{wx[pos]} {y_wheel} {r} 0 0 0</pose>
      {inertial(wheel_mass, wixx, wiyy, wizz)}
      <collision name="tyre_collision"><pose>0 0 0 1.5708 0 0</pose>
        <geometry><cylinder><radius>{r}</radius><length>{w['width']}</length></cylinder></geometry>
        <surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision>
      {mesh_visual("wheel", f"wheel_{side}", use_meshes) or f'<visual name="tyre"><pose>0 0 0 1.5708 0 0</pose><geometry><cylinder><radius>{r}</radius><length>{w["width"]}</length></cylinder></geometry>{material(dark)}</visual>'}
    </link>""")
            jn = f"{name}_joint"
            wheel_joint_names[side].append(jn)
            joints.append(revolute(jn, parent, name, None, None, 0.01, effort=round(wtq, 4), velocity=max_wheel_speed))

    left = "".join(f"<left_joint>{j}</left_joint>" for j in wheel_joint_names["left"])
    right = "".join(f"<right_joint>{j}</right_joint>" for j in wheel_joint_names["right"])
    diff = s["differential"]
    coupler = ""
    if diff["type"] == "coupler":
        coupler = f"""
    <plugin filename="gz-sim-python-system-loader-system" name="gz::sim::systems::PythonSystemLoader">
      <module_name>rocker_differential</module_name>
      <left_joint>left_rocker_joint</left_joint><right_joint>right_rocker_joint</right_joint>
      <stiffness>{diff['stiffness']}</stiffness><damping>{diff['damping']}</damping>
    </plugin>"""
    plugins = coupler + f"""
    <plugin filename="gz-sim-diff-drive-system" name="gz::sim::systems::DiffDrive">
      {left}{right}
      <wheel_separation>{d['track_width']}</wheel_separation><wheel_radius>{r}</wheel_radius>
      <max_linear_velocity>{d['max_speed']}</max_linear_velocity><min_linear_velocity>-{d['max_speed']}</min_linear_velocity>
      <max_linear_acceleration>{d['max_accel']}</max_linear_acceleration><min_linear_acceleration>-{d.get('max_decel', d['max_accel'])}</min_linear_acceleration>
      <topic>cmd_vel</topic><odom_topic>odom</odom_topic><tf_topic>tf</tf_topic>
      <frame_id>odom</frame_id><child_frame_id>base_link</child_frame_id><odom_publish_frequency>50</odom_publish_frequency>
    </plugin>
    <plugin filename="gz-sim-joint-state-publisher-system" name="gz::sim::systems::JointStatePublisher">
      <topic>joint_states</topic>
    </plugin>
    <plugin filename="gz-sim-odometry-publisher-system" name="gz::sim::systems::OdometryPublisher">
      <odom_frame>world</odom_frame><robot_base_frame>base_link</robot_base_frame>
      <odom_topic>ground_truth</odom_topic><tf_topic>ground_truth_tf</tf_topic>
      <dimensions>3</dimensions><odom_publish_frequency>50</odom_publish_frequency>
    </plugin>"""

    sdf = f"""<?xml version="1.0"?>
<!-- GENERATED by tools/gen_model.py from params/cart.yaml. Do not edit by hand. -->
<sdf version="1.11">
  <model name="{p['meta']['name']}">
    <self_collide>false</self_collide>{''.join(parts)}
    {''.join(joints)}{plugins}
  </model>
</sdf>
"""
    summary = {
        "mass_total_kg": round(mass_total - pay.get("mass", 0.0), 3),   # cart only, without payload
        "payload_kg": round(pay.get("mass", 0.0), 3),
        "overall_length_m": round(wx["front"] - wx["rear"] + 2 * r, 3),
        "overall_width_m": round(d["track_width"] + w["width"], 3),
        "overall_height_m": round(max(L["z_max"], p["sensors"]["lidar"]["pose"][2] + 0.021), 3),
        "body_underside_m": round(T["z_min"], 3),
        "wheel_torque_limit_nm": tq,
        "top_speed_no_load_mps": round(max_wheel_speed * r, 3),
    }
    return sdf, summary


def check(p: dict, summary: dict) -> list[str]:
    """Checks that fail the generation when the params are inconsistent."""
    e, problems = p["envelope"], []
    if summary["overall_length_m"] > e["length"]:
        problems.append(f"length {summary['overall_length_m']} m exceeds envelope {e['length']} m")
    if summary["overall_width_m"] > e["width"]:
        problems.append(f"width {summary['overall_width_m']} m exceeds envelope {e['width']} m")
    if summary["overall_height_m"] > e["height"]:
        problems.append(f"height {summary['overall_height_m']} m exceeds envelope {e['height']} m")
    if summary["mass_total_kg"] > p["mass_budget"]["all_up_max"] + 1e-6:
        problems.append(f"mass {summary['mass_total_kg']} kg exceeds budget {p['mass_budget']['all_up_max']} kg")
    body_half, arm_y = p["body"]["tray"]["y"] / 2, p["suspension"]["arm_y"]
    wheel_inner = p["drivetrain"]["track_width"] / 2 - p["wheel"]["width"] / 2
    if not body_half < arm_y - 0.01:
        problems.append("rocker arm overlaps the body side")
    if not arm_y + 0.01 <= wheel_inner + 1e-9:
        problems.append("rocker arm overlaps the wheels")
    cargo, up = p["cargo"]["size"], p["body"]["upper"]
    if cargo["x"] > up["x"] or cargo["y"] > up["y"]:
        problems.append("cargo tub does not fit inside the upper body")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", default=str(ROOT / "params/cart.yaml"))
    ap.add_argument("--out", default=str(ROOT / "cart_description/models/cart"))
    ap.add_argument("--torque-limit", type=float, default=None, help="override the per-wheel torque cap (N.m)")
    ap.add_argument("--sensors", action="store_true", help="include IMU, LiDAR, camera and ToF sensors")
    ap.add_argument("--primitives", action="store_true", help="box/cylinder visuals even if CAD meshes exist")
    ap.add_argument("--grip", type=float, default=None, help="override tyre friction on all six wheels (what-if)")
    ap.add_argument("--tof-rate", type=float, default=None, help="override the ToF update rate (CPU budget)")
    args = ap.parse_args()

    p = yaml.safe_load(Path(args.params).read_text())
    if args.tof_rate is not None:
        p["sensors"].setdefault("tof", {})["rate"] = args.tof_rate
    if args.grip is not None:
        p.setdefault("randomization", {})["wheel_friction"] = {
            f"{s}_{q}": args.grip for s in ("left", "right") for q in ("front", "middle", "rear")}
    use_meshes = not args.primitives and all(
        (MESH_DIR / f"{n}.glb").exists() for n in ("body", "rocker_left", "rocker_right", "bogie_left",
                                                   "bogie_right", "wheel_left", "wheel_right"))
    sdf, summary = build(p, args.torque_limit, args.sensors, use_meshes)
    summary["visuals"] = "cad meshes" if use_meshes else "primitives"
    problems = check(p, summary)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.sdf").write_text(sdf)
    if use_meshes:
        import shutil
        shutil.copytree(MESH_DIR, out / "meshes", dirs_exist_ok=True)
    (out / "model.config").write_text(
        f"""<?xml version="1.0"?>
<model><name>{p['meta']['name']}</name><version>{p['meta']['version']}</version>
<sdf version="1.11">model.sdf</sdf>
<description>Generated from params/cart.yaml</description></model>
"""
    )
    (out / "summary.yaml").write_text(yaml.safe_dump(summary, sort_keys=False))
    for k, v in summary.items():
        print(f"{k}: {v}")
    if problems:
        raise SystemExit("PARAM CHECK FAILED:\n  - " + "\n  - ".join(problems))
    print("param checks: ok")


if __name__ == "__main__":
    main()
