#!/usr/bin/env python3
"""Generate the Gazebo (SDF) model of the cart from params/cart.yaml.

Usage:
    python tools/gen_model.py [--params params/cart.yaml] [--out cart_description/models/cart]
                              [--torque-limit NM] [--sensors]

The cart (decision D-013) is two driven wheels on one axle and two swivel casters behind it. base_link has its
origin on the ground under the middle of the drive axle. Each caster is a fork that turns freely about a vertical
pin and a wheel that trails behind the pin. The six-wheel rocker-bogie generator is in git history.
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


MESHES = ("body", "wheel_left", "wheel_right", "caster_fork", "caster_wheel")
G = 9.81


def mass_and_com(p: dict, payload: dict | None = None) -> tuple[float, list[float]]:
    """Total mass and centre of mass of the cart (with an optional payload), in base_link."""
    w, c, b, half = p["wheel"], p["caster"], p["body"], p["drivetrain"]["track_width"] / 2
    items = [(b["mass"], b["com"])]
    for sign in (1.0, -1.0):
        items.append((w["mass"], [0.0, sign * half, w["radius"]]))
        items.append((c["fork_mass"], [c["pin_x"], sign * c["pin_y"], c["radius"] + 0.05]))
        items.append((c["wheel_mass"], [c["pin_x"] - c["trail"], sign * c["pin_y"], c["radius"]]))
    if payload and payload.get("mass"):
        bk = b["bucket"]
        centre = [(bk["x_min"] + bk["x_max"]) / 2, 0.0, bk["z_min"] + 0.12]
        items.append((payload["mass"], [payload.get("x", centre[0]), payload.get("y", 0.0), payload.get("z", centre[2])]))
    m = sum(i[0] for i in items)
    return m, [sum(i[0] * i[1][k] for i in items) / m for k in range(3)]


def tip_limit(p: dict, payload_mass: float = 0.0, slope: float = 0.0) -> float:
    """Braking (m/s2) at which the cart starts to tip forward about the drive axle, driving down `slope`."""
    _, com = mass_and_com(p, {"mass": payload_mass} if payload_mass else None)
    a = math.atan(slope)
    return G * (-com[0] * math.cos(a) - com[2] * math.sin(a)) / com[2]


def lidar3d_top(p: dict) -> float:
    """Highest point of the forward 3D LiDAR's body, 0 if the cart has none."""
    L3 = p["sensors"].get("lidar3d")
    if not L3:
        return 0.0
    pitch, (sx, _, sz) = L3["pose"][4], L3["size"]
    return L3["pose"][2] + 0.5 * (sx * abs(math.sin(pitch)) + sz * abs(math.cos(pitch)))


def build(p: dict, torque_limit: float | None, sensors: bool | str, use_meshes: bool = False, lights: bool = True,
          lidar3d: bool = True) -> tuple[str, dict]:
    w, c, d, b = p["wheel"], p["caster"], p["drivetrain"], p["body"]
    r, half_track = w["radius"], d["track_width"] / 2
    motor = d["motor"]
    tq = torque_limit if torque_limit is not None else motor["sim_torque_limit"]
    max_wheel_speed = motor["no_load_rpm"] * 2 * math.pi / 60  # rad/s
    dark, grey, light = (0.12, 0.12, 0.13), (0.62, 0.64, 0.66), (0.85, 0.5, 0.15)

    parts: list[str] = []
    F, B, M = b["frame"], b["bucket"], b["mast"]
    boxes = {  # name: (size x, y, z, centre x, y, z)
        "frame": (F["x_max"] - F["x_min"], F["y"], F["z_max"] - F["z_min"], (F["x_min"] + F["x_max"]) / 2, 0.0, (F["z_min"] + F["z_max"]) / 2),
        "bucket": (B["x_max"] - B["x_min"], B["y"], B["z_max"] - B["z_min"], (B["x_min"] + B["x_max"]) / 2, 0.0, (B["z_min"] + B["z_max"]) / 2),
        "mast": (0.02, 0.02, M["z_max"] - F["z_max"], M["x"], M["y"], (M["z_max"] + F["z_max"]) / 2),
    }
    L3p = (p["sensors"].get("lidar3d") or {}).get("pose") if lidar3d else None
    if L3p:   # the post that carries the forward 3D LiDAR (and the camera below it), on the front top rail
        boxes["front_post"] = (0.02, 0.02, L3p[2] - F["z_max"], L3p[0] - 0.03, L3p[1], (L3p[2] + F["z_max"]) / 2)
    # Domain randomization (tools/dr_batch.py) may add a "randomization" block to a copy of the
    # params. cart.yaml itself never has one.
    rnd = p.get("randomization") or {}
    pay = rnd.get("payload") or {}
    body_m, com = b["mass"], list(b["com"])
    if pay.get("mass"):  # payload lumped into the body: combined mass and centre of mass
        pm = pay["mass"]
        pc = [pay.get("x", (B["x_min"] + B["x_max"]) / 2), pay.get("y", 0.0), pay.get("z", B["z_min"] + 0.12)]
        com = [(body_m * q + pm * k) / (body_m + pm) for q, k in zip(com, pc)]
        body_m += pm
    ixx, iyy, izz = box_inertia(body_m, F["x_max"] - F["x_min"], F["y"], B["z_max"] - F["z_min"])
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
        gn = sp.get("gnss", {})
        gstd = gn.get("noise_std_m", 0.014)
        # Gazebo applies the horizontal noise to latitude and longitude in DEGREES, the vertical one in metres
        gnoise = '<noise type="gaussian"><mean>0</mean><stddev>{}</stddev></noise>'
        # ZED-F9P antenna: Gazebo's NavSat sensor reports latitude/longitude from the world's <spherical_coordinates>
        gps = f"""
      <sensor name="navsat" type="navsat"><pose>{pose(gn['antenna_pose'])}</pose><always_on>1</always_on>
        <update_rate>{gn.get('rate', 5)}</update_rate><topic>gps/fix</topic><gz_frame_id>gnss_link</gz_frame_id>
        <navsat><position_sensing><horizontal>{gnoise.format(f'{gstd / 111320:.3e}')}</horizontal><vertical>{gnoise.format(gstd)}</vertical></position_sensing></navsat></sensor>""" if gn.get("antenna_pose") else ""
        # Forward-looking 3D LiDAR (proposed Unitree L2). The unit scans "spokes" that run from its axis out to
        # 6 deg past its base plane. With the Gazebo sensor's z axis laid along the unit's axis (that is what the
        # pose's pitch does), Gazebo's "horizontal" angle is the spoke number and its "vertical" angle is the
        # position along the spoke. Do not flatter the sensor: 216 spokes/s at 5.55 rev/s is 38.9 -> 38 spokes per
        # revolution; 64,000 points/s / 216 spokes/s is 296.3 -> 296 points per spoke; 38 x 296 = 11,248 points
        # per revolution against the real 64,000 / 5.55 = 11,532. Same pattern every revolution (the real
        # one drifts, which fills gaps over time: not modelled).
        l3 = ""
        L3 = sp.get("lidar3d") if lidar3d else None
        if L3:
            n_spoke = int(L3["spokes_per_s"] / L3["rev_per_s"])
            n_along = int(L3["points_per_s"] / L3["spokes_per_s"])
            l3 = f"""
      <sensor name="lidar3d" type="gpu_lidar"><pose>{pose(L3['pose'])}</pose><always_on>1</always_on>
        <update_rate>{L3['rev_per_s']}</update_rate><topic>lidar3d</topic><gz_frame_id>lidar3d_link</gz_frame_id>
        <lidar><scan><horizontal><samples>{n_spoke}</samples><resolution>1</resolution>
          <min_angle>{-math.pi:.5f}</min_angle><max_angle>{math.pi - 2 * math.pi / n_spoke:.5f}</max_angle></horizontal>
          <vertical><samples>{n_along}</samples><resolution>1</resolution>
          <min_angle>{math.radians(L3['elevation_min_deg']):.5f}</min_angle><max_angle>{math.pi / 2:.5f}</max_angle></vertical></scan>
          <range><min>{L3['range_min']}</min><max>{L3['range_max']}</max><resolution>0.001</resolution></range>
          <noise><type>gaussian</type><mean>0</mean><stddev>{L3['noise_std']}</stddev></noise></lidar></sensor>"""
        imu_sdf = f"""
      <sensor name="imu" type="imu"><pose>{pose(imu['pose'])}</pose><always_on>1</always_on>
        <update_rate>{imu['rate']}</update_rate><topic>imu</topic><gz_frame_id>imu_link</gz_frame_id></sensor>"""
        body_sensors = imu_sdf + gps if sensors == "position" else f"""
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
          <clip><near>0.05</near><far>50</far></clip></camera></sensor>{tof}{gps}{l3}"""
    lamps = ""
    L_ = (p["sensors"].get("lights") or {}) if lights else {}
    for i, lp in enumerate(L_.get("poses", [])):
        half = math.radians(L_.get("cone_deg", 70)) / 2
        k = L_.get("intensity", 1.0)
        lamps += f"""
      <light name="headlight_{i}" type="spot"><pose>{' '.join(str(v) for v in lp)}</pose>
        <diffuse>{k} {k} {0.95 * k:.3f} 1</diffuse><specular>0.2 0.2 0.2 1</specular>
        <attenuation><range>{L_.get('range', 12.0)}</range><constant>0.2</constant><linear>0.08</linear><quadratic>0.02</quadratic></attenuation>
        <direction>1 0 0</direction>
        <spot><inner_angle>{half * 0.7:.3f}</inner_angle><outer_angle>{half:.3f}</outer_angle><falloff>1.0</falloff></spot>
        <cast_shadows>false</cast_shadows></light>"""
    colours = {"frame": grey, "bucket": light, "mast": grey, "front_post": grey}
    collisions = "".join(
        f'<collision name="{n}_collision"><pose>{cx:.4f} {cy:.4f} {cz:.4f} 0 0 0</pose>'
        f'<geometry><box><size>{sx:.4f} {sy:.4f} {sz:.4f}</size></box></geometry></collision>'
        for n, (sx, sy, sz, cx, cy, cz) in boxes.items())
    visuals = mesh_visual("body", "body", use_meshes) or "".join(
        f'<visual name="{n}_visual"><pose>{cx:.4f} {cy:.4f} {cz:.4f} 0 0 0</pose>'
        f'<geometry><box><size>{sx:.4f} {sy:.4f} {sz:.4f}</size></box></geometry>{material(colours[n])}</visual>'
        for n, (sx, sy, sz, cx, cy, cz) in boxes.items())
    parts.append(f"""
    <link name="base_link">
      {inertial(body_m, ixx, iyy, izz, f"{com[0]:.4f} {com[1]:.4f} {com[2]:.4f} 0 0 0")}
      {collisions}
      {visuals}{body_sensors}{lamps}
    </link>""")

    def friction(key: str, default: float) -> float:
        wf = rnd.get("wheel_friction") or {}
        return wf.get(key, wf.get("all", default))

    def tyre(name, x, y, radius, width, mass, mu, mesh):
        ixx_, iyy_, izz_ = cyl_inertia_y(mass, radius, width)
        cyl = f"<geometry><cylinder><radius>{radius}</radius><length>{width}</length></cylinder></geometry>"
        return f"""
    <link name="{name}"><pose>{x:.4f} {y:.4f} {radius} 0 0 0</pose>
      {inertial(mass, ixx_, iyy_, izz_)}
      <collision name="tyre_collision"><pose>0 0 0 1.5708 0 0</pose>{cyl}
        <surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision>
      {mesh_visual("wheel", mesh, use_meshes) or f'<visual name="tyre"><pose>0 0 0 1.5708 0 0</pose>{cyl}{material(dark)}</visual>'}
    </link>"""

    joints: list[str] = []
    drive_joints = {}
    for side, sign in (("left", 1.0), ("right", -1.0)):
        # --- driven wheel -------------------------------------------------------------------
        name = f"{side}_wheel"
        parts.append(tyre(name, 0.0, sign * half_track, r, w["width"], w["mass"], friction(side, w["friction"]), f"wheel_{side}"))
        wtq = tq * (rnd.get("wheel_torque_scale") or {}).get(side, 1.0)
        drive_joints[side] = f"{name}_joint"
        joints.append(revolute(drive_joints[side], "base_link", name, None, None, 0.01, effort=round(wtq, 4), velocity=max_wheel_speed))
        # --- swivel caster: the fork turns about a vertical pin, the wheel trails behind it -------
        fork, cw = f"{side}_caster_fork", f"{side}_caster_wheel"
        pin_z = c["radius"] + 0.05
        parts.append(f"""
    <link name="{fork}"><pose>{c['pin_x']} {sign * c['pin_y']} {pin_z:.4f} 0 0 0</pose>
      {inertial(c['fork_mass'], 3e-4, 3e-4, 2e-4)}
      {mesh_visual("fork", "caster_fork", use_meshes) or f'<visual name="fork"><pose>{-c["trail"] / 2} 0 0.02 0 0 0</pose><geometry><box><size>{c["trail"] + 0.03} 0.04 0.04</size></box></geometry>{material(grey)}</visual>'}
    </link>""")
        parts.append(tyre(cw, c["pin_x"] - c["trail"], sign * c["pin_y"], c["radius"], c["width"], c["wheel_mass"],
                          friction(f"{side}_caster", c["friction"]), "caster_wheel"))
        joints.append(f'<joint name="{fork}_swivel" type="revolute"><parent>base_link</parent><child>{fork}</child>'
                      f"<axis><xyz>0 0 1</xyz><dynamics><damping>0.005</damping></dynamics></axis></joint>")
        joints.append(revolute(f"{cw}_joint", fork, cw, None, None, 0.002))

    plugins = f"""
    <plugin filename="gz-sim-diff-drive-system" name="gz::sim::systems::DiffDrive">
      <left_joint>{drive_joints['left']}</left_joint><right_joint>{drive_joints['right']}</right_joint>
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
    mass, cart_com = mass_and_com(p)
    rear = min(F["x_min"], c["pin_x"] - c["trail"] - c["radius"])
    summary = {
        "mass_total_kg": round(mass, 3),   # cart only, without payload
        "payload_kg": round(pay.get("mass", 0.0), 3),
        "com_m": [round(v, 3) for v in cart_com],
        "drive_wheel_load_share": round((cart_com[0] - (c["pin_x"] - c["trail"])) / -(c["pin_x"] - c["trail"]), 2),
        "overall_length_m": round(max(F["x_max"], r) - rear, 3),
        "overall_width_m": round(d["track_width"] + w["width"], 3),
        "overall_height_m": round(max(M["z_max"] + 0.025, lidar3d_top(p)), 3),
        "body_underside_m": round(F["z_min"], 3),
        "wheel_torque_limit_nm": tq,
        "top_speed_no_load_mps": round(max_wheel_speed * r, 3),
        "tip_forward_braking_mps2": {
            "empty_flat": round(tip_limit(p), 2),
            "loaded_flat": round(tip_limit(p, p["mass_budget"]["payload_max"]), 2),
            "loaded_down_1in12": round(tip_limit(p, p["mass_budget"]["payload_max"], 1 / 12), 2),
        },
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
    w, c, d, b = p["wheel"], p["caster"], p["drivetrain"], p["body"]
    if not b["frame"]["y"] / 2 + 0.005 <= d["track_width"] / 2 - w["width"] / 2 + 1e-9:
        problems.append("the frame side overlaps the driven wheels")
    if c["pin_y"] + c["trail"] + c["radius"] > d["track_width"] / 2 + w["width"] / 2 + 1e-9:
        problems.append("a caster swings outside the width of the driven wheels")
    if 2 * c["radius"] + 0.02 > b["frame"]["z_min"] + 1e-9:
        problems.append("the casters do not fit under the frame")
    bk, fr = b["bucket"], b["frame"]
    if bk["x_min"] < fr["x_min"] or bk["x_max"] > fr["x_max"] or bk["y"] > fr["y"]:
        problems.append("the bucket overhangs the frame")
    if not 0.5 <= summary["drive_wheel_load_share"] <= 0.8:
        problems.append(f"driven wheels carry {summary['drive_wheel_load_share']:.0%} of the weight (want 50-80 %)")
    worst = min(summary["tip_forward_braking_mps2"].values())
    need = 1.5 * d.get("max_decel", d["max_accel"])
    if worst < need:
        problems.append(f"tips forward at {worst} m/s2 of braking; safety stops need {need} (1.5 x max_decel)")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", default=str(ROOT / "params/cart.yaml"))
    ap.add_argument("--out", default=str(ROOT / "cart_description/models/cart"))
    ap.add_argument("--torque-limit", type=float, default=None, help="override the per-wheel torque cap (N.m)")
    ap.add_argument("--sensors", action="store_true", help="include IMU, LiDAR, camera and ToF sensors")
    ap.add_argument("--position-sensors", action="store_true",
                    help="include only the IMU and the GPS antenna: nothing to render, so localisation tests run fast")
    ap.add_argument("--primitives", action="store_true", help="box/cylinder visuals even if CAD meshes exist")
    ap.add_argument("--grip", type=float, default=None, help="override tyre friction on every wheel (what-if)")
    ap.add_argument("--tof-rate", type=float, default=None, help="override the ToF update rate (CPU budget)")
    ap.add_argument("--no-lights", action="store_true", help="leave the two headlights out (night comparison)")
    ap.add_argument("--no-lidar3d", action="store_true", help="leave the forward 3D LiDAR out (the cart of D-015, for comparison)")
    args = ap.parse_args()

    p = yaml.safe_load(Path(args.params).read_text())
    if args.tof_rate is not None:
        p["sensors"].setdefault("tof", {})["rate"] = args.tof_rate
    if args.grip is not None:
        p.setdefault("randomization", {})["wheel_friction"] = {"all": args.grip}
    use_meshes = not args.primitives and all((MESH_DIR / f"{n}.glb").exists() for n in MESHES)
    sdf, summary = build(p, args.torque_limit, "position" if args.position_sensors else args.sensors, use_meshes, lights=not args.no_lights, lidar3d=not args.no_lidar3d)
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
