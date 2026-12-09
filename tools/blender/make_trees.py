#!/usr/bin/env python3
"""Make the tree crowns the campus world uses, with Blender. Looks only.

    /opt/blender/venv/bin/python tools/blender/make_trees.py

Writes worlds_src/assets/trees/crown_<shape>_<hi|lo>.obj and leaves.jpg. The simulator does not need Blender:
those files are committed, and tools/campus_looks.py scales one to every tree the lidar found (its height and
its crown width stay the lidar's; the trunk is not touched, so what the cart's LiDAR sees does not change).

A crown is a handful of spheres fused into one lumpy shape (voxel remesh), roughened with noise, reduced to a
few hundred triangles and fitted into a ball of radius 1. `hi` is for trees near the route, `lo` for the rest.
Nothing is copied from anywhere: shapes are random with a fixed seed, the leaf picture is filtered noise.
"""
import math
import random
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "worlds_src/assets/trees"
# shape: how the spheres are spread (x/y spread, z spread, how many, radius range, taper towards the top)
SHAPES = {
    "round": dict(xy=0.50, z=0.50, n=8, r=(0.40, 0.58), taper=0.0),
    "broad": dict(xy=0.62, z=0.36, n=10, r=(0.34, 0.50), taper=0.15),
    "oval": dict(xy=0.36, z=0.58, n=8, r=(0.36, 0.52), taper=0.1),
    "open": dict(xy=0.58, z=0.50, n=7, r=(0.30, 0.44), taper=0.0),
    "cone": dict(xy=0.30, z=0.62, n=9, r=(0.22, 0.50), taper=0.85),
}
TARGET = {"hi": 320, "lo": 110}      # triangles


def crown(shape, seed):
    s = SHAPES[shape]
    rng = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts, faces = [], []
    for i in range(s["n"]):
        t = (i + 0.5) / s["n"]                            # 0 at the bottom, 1 at the top
        pz = (t * 2 - 1) * s["z"]
        spread = s["xy"] * (1 - s["taper"] * t) * (0.25 if i == 0 else 1.0)
        a, d = rng.uniform(0, 2 * math.pi), spread * math.sqrt(rng.uniform(0.15, 1.0))
        r = rng.uniform(*s["r"]) * (1 - 0.6 * s["taper"] * t)
        me = bpy.data.meshes.new("s")
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        base = len(verts)
        for v in bm.verts:
            verts.append((v.co.x + d * math.cos(a), v.co.y + d * math.sin(a), v.co.z * 0.9 + pz))
        for f in bm.faces:
            faces.append([base + v.index for v in f.verts])
        bm.free()
    me = bpy.data.meshes.new("crown")
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("crown", me)
    bpy.context.scene.collection.objects.link(o)
    rem = o.modifiers.new("fuse", "REMESH")
    rem.mode, rem.voxel_size = "VOXEL", 0.07
    tex = bpy.data.textures.new("lumps", "CLOUDS")
    tex.noise_scale, tex.noise_depth = 0.38, 2
    dis = o.modifiers.new("lumps", "DISPLACE")
    dis.texture, dis.strength, dis.mid_level, dis.texture_coords = tex, 0.22, 0.5, "LOCAL"
    out = {}
    for lod, target in TARGET.items():
        for m in list(o.modifiers):
            if m.type == "DECIMATE":
                o.modifiers.remove(m)
        dec = o.modifiers.new("reduce", "DECIMATE")
        dec.decimate_type, dec.use_collapse_triangulate = "COLLAPSE", True
        dec.ratio = 1.0
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        full = len(o.evaluated_get(dg).data.polygons) * 2
        dec.ratio = min(1.0, target / max(1, full))
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = o.evaluated_get(dg)
        m2 = ev.to_mesh()
        m2.calc_loop_triangles()
        v = np.array([p.co[:] for p in m2.vertices])
        n = np.array([p.normal[:] for p in m2.vertices])
        tris = np.array([t.vertices[:] for t in m2.loop_triangles])
        ev.to_mesh_clear()
        lo, hi = v.min(0), v.max(0)                        # fit into the unit ball: x, y in -1..1, z in -1..1
        c = (lo + hi) / 2
        v = (v - c) / np.array([max(hi[0] - lo[0], hi[1] - lo[1]) / 2] * 2 + [(hi[2] - lo[2]) / 2])
        out[lod] = (v, n, tris)
    return out


def write_obj(path, v, n, tris, comment):
    # leaf picture wrapped round the crown: 3 times round, 2 times up; triangles on the seam get their own corners
    u = np.arctan2(v[:, 1], v[:, 0]) / (2 * math.pi) * 3.0
    w = (v[:, 2] + 1.0)
    with open(path, "w") as fh:
        fh.write(f"# {comment}\n")
        fh.writelines(f"v {x:.4f} {y:.4f} {z:.4f}\n" for x, y, z in v)
        fh.writelines(f"vn {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in n)
        k = 0
        lines = []
        for t in tris:
            uu = [u[i] for i in t]
            if max(uu) - min(uu) > 1.5:                     # the seam: bring the low corners round
                uu = [x + 3.0 if x < 0 else x for x in uu]
            for i, x in zip(t, uu):
                fh.write(f"vt {x:.4f} {w[i]:.4f}\n")
            lines.append("f " + " ".join(f"{i + 1}/{k + j + 1}/{i + 1}" for j, i in enumerate(t)))
            k += 3
        fh.write("\n".join(lines) + "\n")


def leaves(path, size=256, seed=7):
    """A picture of leaf clumps that repeats without a seam: noise filtered in the frequency domain."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size), indexing="ij")
    f = np.hypot(fx, fy) * size

    def layer(lo, hi):
        spec = np.fft.fft2(rng.standard_normal((size, size))) * ((f > lo) & (f < hi))
        x = np.real(np.fft.ifft2(spec))
        return (x - x.min()) / (x.max() - x.min())
    clumps, fine = layer(1.5, 7), layer(10, 45)
    t = np.clip(0.62 * clumps + 0.38 * fine, 0, 1)
    t = np.clip((t - 0.25) / 0.5, 0, 1)[..., None]
    dark, light = np.array([50, 84, 36]), np.array([128, 162, 74])
    img = dark + (light - dark) * t
    img = img * (0.86 + 0.28 * fine[..., None])            # speckle, so that a crown never reads as a smooth ball
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path, quality=90)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for k, shape in enumerate(SHAPES):
        for lod, (v, n, tris) in crown(shape, 100 + k).items():
            write_obj(OUT / f"crown_{shape}_{lod}.obj", v, n, tris,
                      f"GENERATED by tools/blender/make_trees.py: a {shape} tree crown in a ball of radius 1, {len(tris)} triangles")
            print(shape, lod, len(v), "vertices", len(tris), "triangles")
    leaves(OUT / "leaves.jpg")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
