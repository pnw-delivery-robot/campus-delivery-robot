"""The truth layer's .glb writer with PBR texture sets, turned nodes and animations."""
from __future__ import annotations

import math

import numpy as np
import unity_export as ue

C_GL = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])         # campus (e, n, u) -> glTF (X, Y, Z)


def to_gl(P):
    return np.asarray(P) @ C_GL.T


def rot_about(axis, ang):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def quat_of(R):
    """Unit quaternion (x, y, z, w) of a rotation matrix."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x, y, z = (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        w, x, y, z = (R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        w, x, y, z = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        w, x, y, z = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


class Glb(ue.Glb):
    """The truth layer's writer, with PBR texture sets, node rotation and animations. Normals as signed bytes
    (KHR_mesh_quantization, glTFast and Blender read it): a quarter of the bytes, the look the same."""

    normals_int8 = True

    def __init__(self, generator, copyright_):
        super().__init__(generator, copyright_)
        self._pbr = {}

    def pbr_material(self, name, d) -> int:
        if name in self._pbr:
            return self._pbr[name]
        pbr = {"baseColorFactor": [float(v) for v in d["rgba"]], "metallicFactor": float(d["metal"]), "roughnessFactor": float(d["rough"])}
        m = {"name": name, "pbrMetallicRoughness": pbr}
        t = d["tex"]
        if t is not None:
            pbr["baseColorTexture"] = {"index": self.image_bytes(t.name + "_base", t.jpeg("base"))}
            pbr["metallicRoughnessTexture"] = {"index": self.image_bytes(t.name + "_mr", t.jpeg("mr", 80))}
            if not t.name.startswith("glass"):
                m["normalTexture"] = {"index": self.image_bytes(t.name + "_normal", t.jpeg("normal", 85)), "scale": 1.0}
        self.j["materials"].append(m)
        self._pbr[name] = len(self.j["materials"]) - 1
        return self._pbr[name]

    def image_bytes(self, key, data: bytes) -> int:
        if key not in self._img:
            self.j["images"].append({"name": key, "mimeType": "image/jpeg", "bufferView": self._view(data)})
            self.j["textures"].append({"name": key, "sampler": 0, "source": len(self.j["images"]) - 1})
            self._img[key] = len(self.j["textures"]) - 1
        return self._img[key]

    def node_full(self, name, mesh=None, children=None, translation=None, rotation=None, extras=None) -> int:
        i = self.node(name, mesh=mesh, children=children, translation=translation, extras=extras)
        if rotation is not None:
            self.j["nodes"][i]["rotation"] = [float(v) for v in rotation]
        return i

    def animation(self, name, channels):
        """channels: [(node index, times (n,), quaternions (n, 4))]"""
        anim = {"name": name, "samplers": [], "channels": []}
        for ni, times, quats in channels:
            ti = self._accessor(np.asarray(times, np.float32), 5126, "SCALAR", None, bounds=False)
            self.j["accessors"][ti]["min"] = [float(times[0])]
            self.j["accessors"][ti]["max"] = [float(times[-1])]
            qi = self._accessor(np.asarray(quats, np.float32), 5126, "VEC4", None)
            anim["samplers"].append({"input": ti, "output": qi, "interpolation": "LINEAR"})
            anim["channels"].append({"sampler": len(anim["samplers"]) - 1, "target": {"node": ni, "path": "rotation"}})
        self.j.setdefault("animations", []).append(anim)
