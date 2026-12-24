# /// script
# dependencies = ["pyyaml"]
# ///
"""A swivel caster in two links, as the simulator has it.

caster_fork: origin on the swivel pin, 50 mm above the wheel axle (the fork link's frame); its top
plate does not swivel and is in drive_mount.py. caster_wheel: origin at the axle centre, axle along Y. The wheel trails `caster.trail`
behind the pin when the cart drives forward.
"""
import build123d as bd
from cad import model

from lib import params, style

PIN_ABOVE_AXLE = 50.0   # tools/gen_model.py puts the fork link this far above the caster axle


def fork_shape():
    p = params.load()
    c = p["caster"]
    r, trail, w = params.mm(c["radius"]), params.mm(c["trail"]), params.mm(c["width"])
    top = params.mm(p["body"]["frame"]["z_min"]) - (r + PIN_ABOVE_AXLE)      # underside of the lower rail, fork frame
    yoke = top - 16                                                          # under the still plate (4 mm) and the ball race
    race = bd.Pos(0, 0, yoke + 6) * bd.Cylinder(24, 12) + bd.Pos(-trail / 2, 0, yoke - 2) * bd.Box(trail + 30, w + 14, 4)
    race.label, race.color = "caster_race", bd.Color(style.METAL)
    out = [race]
    for sy in (1, -1):
        leg = bd.Pos(-trail / 2, sy * (w / 2 + 5), (yoke - 4 - PIN_ABOVE_AXLE - 10) / 2) * bd.Box(trail + 30, 4, yoke - 4 + PIN_ABOVE_AXLE + 10)
        leg.label, leg.color = f"caster_leg_{'left' if sy > 0 else 'right'}", bd.Color(style.METAL)
        out.append(leg)
    return bd.Compound(children=out, label="caster_fork")


def wheel_shape():
    c = params.load()["caster"]
    r, w = params.mm(c["radius"]), params.mm(c["width"])
    tyre = bd.fillet((bd.Rot(90, 0, 0) * bd.Cylinder(r, w)).edges(), 5)
    tyre.label, tyre.color = "tyre", bd.Color(style.TYRE)
    hub = bd.Rot(90, 0, 0) * bd.Cylinder(r * 0.45, w + 2)
    hub.label, hub.color = "hub_face", bd.Color(style.HUB)
    return bd.Compound(children=[tyre, hub], label="caster_wheel")


@model
def caster_fork():
    return fork_shape()


@model
def caster_wheel():
    return wheel_shape()


if __name__ == "__main__":
    caster_fork()
    caster_wheel()
