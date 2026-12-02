# /// script
# dependencies = ["pyyaml"]
# ///
"""Standing deliverables. Run after any CAD or params change:

    cad run src/exports.py            # STEP + sim meshes + renders
    cad run src/exports.py --no-renders

- cad/STEP/cart.step, cart_lid_open.step,     assembly for Adrian / Onshape (git-ignored; CI artifact);
  cart_inside.step                            cart_inside has the bought parts and no shell
- cart_description/meshes/*.glb                one mesh per sim link, in the link's frame (committed,
                                               so the sim runs without the CAD toolchain)
- cad/renders/*.png                            fixed views, committed, compared on every PR
"""
import sys
from pathlib import Path

from cad import model

from arms import bogie_left, bogie_right, rocker_left, rocker_right
from body import body
from cart import cart, cart_lid_open, cart_on_a_bump
from components import cart_inside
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
    "cart_lid_open": (cart_lid_open, "40:24"),
    "cart_on_a_bump": (cart_on_a_bump, "back"),
    "cart_inside": (cart_inside, "40:42"),          # shell off: the bought parts on the base plate
}

if __name__ == "__main__":
    (CAD / "STEP").mkdir(exist_ok=True)
    MESHES.mkdir(parents=True, exist_ok=True)
    model.export(cart(), CAD / "STEP/cart.step")
    model.export(cart_lid_open(), CAD / "STEP/cart_lid_open.step")
    model.export(cart_inside(), CAD / "STEP/cart_inside.step")
    for m in (body, rocker_left, rocker_right, bogie_left, bogie_right, wheel_left, wheel_right):
        model.export(m(), MESHES / f"{m.__name__}.glb", tolerance=0.4, angle=8)
    if "--no-renders" not in sys.argv:
        (CAD / "renders").mkdir(exist_ok=True)
        for name, (m, cam) in VIEWS.items():
            m().snapshot(CAD / f"renders/{name}.png", preview=True, camera=cam, size_profile="simple")
    print("exports: done")
