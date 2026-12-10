#!/usr/bin/env python3
"""Pictures of the props layer, drawn from campus_props.glb (and a lineup GLB of every model), offscreen with pyrender.

    PYOPENGL_PLATFORM=egl python docs/reports/2026-12-10-unity-look/props_pictures.py \
        --props unity/com.pnw.campus-sim/Campus --kit /tmp/props_kit.glb

The kit comes from `python tools/unity_look/props.py --kit /tmp/props_kit.glb ...`. The car-park views draw the truth
layer's ground and kerbs from campus.glb with the props on top. glTF frame: X = -east, Y = up, Z = north. Simulation only.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
from pathlib import Path

os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np                      # noqa: E402
import pyrender                         # noqa: E402
import trimesh                          # noqa: E402
from PIL import Image, ImageDraw        # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location("pics", ROOT / "docs/reports/2026-12-09-unity-export/pictures.py")
pics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pics)
look_at, font, label, save = pics.look_at, pics.font, pics.label, pics.save


def base(n):
    """trimesh adds _<hash> to the name of a node whose mesh has several primitives."""
    h = n.rsplit("_", 1)
    return h[0] if len(h) == 2 and len(h[1]) == 6 and all(c in "0123456789abcdef" for c in h[1]) else n


def gl(e, n, u=0.0):
    return np.array([-e, u, n], float)


def scene_from(path, skip=lambda name: False, ambient=0.5):
    sc = trimesh.load(str(path), process=False)
    s = pyrender.Scene(bg_color=[0.80, 0.86, 0.93, 1.0], ambient_light=[ambient] * 3)
    parts = []
    for node in sc.graph.nodes_geometry:
        if skip(node):
            continue
        T, gname = sc.graph[node]
        m = sc.geometry[gname].copy()
        m.apply_transform(T)
        parts.append((node, m))
        s.add(pyrender.Mesh.from_trimesh(m, smooth=False))
    return s, parts


def light_rig(s, centre, strength=2.4):
    s.add(pyrender.DirectionalLight(color=np.ones(3), intensity=strength), pose=look_at(centre + np.array([-6, 12, -9.0]), centre))
    s.add(pyrender.DirectionalLight(color=np.array([0.8, 0.85, 1.0]), intensity=strength * 0.45),
          pose=look_at(centre + np.array([8, 6, 10.0]), centre))


def render(s, eye, target, w, h, yfov=35, znear=0.1, zfar=500):
    cam = pyrender.PerspectiveCamera(yfov=math.radians(yfov), znear=znear, zfar=zfar)
    s.add(cam, pose=look_at(eye, target))
    r = pyrender.OffscreenRenderer(w, h)
    color, _ = r.render(s)
    r.delete()
    return Image.fromarray(color)


def kit_pictures(kit, out):
    sizes = {}
    man = {}
    sc = trimesh.load(str(kit), process=False)
    names = [n for n in sc.graph.nodes_geometry]
    pos = {}
    for n in names:
        T, g = sc.graph[n]
        v = trimesh.transform_points(sc.geometry[g].vertices, T)
        pos[n] = (v.min(0), v.max(0))

    def lineup(prefix_ok, title, fname, elev_deg, tgt_off, w=1500, h=620, yfov=32, ground_pad=3.0, margin=1.0):
        sel = [n for n in names if prefix_ok(n)]
        lo = np.min([pos[n][0] for n in sel], axis=0)
        hi = np.max([pos[n][1] for n in sel], axis=0)
        s, parts = scene_from(kit, skip=lambda nm: not prefix_ok(nm))
        c = (lo + hi) / 2
        gx0, gx1, gz0, gz1 = lo[0] - ground_pad, hi[0] + ground_pad, lo[2] - ground_pad, hi[2] + ground_pad
        gm = trimesh.Trimesh(vertices=[[gx0, -0.002, gz0], [gx1, -0.002, gz0], [gx1, -0.002, gz1], [gx0, -0.002, gz1]],
                             faces=[[0, 2, 1], [0, 3, 2]], process=False)
        gm.visual.face_colors = [96, 98, 96, 255]
        s.add(pyrender.Mesh.from_trimesh(gm, smooth=False))
        tgt = c + np.array(tgt_off, float)
        light_rig(s, tgt)
        half_w = (hi[0] - lo[0]) / 2 + margin
        half_h = (hi[1] - lo[1]) / 2 + margin
        t = math.tan(math.radians(yfov) / 2)
        d = max(half_w / (t * w / h), half_h / t)
        el = math.radians(elev_deg)
        img = render(s, tgt + d * np.array([0, math.sin(el), -math.cos(el)]), tgt, w, h, yfov=yfov)
        d = ImageDraw.Draw(img)
        label(d, (img.width // 2, 20), title, font(20))
        return img, save(img, out / fname)

    # row of short furniture: x is -east, so the camera sits at +Z (north side) looking south... use -Z side (south) looking north
    _, sizes["props_kinds_furniture.jpg"] = lineup(
        lambda n: base(n).startswith("kit_") and base(n)[4:] in ("bench", "slab_bench", "round_table", "picnic_table", "bin", "bollard",
                                                    "planter_round", "planter_rect", "bike_rack"),
        "back row: bench, slab bench, round table, picnic table, bin. front row: bollard, round planter, rectangular planter, "
        "bike rack (typical sizes)", "props_kinds_furniture.jpg", 32, (0, 0.5, 0), w=1500, h=760, yfov=30, margin=0.6)
    _, sizes["props_kinds_posts.jpg"] = lineup(
        lambda n: base(n).startswith("kit_") and base(n)[4:] in ("sign_post", "lamp_post", "light_pole"),
        "sign post (blank panel), lamp post, car-park light pole (8.5 m)", "props_kinds_posts.jpg", 8, (0, 0.0, 0),
        w=1000, h=900, yfov=42, margin=0.8)
    _, sizes["props_kinds_cars.jpg"] = lineup(
        lambda n: base(n).startswith("kit_car_"),
        "sedan, SUV and pickup in three paints, nose to the right of the picture (plain colours, no marks)",
        "props_kinds_cars.jpg", 34, (0, 0.6, 0), w=1500, h=800, yfov=34, margin=0.8)
    return sizes


def carpark_pictures(props_dir, truth_dir, out):
    sizes = {}
    truth = truth_dir / "campus.glb"
    tsc = trimesh.load(str(truth), process=False)

    def build_scene():
        s = pyrender.Scene(bg_color=[0.80, 0.86, 0.93, 1.0], ambient_light=[0.55] * 3)
        for node in tsc.graph.nodes_geometry:
            T, gname = tsc.graph[node]
            grp = None
            p = node
            parent = {e[1]: e[0] for e in tsc.graph.to_edgelist()}
            while p in parent:
                p = parent[p]
                if p in ("Ground", "Curbs", "Trees", "Buildings", "Structures", "Furniture", "Collision"):
                    grp = p
                    break
            if grp not in ("Ground", "Curbs", "Buildings", "Structures"):
                continue
            m = tsc.geometry[gname].copy()
            m.apply_transform(T)
            # keep only what is near the car park: a box around it
            v = m.vertices
            if (-v[:, 0] < -90).all() or (-v[:, 0] > 5).all() or (v[:, 2] < -300).all() or (v[:, 2] > -95).all():
                continue
            s.add(pyrender.Mesh.from_trimesh(m, smooth=False))
        psc = trimesh.load(str(props_dir / "campus_props.glb"), process=False)
        for node in psc.graph.nodes_geometry:
            T, gname = psc.graph[node]
            m = psc.geometry[gname].copy()
            m.apply_transform(T)
            c = m.vertices.mean(0)
            if -c[0] < -90 or -c[0] > 5 or c[2] < -300 or c[2] > -95:
                continue
            s.add(pyrender.Mesh.from_trimesh(m, smooth=False))
        return s

    def view(eye_en_u, tgt_en_u, fname, w=1500, h=900, yfov=45):
        s = build_scene()
        tgt = gl(*tgt_en_u)
        s.add(pyrender.DirectionalLight(color=np.ones(3), intensity=3.2), pose=look_at(tgt + np.array([-30, 50, -25.0]), tgt))
        s.add(pyrender.DirectionalLight(color=np.array([0.8, 0.85, 1.0]), intensity=1.2), pose=look_at(tgt + np.array([40, 30, 30.0]), tgt))
        img = render(s, gl(*eye_en_u), tgt, w, h, yfov=yfov, zfar=900)
        sizes[fname] = save(img, out / fname)
        return img

    # 20 m oblique: from above the main walk looking east-south-east over the car park beside it
    view((-66.0, -186.0, 11.0), (-53.0, -196.0, 0.5), "props_carpark_oblique.jpg", yfov=55)
    view((-62.0, -134.0, 11.0), (-56.0, -160.0, 0.5), "props_carpark_north.jpg", w=1500, h=900, yfov=60)
    return sizes


def stalls_on_photo(props_dir, out):
    """The measured stalls and the cars' footprints drawn over the 2023 photo they were read from."""
    man = json.loads((props_dir / "campus_props_manifest.json").read_text())
    meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
    r = meta["route_img"]
    e = r["ext"]
    c = math.cos(math.radians(meta["lat0"])) * 111320
    E0, E1 = (e["xmin"] - meta["lon0"]) * c, (e["xmax"] - meta["lon0"]) * c
    N0, N1 = (e["ymin"] - meta["lat0"]) * 110574, (e["ymax"] - meta["lat0"]) * 110574
    im = Image.open(ROOT / "worlds_src/indiana" / r["file"]).convert("RGB")
    W, H = im.size
    e0, e1, n0, n1 = -68.0, -29.98, -258.0, -126.0
    px = lambda e_, n_: ((e_ - E0) / (E1 - E0) * W, (N1 - n_) / (N1 - N0) * H)   # noqa: E731
    (xa, ya), (xb, yb) = px(e0, n1), px(e1, n0)
    crop = im.crop((int(xa), int(ya), int(xb), int(yb)))
    k = 6
    crop = crop.resize((crop.width * k, crop.height * k), Image.BICUBIC)
    d = ImageDraw.Draw(crop, "RGBA")
    sx = lambda e_, n_: ((px(e_, n_)[0] - int(xa)) * k, (px(e_, n_)[1] - int(ya)) * k)   # noqa: E731
    col = {"filled": (255, 60, 60), "empty": (60, 200, 60), "hatched": (255, 170, 0), "too short for a car": (200, 60, 200)}
    for s in man["stalls"]:
        cc = col.get(s["status"], (0, 120, 255))
        pts = [sx(s["e_min"], s["n_min"]), sx(s["e_max"], s["n_min"]), sx(s["e_max"], s["n_max"]), sx(s["e_min"], s["n_max"])]
        d.polygon(pts, outline=cc + (255,), fill=cc + (40,))
    size_of = {n["name"]: n for n in man["nodes"]}
    for n in man["nodes"]:
        if not n["kind"].startswith("car_"):
            continue
        yaw = math.radians(n["yaw_deg"])
        L, Wc = n["size_x_m"], n["size_y_m"]
        pts = []
        for lx, ly in ((L / 2, Wc / 2), (L / 2, -Wc / 2), (-L / 2, -Wc / 2), (-L / 2, Wc / 2)):
            pts.append(sx(n["e"] + lx * math.cos(yaw) - ly * math.sin(yaw), n["n"] + lx * math.sin(yaw) + ly * math.cos(yaw)))
        d.polygon(pts, outline=(255, 255, 255, 255), fill=(255, 255, 255, 70))
        nose = sx(n["e"] + (L / 2) * math.cos(yaw), n["n"] + (L / 2) * math.sin(yaw))
        ctr = sx(n["e"], n["n"])
        d.line([ctr, nose], fill=(255, 255, 0, 255), width=3)
    for n in man["nodes"]:
        if n["kind"] in ("sign_post", "light_pole", "lamp_post"):
            x, y = sx(n["e"], n["n"])
            cc = {"sign_post": (0, 160, 255), "light_pole": (255, 0, 255), "lamp_post": (255, 255, 0)}[n["kind"]]
            if 0 <= x <= crop.width and 0 <= y <= crop.height:
                d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=cc + (255,), width=3)
    f = font(22)
    d.rectangle((0, 0, 1000, 34), fill=(255, 255, 255, 255))
    d.text((8, 5), "stalls read from the 2023 15 cm photo (red: car, green: empty, orange: hatched); white: car footprint, yellow: nose",
           font=f, fill=(0, 0, 0))
    return {"props_stalls_on_photo.jpg": save(crop.resize((crop.width * 3 // 5, crop.height * 3 // 5), Image.LANCZOS), out / "props_stalls_on_photo.jpg", quality=80)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--props", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--truth", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--kit", default="/tmp/props_kit.glb")
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = Path(a.out)
    sizes = {}
    if a.only in ("", "kit"):
        sizes.update(kit_pictures(Path(a.kit), out))
    if a.only in ("", "photo"):
        sizes.update(stalls_on_photo(Path(a.props), out))
    if a.only in ("", "carpark"):
        sizes.update(carpark_pictures(Path(a.props), Path(a.truth), out))
    print(json.dumps(sizes))


if __name__ == "__main__":
    main()
