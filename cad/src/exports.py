# /// script
# dependencies = ["pyyaml"]
# ///
"""Standing deliverables. Run after any CAD or params change:

    cad run src/exports.py            # STEP + sim meshes + renders
    cad run src/exports.py --no-renders

- cad/STEP/cart.step                           the whole cart, lid off, for Adrian / Onshape (git-ignored; CI artifact)
- cart_description/meshes/*.glb                one mesh per kind of sim link, in the link's frame (committed,
                                               so the sim runs without the CAD toolchain)
- cad/renders/*.png                            fixed views, committed, compared on every PR
"""
import sys
from pathlib import Path

from cad import model

from cart import cart, cart_open, cart_turning
from caster import caster_fork, caster_wheel
from frame import body
from wheel import wheel_left, wheel_right

CAD = Path(__file__).resolve().parents[1]
REPO = CAD.parent
MESHES = REPO / "cart_description" / "meshes"
# cad's camera presets are world axes ("front" looks from -Y); the cart faces +X, so its
# front is the "right" preset and its left side is "back".
VIEWS = {  # name: (model, camera)
    "cart_iso": (cart, "35:18"),
    "cart_front": (cart, "right"),
    "cart_left_side": (cart, "back"),
    "cart_rear_iso": (cart, "215:20"),
    "cart_from_above": (cart, "40:58"),            # the deck parts and the bucket from above
    "cart_turning": (cart_turning, "215:20"),      # casters swung sideways
}

if __name__ == "__main__":
    (CAD / "STEP").mkdir(exist_ok=True)
    MESHES.mkdir(parents=True, exist_ok=True)
    model.export(cart_open(), CAD / "STEP/cart.step")
    for m in (body, wheel_left, wheel_right, caster_fork, caster_wheel):
        model.export(m(), MESHES / f"{m.__name__}.glb", tolerance=0.4, angle=8)
    if "--no-renders" not in sys.argv:
        (CAD / "renders").mkdir(exist_ok=True)
        for name, (m, cam) in VIEWS.items():
            m().snapshot(CAD / f"renders/{name}.png", preview=True, camera=cam, size_profile="simple")
    print("exports: done")
