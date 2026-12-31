# /// script
# dependencies = ["pyyaml"]
# ///
"""Drive wheel with its hub, in the wheel link's frame: origin in the middle of the tyre, axle along Y.

goBILDA Wasteland wheel 3616-0014-0192 with hub 1313-1632-4008, drawn plain from the maker's sizes (params/components.yaml
drive_axle). The core is hollow towards the cart; the hub, and the outer bearing block with it, sit inside. wheel_left has
its closed face to +Y (outboard on the left side), wheel_right to -Y.
"""
import build123d as bd
from cad import model

from components import load as load_components
from lib import params, style

OPENING = (48.0, 24.0)         # the eight openings: from the axle, across. By eye: measure the real ones
SHIELD = (136.0, 60.0, 4.0)    # a ring of the corrugated sheet inside the wheel, over those openings, tied through them: a finger does not get through the turning wheel. Across, hole, thickness
WASHER = (9.0, 4.3, 0.8)       # M4 washer under each screw head: across, hole, thickness
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def ring(y0, y1, d_out, d_in=0.0):
    """A disc or ring round the axle from y0 to y1."""
    s = bd.Plane(origin=(0, y0, 0), z_dir=(0, 1, 0)).location * bd.Cylinder(d_out / 2, y1 - y0, align=MIN)
    return s - bd.Plane(origin=(0, y0 - 1, 0), z_dir=(0, 1, 0)).location * bd.Cylinder(d_in / 2, y1 - y0 + 2, align=MIN) if d_in else s


def at(shape, x, z):
    return bd.Pos(x, 0, z) * shape


def wheel_body(side: int):
    p, axle = params.load(), load_components()["drive_axle"]
    r, half = params.mm(p["wheel"]["radius"]), params.mm(p["wheel"]["width"]) / 2
    web, hub = axle["wheel_web"], axle["hub"]
    outer = half - web["from_outside"]                     # the web's two faces, drawn for the left wheel
    inner = outer - web["thickness"]
    h = web["hole_pattern"] / 2
    corners = [(sx * h, sz * h) for sx in (1, -1) for sz in (1, -1)]

    tyre = bd.fillet(ring(-half, half, 2 * r).edges(), 9) - ring(-half - 1, half + 1, web["cavity"] + 6)
    core = ring(-half, half, web["cavity"] + 6, web["cavity"]) + ring(inner, outer, web["cavity"] + 1, web["bore"])
    for k in range(8):                                     # the openings between its spokes, sizes by eye
        core -= bd.Rot(0, 45 * k + 22.5, 0) * at(ring(inner - 1, outer + 1, OPENING[1]), OPENING[0], 0)
    wide, hole, thick = SHIELD
    assert wide / 2 >= OPENING[0] + OPENING[1] / 2 + 4 and hole / 2 <= OPENING[0] - OPENING[1] / 2 - 4 and wide < web["cavity"], "the ring inside the wheel does not cover its openings"
    shield = ring(inner - thick, inner, wide, hole)
    grip = ring(inner - hub["length"], inner - hub["flange"], hub["body"], 8) + ring(inner - hub["flange"], inner, 24, 8) \
        + ring(inner, inner + hub["boss"], web["bore"] - 0.1, 8)
    for a in (45, 135):
        arm = bd.Rot(0, a, 0) * (bd.Pos(0, inner - hub["flange"] / 2, 0) * bd.Box(2 * h * 2 ** 0.5 + 8, hub["flange"], 8))
        grip += arm - ring(inner - 10, inner + 1, 8)
    screws = []
    for i, (x, z) in enumerate(corners):
        core -= at(ring(inner - 1, outer + 1, 4.2), x, z)
        grip -= at(ring(inner - 10, inner + 1, 4), x, z)
        s = at(ring(outer + WASHER[2] - 16, outer + WASHER[2], 4) + ring(outer + WASHER[2], outer + WASHER[2] + 2.2, 7.6), x, z)
        screws.append((s, f"screw_wheel_{i}", style.DARK))
        screws.append((at(ring(outer, outer + WASHER[2], WASHER[0], WASHER[1]), x, z), f"washer_wheel_{i}", style.METAL))      # the web is plastic: the bare head pressed on 33 mm2 of it
    kids = []
    for s, label, colour in [(tyre, "tyre", style.TYRE), (core, "wheel_core", style.HUB), (grip, "wheel_hub", style.METAL), (shield, "wheel_shield", "#FFFDF2"), *screws]:
        s = s if side > 0 else bd.mirror(s, about=bd.Plane.XZ)
        s.label, s.color = label, bd.Color(colour)
        assert s.is_valid and s.volume > 0, label
        kids.append(s)
    return bd.Compound(children=kids, label="wheel")


@model
def wheel_left():
    return wheel_body(+1)


@model
def wheel_right():
    return wheel_body(-1)


if __name__ == "__main__":
    wheel_left()
    wheel_right()
