# /// script
# dependencies = ["pyyaml"]
# ///
"""The bought parts on the deck, at their real outer sizes, where params/components.yaml puts them.

Each part is a plain box: enough to see whether things fit and where the cables run. Fit, overlaps and cable
lengths are checked by tools/placement_eval.py, not here. frame.py adds these to the body.
"""
import build123d as bd
import yaml
from cad import model

from lib import params, style

COMPONENTS_FILE = params.PARAMS_FILE.with_name("components.yaml")
COLOUR = {"battery_20ah": "#2F6FB0", "roboclaw": "#C0392B", "jetson": "#6BAA2C", "pi5": "#B03A6E",
          "dcdc": "#D68910", "dcdc_5v": "#D68910", "dcdc_l2": "#D68910", "fuse_disconnect": "#7D3C98", "estop_contactor": "#F2C200", "board_control": "#2E7D32", "board_brake": "#2E7D32",
          "bus_minus": "#222222", "d1": "#222222", "fuse_f1": "#7D3C98"}


def load() -> dict:
    return yaml.safe_load(COMPONENTS_FILE.read_text())


def internals_shapes():
    comp = load()
    parts = {k: v for grp in ("sensors", "compute", "power") for k, v in comp[grp].items()}
    out = []
    for key, spec in comp["layout"].items():
        sx, sy, sz = parts[spec.get("part", key)]["size"]
        if spec.get("rot90"):
            sx, sy = sy, sx
        shape = bd.Pos(*spec["at"]) * bd.Box(sx, sy, sz)
        shape.label, shape.color = key, bd.Color(COLOUR.get(key, style.METAL))
        out.append(shape)
    return out


@model
def internals():
    return bd.Compound(children=internals_shapes(), label="internals")


if __name__ == "__main__":
    internals()
