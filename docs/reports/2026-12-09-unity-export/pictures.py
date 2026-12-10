#!/usr/bin/env python3
"""Draw the report's pictures from campus.glb itself (not from the SDF), offscreen.

    PYOPENGL_PLATFORM=egl python docs/reports/2026-12-09-unity-export/pictures.py --dir unity/com.pnw.campus-sim/Campus

Reads campus.glb with trimesh, draws it with pyrender (pip install pyrender; EGL or OSMesa for offscreen), and
writes JPEGs next to this file. Labels and the route are placed from campus_manifest.json with the same
projection, so a mirrored or shifted campus shows as labels off their buildings. The glTF frame is X = -east,
Y = up, Z = north (campus_manifest.json "frame"). Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np                      # noqa: E402
import pyrender                         # noqa: E402
import trimesh                          # noqa: E402
from PIL import Image, ImageDraw, ImageFont   # noqa: E402

HERE = Path(__file__).resolve().parent
VISIBLE_GROUPS = ("Ground", "Curbs", "Trees", "Buildings", "Structures", "Furniture")


def gl(e, n, u=0.0):
    """Campus (east, north, up) -> glTF (X, Y, Z)."""
    return np.array([-e, u, n], dtype=float)


def load(glb: Path):
    sc = trimesh.load(str(glb), process=False)
    parts = []                                   # (node name, group, trimesh in glTF world coordinates)
    parent = {}
    for edge in sc.graph.to_edgelist():
        parent[edge[1]] = edge[0]
    for node in sc.graph.nodes_geometry:
        T, gname = sc.graph[node]
        p, group = node, None
        while p in parent:
            p = parent[p]
            if p in ("Anchors",) + VISIBLE_GROUPS + ("Collision",):
                group = p
                break
        m = sc.geometry[gname].copy()
        m.apply_transform(T)
        parts.append((node, group, m))
    return parts


def clip_mesh(m: trimesh.Trimesh, point, normal):
    """The part of m where normal . (x - point) <= 0, triangles cut at the plane (no cap). Untextured meshes only."""
    nrm, pt = np.asarray(normal, float), np.asarray(point, float)
    out = []
    for tri in m.triangles:
        d = (tri - pt) @ nrm
        poly = []
        for i in range(3):
            a, b, da, db = tri[i], tri[(i + 1) % 3], d[i], d[(i + 1) % 3]
            if da <= 0:
                poly.append(a)
            if (da <= 0) != (db <= 0):
                poly.append(a + (b - a) * da / (da - db))
        out += [[poly[0], poly[k], poly[k + 1]] for k in range(1, len(poly) - 1)]
    if not out:
        return None
    V = np.array(out).reshape(-1, 3)
    mm = trimesh.Trimesh(V, np.arange(len(V)).reshape(-1, 3), process=False)
    mat = getattr(m.visual, "material", None)
    if mat is not None:
        mm.visual = trimesh.visual.TextureVisuals(material=mat)
    return mm


def scene_of(parts, keep=lambda name, group: True, edit=None, ambient=0.45):
    s = pyrender.Scene(bg_color=[1.0, 1.0, 1.0, 1.0], ambient_light=[ambient] * 3)
    for name, group, m in parts:
        if group not in VISIBLE_GROUPS or not keep(name, group):
            continue
        if edit:
            m = edit(name, group, m)
            if m is None or not len(m.faces):
                continue
        s.add(pyrender.Mesh.from_trimesh(m, smooth=False))
    return s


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


def top_down(s, centre_en, half_w, half_h, px_w):
    """Orthographic, north up, east right. Returns (image, to_px) with to_px(e, n) -> (col, row)."""
    px_h = int(round(px_w * half_h / half_w))
    ce, cn = centre_en
    cam = pyrender.OrthographicCamera(xmag=half_w, ymag=half_h, znear=1.0, zfar=600.0)
    pose = np.eye(4)
    pose[:3, 0] = (-1.0, 0.0, 0.0)            # image right = east = -X
    pose[:3, 1] = (0.0, 0.0, 1.0)             # image up = north = +Z
    pose[:3, 2] = (0.0, 1.0, 0.0)             # the camera looks along -Y: down
    pose[:3, 3] = gl(ce, cn, 300.0)
    s.add(cam, pose=pose)
    light = pyrender.DirectionalLight(color=np.ones(3), intensity=2.2)
    s.add(light, pose=look_at(gl(ce + 60, cn - 120, 200), gl(ce, cn, 0), up=(0, 0, 1)))
    r = pyrender.OffscreenRenderer(px_w, px_h)
    color, _ = r.render(s)
    r.delete()

    def to_px(e, n):
        return ((e - ce) / half_w * 0.5 + 0.5) * px_w, (0.5 - (n - cn) / half_h * 0.5) * px_h
    return Image.fromarray(color), to_px


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def label(d, xy, text, f, fill=(20, 20, 20)):
    x, y = xy
    bb = d.textbbox((x, y), text, font=f, anchor="mm")
    d.rectangle((bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2), fill=(255, 255, 255))
    d.text((x, y), text, font=f, fill=fill, anchor="mm")


def axes_box(d, img, f, scale_m, to_px, corner=(40, 40)):
    """North arrow, east arrow and a scale bar, drawn from the projection."""
    x0, y0 = corner
    px_per_m = abs(to_px(1.0, 0.0)[0] - to_px(0.0, 0.0)[0])
    L = 60
    d.line((x0, y0 + L, x0, y0), fill=(0, 0, 0), width=4)
    d.polygon([(x0 - 8, y0 + 8), (x0 + 8, y0 + 8), (x0, y0 - 8)], fill=(0, 0, 0))
    d.text((x0 + 12, y0), "N", font=f, fill=(0, 0, 0))
    d.line((x0, y0 + L, x0 + L, y0 + L), fill=(0, 0, 0), width=4)
    d.polygon([(x0 + L - 8, y0 + L - 8), (x0 + L - 8, y0 + L + 8), (x0 + L + 8, y0 + L)], fill=(0, 0, 0))
    d.text((x0 + L + 12, y0 + L - 12), "E", font=f, fill=(0, 0, 0))
    yb = img.height - 40
    d.rectangle((x0 - 6, yb - 30, x0 + scale_m * px_per_m + 60, yb + 12), fill=(255, 255, 255))
    d.line((x0, yb, x0 + scale_m * px_per_m, yb), fill=(0, 0, 0), width=5)
    d.text((x0, yb - 26), f"{scale_m} m (1 unit = 1 m)", font=f, fill=(0, 0, 0))


def save(img, path, quality=82):
    img.convert("RGB").save(path, "JPEG", quality=quality, optimize=True)
    return path.stat().st_size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(HERE.parents[2] / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args()
    d_in, out = Path(a.dir), Path(a.out)
    man = json.loads((d_in / "campus_manifest.json").read_text())
    parts = load(d_in / "campus.glb")
    sizes = {}
    bfoot = {b["id"]: b for b in man["buildings"]}

    def centroid(b):
        P = np.array([[q["e"], q["n"]] for q in b["footprint"]])
        return P.mean(axis=0)
    short = {"169th St. Parking Garage": "Garage", "Purdue Fitness & Recreation Center": "Fitness Ctr",
             "Student Union and Library": "SULB", "Donald S. Powers Computer Education Building": "Powers",
             "Andrey A. Potter Laboratory Building": "Potter", "Classroom Office Building": "CLO",
             "Edward D. Anderson Building": "Anderson", "Gene Stratton Porter Hall": "Porter",
             "Purdue University Police": "Police", "University Services": "Univ. Services",
             "Nils K. Nelson Bioscience Innovation Building": "Nelson", "Millard E. Gyte Science Building": "Gyte",
             "C.H. Lawshe Hall": "Lawshe", "Calumet Hall": "Calumet Hall", "Peregrine Hall": "Peregrine",
             "Griffin Hall": "Griffin", "Gyte Annex": "Gyte Annex"}
    route = [(w["e"], w["n"]) for w in man["route"]["waypoints"]]

    # 1. the whole campus, top down
    allP = np.concatenate([m.vertices for n, g, m in parts if n == "ground_aerial"])     # the extent of the ground picture
    e0, e1, n0, n1 = -allP[:, 0].max(), -allP[:, 0].min(), allP[:, 2].min(), allP[:, 2].max()
    ce, cn = (e0 + e1) / 2, (n0 + n1) / 2
    hw, hh = (e1 - e0) / 2 + 5, (n1 - n0) / 2 + 5
    img, to_px = top_down(scene_of(parts), (ce, cn), hw, hh, 1500)
    dr = ImageDraw.Draw(img)
    f = font(20)
    for b in man["buildings"]:
        x, y = to_px(*centroid(b))
        label(dr, (x, y - 22) if b["id"] == "bldg_05" else (x, y), short.get(b["name"], b["name"]), f)   # SULB: off the origin mark
    dr.line([to_px(e, n) for e, n in route], fill=(220, 30, 30), width=5)
    for nm, (e, n) in (("origin", (0, 0)), ("E100", (100, 0)), ("N100", (0, 100))):    # the GLB's anchors, from the manifest
        x, y = to_px(e, n)
        dr.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(0, 0, 255), width=3)
        dr.text((x + 9, y + 2), nm, font=font(16), fill=(0, 0, 255))
    axes_box(dr, img, f, 100, to_px)
    sizes["campus_top_down.jpg"] = save(img, out / "campus_top_down.jpg")

    # 2. the SULB to Calumet Hall route, top down, closer
    R = np.array(route)
    ce, cn = (R[:, 0].min() + R[:, 0].max()) / 2, (R[:, 1].min() + R[:, 1].max()) / 2
    hh = (R[:, 1].max() - R[:, 1].min()) / 2 + 45
    hw = hh * 0.72
    img, to_px = top_down(scene_of(parts), (ce, cn), hw, hh, 1150)
    dr = ImageDraw.Draw(img)
    dr.line([to_px(e, n) for e, n in route], fill=(220, 30, 30), width=4)
    for k, (e, n) in enumerate(route):
        x, y = to_px(e, n)
        dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(220, 30, 30))
    for b in man["buildings"]:
        x, y = to_px(*centroid(b))
        if 0 < x < img.width and 0 < y < img.height:
            label(dr, (x, y), short.get(b["name"], b["name"]), font(22))
        for dd in b["doors"]:
            x, y = to_px(dd["e"], dd["n"])
            if 0 < x < img.width and 0 < y < img.height:
                dr.rectangle((x - 6, y - 6, x + 6, y + 6), outline=(0, 110, 0), width=3)
    x, y = to_px(*route[0])
    label(dr, (x - 90, y - 40), "route start (SULB)", font(20), fill=(180, 0, 0))
    x, y = to_px(*route[-1])
    label(dr, (x - 120, y - 25), "route end (Calumet Hall)", font(20), fill=(180, 0, 0))
    dr.rectangle((img.width - 330, img.height - 62, img.width - 8, img.height - 8), fill=(255, 255, 255))
    dr.rectangle((img.width - 320, img.height - 50, img.width - 308, img.height - 38), outline=(0, 110, 0), width=3)
    dr.text((img.width - 300, img.height - 54), "door cut (6, all at SULB and Gyte)", font=font(17), fill=(0, 0, 0))
    dr.line((img.width - 322, img.height - 20, img.width - 306, img.height - 20), fill=(220, 30, 30), width=4)
    dr.text((img.width - 300, img.height - 31), "route.json waypoints (356.2 m)", font=font(17), fill=(0, 0, 0))
    axes_box(dr, img, font(20), 50, to_px)
    sizes["route_top_down.jpg"] = save(img, out / "route_top_down.jpg")

    # 3. oblique: the garage cut open on a north-south plane through its middle, roof and floor included
    g = bfoot["bldg_00"]
    P = np.array([[q["e"], q["n"]] for q in g["footprint"]])
    cut_e = float(P[:, 0].mean())
    lo, hi = P.min(axis=0) - 3.0, P.max(axis=0) + 3.0

    def cut(name, group, m):
        if group not in ("Buildings",):
            return m
        v = m.vertices
        inb = (-v[:, 0] >= lo[0]) & (-v[:, 0] <= hi[0]) & (v[:, 2] >= lo[1]) & (v[:, 2] <= hi[1])
        if not inb.any():
            return m
        # only the garage's own nodes and the front panels near it are cut; everything east of the plane goes
        if name.startswith("bldg_00") or name.startswith("facade_"):
            if name.startswith("bldg_00"):                      # keep the west half: -X is east, so east of the plane is X < -cut_e
                return clip_mesh(m, gl(cut_e, 0.0), np.array([-1.0, 0.0, 0.0]))
            # front panels: drop the faces east of the plane inside the garage's box
            c = m.triangles_center
            drop = (-c[:, 0] > cut_e) & (c[:, 2] >= lo[1]) & (c[:, 2] <= hi[1]) & (-c[:, 0] <= hi[0])
            mm = m.copy()
            mm.update_faces(~drop)
            mm.remove_unreferenced_vertices()
            return mm
        return m
    s = scene_of(parts, edit=cut, ambient=0.5)
    target = gl(cut_e - 12, float(P[:, 1].mean()) + 4, 3.5)
    eye = gl(cut_e + 72, float(P[:, 1].mean()) - 70, 10.0)
    cam = pyrender.PerspectiveCamera(yfov=math.radians(40), znear=0.5, zfar=800)
    cam_pose = look_at(eye, target)
    s.add(cam, pose=cam_pose)
    s.add(pyrender.DirectionalLight(color=np.ones(3), intensity=2.5), pose=look_at(gl(cut_e + 80, -40, 120), gl(cut_e, 100, 0)))
    s.add(pyrender.DirectionalLight(color=np.ones(3), intensity=1.0), pose=look_at(gl(cut_e - 80, 200, 60), gl(cut_e, 100, 0)))
    r = pyrender.OffscreenRenderer(1400, 900)
    color, _ = r.render(s)
    r.delete()
    img = Image.fromarray(color)
    dr = ImageDraw.Draw(img)
    # the section: where the garage's walls, roof and floor meet the cutting plane, drawn in red from the GLB
    Pm = cam.get_projection_matrix(1400, 900) @ np.linalg.inv(cam_pose)
    for name, group, m in parts:
        if not name.startswith("bldg_00_"):
            continue
        try:
            segs = trimesh.intersections.mesh_plane(m, np.array([1.0, 0.0, 0.0]), gl(cut_e, 0.0))
        except Exception:
            continue
        for a_, b_ in segs:
            q = Pm @ np.array([[*a_, 1.0], [*b_, 1.0]]).T
            if (q[3] <= 0).any():
                continue
            xy = q[:2] / q[3]
            pts_ = [((xy[0, k] + 1) / 2 * 1400, (1 - xy[1, k]) / 2 * 900) for k in range(2)]
            dr.line(pts_, fill=(230, 0, 0), width=3)
    dr.rectangle((0, 0, 1400, 70), fill=(255, 255, 255))
    dr.text((14, 10), "169th St. Parking Garage, cut open on a north-south plane through its middle (the east half is left out of "
                      "this picture only).", font=font(19), fill=(0, 0, 0))
    dr.text((14, 38), "Seen from the south-east, 10 m up. Red: the cut through the 0.30 m walls, roof slab and floor slab. "
                      "Inside: nothing but the shell's own faces.", font=font(18), fill=(0, 0, 0))
    sizes["garage_cut_open.jpg"] = save(img, out / "garage_cut_open.jpg")
    print(json.dumps(sizes))


if __name__ == "__main__":
    main()
