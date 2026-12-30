"""Does the cart tip when it drives off a drop (a kerb, a step), by height, by the angle to its edge and by load? Run in the folder that setup.sh makes. About 5 minutes on 3 cores."""
import itertools
import math
from multiprocessing import Pool

from imp import *                      # noqa: F403 - the study's own cart: draw, realise, build_xml, Path, R, W0, mujoco

LOADS = {"empty": (0.0, (-.296, 0, .5)), "5 kg in the middle": (5.0, (-.296, 0, .5)), "5 kg badly placed": (5.0, (-.202, -.10, .6016))}


def off_the_kerb(h, angle, cargo, cg, v=.55, seconds=6.0):
    """angle: between the way it drives and the edge, 90 = straight off. v under 0: backwards, a caster first. Returns the largest tilt in degrees, 90 = it lies down. The motors keep driving."""
    q = draw(5)
    q.update(cargo=cargo, cargo_z=cg[2], lip_mm=0., bumps=[(.9, 0, 0.)], grade=0., estop=0)
    p = realise(q, {"all": 0.})
    p.update(mu=[.75] * 4, patch_ratio=None, cross=0., grade=0., slide=(0, 0), cg=cg, cargo=cargo, lip_mm=0., one_sided=0, lip_skew=0)
    a = math.radians(angle)
    n, (px, py) = (math.sin(a), -math.cos(a)), (1.0, 0. if angle > 80 else -.277)       # the edge passes the right tyre 1 m ahead
    if v < 0:
        n, (px, py) = (-math.sin(a), -math.cos(a)), (-1.0, 0. if angle > 80 else -.17)     # the right caster
    slab = f'<geom type="box" class="ground" pos="{px - 3 * n[0]} {py - 3 * n[1]} {h / 2}" size="3 8 {h / 2}" euler="0 0 {math.degrees(math.atan2(n[1], n[0]))}"/>'
    floor = 'size="60 60 .1" class="ground"/>'
    m = mujoco.MjModel.from_xml_string(build_xml(p, Path(6., 2., .8, 12.), .001).replace(floor, floor + slab, 1))
    d, c, most = mujoco.MjData(m), m.body("cart").id, 0.
    d.qpos[2] += h
    dof = [m.joint(j).dofadr[0] for j in ("dL", "dR")]
    mujoco.mj_step(m, d, 200)
    while d.time < seconds:
        for k in (0, 1):
            d.ctrl[k] = max(-.65, min(.65, v / R / W0 + .8 * (v / R - d.qvel[dof[k]])))
        mujoco.mj_step(m, d, 5)
        most = max(most, math.degrees(math.acos(min(1., d.xmat[c][8]))))
        if most > 70:
            return 90
    return round(most)


def job(x):
    h, angle, load, v = x
    return x, off_the_kerb(h, angle, *LOADS[load], v=v, seconds=6.0 if v > 0 else 11.0)


if __name__ == "__main__":
    ways, heights, angles = {"forward": .55, "backwards": -.2}, (.05, .08, .10, .12, .15, .20), (10, 20, 30, 45, 90)
    with Pool(3) as P:
        got = dict(P.imap_unordered(job, itertools.product(heights, angles, LOADS, ways.values())))
    for way, v in ways.items():
        for load in LOADS:
            for h in heights:
                print(f"{way:9} {load:18} {100 * h:3.0f} cm  " + "  ".join(f"{a} deg: {'TIPPED' if got[h, a, load, v] == 90 else got[h, a, load, v]}" for a in angles), flush=True)
