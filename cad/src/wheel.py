# /// script
# dependencies = ["pyyaml"]
# ///
"""Drive wheel, 200 mm, in the wheel link's frame: origin at the axle centre, axle along Y.

wheel_left has its decorated face to +Y (outboard on the left side), wheel_right to -Y.
"""
import build123d as bd
from cad import model

from lib import params, style


def wheel_body(side: int):
    p = params.load()
    r = params.mm(p["wheel"]["radius"])
    w = params.mm(p["wheel"]["width"])
    face_y = side * w / 2

    tyre = bd.Rot(90, 0, 0) * bd.Cylinder(r, w)
    tyre = bd.fillet(tyre.edges(), 9)
    tyre = tyre - bd.Pos(0, face_y, 0) * (bd.Rot(90, 0, 0) * bd.Cylinder(r * 0.74, 8))
    tyre.label = "tyre"
    tyre.color = style.TYRE

    disc = bd.Pos(0, face_y - side * 3, 0) * (bd.Rot(90, 0, 0) * bd.Cylinder(r * 0.72, 4))
    disc.label = "hub_face"
    disc.color = style.HUB

    ring = bd.Pos(0, face_y - side * 0.5, 0) * (
        bd.Rot(90, 0, 0) * (bd.Cylinder(r * 0.36, 1.2) - bd.Cylinder(r * 0.30, 1.2)))
    ring.label = "accent_ring"
    ring.color = style.ACCENT

    return bd.Compound(children=[tyre, disc, ring], label="wheel")


@model
def wheel_left():
    return wheel_body(+1)


@model
def wheel_right():
    return wheel_body(-1)


if __name__ == "__main__":
    wheel_left()
    wheel_right()
