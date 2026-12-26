# /// script
# dependencies = ["pyyaml"]
# ///
"""Strength-check models. cad run fea_models.py, export each to <folder>/<name>.step, then run_fea.py.

The printed mounts are glued to a stiff sensor block and held at their screw sleeves. The mast is one bonded assembly from
the top cross rail to the 3D LiDAR; its rails are square tubes with the real rail's bending stiffness. Bonded joints are
stiffer than bolted ones, so the movement it gives is a lower limit. Half a millimetre is left between the post's end and
the rail, and between the rail and the tube: only the plates and the corner brackets carry load there.
"""
import sys
from pathlib import Path

import build123d as bd
from cad import model

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "cad" / "src"))
import sensor_mounts as m  # noqa: E402

RAIL_BORE = (20 ** 4 - 12 * 7420) ** 0.25           # MISUMI HFS5-2020: I = 7,420 mm4
BORE_X, BORE_Y = 16.62, 34.19                       # HFS5-2040 across the cart: 13,580 fore and aft, 51,300 sideways


def group(name, **parts):
    for k, v in parts.items():
        v.label = k
    return bd.Compound(children=list(parts.values()), label=name)


def rail(x0, x1, y0, y1, z0, z1, axis):
    b, c = RAIL_BORE / 2, [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]
    box = [[c[i] - b, c[i] + b] for i in range(3)]
    box[axis] = [[x0, x1], [y0, y1], [z0, z1]][axis]
    box[axis] = [box[axis][0] - 1, box[axis][1] + 1]
    return m.ext(x0, x1, y0, y1, z0, z1) - m.ext(*box[0], *box[1], *box[2])


def post(end):
    x, y = BORE_X / 2, BORE_Y / 2
    return m.ext(-40, -20, -m.POST_Y, m.POST_Y, end, m.POST_TOP) - m.ext(-30 - x, -30 + x, -y, y, end - 1, m.POST_TOP + 1)


def head():
    a, b, c, d = (m.l2_at(-m.T - x, t) for x, t in ((20, -88), (0, -88), (0, 52), (20, 52)))
    e = (20 - BORE_X) / 2
    bore = [m.l2_at(-m.T - x, t) for x, t in ((20 - e, -89), (e, -89), (e, 53), (20 - e, 53))]
    return m.prism([a, b, c, d], -m.POST_Y, m.POST_Y) - m.prism(bore, -BORE_Y / 2, BORE_Y / 2)


def front(y):
    return m.hf.wedge((-20, y, 385), (1, 0, 0), (0, 0, 1), (0, 1, 0)) - m.ext(-21, -19.4, y - 15, y + 15, 384, 386)


def mast(name, end):
    """end: height of the post's lower end. 385 is glued to the rail under it, 385.5 does not touch it."""
    p = m.poses()
    tx, tz, w = -20 + m.TUBE, 385 - m.TUBE, m.WALL
    return group(
        name, sensor=m.rod(p["l2_base"], p["l2_axis"], 65, 75), plate=m.l2_plate(), head=head(),
        cheek_l=m.l2_cheek(1), cheek_r=m.l2_cheek(-1), post=post(end),
        cross=rail(-40, -20, -180, 180, 365, 385, 1), tee=m.foot_tee(),
        tube=m.ext(-19.5, tx, -200, 200, tz, 385) - m.ext(-19.5 + w, tx - w, -201, 201, tz + w, 385 - w),
        bracket_f=front(-10), bracket_g=front(10),
        bracket_l=m.hf.wedge((-30, 20, 385), (0, 1, 0), (0, 0, 1), (1, 0, 0)),
        bracket_r=m.hf.wedge((-30, -20, 385), (0, -1, 0), (0, 0, 1), (1, 0, 0)))


@model
def fea_mast():
    return mast("fea_mast", 385.5)


@model
def fea_mast_clamped():
    return mast("fea_mast_clamped", 385.0)


@model
def fea_camera():
    p = m.poses()
    return group("fea_camera", mount=m.camera_plate(),
                 sensor=m.ext(m.CAM_X, m.CAM_X + 17.5, -45.5, 45.5, p["cam_z0"], p["cam_z0"] + 28))


@model
def fea_c1():
    p = m.poses()
    x, z = p["c1_x"], p["c1_base"]
    return group("fea_c1", mount=m.c1_stool(), sensor=m.ext(x - 27.8, x + 27.8, -27.8, 27.8, z, z + 41.3))


@model
def fea_tof():
    """The curb board pushed by a hand: a stiff pad on the leaning face."""
    q, n, _ = m.tof_face(m.poses(), 0, 2.5, -2.2)
    pad = bd.Plane(origin=m.add(q, n, 1.0), x_dir=m.Y, z_dir=n).location * bd.Box(17.8, 8.0, 2.0)
    return group("fea_tof", mount=m.tof_block(0), sensor=pad)


if __name__ == "__main__":
    fea_mast()
    fea_mast_clamped()
    fea_camera()
    fea_c1()
    fea_tof()
