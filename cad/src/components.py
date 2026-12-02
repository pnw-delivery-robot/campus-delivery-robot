# /// script
# dependencies = ["pyyaml"]
# ///
"""The bought parts inside the cart, at their real outer sizes, where params/components.yaml puts them.

Each part is a plain box (a cylinder for nothing yet): enough to see whether things fit, where the cables
run and what Adrian has to design mounts for. Not part of the `body` mesh the simulator shows; `cart_inside`
is the cart with the shell, tub and lid taken off. Fit, overlaps and cable lengths are checked by
tools/placement_eval.py, not here.
"""
import build123d as bd
import yaml
from cad import model

from body import build_body
from cart import place_links
from lib import params, style

COMPONENTS_FILE = params.PARAMS_FILE.with_name("components.yaml")
COLOUR = {"battery_20ah": "#2F6FB0", "roboclaw": "#C0392B", "jetson": "#6BAA2C", "teensy": "#1E8449",
          "pi5": "#B03A6E", "lte_router": "#D9D9D4", "dcdc": "#D68910", "dcdc_5v": "#D68910",
          "fuse_disconnect": "#7D3C98", "estop_contactor": "#F2C200"}
SHELL = ("tray", "upper", "visor", "rim", "lid", "lid_handle", "cargo_tub", "band", "hinge")


def internals_shapes():
    comp = yaml.safe_load(COMPONENTS_FILE.read_text())
    parts = {k: v for grp in ("sensors", "compute", "power") for k, v in comp[grp].items()}
    out = []
    for key, spec in comp["layout"].items():
        sx, sy, sz = parts[spec.get("part", key)]["size"]
        if spec.get("rot90"):
            sx, sy = sy, sx
        shape = bd.Pos(*spec["at"]) * bd.Box(sx, sy, sz)
        shape.label, shape.color = key, bd.Color(COLOUR.get(key, style.METAL))
        out.append(shape)
    p = params.load()
    T = p["body"]["tray"]
    plate = bd.Pos(0, 0, params.mm(T["z_min"]) + 4.5) * bd.Box(params.mm(T["x"]) - 12, params.mm(T["y"]) - 12, 3)
    plate.label, plate.color = "base_plate", bd.Color(style.METAL)
    out.append(plate)
    return out


@model
def internals():
    return bd.Compound(children=internals_shapes(), label="internals")


@model
def cart_inside():
    """Shell, tub and lid removed: base plate, the inside parts, the sensors, suspension and wheels."""
    keep = [s for s in build_body().children if not any(str(s.label).startswith(n) for n in SHELL)]
    children = internals_shapes() + keep
    for label, shape in place_links():
        shape.label = label
        children.append(shape)
    return bd.Compound(children=children, label="cart_inside")


if __name__ == "__main__":
    internals()
    cart_inside()
