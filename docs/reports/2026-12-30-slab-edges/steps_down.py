"""Steps down between slabs: does the cart tip, hang or turn off, by height, for the cart in params/cart.yaml? SIMULATION ONLY, nothing measured.

    python steps_down.py full  N       N random drives for each height, the edge over the whole walk
    python steps_down.py half  N       the low part covers only one half of the walk: the cart's wheels can stand on both
    python steps_down.py sunken N      the ground comes up again behind the step: a sunken slab, a gutter
    python steps_down.py worst         the worst of everything at once: 1:12 down, 5 kg badly placed, braking hard at every place over the edge, then on from a stand
Run it in the folder that docs/reports/2026-12-30-cad-buy-once/sims/setup.sh makes. A minute or so on 4 cores."""
import collections
import math
import sys
from multiprocessing import Pool

import mujoco
import numpy as np
from imp import CR, KT, TR, Path, R, build_xml, draw, realise      # the study's own cart

X, CAP = 3.0, 6.0 * KT
LOADS = {"empty": (0.0, (-.296, 0, .5)), "5 kg": (5.0, (-.296, 0, .5)), "5 kg badly placed": (5.0, (-.202, -.10, .6016))}
HEIGHTS = (.015, .020, .025, .030, .035, .040, .050, .060, .080)


def down(h, skew=0., v=.55, mu=.75, load="empty", grade=0., cross=0., half=0, off=0., brake=None, tc=.02, again=None):
    """half: 1 the left, -1 the right half of the walk is the low one, 0 all of it; off: m the cart's middle is beside the end of the low part;
    again: m behind the edge where the ground is as high as before; tc: s, how soft the contact is; brake: m past the edge at which the drive axle is told to stop, for 1.5 s. -> (what happened, largest tilt against the ground in degrees, turned by)"""
    q = draw(5)
    cargo, cg = LOADS[load]
    q.update(cargo=cargo, cargo_z=cg[2], lip_mm=0., bumps=[(.9, 0, 0.)], grade=grade, estop=0)
    p = realise(q, {"all": 0.})
    p.update(mu=[mu] * 2 + [.8 * mu / .9] * 2, patch_ratio=None, cross=cross, grade=grade, slide=(0, 0), cg=cg, cargo=cargo, lip_mm=0., one_sided=0, lip_skew=0)
    s, c = math.sin(math.radians(skew)), math.cos(math.radians(skew))
    def slab(middle_x, middle_y, wide):        # its far side is the edge, turned by the skew about (X, 0)
        x, y = X + middle_x * c - middle_y * s, middle_x * s + middle_y * c
        return f'<geom type="box" class="ground" pos="{x} {y} {-h / 2 - .05}" size="4 {wide} {h / 2 + .05}" euler="0 0 {skew}"/>'
    upper = slab(-4, 0, 6)
    if again:
        upper += slab(4 + again, 0, 6)
    if half:                                   # beyond the edge the high ground goes on beside the low part
        upper += slab(4, -half * 3, 3)
    xml = build_xml(p, Path(9., 2., .8, 16.), .001, tc=tc)
    a = '<geom name="floor" type="plane"'; b = '<body name="cart" pos="0 0 0.003">'
    assert a in xml and b in xml
    xml = xml.replace(a, f'<geom name="floor" pos="0 0 {-h - .0001}" type="plane"').replace(b, upper + f'<body name="cart" pos="{X - .8} {off} .004">')
    m = mujoco.MjModel.from_xml_string(xml)
    d, body = mujoco.MjData(m), m.body("cart").id
    dof = [m.joint(n).dofadr[0] for n in ("dL", "dR")]
    for k in dof:
        d.qvel[k] = v / R
    d.qvel[0] = v
    for n in ("rL", "rR"):
        d.qvel[m.joint(n).dofadr[0]] = v / CR
    down_ = -np.array(m.opt.gravity) / np.linalg.norm(m.opt.gravity)
    asked, i, best, moved, most, held, turned = v, [0., 0.], -9., 0., 0., 0., 0.
    while d.time < 16:
        x, y = d.qpos[0], d.qpos[1] - off
        qq = d.qpos
        yaw = math.atan2(2 * (qq[3] * qq[6] + qq[4] * qq[5]), 1 - 2 * (qq[5] ** 2 + qq[6] ** 2))
        w, want = max(-.4, min(.4, -2.5 * yaw - 1.5 * y)), v
        if brake is not None and x > X + brake and held < 1.5:
            held, want, w, moved = held + .003, 0., 0., d.time
        asked += max(-2.2 * .003, min(1.0 * .003, want - asked))
        for k, sg in ((0, -1), (1, 1)):
            e = (asked + sg * w * TR / 2) / R - d.qvel[dof[k]]
            i[k] = max(-CAP, min(CAP, i[k] + e * 3. * .003))
            d.qfrc_applied[dof[k]] = max(-CAP, min(CAP, e * 1.2 + i[k]))
        mujoco.mj_step(m, d, 3)
        up = d.xmat[body].reshape(3, 3)[:, 2]
        most, turned = max(most, math.degrees(math.acos(min(1., up[2])))), max(turned, abs(math.degrees(yaw)))
        if up @ down_ < .5:
            return "TIPPED", 90., turned
        if x > X + .75 + .2 * abs(s) + (1.0 if half else again or 0.):
            return "over", most, turned
        if abs(y) > 1.0:
            return "off", most, turned
        if x > best + .01:
            best, moved = x, d.time
        if d.time - moved > 3:
            break
    return "stuck", most, turned


def drive(kw):
    return kw, down(**kw)


def random_drive(k, h, what):
    g = np.random.default_rng(7_000_000 + k)
    kw = dict(h=h, skew=float(g.uniform(-40, 40)), v=float(g.choice([.55, .45, .3])), mu=float(g.uniform(.4, .9)), load=str(g.choice(list(LOADS))), tc=float(g.choice([.02, .008])),
              grade=float(g.uniform(-.0833, .0833)), cross=float(g.uniform(-.04, .04)), brake=None if g.random() < .5 else float(g.uniform(-.1, .5)))
    if what == "sunken":
        kw |= dict(again=float(g.choice([.45, 1.0, 1.5, 2.5])), skew=float(g.uniform(-15, 15)))
    if what == "half":
        kw |= dict(half=int(g.choice([1, -1])), off=float(g.uniform(-.55, .55)), skew=float(g.uniform(-20, 20)))
    return kw


def show(rows, by):
    got = collections.defaultdict(list)
    for kw, r in rows:
        got[by(kw)].append(r)
    for k in sorted(got):
        r = got[k]
        print(f"{k}: {len(r)} drives, over {sum(q[0] == 'over' for q in r)}, tipped {sum(q[0] == 'TIPPED' for q in r)}, stuck {sum(q[0] == 'stuck' for q in r)}, off {sum(q[0] == 'off' for q in r)}; "
              f"largest tilt {max(q[1] for q in r):.1f} deg, turned at most {max(q[2] for q in r):.0f} deg", flush=True)


if __name__ == "__main__":
    what, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60
    if what == "worst":
        jobs = [dict(h=h, skew=s, load=q, grade=-.0833, mu=mu, brake=b, tc=tc) for h in HEIGHTS for s in (0, 25) for q in LOADS for mu in (.6, .9)
                for b in (-.05, .02, .1, .2, .3, .39, .45) for tc in (.02, .008)]
    else:
        jobs = [random_drive(k + 1000 * j, h, what) for j, h in enumerate(HEIGHTS) for k in range(n)]
    with Pool(4) as P:
        rows = list(P.imap_unordered(drive, jobs, chunksize=4))
    show(rows, lambda kw: f"{1000 * kw['h']:3.0f} mm")
