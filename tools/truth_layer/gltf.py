"""Write a glTF 2.0 binary (.glb)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image


def to_gltf(a):
    """Campus (e, n, u) -> glTF (X, Y, Z) = (-e, u, n). Determinant +1: a rotation."""
    a = np.asarray(a, dtype=np.float64)
    return np.stack([-a[..., 0], a[..., 2], a[..., 1]], axis=-1)


def normals_int8(N):
    """Unit normals as KHR_mesh_quantization's signed bytes (normalized, n = c / 127): 4 bytes a vertex with the
    padding instead of 12, at most 0.5 deg off. Returns (k, 4) int8, the fourth byte 0."""
    N = np.asarray(N, dtype=np.float64)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
    q = np.zeros((len(N), 4), np.int8)
    q[:, :3] = np.clip(np.round(N * 127.0), -127, 127)
    return q


class Glb:
    normals_int8 = False        # True: NORMAL as signed bytes (KHR_mesh_quantization); the truth layer keeps floats

    def __init__(self, generator, copyright_):
        self.bin = bytearray()
        self.j = {"asset": {"version": "2.0", "generator": generator, "copyright": copyright_,
                            "extras": {"units": "metres", "axes": "X = -east, Y = up, Z = north (right-handed)"}},
                  "scene": 0, "scenes": [{"name": "campus", "nodes": []}], "nodes": [], "meshes": [], "materials": [],
                  "accessors": [], "bufferViews": [], "buffers": [{}],
                  "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
                  "textures": [], "images": []}
        self._img, self._mat = {}, {}

    def _view(self, data: bytes, target=None, stride=None) -> int:
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        if stride:
            v["byteStride"] = stride
        self.bin += data
        self.j["bufferViews"].append(v)
        return len(self.j["bufferViews"]) - 1

    def _accessor(self, arr, ctype, kind, target, bounds=False) -> int:
        a = {"bufferView": self._view(arr.tobytes(), target), "componentType": ctype, "count": int(len(arr)), "type": kind}
        if bounds:
            a["min"], a["max"] = [float(v) for v in arr.min(axis=0)], [float(v) for v in arr.max(axis=0)]
        self.j["accessors"].append(a)
        return len(self.j["accessors"]) - 1

    def image(self, path: Path) -> int:
        path = Path(path)
        if str(path) not in self._img:
            mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}[path.suffix.lower().lstrip(".")]
            with Image.open(path) as im:
                im.verify()
            self.j["images"].append({"name": path.stem, "mimeType": mime, "bufferView": self._view(path.read_bytes())})
            self.j["textures"].append({"name": path.stem, "sampler": 0, "source": len(self.j["images"]) - 1})
            self._img[str(path)] = len(self.j["textures"]) - 1
        return self._img[str(path)]

    def material(self, rgba, albedo, roughness, invisible=False) -> int:
        key = (tuple(round(float(v), 4) for v in rgba), str(albedo) if albedo else None, round(float(roughness), 3), invisible)
        if key not in self._mat:
            pbr = {"baseColorFactor": [float(v) for v in key[0]], "metallicFactor": 0.0, "roughnessFactor": key[2]}
            name = "collision_invisible" if invisible else (
                "tex_" + Path(albedo).stem + ("" if key[0][:3] == (1.0, 1.0, 1.0) else "_tint_" + "_".join(f"{v:g}" for v in key[0][:3]))
                if albedo else "rgb_" + "_".join(f"{v:g}" for v in key[0][:3]))
            m = {"name": name, "pbrMetallicRoughness": pbr}
            if albedo:
                pbr["baseColorTexture"] = {"index": self.image(albedo)}
            if invisible:
                m["alphaMode"] = "BLEND"
            self.j["materials"].append(m)
            self._mat[key] = len(self.j["materials"]) - 1
        return self._mat[key]

    def mesh(self, name, prims) -> tuple:
        """prims: [(Soup, material index)]. Welds equal corners. Returns (mesh index, triangles, vertices)."""
        out, ntri, nvert = [], 0, 0
        for soup, mat in prims:
            if not len(soup):
                continue
            cols = [to_gltf(soup.P).reshape(-1, 3), to_gltf(soup.N).reshape(-1, 3)]
            if self.normals_int8:                                    # weld on the normals as they will be stored
                cols[1] = normals_int8(cols[1])[:, :3].astype(np.float64)
            if soup.UV is not None:
                cols.append(soup.UV.reshape(-1, 2))
            rows = np.ascontiguousarray(np.concatenate(cols, axis=1).astype(np.float32)) + 0.0     # +0.0: no -0.0
            uniq, inv = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]), return_inverse=True)
            V = uniq.view(rows.dtype).reshape(-1, rows.shape[1])
            idx = inv.reshape(-1)
            pacc = self._accessor(np.ascontiguousarray(V[:, 0:3]), 5126, "VEC3", 34962, bounds=True)
            if self.normals_int8:
                q = np.zeros((len(V), 4), np.int8)
                q[:, :3] = V[:, 3:6].astype(np.int8)
                self.j["accessors"].append({"bufferView": self._view(q.tobytes(), 34962, stride=4), "componentType": 5120,
                                            "normalized": True, "count": int(len(V)), "type": "VEC3"})
                nacc = len(self.j["accessors"]) - 1
            else:
                nacc = self._accessor(np.ascontiguousarray(V[:, 3:6]), 5126, "VEC3", 34962)
            attr = {"POSITION": pacc, "NORMAL": nacc}
            if soup.UV is not None:
                attr["TEXCOORD_0"] = self._accessor(np.ascontiguousarray(V[:, 6:8]), 5126, "VEC2", 34962)
            big = len(V) > 65535                                     # 32-bit indices only where needed
            ind = self._accessor(idx.astype(np.uint32 if big else np.uint16), 5125 if big else 5123, "SCALAR", 34963)
            out.append({"attributes": attr, "indices": ind, "material": mat, "mode": 4})
            ntri += len(idx) // 3
            nvert += len(V)
        self.j["meshes"].append({"name": name, "primitives": out})
        return len(self.j["meshes"]) - 1, ntri, nvert

    def node(self, name, mesh=None, children=None, translation=None, extras=None) -> int:
        n = {"name": name}
        if mesh is not None:
            n["mesh"] = mesh
        if children:
            n["children"] = list(children)
        if translation is not None:
            n["translation"] = [float(v) for v in translation]
        if extras:
            n["extras"] = extras
        self.j["nodes"].append(n)
        return len(self.j["nodes"]) - 1

    def write(self, path: Path, root: int) -> int:
        self.j["scenes"][0]["nodes"] = [root]
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        for k in ("textures", "images"):
            if not self.j[k]:
                del self.j[k]
        if "textures" not in self.j:
            del self.j["samplers"]
        if any(a["componentType"] == 5120 for a in self.j["accessors"]):
            for k in ("extensionsUsed", "extensionsRequired"):
                self.j[k] = sorted(set(self.j.get(k, [])) | {"KHR_mesh_quantization"})
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<4sII", b"glTF", 2, total))
            fh.write(struct.pack("<I4s", len(js), b"JSON") + js)
            fh.write(struct.pack("<I4s", len(self.bin), b"BIN\x00") + bytes(self.bin))
        return total
