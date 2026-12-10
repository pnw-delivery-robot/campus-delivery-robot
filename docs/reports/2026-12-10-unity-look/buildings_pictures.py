#!/usr/bin/env python3
"""Pictures of the buildings layer, drawn from campus_buildings.glb itself with pyrender (offscreen, EGL).

    PYOPENGL_PLATFORM=egl python docs/reports/2026-12-10-unity-look/buildings_pictures.py \
        --dir unity/com.pnw.campus-sim/Campus [--only sulb_west,door]

Context (ground picture, curbs, trees, furniture) comes from the truth layer campus.glb, or from
campus_ground.glb / campus_props.glb when those layers exist; the truth layer's Buildings and Structures groups are
left out, as the layer contract says. Door leaves are posed by turning them about their hinge (local +Y) by the
angle the manifest gives, scaled (the half-open picture uses 45 degrees). Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from pathlib import Path

os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np                      # noqa: E402
import pyrender                         # noqa: E402
import trimesh                          # noqa: E402
from PIL import Image, ImageDraw        # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TRUTH_KEEP = ("Ground", "Curbs", "Trees", "Furniture")


def gl(e, n, u=0.0):
    return np.array([-e, u, n], dtype=float)


def look_at(eye, target, up=(0.0, 1.0, 0.0)):
    eye, target, up = (np.asarray(v, float) for v in (eye, target, up))
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, eye
    return M


def parts_of(glb: Path, keep_groups=None):
    sc = trimesh.load(str(glb), process=False)
    parent = {e[1]: e[0] for e in sc.graph.to_edgelist()}
    out = []
    for node in sc.graph.nodes_geometry:
        T, gname = sc.graph[node]
        grp, q = None, node
        while q in parent:
            q = parent[q]
            if keep_groups and q in keep_groups:
                grp = q
        if keep_groups and grp is None:
            continue
        out.append((node, sc.geometry[gname], np.array(T)))
    return out


def rot_y(deg):
    a = math.radians(deg)
    R = np.eye(4)
    R[0, 0], R[0, 2], R[2, 0], R[2, 2] = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    return R


class Scene:
    def __init__(self, folder: Path, door_open=0.0, sky=(0.74, 0.82, 0.90)):
        self.folder = folder
        man = json.loads((folder / "campus_buildings_manifest.json").read_text())
        self.man = man
        leaf_deg = {}
        for d in man["doors"]:
            for nm, deg in zip(d["leaf_nodes"], d["leaf_open_deg_gltf"]):
                leaf_deg[nm] = deg
        self.s = pyrender.Scene(bg_color=[*sky, 1.0], ambient_light=[0.34, 0.35, 0.38])
        ground = folder / "campus_ground.glb"
        props = folder / "campus_props.glb"
        keep = list(TRUTH_KEEP)
        if ground.exists():
            keep = [g for g in keep if g not in ("Ground", "Curbs", "Trees")]
        if props.exists():
            keep = [g for g in keep if g != "Furniture"]
        self.ctx = []
        for name, m, T in parts_of(folder / "campus.glb", keep_groups=keep):
            self.s.add(pyrender.Mesh.from_trimesh(m, smooth=False), pose=T)
        for extra in (ground, props):
            if extra.exists():
                for name, m, T in parts_of(extra):
                    self.s.add(pyrender.Mesh.from_trimesh(m, smooth=False), pose=T)
        self.leaf_nodes = {}
        for name, m, T in parts_of(folder / "campus_buildings.glb"):
            base = re.sub(r"_[0-9a-f]{6}$", "", name)          # trimesh names one node per primitive
            if base in leaf_deg and door_open:
                T = T @ rot_y(leaf_deg[base] * door_open)
            self.s.add(pyrender.Mesh.from_trimesh(m, smooth=False), pose=T, name=name)

    def render(self, eye_enu, target_enu, w=1600, h=900, fov=55.0, sun_from=(-0.45, -0.6, 0.66), sun=3.2, path=None):
        cam = pyrender.PerspectiveCamera(yfov=math.radians(fov), aspectRatio=w / h, znear=0.3, zfar=2500.0)
        cn = self.s.add(cam, pose=look_at(gl(*eye_enu), gl(*target_enu)))
        sd = np.array(sun_from, float)
        sd /= np.linalg.norm(sd)
        sun_pos = gl(*(np.array(target_enu) + sd * 300.0))
        ln = self.s.add(pyrender.DirectionalLight(color=[1.0, 0.97, 0.92], intensity=sun), pose=look_at(sun_pos, gl(*target_enu)))
        fill = self.s.add(pyrender.DirectionalLight(color=[0.75, 0.82, 1.0], intensity=0.9),
                          pose=look_at(gl(*(np.array(target_enu) + np.array((-sd[0], -sd[1], 0.4)) * 300.0)), gl(*target_enu)))
        r = pyrender.OffscreenRenderer(w, h)
        flags = pyrender.RenderFlags.SHADOWS_DIRECTIONAL
        try:
            color, _ = r.render(self.s, flags=flags)
        except Exception:
            color, _ = r.render(self.s)
        r.delete()
        for n_ in (cn, ln, fill):
            self.s.remove_node(n_)
        img = Image.fromarray(color)
        if path:
            img.save(path, "JPEG", quality=88, optimize=True)
        return img


VIEWS = {
    # name: (eye e, n, u), (target e, n, u), fov, caption
    "sulb_west": ((-72.0, 16.0, 1.7), (-49.5, -2.0, 3.6), 62.0,
                  "Student Union and Library, west side, from the service drive at eye height (1.7 m)"),
    "gyte_walk": ((-58.0, 46.0, 1.7), (-70.0, 84.0, 4.0), 64.0,
                  "Millard E. Gyte Science Building from the walk north of the Student Union, eye height"),
    "door": None,                        # placed from the manifest
    "north_oblique": ((-190.0, 20.0, 105.0), (-45.0, 190.0, 0.0), 52.0,
                      "the north half of campus, oblique from the south-west"),
}


def door_view(man, did):
    d = next(q for q in man["doors"] if q["id"] == did)
    c = d["centre"]
    ne, nn = d["normal_e"], d["normal_n"]
    side = (-nn, ne)
    eye = (c["e"] + ne * 4.6 + side[0] * 1.6, c["n"] + nn * 4.6 + side[1] * 1.6, c["u"] + 1.6)
    tgt = (c["e"] + ne * 0.6, c["n"] + nn * 0.6, c["u"] + 1.25)
    return eye, tgt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--out", type=Path, default=HERE)
    ap.add_argument("--only", default="")
    ap.add_argument("--door", default="door_bldg_08_sv04_x")
    ap.add_argument("--prefix", default="buildings_")
    a = ap.parse_args()
    only = [x for x in a.only.split(",") if x]
    sc = Scene(a.dir)
    for name, v in VIEWS.items():
        if only and name not in only:
            continue
        if name == "door":
            continue
        eye, tgt, fov, cap = v
        p = a.out / f"{a.prefix}{name}.jpg"
        sc.render(eye, tgt, fov=fov, path=p)
        print(p, p.stat().st_size)
    if not only or "door" in only:
        sc2 = Scene(a.dir, door_open=0.5)
        eye, tgt = door_view(sc2.man, a.door)
        p = a.out / f"{a.prefix}door_half_open.jpg"
        sc2.render(eye, tgt, fov=50.0, path=p)
        print(p, p.stat().st_size)


if __name__ == "__main__":
    main()
