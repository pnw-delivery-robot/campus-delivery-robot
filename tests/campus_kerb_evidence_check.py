#!/usr/bin/env python3
"""Every kerb of the campus needs a source (no simulator, no Unity, no build: it reads worlds_src/ only, about a minute).

    python tests/campus_kerb_evidence_check.py [--json out.json]

Jih, 25 Dec 2026: some streets were "just black blobs here and there because they got blocked by trees". Every half metre of
every car surface's edge is put in one of four classes:
  photo     the 2023 aerial at 15 cm shows a step in colour or brightness within 0.5 m of the kerb (median over 4.5 m along it)
  lidar     the photo does not, the 2018 lidar does: a step in echo strength or height between the two sides
  straight  neither does, but the stretch lies within 0.2 m of one straight line with the kerb 8 m before and after it,
            at least half of which is shown on each side
  guess     none of these: only a look on site settles it
It fails when the guesses pass LIMIT of all kerbs, so a street or car park cannot be drawn where nothing shows one.
"straight" is a conclusion, not a sighting: a driveway's dropped kerb inside such a stretch would be missed.
Where the half metres begin is chance, and it moved the guesses between 2.2 and 2.6 % on the same map, so a last digit that
differs from one processor to the next passed or failed the check. So every kerb is read STARTS times, its half metres beginning
25 mm further on each time, and the figure is the mean of all. With 10 readings a corner that moved by a millimetre still shifted
the figure by up to 0.035 of a percent, with 20 by 0.019 (40 redrawings each, 30 Dec 2026). tests/campus_kerb_same_test.py holds it to that.
Not covered: edges within 0.6 m of a building (its wall is the edge) and outside the photo. In one reading a stretch under 5 m
counts as shown.
"""
from __future__ import annotations

import argparse
import functools
import json
import sys
from pathlib import Path

import numpy as np
import shapely
import yaml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_buildings as cb  # noqa: E402 - the path is set above
import campus_ground as cg  # noqa: E402 - the path is set above
import campus_lidar as cl  # noqa: E402 - the path is set above
import campus_streets as cs  # noqa: E402 - the path is set above

LIMIT = 0.025               # share of the kerbs that may be a guess: 2.40 % on 30 Dec 2026, so some 20 m of new guesses fail. Lower it, never raise it
STEP = 5.0                  # grey levels: the smallest colour step taken as seen
SHORT, STRAIGHT, BESIDE = 5.0, 0.2, 8.0          # m
APART, STARTS = 0.5, 20                          # m between the points along a kerb, and how many beginnings they are read from
SAME = 0.005                                     # m: corners nearer than this are one, whichever computer drew them
FRAME = (-272, 393, -512, 462)                   # the photo, less a margin


def car_surface():
    extra = yaml.safe_load((cg.SRC / "pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)                                 # the walls where the model has them, not OpenStreetMap's 1.5 m off
    osm["buildings"] = osm["buildings"] + extra["buildings"]     # and those OpenStreetMap lacks
    patches = extra.get("site_patches", [])
    shape = cs.clean(cg.car_shape(extra), [hb["pts"] for hb in extra.get("house_blocks", [])],
                     [r["pts"] for r in osm["roads"] if r["name"] not in cs.STREETS], [sp["pts"] for sp in patches])
    return cg.patched(shape, [sp for sp in patches if sp.get("exact")]), osm


def lidar_points():
    a, b = cl.load_points(), cl.read_tiles("lidar_edge")
    q = {k: np.r_[a[k], b[k]] for k in ("x", "y", "z", "i", "nr", "cls")}
    g = np.isin(q["cls"], (2, 11)) & (q["nr"] <= 1)
    return np.c_[q["x"], q["y"]][g], q["z"][g] * 100, np.minimum(q["i"], 50000)[g] / 1000


@functools.cache
def photo_and_lidar():
    xy, z, echo = lidar_points()
    return cs._Photo(), (cKDTree(xy), xy, (echo, z))


def lidar_step(tree, xy, vals, p, n):
    """Is there a step in height or echo strength across the kerb points p (outward normals n)?"""
    ids = np.unique(np.concatenate([np.asarray(a, int) for a in tree.query_ball_point(p, 2)] + [np.zeros(0, int)]))
    if len(ids) < 16:
        return False
    _, k = cKDTree(p).query(xy[ids])
    ac = ((xy[ids] - p[k]) * n[k]).sum(1)
    a, b = ac < -.3, ac > .3
    if a.sum() < 6 or b.sum() < 6:
        return False
    for v in vals:
        v = v[ids]
        ma, mb = np.median(v[a]), np.median(v[b])
        sd = 1.25 * np.r_[np.abs(v[a] - ma), np.abs(v[b] - mb)].mean() + 1
        if abs(mb - ma) / (sd * np.sqrt(1 / a.sum() + 1 / b.sum())) > 5:
            return True
    return False


def tidy(ring):
    """The same closed line whichever computer drew it: millimetres, no doubled corners, beginning at its westernmost corner."""
    c = shapely.get_coordinates(ring)[:-1].round(3)
    c = np.roll(c, -int(np.lexsort((c[:, 1], c[:, 0].round(2)))[0]), 0)
    return shapely.remove_repeated_points(shapely.LinearRing(c), SAME)


def sample(ring, begin=0.0):
    """Points every half metre along a kerb from `begin` metres on, and the unit normals there."""
    c = shapely.get_coordinates(ring)
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    t = np.arange(0, along[-1], APART) + begin

    def at(s):
        return np.c_[np.interp(s % along[-1], along, c[:, 0]), np.interp(s % along[-1], along, c[:, 1])]
    u = at(t + 1) - at(t - 1)
    u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]
    return at(t), np.c_[-u[:, 1], u[:, 0]]


def photo_step(ph, p, n):
    """The strongest step in colour or brightness across the kerb at each point."""
    off = np.arange(-1.2, 1.21, .1)
    A = p[:, None] + n[:, None] * off[None, :, None]

    def step(band, scale):
        v = ph.ndi.median_filter(np.asarray(ph.at(A[..., 0], A[..., 1], band)) / scale, size=(9, 1), mode="wrap")
        return np.stack([v[:, j:j + 6].mean(1) - v[:, j - 6:j].mean(1) for j in range(7, len(off) - 6)], 1)
    return np.maximum(step(None, 1), np.abs(step(ph.lum, 2.5))).max(1)


def stretches(bad):
    """[(from, to)] of the points without a step round a closed kerb, at least SHORT long; a gap of two points does not end one.
    `to` may pass the last point: the line is closed, and where it begins means nothing."""
    n = len(bad)
    twice = np.r_[bad, bad, bad[:3]]
    shown = np.flatnonzero(~(twice[:n] | twice[1:n + 1] | twice[2:n + 2]))       # three shown points in a row: a stretch ends there
    if not len(shown):
        return [(0, n)] if n * APART >= SHORT else []
    out, i, end = [], int(shown[0]), int(shown[0]) + n
    while i < end:
        if not twice[i]:
            i += 1
            continue
        j = i
        while j < end and twice[j:j + 3].any():
            j += 1
        if (j - i) * APART >= SHORT:
            out.append((i, j))
        i = j
    return out


def goes_straight_on(p, i, j, dark):
    """Is the stretch i..j in one straight line with the kerb the photo shows on both sides of it?"""
    m = int(BESIDE / APART)
    q0, q1 = np.arange(i - m, i - 1) % len(p), np.arange(j + 1, j + m) % len(p)
    q = np.r_[q0, q1]
    c = p[q].mean(0)
    w = np.linalg.svd(p[q] - c)[2][1]
    return np.abs((p[np.r_[q, np.arange(i, j) % len(p)]] - c) @ w).max() <= STRAIGHT and max(dark[q0].mean(), dark[q1].mean()) <= .5


class Sources:
    """What a kerb is held against: the photo, the lidar, and where buildings and car surfaces are."""
    def __init__(self, shape, osm):
        self.ph, self.lidar = photo_and_lidar()
        self.shape = shape
        self.near = shapely.buffer(shapely.union_all([shapely.Polygon(b["pts"]) for b in osm["buildings"]]), 0.6)
        shapely.prepare(self.near)
        shapely.prepare(self.shape)

    def read(self, ring, begin):
        """(metres of this kerb looked at, [(from, to, class)] of the stretches the photo does not show), in points."""
        p, n = sample(ring, begin)
        n[shapely.contains_xy(self.shape, *(p + n * .3).T)] *= -1
        x, y = p.T
        ins = (x > FRAME[0]) & (x < FRAME[1]) & (y > FRAME[2]) & (y < FRAME[3]) & ~shapely.contains_xy(self.near, x, y)
        mine = [(i, j, lidar_step(*self.lidar, p[np.arange(i, j) % len(p)], n[np.arange(i, j) % len(p)]))
                for i, j in stretches(ins & (photo_step(self.ph, p, n) < STEP))]
        dark = np.zeros(len(p), bool)
        for i, j, k in mine:
            dark[np.arange(i, j) % len(p)] |= not k
        return ins.sum() * APART, [(i, j, "lidar" if k else "straight" if goes_straight_on(p, i, j, dark) else "guess") for i, j, k in mine]


def places(ring, count):
    """[(metres on average, from, to, share of the readings)] of the stretches of a kerb that got one class; count: how many
    readings gave it to each APART / STARTS of a metre."""
    if not count.any():
        return []
    fine = APART / STARTS
    lo = int(np.argmin(count))                                   # begin where fewest readings gave it, so none is cut in two
    c = np.r_[0, np.roll(count, -lo), 0]
    edge = np.flatnonzero(np.diff((c > 0).astype(np.int8)))
    at = [shapely.get_coordinates(ring.interpolate(((e + lo) * fine) % ring.length))[0].round(1).tolist() for e in edge]
    return [(c[a + 1:b + 1].sum() * fine / STARTS, at[k], at[k + 1], c[a + 1:b + 1].max() / STARTS)
            for k, (a, b) in enumerate(zip(edge, edge[1:])) if k % 2 == 0]


def read_kerbs(surface=None):
    """(metres of kerb, [the stretches where the photo shows no step, each with what says it is there]), the mean of all readings."""
    shape, osm = surface or car_surface()
    seen = Sources(shape, osm)
    roads = [(r["name"] or "drive", shapely.LineString(r["pts"])) for r in osm["roads"]]
    total, runs = 0.0, []
    for ring in shapely.get_rings(shapely.get_parts(shape)):
        if ring.length < 8:
            continue
        ring = tidy(ring)
        points = len(np.arange(0, ring.length, APART))
        count = {k: np.zeros(points * STARTS, int) for k in ("lidar", "straight", "guess")}
        for b in range(STARTS):
            m, mine = seen.read(ring, b * APART / STARTS)
            total += m / STARTS
            for i, j, what in mine:
                count[what][np.arange(i * STARTS + b, j * STARTS + b) % len(count[what])] += 1
        for what, c in count.items():
            for length, frm, to, share in places(ring, c):
                mid = shapely.Point(np.mean([frm, to], 0))
                d, name = min((g.distance(mid), nm) for nm, g in roads)
                runs.append(dict(length_m=round(length, 3), frm=frm, to=to, share=share, what=what, where=name if d < 9 else "car park or drive"))
    return total, sorted(runs, key=lambda q: -q["length_m"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    total, runs = read_kerbs()
    s = {k: sum(q["length_m"] for q in runs if q["what"] == k) for k in ("lidar", "straight", "guess")}
    print(f"{total:.0f} m of kerb: photo {total - sum(s.values()):.0f}, lidar {s['lidar']:.0f}, straight {s['straight']:.0f}, "
          f"guess {s['guess']:.0f} ({100 * s['guess'] / total:.2f} %, at most {100 * LIMIT:.1f} %)")
    for q in [q for q in runs if q["what"] == "guess"][:12]:
        print(f"  {q['length_m']:5.1f} m  {q['frm']} to {q['to']}  {q['where']}, a guess in {q['share']:.0%} of the readings")
    if a.json:
        a.json.write_text(json.dumps(dict(kerb_m=round(total), **{k: round(v) for k, v in s.items()}, runs=runs), indent=0))
    ok = s["guess"] <= LIMIT * total
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
