#!/usr/bin/env python3
"""Holes in the roofs of the landmarks layer: what someone looking down on them sees between two roof pieces.

    python tests/unity_look_roof_gaps.py --dir <layers>        # the list, largest first

Rays straight down on a 4 cm grid over every building (a height map: the topmost face of each cell), and rays down at a
slant from four sides (the same map of the building sheared by SLANT). Three kinds of spot:
  * slit: a gap under GAP wide between two pieces at least DROP higher than what is seen in it (the height map
    closed by GAP and less itself);
  * slant: the same at a slant. Listed only: a porch before a front makes one too, so each is looked at by eye (Gyte's open
    step between two roofs beside its court showed only here);
  * inner: the first face a ray meets, straight or slanted, is met from behind: a roof or parapet seen from inside, which
    Unity does not draw: one looks through it.
An open courtyard, a light well or a street is wider than GAP and is left alone; so is anything whose higher sides are
under LOW over the ground. Used by unity_look_landmarks_check.py. Needs numpy, scipy, pygltflib. Simulation only.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

CELL, GAP = 0.04, 0.4           # m
DROP, LOW = 2.0, 2.3            # m
SLANT = 0.7                     # m sideways per m down: rays 35 degrees off the plumb line
AREA, LONG = 0.03, 0.5          # m2 and m: a smaller spot is not reported

JOINED = {"potter": "powers", "cob": "powers", "anderson": "powers"}         # the links between them
MOST = {"slit": 0.1, "inner": 0.4}                     # m2: a larger spot fails the landmarks check (seams of eaves are smaller)
REAL = [                                               # narrow places that are there: (building, x0, y0, x1, y1, why)
    ("nelson", 36.5, -88.0, 43.0, -86.0, "beside the cooling towers in the penthouse's well"),
    ("sulb", 34.0, -46.0, 65.0, -35.0, "between the free canopy's plates and its piers"),
    ("powers", -127.2, 201.5, -126.0, 220.5, "between the ends of two window hoods, at the piers"),
    ("powers", -116.2, 228.5, -115.5, 229.8, "between the ends of two window hoods"),
    ("powers", -88.5, 197.2, -86.2, 197.6, "between the lean-to's south end and the wall of the block south of it"),
]
SKIP = {"houses", "lamps", "car", "campus", "signs", "bell", "streets", "furniture"}  # not buildings with a flat roof


def height_map(T, x0, y0, nx, ny):
    """The topmost face over each cell's middle: its height, and whether it looks down there."""
    top, down = np.full((ny, nx), -np.inf), np.zeros((ny, nx), bool)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for t, n in zip(T, N):
        if abs(n[2]) < 1e-3 * np.linalg.norm(n) or n[2] == 0:
            continue
        g = (t[:, :2] - (x0, y0)) / CELL - 0.5
        a, b = np.maximum(np.ceil(g.min(0)).astype(int), 0), np.minimum(np.floor(g.max(0)).astype(int), (nx - 1, ny - 1))
        if (a > b).any():
            continue
        X, Y = np.arange(a[0], b[0] + 1)[None], np.arange(a[1], b[1] + 1)[:, None]
        s, inside = np.sign(n[2]), True
        for i in range(3):
            p, q = g[i], g[(i + 1) % 3]
            inside = inside & (s * ((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])) >= -1e-6)
        z = t[0, 2] - ((X - g[0, 0]) * n[0] + (Y - g[0, 1]) * n[1]) * CELL / n[2]
        w = np.s_[a[1]:b[1] + 1, a[0]:b[0] + 1]
        # two faces back to back on one level: the one that looks up is the one seen from above
        new = inside & ((z > top[w] + 1e-3) | ((z > top[w] - 1e-3) & (s > 0) & down[w]))
        top[w] = np.where(new, z, top[w])
        down[w] = np.where(new, s < 0, down[w])
    return top, down


def closed(h):
    """The height map with every gap under GAP wide, along or across, filled to its lower side."""
    k = int(round(GAP / CELL)) | 1
    return np.maximum(ndimage.grey_closing(h, size=(1, k)), ndimage.grey_closing(h, size=(k, 1)))


def spots(kind, bad, h, shut, lo, lean=(0, 0)):
    """The connected cells of `bad` large enough to report."""
    out = []
    lab, _ = ndimage.label(bad, np.ones((3, 3)))
    for i, w in enumerate(ndimage.find_objects(lab), 1):
        m = lab[w] == i
        if m.sum() * CELL ** 2 < AREA and max(m.shape) * CELL < LONG or ndimage.binary_erosion(m, np.ones((2, 2))).sum() == 0:
            continue                            # one cell wide: an edge
        z = float(np.median(h[w][m]))
        at = lo - np.array(lean) * z
        out.append((kind, float(m.sum() * CELL ** 2), *(at + np.array([w[1].start, w[0].start]) * CELL),
                    *(at + np.array([w[1].stop, w[0].stop]) * CELL), z, float(np.median(shut[w][m]))))
    return out


def gaps(T):
    """[(kind, area m2, x0, y0, x1, y1, seen at z, sides at z)] of one building's drawn triangles, campus metres."""
    if not len(T):
        return []
    lo, hi = T[:, :, :2].min((0, 1)) - 1, T[:, :, :2].max((0, 1)) + 1
    nx, ny = np.ceil((hi - lo) / CELL).astype(int)
    top, down = height_map(T, lo[0], lo[1], nx, ny)
    h = np.where(np.isfinite(top), top, 0.0)
    shut = closed(h)
    out = spots("slit", (shut - h > DROP) & (shut > LOW), h, shut, lo) + spots("inner", down & (h > LOW), h, shut, lo)
    for dx, dy in ((SLANT, 0), (0, SLANT), (-SLANT, 0), (0, -SLANT)):
        S = T.copy()
        S[:, :, 0] += dx * T[:, :, 2]
        S[:, :, 1] += dy * T[:, :, 2]
        lo, hi = S[:, :, :2].min((0, 1)) - 1, S[:, :, :2].max((0, 1)) + 1
        top, down = height_map(S, lo[0], lo[1], *np.ceil((hi - lo) / CELL).astype(int))
        h = np.where(np.isfinite(top), top, 0.0)
        out += spots("inner", down & (h > LOW), h, h, lo, (dx, dy))
        shut = closed(h)
        out += spots("slant", (shut - h > DROP) & (shut > LOW), h, shut, lo, (dx, dy))
    return sorted(out, key=lambda g: -g[1])


def buildings(meshes, nodes):
    """{building: triangles} of the layer's drawn nodes, by the second word of their names (lmk_gyte_roof: gyte); blocks
    that stand against each other are one, as one closes the other's side."""
    out = {}
    for name, T in meshes.items():
        if name in nodes:
            out.setdefault(JOINED.get(name.split("_")[1], name.split("_")[1]), []).append(T)
    return {k: np.concatenate(v) for k, v in out.items()}


def drawn(man):
    """What a building draws, its glass too: a pane keeps the look inside out of a roof."""
    return {n["name"] for n in man["nodes"] if n.get("render", True) and n["name"].split("_")[1] not in SKIP}


def faults(meshes, man):
    """The spots of all buildings over MOST and not in REAL, as text."""
    out = []
    for b, T in buildings(meshes, drawn(man)).items():
        for k, m2, x0, y0, x1, y1, z, _up in gaps(T):
            at = ((x0 + x1) / 2, (y0 + y1) / 2)
            if m2 >= MOST.get(k, np.inf) and not any(b == q[0] and q[1] < at[0] < q[3] and q[2] < at[1] < q[4] for q in REAL):
                out.append(f"{b} {k} {m2:.2f} m2 at x {x0:.1f}..{x1:.1f} y {y0:.1f}..{y1:.1f} z {z:.1f}")
    return out


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    from unity_look_landmarks_check import glb_meshes
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--only", default="", help="one building's word, for example gyte")
    a = ap.parse_args()
    man = json.loads((a.dir / "campus_landmarks_manifest.json").read_text())
    nodes = glb_meshes(a.dir / "campus_landmarks.glb")[0]
    meshes = {n: v[3] for n, v in nodes.items() if v[3] is not None}
    for b, T in buildings(meshes, drawn(man)).items():
        if a.only in b:
            for k, m2, x0, y0, x1, y1, z, up in gaps(T):
                print(f"{b:10s} {k:5s} {m2:7.2f} m2  x {x0:.2f}..{x1:.2f} y {y0:.2f}..{y1:.2f}  seen at {z:.2f}, sides {up:.2f}")
