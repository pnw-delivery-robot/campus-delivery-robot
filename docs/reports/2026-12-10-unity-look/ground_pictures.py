#!/usr/bin/env python3
"""Draw the ground layer's pictures from campus_ground.glb itself, offscreen with pyrender.

    PYOPENGL_PLATFORM=egl python docs/reports/2026-12-10-unity-look/ground_pictures.py --dir unity/com.pnw.campus-sim/Campus

Reads the GLB with pygltflib (not trimesh: trimesh does not expand EXT_mesh_gpu_instancing), expands every
instanced node (trees, tufts) into pyrender instances, and draws three views into this folder:

  ground_eye_main_walk.jpg   a person's eye (1.6 m above the walk) on the main walk between the Student Union and
                             Calumet Hall, looking south
  ground_oblique_car_park.jpg  30 m up, looking down at a car park and a curb ramp
  ground_top_down.jpg        the whole generated ground, north up, orthographic

The buildings are the truth layer's shells (campus.glb, groups Buildings and Structures) drawn in plain grey, for
scale only: they are not part of this layer. The sky is a gradient behind the picture and a little haze is added
with distance; both are picture-making only. The glTF frame is X = -east, Y = up, Z = north. Simulation only.
"""
from __future__ import annotations

import argparse
import io
import math
import os
from pathlib import Path

os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np                       # noqa: E402
if not hasattr(np, "infty"):             # pyrender 0.1.45 still uses the name NumPy 2 removed
    np.infty = np.inf
import pygltflib                         # noqa: E402
import pyrender                          # noqa: E402
from PIL import Image, ImageDraw         # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def gl(e, n, u=0.0):
    return np.array([-e, u, n], float)


class GlbReader:
    def __init__(self, path: Path):
        self.g = pygltflib.GLTF2.load(str(path))
        self.blob = self.g.binary_blob()
        self._img = {}

    def acc(self, i):
        a = self.g.accessors[i]
        v = self.g.bufferViews[a.bufferView]
        dt = COMP[a.componentType]
        n = NCOMP[a.type]
        start = (v.byteOffset or 0) + (a.byteOffset or 0)
        arr = np.frombuffer(self.blob, dtype=dt, count=a.count * n, offset=start).reshape(a.count, n)
        if a.normalized:
            arr = arr.astype(np.float32) / np.iinfo(dt).max
        return arr

    def image(self, tex_index):
        if tex_index not in self._img:
            t = self.g.textures[tex_index]
            im = self.g.images[t.source]
            v = self.g.bufferViews[im.bufferView]
            data = self.blob[v.byteOffset:v.byteOffset + v.byteLength]
            self._img[tex_index] = Image.open(io.BytesIO(data))
        return self._img[tex_index]

    def material(self, i, cache={}):
        key = (id(self), i)
        if key in cache:
            return cache[key]
        m = self.g.materials[i]
        p = m.pbrMetallicRoughness
        smp = pyrender.Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)
        kw = {"baseColorFactor": p.baseColorFactor, "metallicFactor": p.metallicFactor or 0.0,
              "roughnessFactor": p.roughnessFactor if p.roughnessFactor is not None else 1.0,
              "doubleSided": bool(m.doubleSided), "alphaMode": m.alphaMode or "OPAQUE",
              "alphaCutoff": m.alphaCutoff if m.alphaCutoff is not None else 0.5}
        if p.baseColorTexture is not None:
            im = self.image(p.baseColorTexture.index)
            ch = "RGBA" if im.mode == "RGBA" else "RGB"
            kw["baseColorTexture"] = pyrender.Texture(source=np.asarray(im.convert(ch)), source_channels=ch, sampler=smp)
        if m.normalTexture is not None:
            kw["normalTexture"] = pyrender.Texture(source=np.asarray(self.image(m.normalTexture.index).convert("RGB")),
                                                   source_channels="RGB", sampler=smp)
        mat = pyrender.MetallicRoughnessMaterial(**kw)
        cache[key] = mat
        return mat

    def nodes(self):
        """(node name, [(positions, normals, uv, colours, indices, material index)], instance matrices or None)."""
        out = []
        root = self.g.nodes[self.g.scenes[0].nodes[0]]
        for ci in root.children or []:
            nd = self.g.nodes[ci]
            if nd.mesh is None:
                continue
            prims = []
            for p in self.g.meshes[nd.mesh].primitives:
                a = p.attributes
                prims.append((self.acc(a.POSITION), self.acc(a.NORMAL), self.acc(a.TEXCOORD_0),
                              self.acc(a.COLOR_0) if a.COLOR_0 is not None else None, self.acc(p.indices).reshape(-1, 3),
                              p.material))
            inst = None
            ext = (nd.extensions or {}).get("EXT_mesh_gpu_instancing")
            if ext:
                at = ext["attributes"]
                T, Q, S = self.acc(at["TRANSLATION"]), self.acc(at["ROTATION"]), self.acc(at["SCALE"])
                inst = np.array([trs(t, q, s) for t, q, s in zip(T, Q, S)])
            out.append((nd.name, prims, inst))
        return out


def trs(t, q, s):
    x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R * np.asarray(s)[None, :]
    M[:3, 3] = t
    return M


def clip_tris(P, I, keep_xz):
    """Triangles with a corner inside the box (x0, x1, z0, z1) in glTF X and Z."""
    x0, x1, z0, z1 = keep_xz
    inside = (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 2] >= z0) & (P[:, 2] <= z1)
    return I[inside[I].any(1)]


def build_scene(reader: GlbReader, truth_glb: Path | None, keep=None, skip=(), sun_dir=(0.45, -0.75, 0.48),
                ambient=0.42, sun=3.2):
    sc = pyrender.Scene(ambient_light=np.full(3, ambient), bg_color=np.zeros(4))
    for name, prims, inst in reader.nodes():
        if any(s in name for s in skip):
            continue
        if inst is not None and keep is not None:
            x0, x1, z0, z1 = keep
            m = (inst[:, 0, 3] >= x0) & (inst[:, 0, 3] <= x1) & (inst[:, 2, 3] >= z0) & (inst[:, 2, 3] <= z1)
            inst = inst[m]
            if not len(inst):
                continue
        ps = []
        for P, N, UV, C, I, mi in prims:
            if keep is not None and inst is None:
                I = clip_tris(P, I, keep)
                if not len(I):
                    continue
            ps.append(pyrender.Primitive(positions=P, normals=N, texcoord_0=UV, color_0=C, indices=I,
                                         material=reader.material(mi), mode=4, poses=inst))
        if ps:
            sc.add(pyrender.Mesh(ps), name=name)
    if truth_glb is not None:
        import trimesh
        tsc = trimesh.load(str(truth_glb), process=False)
        parent = {e[1]: e[0] for e in tsc.graph.to_edgelist()}
        grey = pyrender.MetallicRoughnessMaterial(baseColorFactor=(0.74, 0.72, 0.69, 1.0), metallicFactor=0.0,
                                                  roughnessFactor=0.9)
        for node in tsc.graph.nodes_geometry:
            p, grp = node, None
            while p in parent:
                p = parent[p]
                if p in ("Buildings", "Structures"):
                    grp = p
                    break
            if grp is None:
                continue
            T, gname = tsc.graph[node]
            m = tsc.geometry[gname].copy()
            m.apply_transform(T)
            if keep is not None:
                x0, x1, z0, z1 = keep
                c = m.vertices
                if not ((c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)).any():
                    continue
            m.visual = trimesh.visual.ColorVisuals(m)
            sc.add(pyrender.Mesh.from_trimesh(m, material=grey, smooth=False))
    d = np.asarray(sun_dir, float)
    d /= np.linalg.norm(d)
    z = -d
    x = np.cross([0.0, 1.0, 0.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    pose = np.eye(4)
    pose[:3, :3] = np.c_[x, y, z]
    sc.add(pyrender.DirectionalLight(color=np.array([1.0, 0.97, 0.9]), intensity=sun), pose=pose)
    return sc


def look_at(eye, target, up=(0.0, 1.0, 0.0)):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, :3] = np.c_[x, y, z]
    M[:3, 3] = eye
    return M


def sky(w, h, horizon_frac=0.5):
    t = np.linspace(0, 1, h)[:, None]
    top, hor = np.array([92, 140, 205], float), np.array([196, 214, 230], float)
    k = np.clip(t / max(horizon_frac, 1e-3), 0, 1) ** 1.6
    rgb = top * (1 - k[..., None]) + hor * k[..., None]
    return np.repeat(rgb, w, axis=1)


def mask_shaders() -> str:
    """pyrender's shaders with glTF alphaMode MASK added (pyrender draws MASK as opaque): a texel under 0.5 alpha is
    discarded. Only the alpha-cut materials (leaf cards, tufts) have alpha below 1."""
    import shutil
    import tempfile
    src = Path(pyrender.__file__).parent / "shaders"
    dst = Path(tempfile.mkdtemp(prefix="pyrender_mask_")) / "shaders"
    shutil.copytree(src, dst)
    f = dst / "mesh.frag"
    t = f.read_text()
    key = "base_color = base_color * srgb_to_linear(texture(material.base_color_texture, uv_0));\n#endif\n"
    assert key in t, "pyrender mesh.frag changed"
    f.write_text(t.replace(key, key + "    if (base_color.a < 0.5) discard;\n"))
    return str(dst)


SHADERS = None


def render(sc, cam, pose, w, h, haze=(200, 212, 222), haze_m=900.0, shadows=True, horizon_frac=0.5):
    global SHADERS
    from pyrender.shader_program import ShaderProgramCache
    SHADERS = SHADERS or mask_shaders()
    cn = sc.add(cam, pose=pose)
    r = pyrender.OffscreenRenderer(w, h)
    r._renderer._program_cache = ShaderProgramCache(shader_dir=SHADERS)
    flags = pyrender.RenderFlags.RGBA | (pyrender.RenderFlags.SHADOWS_DIRECTIONAL if shadows else 0)
    color, depth = r.render(sc, flags=flags)
    r.delete()
    sc.remove_node(cn)
    rgb = color[..., :3].astype(float)
    a = (depth > 0).astype(float)[..., None]                 # background where nothing was drawn
    if haze_m:
        f = (1 - np.exp(-np.where(depth > 0, depth, 0) / haze_m))[..., None] * 0.55
        rgb = rgb * (1 - f) + np.array(haze, float) * f
    out = rgb * a + sky(w, h, horizon_frac) * (1 - a)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def save(im: Image.Image, name: str, out_dir: Path, limit=1_000_000):
    q = 90
    while True:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q, optimize=True)
        if b.tell() < limit or q <= 50:
            break
        q -= 5
    (out_dir / name).write_bytes(b.getvalue())
    print(f"{name}: {im.size[0]} x {im.size[1]}, {b.tell() / 1e3:.0f} kB (JPEG q {q})")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--no-buildings", action="store_true")
    a = ap.parse_args()
    d, out = Path(a.dir), Path(a.out)
    pyrender.light.SHADOW_TEX_SZ = 8192
    pyrender.renderer.SHADOW_TEX_SZ = 8192
    reader = GlbReader(d / "campus_ground.glb")
    truth = None if a.no_buildings else d / "campus.glb"
    want = set(a.only or ["eye", "oblique", "top"])

    if "eye" in want:
        # the main walk (Peregrine Path) at x = -68, between the Student Union (north) and Calumet Hall (south)
        e, n = -68.0, -96.0
        eye = gl(e, n, 0.15 + 1.6)
        tgt = gl(e, n - 40.0, 0.15 + 0.4)
        keep = (-(e + 140), -(e - 140), n - 260, n + 60)          # glTF X runs opposite to east
        keep = (min(keep[0], keep[1]), max(keep[0], keep[1]), keep[2], keep[3])
        sc = build_scene(reader, truth, keep=keep, skip=("ground_far",))
        cam = pyrender.PerspectiveCamera(yfov=math.radians(50), znear=0.1, zfar=1500.0, aspectRatio=16 / 9)
        im = render(sc, cam, look_at(eye, tgt), 1600, 900, haze_m=700.0, horizon_frac=0.52)
        save(im, "ground_eye_main_walk.jpg", out)

    if "oblique" in want:
        # the car park east of the main walk and the curb ramp at the north end of its access aisle
        # (curb ramps at (-64.5, -149.4) and (-64.5, -162.2) lead from the car park up to the main walk)
        target_e, target_n = -62.0, -156.0
        eye = gl(target_e + 24.0, target_n - 20.0, 30.0)
        tgt = gl(target_e, target_n, 0.0)
        keep = (-(target_e + 160), -(target_e - 160), target_n - 160, target_n + 160)
        keep = (min(keep[0], keep[1]), max(keep[0], keep[1]), keep[2], keep[3])
        sc = build_scene(reader, truth, keep=keep, skip=("ground_far",))
        cam = pyrender.PerspectiveCamera(yfov=math.radians(48), znear=0.5, zfar=2000.0, aspectRatio=16 / 10)
        im = render(sc, cam, look_at(eye, tgt), 1600, 1000, haze_m=1500.0, horizon_frac=0.2)
        save(im, "ground_oblique_car_park.jpg", out)

    if "top" in want:
        e0, n0, e1, n1 = -280.0, -520.0, 330.0, 440.0
        ce, cn = (e0 + e1) / 2, (n0 + n1) / 2
        sc = build_scene(reader, truth, keep=(-(e1 + 5), -(e0 - 5), n0 - 5, n1 + 5), skip=("ground_far",))
        cam = pyrender.OrthographicCamera(xmag=(e1 - e0) / 2, ymag=(n1 - n0) / 2, znear=1.0, zfar=1000.0)
        pose = np.eye(4)
        # camera looks down (-Y in glTF), image right = east (glTF -X), image up = north (glTF +Z)
        R = np.c_[[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]
        pose[:3, :3] = R
        pose[:3, 3] = gl(ce, cn, 400.0)
        h = 2000
        w = int(round(h * (e1 - e0) / (n1 - n0)))
        im = render(sc, cam, pose, w, h, haze_m=0, shadows=True)
        dr = ImageDraw.Draw(im)
        dr.line([(30, h - 40), (30 + 100 * w / (e1 - e0), h - 40)], fill=(255, 255, 255), width=4)
        dr.text((30, h - 70), "100 m", fill=(255, 255, 255))
        dr.text((30, 20), "N up  -  ground layer (campus_ground.glb); buildings: truth layer massing in grey", fill=(255, 255, 255))
        save(im, "ground_top_down.jpg", out)


if __name__ == "__main__":
    main()
