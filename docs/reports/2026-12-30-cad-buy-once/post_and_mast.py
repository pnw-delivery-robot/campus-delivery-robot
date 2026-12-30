#!/usr/bin/env python3
"""Hand sums for the front post (3D LiDAR) and the rear mast (E-stop button), each held by M5 screws straight through it into two cross rails 180 mm apart.
Nothing is measured. ASSUMED: the rail's stiffness (MISUMI's 0.742 cm4 scaled by weight, 0.45 to 0.50 kg/m), its yield (110 MPa, least for 6063-T5),
friction 0.15, a screw's clamping force 4,000 N at 4 N.m, joints 30 % softer than the bare rail.

    python post_and_mast.py
"""
from pathlib import Path

import yaml

P = yaml.safe_load((Path(__file__).resolve().parents[3] / "params/cart.yaml").read_text())
E, YIELD, MU, CLAMP, SOFT = 69e9, 110e6, 0.15, 4000.0, 1.3
INERTIA = 0.742e-8 * 0.45 / 0.50          # m4, one 20 x 20 rail
LOW, HIGH = 0.195, 0.375                  # heights of the two cross rails


def beam(force, at, rails):
    """A push at height `at`: bend (mm), stress (MPa), the load on the upper and lower screws' joint (N)."""
    a, up = HIGH - LOW, at - HIGH
    bend = SOFT * force * up**2 * (up + a) / (3 * E * INERTIA * rails)
    stress = force * up / (INERTIA * rails / 0.010)
    lower = force * up / a
    return 1e3 * bend, stress / 1e6, force + lower, lower


def main():
    lidar = P["sensors"]["lidar3d"]["pose"][2]
    bend, stress, up, _ = beam(50, lidar, 2)
    mass = 0.23 + 0.22 + 0.24 * 2 * 0.45 * (lidar - HIGH)            # LiDAR, its plates and rails, a quarter of the post
    hz = (50 / (bend / 1e3) / mass) ** 0.5 / 6.283
    print(f"front post, 50 N at the 3D LiDAR ({lidar:.2f} m): {bend:.1f} mm, {stress:.0f} MPa ({YIELD / 1e6 / stress:.1f} times to yield), "
          f"{up / 2:.0f} N on each upper screw, friction holds {MU * CLAMP:.0f}. Shakes at about {hz:.0f} a second")
    e = yaml.safe_load((Path(__file__).resolve().parents[3] / "params/components.yaml").read_text())["estop"]
    button = e["button_top_z"] / 1000
    off = 0.011 + e["wide"] / 2000                                   # the button faces up beside the mast: pressing it bends the mast by this lever, all the way down
    press = 200 * off / (INERTIA / 0.010) / 1e6
    print(f"rear mast, stop button pressed down with 200 N: {press:.0f} MPa ({YIELD / 1e6 / press:.1f} times to yield), {200 * off / 0.034:.0f} N on each screw of its offcut")
    for force, what in ((98, "test 12"), (200, "a hard hit from the side; it tips a free cart first")):
        bend, stress, up, _ = beam(force, button, 1)
        print(f"rear mast, {force} N sideways at the button ({button:.3f} m), {what}: {bend:.1f} mm, {stress:.0f} MPa ({YIELD / 1e6 / stress:.1f} times to yield), "
              f"{up:.0f} N on the upper screw, friction holds {MU * CLAMP:.0f}: {MU * CLAMP / up:.2f} times")


if __name__ == "__main__":
    main()
