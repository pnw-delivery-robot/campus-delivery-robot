# /// script
# dependencies = ["pyyaml"]
# ///
"""Strength-check models of the drive plates and the rear mast (drive_mount.py, hybrid_frame.py).

cad run fea_drive.py, export both to <folder>/<name>.step, then: python run_fea_drive.py <folder>

fea_drive: both plates, both ties, the lower frame from the battery rail forward. The plates touch the side rails only at
their five screws (10 mm pads). Each long screw and its spacers are one 6 mm post, as stiff as a 4 mm steel screw in an aluminium
tube. The shaft touches each bearing on a narrow ring, so it can tilt, and has an arm down to the ground, where the tyre
touches. The motor is left out: it is meant to hold nothing. fea_rear_mast: the mast, its two foot plates and the two rear cross rails.
"""
import sys
from pathlib import Path

import build123d as bd
from cad import model

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fea_models import BORE_X, BORE_Y, RAIL_BORE, group, m, rail  # noqa: E402

import drive_mount as d  # noqa: E402
import hybrid_frame as hf  # noqa: E402
from lib import params  # noqa: E402


GAP = 1.2                                            # between plate and rail away from the screws: more than the solver bonds across


def side(sign):
    n = d.numbers()
    n["load_y"] = params.mm(params.load()["drivetrain"]["track_width"]) / 2
    mirror = (lambda s: s) if sign > 0 else (lambda s: bd.mirror(s, about=bd.Plane.XZ))
    t = "l" if sign > 0 else "r"
    gap = GAP
    plate = d.drive_plate().moved(bd.Location((0, -gap, 0)))
    for x in d.RAIL_SCREWS:
        plate += hf.rod((x, n["plate_out"] - gap - 1, n["rail_z"]), m.Y, gap + 1, 10)
    r, h = n["r"], n["half"]
    blocks = {}
    for name, y0 in (("block_i", n["inner"] - gap), ("block_o", n["outer"] - gap)):
        blocks[name] = hf.ext(-20, 20, y0, y0 + n["t"], r - 20, r + 20) - hf.rod((0, y0 - 1, r), m.Y, 9, 14)
    small = {"thin": d.motor_plate(sunk=False), "brakeplate": d.brake_plate(sunk=False), "outerplate": d.outer_plate(sunk=False)}
    out = {"plate": plate, **{k: v.moved(bd.Location((0, -gap, 0))) for k, v in small.items()}, **blocks}
    a = n["plate_in"] - gap
    # four long screws with their spacers, the three through the inner block and the four through the outer one. The brake itself is left out: it holds nothing here
    groups = {"post": (d.corners(*n["posts"]), a, n["outer"] - gap, ("plate", "thin", "brakeplate", "outerplate")),
              "ipost": (d.block_points(), a, n["brake_in"] - gap, ("plate", "thin", "brakeplate", "block_i")),
              "opost": (d.corners(h, h), n["outer_plate"] - gap, n["outer"] + n["t"] - gap, ("outerplate", "block_o"))}
    for g, (points, y0, y1, through) in groups.items():
        for k, (x, z) in enumerate(points):
            for q in through:
                out[q] -= hf.rod((x, y0 - 1, r + z), m.Y, 90, 6)
            out[f"{g}_{k}"] = hf.rod((x, y0, r + z), m.Y, y1 - y0, 6)
    load_y = n["load_y"]                                     # the middle of the tyre
    shaft = hf.rod((0, n["inner"] - gap - 2, r), m.Y, load_y - n["inner"] + gap + 2, 8) + hf.ext(-15, 15, load_y - 2, load_y + 6, 0, r + 15)
    for q in ("inner", "outer"):                             # each bearing lets the shaft tilt: it touches on a 1 mm wide ring
        shaft += hf.rod((0, n[q] - gap + n["t"] / 2 - 0.5, r), m.Y, 1, 14)
    out["shaft"] = shaft
    return {f"{k}_{t}": mirror(v).moved(bd.Location()) for k, v in out.items()}


@model
def fea_drive():
    n = d.numbers()
    parts = {**side(1), **side(-1)}
    y = n["plate_in"] - GAP
    for i, x in enumerate(d.TIE_X):
        parts[f"tie_{i}"] = rail(x - 10, x + 10, -y, y, d.TIE_Z - 10, d.TIE_Z + 10, 1)
    for s, t in ((1, "l"), (-1, "r")):
        parts[f"rail_{t}"] = rail(-140, 110, *sorted((s * 180, s * 200)), 185, 205, 0)
    parts["cross_back"] = rail(-160, -140, -200, 200, 185, 205, 1)
    parts["cross_front"] = rail(110, 130, -200, 200, 185, 205, 1)
    parts["cross_mid"] = rail(-40, -20, -180, 180, 185, 205, 1)
    for s, t in ((1, "l"), (-1, "r")):                       # the upright's foot: the frame above holds here
        parts[f"foot_{t}"] = hf.ext(-40, -20, *sorted((s * 180, s * 200)), 205, 215)
    return group("fea_drive", **parts)


@model
def fea_rear_mast():
    """20 x 40 mast on two foot plates. Plate, mast and rail touch only at the screws, on 10 mm pads."""
    n = hf.numbers()
    x0, x = n["x0"], n["mast_x"] - 2 * GAP                    # each face moved apart by GAP
    a, b = BORE_X / 2, BORE_Y / 2
    mast = hf.ext(x - 10, x + 10, -hf.MAST_Y, hf.MAST_Y, n["z0"], n["mast_z"]) - hf.ext(x - a, x + a, -b, b, n["z0"] - 1, n["mast_z"] + 1)
    parts = {}
    for i, z in enumerate((n["z0"], n["z1"] - 20)):
        parts[f"cross_{i}"] = rail(x0, x0 + 20, -180, 180, z, z + 20, 1)
        dz = z - 365
        tee = m.foot_tee().moved(bd.Location((x0 + 40 - GAP, 0, dz)))
        for y in m.TEE_Y:
            tee += hf.rod((x0 - GAP - m.T, y, 375 + dz), m.X, GAP + m.T, 10)
        for zz in m.TEE_Z:
            for y in m.ROWS:
                tee += hf.rod((x0 - GAP, y, zz + dz), (-1, 0, 0), GAP + m.T, 10)
        parts[f"plate_{i}"] = tee
    return group("fea_rear_mast", mast=mast, **parts)


if __name__ == "__main__":
    assert 14 < RAIL_BORE < 18
    fea_drive()
    fea_rear_mast()
