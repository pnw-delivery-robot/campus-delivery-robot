# /// script
# dependencies = ["pyyaml"]
# ///
"""The whole cart, assembled from params: body, two driven wheels, two swivel casters (decision D-013).

place_links() returns every moving link in base_link; `swivel_deg` turns both caster forks about their pins
(0 = wheel trailing straight behind, the forward-driving pose). checks.py sweeps the full circle.
"""
import build123d as bd
from cad import model

from caster import PIN_ABOVE_AXLE, caster_fork, caster_wheel
from frame import build_body
from lib import params
from wheel import wheel_left, wheel_right


def place_links(swivel_deg: float = 0.0):
    p = params.load()
    c, r = p["caster"], params.mm(p["wheel"]["radius"])
    half = params.mm(p["drivetrain"]["track_width"]) / 2
    cr, trail = params.mm(c["radius"]), params.mm(c["trail"])
    links = [("wheel_left", bd.Pos(0, half, r) * wheel_left().shape), ("wheel_right", bd.Pos(0, -half, r) * wheel_right().shape)]
    for sy, name in ((1, "left"), (-1, "right")):
        at_pin = bd.Pos(params.mm(c["pin_x"]), sy * params.mm(c["pin_y"]), cr + PIN_ABOVE_AXLE) * bd.Rot(0, 0, swivel_deg)
        links.append((f"caster_fork_{name}", at_pin * caster_fork().shape))
        links.append((f"caster_wheel_{name}", at_pin * bd.Pos(-trail, 0, -PIN_ABOVE_AXLE) * caster_wheel().shape))
    return links


def cart_at(swivel_deg: float = 0.0, lid=True):
    children = [build_body(lid)]
    for label, shape in place_links(swivel_deg):
        shape.label = label
        children.append(shape)
    return bd.Compound(children=children, label="cart")


@model
def cart():
    return cart_at()


@model
def cart_open():
    """Without the lid over the electronics, so the Jetson and its neighbours can be seen. This one goes to Onshape."""
    return cart_at(lid=False)


@model
def cart_turning():
    """Casters swung sideways, as in a turn on the spot."""
    return cart_at(swivel_deg=90.0)


if __name__ == "__main__":
    cart()
    cart_open()
    cart_turning()
