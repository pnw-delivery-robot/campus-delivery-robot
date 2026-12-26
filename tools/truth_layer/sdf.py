"""Read the world the campus generator writes (SDF): what stands where, with which colour."""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from truth_layer.soup import Soup, box_soup, cylinder_soup, load_obj, plane_soup, polyline_soup, sphere_soup

MATTE_ROUGHNESS = 0.9         # for SDF materials without a <pbr> block (chosen here, not from the SDF)


def _need(el: ET.Element | None, tag: str) -> ET.Element:
    found = None if el is None else el.find(tag)
    if found is None:
        raise ValueError(f"<{tag}> is missing in <{'the file' if el is None else el.tag}>")
    return found


def _text(el: ET.Element, tag: str) -> str:
    return (_need(el, tag).text or "").strip()


def pose_matrix(text) -> np.ndarray:
    """SDF pose "x y z roll pitch yaw": rotation = Rz(yaw) Ry(pitch) Rx(roll)."""
    M = np.eye(4)
    if not text or not text.strip():
        return M
    x, y, z, r, p, w = ([float(v) for v in text.split()] + [0.0] * 6)[:6]
    cr, sr, cp, sp, cw, sw = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(w), math.sin(w)
    M[:3, :3] = (np.array([[cw, -sw, 0], [sw, cw, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
                 @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))
    M[:3, 3] = (x, y, z)
    return M


@dataclass
class Shape:
    """One <visual> or <collision> of the world, with its pose in the campus frame. Only a visual has a look."""
    model: str
    link: str
    name: str
    role: str
    T: np.ndarray
    geom: dict
    rgba: tuple | None
    albedo: Path | None
    roughness: float | None

    @property
    def sig(self):
        g = self.geom
        return (g["type"], tuple(np.round(self.T, 4).ravel()),
                tuple(sorted((k, str(v)) for k, v in g.items() if k != "type")))


def _pose_of(el):
    p = el.find("pose")
    if p is not None and p.get("relative_to"):
        raise NotImplementedError(f"pose relative_to={p.get('relative_to')!r} is not handled")
    return pose_matrix(p.text if p is not None else "")


def _geometry(el, base_dir: Path | None, model_path: Path) -> dict:
    kinds = [c for c in el if c.tag in ("box", "cylinder", "sphere", "plane", "polyline", "mesh")]
    if len(kinds) != 1:
        raise NotImplementedError(f"geometry with {[c.tag for c in el]} is not handled")
    g = kinds[0]

    def fl(tag: str) -> list:
        return [float(v) for v in _text(g, tag).split()]
    if g.tag == "box":
        return {"type": "box", "size": tuple(fl("size"))}
    if g.tag == "cylinder":
        return {"type": "cylinder", "radius": fl("radius")[0], "length": fl("length")[0]}
    if g.tag == "sphere":
        return {"type": "sphere", "radius": fl("radius")[0]}
    if g.tag == "plane":
        return {"type": "plane", "normal": tuple(fl("normal")), "size": tuple(fl("size"))}
    if g.tag == "polyline":
        return {"type": "polyline", "points": tuple(tuple(float(v) for v in p.text.split()) for p in g.findall("point")),
                "height": fl("height")[0]}
    uri = _text(g, "uri")
    scale = tuple(fl("scale")) if g.find("scale") is not None else (1.0, 1.0, 1.0)
    if uri.startswith("model://"):
        path = model_path / uri[len("model://"):]
    elif uri.startswith("file://"):
        path = Path(uri[len("file://"):])
    else:
        path = (base_dir or model_path) / uri
    return {"type": "mesh", "path": str(path), "scale": scale}


def _material(el, base_dir: Path | None, model_path: Path):
    m = el.find("material")
    if m is None:
        return (0.7, 0.7, 0.7, 1.0), None, MATTE_ROUGHNESS
    d = m.findtext("diffuse") or m.findtext("ambient") or "0.7 0.7 0.7 1"
    rgba = tuple(([float(v) for v in d.split()] + [1.0])[:4])
    amap, rough = m.findtext("pbr/metal/albedo_map"), m.findtext("pbr/metal/roughness")
    albedo = None
    if amap:
        amap = amap.strip()
        albedo = (model_path / amap[len("model://"):]) if amap.startswith("model://") else (base_dir or model_path) / amap
    return rgba, albedo, float(rough) if rough else MATTE_ROUGHNESS


def _model_shapes(el, T_parent, name, base_dir, model_path, out):
    T_model = T_parent @ _pose_of(el)
    for link in el.findall("link"):
        T_link = T_model @ _pose_of(link)
        for role in ("visual", "collision"):
            for s in link.findall(role):
                rgba, albedo, rough = _material(s, base_dir, model_path) if role == "visual" else (None, None, None)
                out.append(Shape(name, link.get("name"), s.get("name"), role, T_link @ _pose_of(s),
                                 _geometry(s.find("geometry"), base_dir, model_path), rgba, albedo, rough))
    for sub in el.findall("model"):
        _model_shapes(sub, T_model, f"{name}/{sub.get('name')}", base_dir, model_path, out)


def parse_world(world: Path, model_path: Path) -> tuple:
    """([Shape], world facts). <include>d models are read from model_path/<name>/ (model.config names the file)."""
    w = _need(ET.parse(world).getroot(), "world")
    shapes, sc = [], _need(w, "spherical_coordinates")
    facts = {"world": w.get("name"),
             "lat": float(_text(sc, "latitude_deg")), "lon": float(_text(sc, "longitude_deg")),
             "heading_deg": float(sc.findtext("heading_deg") or 0), "includes": []}
    for el in w:
        if el.tag == "model":
            _model_shapes(el, np.eye(4), el.get("name"), None, model_path, shapes)
        elif el.tag == "include":
            uri = _text(el, "uri")
            if not uri.startswith("model://"):
                raise NotImplementedError(f"include {uri!r}: only model:// is handled")
            mdir = model_path / uri[len("model://"):]
            cfg = mdir / "model.config"
            sdf_name = ET.parse(cfg).getroot().findtext("sdf") if cfg.exists() else "model.sdf"
            inc = _need(ET.parse(mdir / (sdf_name or "model.sdf")).getroot(), "model")
            name = el.findtext("name") or inc.get("name")
            facts["includes"].append({"name": name, "uri": uri})
            _model_shapes(inc, _pose_of(el), name, mdir, model_path, shapes)
    return shapes, facts


def shape_soup(s: Shape, obj_cache: dict) -> Soup:
    g = s.geom
    if g["type"] == "box":
        base = box_soup(g["size"])
    elif g["type"] == "cylinder":
        base = cylinder_soup(g["radius"], g["length"])
    elif g["type"] == "sphere":
        base = sphere_soup(g["radius"])
    elif g["type"] == "plane":
        base = plane_soup(g["normal"], g["size"])
    elif g["type"] == "polyline":
        base = polyline_soup(g["points"], g["height"])
    else:
        if g["path"] not in obj_cache:
            obj_cache[g["path"]] = load_obj(Path(g["path"]))
        base = obj_cache[g["path"]]
        if g["scale"] != (1.0, 1.0, 1.0):
            raise NotImplementedError(f"{s.model}/{s.name}: mesh <scale> {g['scale']} (the campus is 1:1, none expected)")
    return base.transformed(s.T)
