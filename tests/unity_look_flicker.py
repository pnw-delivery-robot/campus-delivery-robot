#!/usr/bin/env python3
"""Find what flickers in the campus look layers, without a simulator and without Unity.

    python tests/unity_look_flicker.py [--dir unity/com.pnw.campus-sim/Campus] [--min 0.5]

Two faces on one plane (within PLANE) that look the same way, of different nodes or materials, flicker: Unity draws
one or the other pixel by pixel as the camera moves. Every drawn face of the ground, buildings, props and landmarks
layers is held against those round it, the overlaps are cut exactly, and what is covered (another face within COVER
in front of it) is left out. pairs() gives the area of each pair; tests/unity_look_landmarks_check.py fails on one
over 0.5 m2.
Left out: nodes a later layer replaces, instanced ones (trees, tufts) and two faces of one node in one material.
Needs numpy, shapely (the GLBs are read here: the usual reader takes longer than all the rest). Simulation only.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
import shapely

LAYERS = ("ground", "buildings", "props", "landmarks")
PLANE = 0.004                   # m between two faces that flicker (the camera's far plane is hundreds of metres off)
PARALLEL = 0.999                # the least cosine of the angle between two such faces (2.6 degrees: paving tilts a little)
COVER = 0.03                    # m: a face this close in front hides the pair
SMALL = 1e-4                    # m2: smaller overlaps are not counted
MIN_AREA = 0.5                  # m2 of one pair that anyone would see
DTYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def matrix(nd):
    M = np.eye(4)
    if nd.get("rotation"):
        x, y, z, w = nd["rotation"]
        M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M[:3, :3] *= np.array(nd.get("scale", (1.0, 1.0, 1.0)))
    M[:3, 3] = nd.get("translation", (0.0, 0.0, 0.0))
    return M


def layer_faces(path: Path, skip):
    """[(node, material, (n, 3, 3) corners in campus e, n, u)] of a layer's mesh nodes that are not in `skip`."""
    raw = path.read_bytes()
    end = 20 + struct.unpack("<I", raw[12:16])[0]                       # the JSON chunk, then the binary one
    g, blob = json.loads(raw[20:end]), raw[end + 8:]

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        k, dt = {"SCALAR": 1, "VEC3": 3}[a["type"]], np.dtype(DTYPE[a["componentType"]])
        off, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", k * dt.itemsize)
        A = np.ndarray((a["count"], k), dt, blob, off, (step, dt.itemsize))
        return A / np.iinfo(dt).max if a.get("normalized") else A
    out = []

    def walk(i, M):
        nd = g["nodes"][i]
        M = M @ matrix(nd)
        if "mesh" in nd and nd.get("name") not in skip and "EXT_mesh_gpu_instancing" not in nd.get("extensions", {}):
            for pr in g["meshes"][nd["mesh"]]["primitives"]:
                P = np.asarray(acc(pr["attributes"]["POSITION"]), float) @ M[:3, :3].T + M[:3, 3]
                P = np.stack([-P[:, 0], P[:, 2], P[:, 1]], -1)          # glTF X = -east, Y = up, Z = north
                out.append((nd["name"], g["materials"][pr["material"]]["name"], P[acc(pr["indices"]).reshape(-1, 3)]))
        for c in nd.get("children", []):
            walk(c, M)
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return out


def drawn(folder: Path, rest: Path | None = None):
    """Every face Unity draws of the look layers in a folder (a layer it has not from `rest`): corners (n, 3, 3), key
    index (n), keys (node, material)."""
    at = {q: d for q in LAYERS for d in (rest, folder) if d is not None and (d / f"campus_{q}.glb").exists()}
    mans = {q: json.loads((d / f"campus_{q}_manifest.json").read_text()) for q, d in at.items()}
    skip = {n for m in mans.values() for n in m.get("replaces_nodes", [])}
    skip |= {n["name"] for m in mans.values() for n in m["nodes"] if not n.get("render", True)}
    parts = [p for q in mans for p in layer_faces(at[q] / f"campus_{q}.glb", skip)]
    ids = {k: i for i, k in enumerate(dict.fromkeys((n, m) for n, m, _ in parts))}
    return (np.concatenate([T for _, _, T in parts]),
            np.concatenate([np.full(len(T), ids[n, m]) for n, m, T in parts]), list(ids))


def covered(P, M, T, N):
    """For points P (n, 3) on faces with normals M: is another face within COVER in front (from PLANE on)?"""
    lo, hi = T.min(1), T.max(1)
    tree = shapely.STRtree(shapely.box(lo[:, 0] - COVER, lo[:, 1] - COVER, hi[:, 0] + COVER, hi[:, 1] + COVER))
    i, k = tree.query(shapely.points(P[:, :2]), predicate="intersects")
    ok = (lo[k, 2] < P[i, 2] + COVER) & (hi[k, 2] > P[i, 2] - COVER)
    i, k = i[ok], k[ok]
    den = np.einsum("ij,ij->i", N[k], M[i])
    flat = np.abs(den) > 1e-6
    t = np.einsum("ij,ij->i", N[k], T[k, 0] - P[i]) / np.where(flat, den, 1.0)
    ok = flat & (t > PLANE) & (t < COVER)
    q = P[i] + t[:, None] * M[i]
    for a in range(3):
        A, B = T[k, a], T[k, (a + 1) % 3]
        ok &= np.einsum("ij,ij->i", np.cross(B - A, q - A), N[k]) > -1e-9
    out = np.zeros(len(P), bool)
    out[i[ok]] = True
    return out


def touching(T, N, K):
    """Index pairs of faces of different keys, facing the same way, whose boxes meet and whose planes may."""
    lo, hi = T.min(1), T.max(1)
    box = shapely.box(lo[:, 0], lo[:, 1], hi[:, 0] + PLANE, hi[:, 1] + PLANE)
    tree, out = shapely.STRtree(box), []
    for at in np.array_split(np.arange(len(T)), len(T) // 50000 + 1):
        i, j = tree.query(box[at])
        i = at[i]
        ok = (K[i] < K[j]) & (lo[i, 2] < hi[j, 2] + PLANE) & (lo[j, 2] < hi[i, 2] + PLANE)
        i, j = i[ok], j[ok]
        ok = np.einsum("ij,ij->i", N[i], N[j]) > PARALLEL
        i, j = i[ok], j[ok]
        h = np.einsum("ikj,ij->ik", T[j] - T[i, :1], N[i])
        ok = (h.min(1) < PLANE) & (h.max(1) > -PLANE)
        out.append(np.c_[i[ok], j[ok]])
    return np.concatenate(out).T


def pairs(folder: Path, rest: Path | None = None):
    """[(m2, (node, material), (node, material), a place (e, n, u))], the largest first."""
    T, K, keys = drawn(Path(folder), rest)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    L = np.linalg.norm(N, axis=1)
    big = L > 2 * SMALL
    T, K, N = T[big], K[big], N[big] / L[big, None]
    i, j = touching(T, N, K)
    # each pair in the first face's plane: its axes x and y, from its first corner
    n = N[i]
    x = np.cross(n, np.where(np.abs(n[:, 2:]) < 0.9, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)))
    x /= np.linalg.norm(x, axis=1)[:, None]
    y = np.cross(n, x)
    a, b = (shapely.polygons(np.stack([np.einsum("ikj,ij->ik", T[k] - T[i, :1], v) for v in (x, y)], -1)) for k in (i, j))
    both = shapely.intersection(a, b)
    area = shapely.area(both)
    k = np.flatnonzero(area > SMALL)
    c = shapely.get_coordinates(shapely.point_on_surface(both[k]))
    i, j, n, area = i[k], j[k], n[k], area[k]
    P = T[i, 0] + c[:, :1] * x[k] + c[:, 1:] * y[k]
    h = np.einsum("ij,ij->i", T[j, 0] - P, N[j]) / np.einsum("ij,ij->i", n, N[j])      # the other face over this one
    P += np.maximum(h, 0.0)[:, None] * n
    ok = np.abs(h) < PLANE
    ok[ok] = ~covered(P[ok], n[ok], T, N)
    out = []
    pair, inv = np.unique(np.c_[K[i[ok]], K[j[ok]]], axis=0, return_inverse=True)
    for k, (a, b) in enumerate(pair):
        s, p = area[ok][inv.ravel() == k], P[ok][inv.ravel() == k]
        if s.sum() > MIN_AREA / 10:                                      # too little to list otherwise
            out.append((float(s.sum()), keys[a], keys[b], tuple(np.round(p[s.argmax()], 1).tolist())))
    return sorted(out, reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=Path(__file__).resolve().parents[1] / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--min", type=float, default=MIN_AREA, help="m2 of a pair that fails; smaller ones are only added up")
    a = ap.parse_args()
    every = pairs(a.dir)
    bad = [p for p in every if p[0] > a.min]
    for area, p, q, at in bad:
        print(f"{area:7.2f} m2  {p[0]} / {p[1]}  and  {q[0]} / {q[1]}  at {at}")
    print(f"{len(bad)} pairs over {a.min} m2; {sum(p[0] for p in every):.1f} m2 in all "
          f"{len(every)} pairs over {MIN_AREA / 10} m2")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
