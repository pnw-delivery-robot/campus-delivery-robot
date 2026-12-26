#!/usr/bin/env python3
"""Pieces of the landmarks layer that hang in the air: drawn, and touching nothing that reaches the ground.

    python tests/unity_look_floating.py --dir <layers>        # the list, largest first

Every drawn face of campus_landmarks.glb (every part, every node) is a triangle. Two that come within TOUCH of each other
hold together. What holds, face by face, to the drawn ground, or to a drawn node of the buildings or props layer (those
the landmarks do not stand in for), stands; the rest hangs. A thing people see as touching may be drawn a few centimetres
off (letters proud of a wall, a leaf in its frame), so TOUCH is 6 cm; a wider gap is one that shows. What it cannot see:
a thing that touches only another by a corner and would fall in life. Used by unity_look_landmarks_check.py. Needs numpy,
shapely, pygltflib. Simulation only.
"""
from __future__ import annotations

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

TOUCH = 0.06                    # m (chosen)
WELD = 1e-3                     # m: corners this near are one
CHUNK = 200_000                 # pairs at a time
HIDDEN = {                      # a piece that hangs where nobody outside can see it: a node of it -> why
    "lmk_powers_door13_l": "the double door between Powers' joining block and Potter, upstairs, inside both: the walls it "
                           "stood in are opened where the two blocks join (landmark_kit._open_joins)",
}


def corner_face(p, T):
    """Distance of each point p (N, 3) to the inside of its triangle T (N, 3, 3); inf where its foot lies outside."""
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    n = np.cross(e1, e2)
    nn = np.maximum((n * n).sum(1), 1e-18)
    w = p - a
    u = (np.cross(w, e2) * n).sum(1) / nn
    v = (np.cross(e1, w) * n).sum(1) / nn
    return np.where((u >= 0) & (v >= 0) & (u + v <= 1), np.abs((w * n).sum(1)) / np.sqrt(nn), np.inf)


def edge_edge(p, d, q, e):
    """Distance between the segments p..p+d and q..q+e (Ericson, Real-Time Collision Detection, 5.1.9)."""
    r = p - q
    a, b, c = (d * d).sum(1), (d * e).sum(1), (d * r).sum(1)
    f, g = (e * r).sum(1), np.maximum((e * e).sum(1), 1e-18)
    a = np.maximum(a, 1e-18)
    den = a * g - b * b
    s = np.where(den > 1e-12 * a * g, np.clip((b * f - c * g) / np.where(den > 0, den, 1), 0, 1), 0.0)
    t = np.clip((b * s + f) / g, 0, 1)
    s = np.clip((b * t - c) / a, 0, 1)
    return np.linalg.norm(r + s[:, None] * d - t[:, None] * e, axis=1)


def crosses(p, d, T):
    """Does the segment p..p+d go through its triangle?"""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    inv = 1 / np.where(np.abs(det) > 1e-12, det, np.inf)
    w = p - T[:, 0]
    u = (w * h).sum(1) * inv
    q = np.cross(w, e1)
    v, t = (d * q).sum(1) * inv, (e2 * q).sum(1) * inv
    return (np.abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)


def touch(A, B, tol=TOUCH):
    """Which pairs of triangles (N, 3, 3) come within tol of each other."""
    ok = np.zeros(len(A), bool)
    for X, Y in ((A, B), (B, A)):
        for i in range(3):
            k = np.flatnonzero(~ok)
            ok[k] = (corner_face(X[k, i], Y[k]) <= tol) | crosses(X[k, i], X[k, (i + 1) % 3] - X[k, i], Y[k])
    for i in range(3):
        for j in range(3):
            k = np.flatnonzero(~ok)
            ok[k] = edge_edge(A[k, i], A[k, (i + 1) % 3] - A[k, i], B[k, j], B[k, (j + 1) % 3] - B[k, j]) <= tol
    return ok


def near_pairs(A, B, tol=TOUCH):
    """Pairs (i, j) whose boxes, grown by tol, meet."""
    lo, hi, lb, hb = A.min(1) - tol, A.max(1) + tol, B.min(1), B.max(1)
    tree = shapely.STRtree(shapely.box(lb[:, 0], lb[:, 1], hb[:, 0] + 1e-9, hb[:, 1] + 1e-9))
    i, j = tree.query(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))
    k = (lo[i, 2] <= hb[j, 2]) & (hi[i, 2] >= lb[j, 2])
    return i[k], j[k]


def join(lab, i, j):
    """The labels after pairs i, j of faces hold together."""
    n = lab.max() + 1
    return connected_components(coo_matrix((np.ones(len(i), bool), (lab[i], lab[j])), (n, n)), directed=False)[1][lab]


def hanging(T, owner, fixed, tol=TOUCH):
    """T (N, 3, 3) the drawn faces, owner their node; fixed (M, 3, 3) what stands: the ground, the other layers.
    -> [(area m2, lowest z, (e, n, u) middle, size, node names, faces)] of every piece that hangs."""
    n = len(T)
    _, at = np.unique(np.round(T.reshape(-1, 3) / WELD).astype(np.int64), axis=0, return_inverse=True)
    at = at.reshape(-1)
    hub = connected_components(coo_matrix((np.ones(3 * n, bool), (np.repeat(np.arange(n), 3), n + at)),
                                          (n + at.max() + 1,) * 2), directed=False)[1][:n]
    lab = np.unique(hub, return_inverse=True)[1]
    i, j = near_pairs(T, T, tol)
    k = i < j
    i, j = i[k], j[k]
    for s in range(0, len(i), CHUNK):                    # (pairs already in one piece need no look)
        a, b = i[s:s + CHUNK], j[s:s + CHUNK]
        k = lab[a] != lab[b]
        a, b = a[k], b[k]
        if len(a):
            k = touch(T[a], T[b], tol)
            if k.any():
                lab = join(lab, a[k], b[k])
    stands = np.zeros(lab.max() + 1, bool)
    i, j = near_pairs(T, fixed, tol)
    for s in range(0, len(i), CHUNK):
        a, b = i[s:s + CHUNK], j[s:s + CHUNK]
        k = ~stands[lab[a]]
        a, b = a[k], b[k]
        if len(a):
            stands[lab[a[touch(T[a], fixed[b], tol)]]] = True
    out = []
    for p in np.flatnonzero(~stands):
        k = np.flatnonzero(lab == p)
        V = T[k].reshape(-1, 3)
        area = float(np.linalg.norm(np.cross(T[k, 1] - T[k, 0], T[k, 2] - T[k, 0]), axis=1).sum() / 2)
        out.append((round(area, 3), round(float(V[:, 2].min()), 2), tuple(np.round((V.min(0) + V.max(0)) / 2, 2).tolist()),
                    tuple(np.round(np.ptp(V, axis=0), 2).tolist()), sorted({str(owner[q]) for q in k}), len(k)))
    return sorted(out, reverse=True)


def faults(nodes, man, others, tol=TOUCH):
    """nodes: {name: (N, 3, 3)} of the landmarks layer; others: the same of the ground, buildings and props layers."""
    show = [q["name"] for q in man["nodes"] if q.get("render", True)
            and q["category"] != "landmark_collision" and q["name"] in nodes]
    gone = set(man.get("replaces_nodes", []))
    T = np.concatenate([nodes[n] for n in show])
    owner = np.repeat(show, [len(nodes[n]) for n in show])
    fixed = np.concatenate([t for n, t in others.items() if n not in gone])
    lo, hi = T.reshape(-1, 3).min(0) - 1, T.reshape(-1, 3).max(0) + 1
    fixed = fixed[np.all(fixed.max(1) > lo, 1) & np.all(fixed.min(1) < hi, 1)]
    return [p for p in hanging(T, owner, fixed, tol) if not set(p[4]) & set(HIDDEN)]


def selftest():
    """A slab on two posts stands; the same slab 0.3 m over them hangs; a loose board 5 cm off the slab holds to it."""
    def plate(z, x0=0.0, x1=2.0):
        q = np.array([[x0, 0, z], [x1, 0, z], [x1, 2, z], [x0, 2, z]], float)
        return q[[[0, 1, 2], [0, 2, 3]]]

    def post(x, top):
        q = np.array([[x, .5, 0], [x + .1, .5, 0], [x + .1, .5, top], [x, .5, top]], float)
        return q[[[0, 1, 2], [0, 2, 3]]]
    ground = plate(0.0, -5, 5)
    for top, board, want in ((2.0, 2.05, 0), (1.7, 2.05, 1), (2.0, 2.3, 1)):
        T = np.concatenate([plate(2.0), post(0.2, top), post(1.6, top), plate(board)])
        got = len(hanging(T, np.array(["x"] * len(T)), ground))
        assert got == want, (top, board, got, want)


def main():
    import argparse
    import json
    from pathlib import Path
    from unity_look_landmarks_check import glb_meshes
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--truth", type=Path, default=None)
    a = ap.parse_args()
    selftest()
    nodes = {n: v[3] for n, v in glb_meshes(a.dir / "campus_landmarks.glb")[0].items() if v[3] is not None}
    man = json.loads((a.dir / "campus_landmarks_manifest.json").read_text())
    bad = faults(nodes, man, standing(a.truth or a.dir, glb_meshes))
    for b in bad:
        print(*b)
    print(f"{len(bad)} pieces hang, {sum(b[0] for b in bad):.2f} m2")
    return 1 if bad else 0


def standing(folder, glb_meshes):
    """The drawn nodes of the ground, buildings and props layers in a folder."""
    import json
    out = {}
    for layer in ("ground", "buildings", "props"):
        p = folder / f"campus_{layer}.glb"
        if p.exists():
            hid = {q["name"] for q in json.loads((folder / f"campus_{layer}_manifest.json").read_text())["nodes"]
                   if not q.get("render", True)}
            out.update({n: v[3] for n, v in glb_meshes(p)[0].items() if v[3] is not None and n not in hid})
    return out


if __name__ == "__main__":
    raise SystemExit(main())
