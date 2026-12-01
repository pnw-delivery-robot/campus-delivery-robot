# /// script
# dependencies = ["pyyaml"]
# ///
"""Rocker and bogie arms with their drive motors, each in its own link frame.

Rocker frame: origin at the rocker pivot. Bogie frame: origin at the bogie pivot.
Same frames as cart_description's SDF links, so these export straight to sim meshes.
Arms are 20 x 16 mm bars (aluminium, placeholder for Adrian's design); each driven wheel has a
Pololu 37D gearmotor coaxial with its axle, pointing inboard under the body.
"""
import math

import build123d as bd
from bd_materials import metals
from cad import model

from lib import params, style

BAR_H = 20.0     # bar depth in the X-Z plane
BAR_T = 16.0     # bar thickness along Y
MOTOR_R = 18.5   # Pololu 37D
MOTOR_L = 92.0   # gearbox + motor + encoder, approximate


def bar(p0, p1):
    """A bar in the link's X-Z plane from p0 to p1, each (x, z)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dz)
    angle = -math.degrees(math.atan2(dz, dx))
    mid = ((p0[0] + p1[0]) / 2, 0, (p0[1] + p1[1]) / 2)
    return bd.Pos(*mid) * (bd.Rot(0, angle, 0) * bd.Box(length + BAR_H, BAR_T, BAR_H))


def boss(x, z, r, length, y=0.0):
    return bd.Pos(x, y, z) * (bd.Rot(90, 0, 0) * bd.Cylinder(r, length))


def drive(x, z, side, wheel_y):
    """Motor inboard of the arm and the axle stub out to the wheel, at axle (x, z)."""
    motor = boss(x, z, MOTOR_R, MOTOR_L, y=-side * (BAR_T / 2 + MOTOR_L / 2))
    motor.label = "motor"
    motor.color = style.METAL
    stub_len = abs(wheel_y) - BAR_T / 2
    axle = boss(x, z, 6, stub_len, y=side * (BAR_T / 2 + stub_len / 2))
    axle.label = "axle"
    axle.color = style.METAL
    return [motor, axle]


def arm_part(points, pivot_r, label):
    shape = None
    for a, b in zip(points[:-1], points[1:]):
        shape = bar(a, b) if shape is None else shape + bar(a, b)
    shape = shape + boss(0, 0, pivot_r, BAR_T + 4)
    shape.material = metals.aluminum()
    shape.color = style.DARK
    shape.label = label
    return shape


def rocker_body(side: int):
    p = params.load()
    s, d = p["suspension"], p["drivetrain"]
    r = params.mm(p["wheel"]["radius"])
    px, pz = params.mm(s["rocker_pivot"]["x"]), params.mm(s["rocker_pivot"]["z"])
    bx, bz = params.mm(s["bogie_pivot"]["x"]) - px, params.mm(s["bogie_pivot"]["z"]) - pz
    fx, fz = params.mm(d["wheel_x"]["front"]) - px, r - pz
    wheel_y = params.mm(d["track_width"] / 2 - s["arm_y"])
    arm = arm_part([(fx, fz), (0, 0), (bx, bz)], 24, "rocker_arm")
    cap = boss(0, 0, 14, 3, y=side * (BAR_T / 2 + 3.5))
    cap.label, cap.color = "pivot_cap", style.ACCENT
    socket = boss(bx, bz, 20, BAR_T + 2)
    socket.label, socket.color = "bogie_socket", style.DARK
    return bd.Compound(children=[arm, cap, socket, *drive(fx, fz, side, wheel_y)], label="rocker")


def bogie_body(side: int):
    p = params.load()
    s, d = p["suspension"], p["drivetrain"]
    r = params.mm(p["wheel"]["radius"])
    px, pz = params.mm(s["bogie_pivot"]["x"]), params.mm(s["bogie_pivot"]["z"])
    mx, rx = params.mm(d["wheel_x"]["middle"]) - px, params.mm(d["wheel_x"]["rear"]) - px
    wz = r - pz
    wheel_y = params.mm(d["track_width"] / 2 - s["arm_y"])
    arm = arm_part([(mx, wz), (0, 0), (rx, wz)], 18, "bogie_arm")
    cap = boss(0, 0, 11, 3, y=side * (BAR_T / 2 + 3.5))
    cap.label, cap.color = "pivot_cap", style.ACCENT
    return bd.Compound(children=[arm, cap, *drive(mx, wz, side, wheel_y), *drive(rx, wz, side, wheel_y)],
                       label="bogie")


@model
def rocker_left():
    return rocker_body(+1)


@model
def rocker_right():
    return rocker_body(-1)


@model
def bogie_left():
    return bogie_body(+1)


@model
def bogie_right():
    return bogie_body(-1)


if __name__ == "__main__":
    rocker_left()
    rocker_right()
    bogie_left()
    bogie_right()
