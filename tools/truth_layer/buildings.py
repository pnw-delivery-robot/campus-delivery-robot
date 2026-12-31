"""The buildings: the SDF's solid blocks turned into shells with a floor, walls, doors and a roof."""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from truth_layer.doors import DOOR_H, place_doors
from truth_layer.geometry import area2d
from truth_layer.panels import clip_pad
from truth_layer.scene import Levels, Scene, solid_and_visual
from truth_layer.sdf import Shape
from truth_layer.shells import ROOF_T, WALL_T, GridRegion, PolyRegion, build_walls, wall_edges
from truth_layer.soup import TriList, fix_winding

FLOOR_ABOVE_GROUND = 0.010    # m, floor top above the local ground: the same 10 mm the generator gives the
#                               floor pads under roofs (campus_buildings.sdf: ground_z + 0.010), which keeps
#                               the floor above the ground picture (drawn 3 and 6 mm above the ground)
FLOOR_RGBA = (0.72, 0.71, 0.68, 1.0)
# What the sources say about a building that this export does not build (manifest "source_notes").
SOURCE_NOTES = {
    "169th St. Parking Garage": (
        "An open parking structure by the Street View notes (worlds_src/street_view/east_south.yaml, "
        "entrances_2026-12-09.yaml; Jul 2011 and May 2024): ground level, one covered deck and an open roof deck; "
        "open sides between brick piers, with mesh grilles at ground level; stair towers at three corners with "
        "pedestrian doors; cars in and out through three open lanes in the middle of the north face. "
        "worlds_src/pnw_hammond_building_details.yaml lists it under seen_not_built_elsewhere. Exported as a closed, "
        "empty shell like every other building: no deck, opening or stair tower is built, because none has a "
        "measured height or place."),
}


@dataclass
class Block:
    """A building as the SDF has it: solid storeys. regions[k] fills zb[k] to zb[k + 1]; `names` are its shapes."""
    regions: list
    zb: list
    wall_rgba: tuple
    roof_rgba: tuple
    names: set

    @property
    def height(self) -> float:
        return self.zb[-1]


@dataclass
class World:
    """What is known about every building before one is built."""
    truth: dict                 # the generator's truth.json
    levels: Levels
    doors: list                 # collect_doors()["records"]
    low_parts: dict             # collect_beside("low_parts")
    sunken: dict                # collect_beside("sunken")
    entrances: dict             # collect_entrances_noted()["by_building"]
    roof_cover: tuple           # the colour of a roof that has none of its own
    door_snap: float


@dataclass
class Built:
    """What the buildings leave for the later steps and the manifest."""
    entries: list = field(default_factory=list)          # the manifest's "buildings"
    envelopes: list = field(default_factory=list)        # the space each one takes up (clip_to_open_air)
    openings: list = field(default_factory=list)         # the doors cut (cut_facade_doors)
    doors_refused: list = field(default_factory=list)
    pads_cut: list = field(default_factory=list)


def read_block(model: str, shapes: list[Shape], tb: dict, truth: dict, roof_cover: tuple) -> Block:
    vis = {s.name: s for s in shapes if s.role == "visual"}
    slab_boxes = [s for s in shapes if s.role == "visual" and re.fullmatch(r"s\d+_\d+", s.name)]
    if "v" in vis and vis["v"].geom["type"] == "polyline":
        if not np.allclose(vis["v"].T, np.eye(4)):
            raise NotImplementedError(f"{model}: a posed building block")
        return Block([PolyRegion(vis["v"].geom["points"])], [0.0, vis["v"].geom["height"]], vis["v"].rgba,
                     vis["roof"].rgba if "roof" in vis else roof_cover, {"v", "roof"})
    if slab_boxes:
        regions, zb = _storeys_of_boxes(model, slab_boxes, tb, truth)
        return Block(regions, zb, slab_boxes[0].rgba, roof_cover, {s.name for s in slab_boxes})
    raise SystemExit(f"{model}: neither a polyline block nor slab boxes: do not know how to hollow it")


def _snapper(model: str, name: str, grid: list) -> Callable[[float], float]:
    """The SDF rounds box centres to 1 cm: back to the corner coordinate in truth.json."""
    def snap(v: float) -> float:
        b = min(grid, key=lambda q: abs(q - v))
        if abs(b - v) > 0.006:
            raise SystemExit(f"{model}: SDF box edge at {v:.3f} is not a corner coordinate of {name} in truth.json")
        return b
    return snap


def _storeys_of_boxes(model: str, slab_boxes: list[Shape], tb: dict, truth: dict) -> tuple[list, list]:
    own = [tb["pts"]] + [r["pts"] for kind in ("roofed_areas", "courtyards") for r in truth[kind] if r["building"] == tb["name"]]
    gx, gy = (sorted({round(p[i], 2) for poly in own for p in poly}) for i in (0, 1))
    snap_x, snap_y = _snapper(model, tb["name"], gx), _snapper(model, tb["name"], gy)
    slabs = {}
    for s in slab_boxes:
        if not np.allclose(s.T[:3, :3], np.eye(3)):
            raise NotImplementedError(f"{model}/{s.name}: a turned slab box")
        (cx, cy, cz), (sx, sy, sz) = s.T[:3, 3], s.geom["size"]
        slab = slabs.setdefault(int(s.name[1:].split("_")[0]), {"rects": [], "z": set()})
        slab["rects"].append((snap_x(cx - sx / 2), snap_y(cy - sy / 2), snap_x(cx + sx / 2), snap_y(cy + sy / 2)))
        slab["z"].add((round(cz - sz / 2, 3), round(cz + sz / 2, 3)))
    regions, zb = [], [0.0]
    for k in sorted(slabs):
        if len(slabs[k]["z"]) != 1:
            raise SystemExit(f"{model}: slab {k} has boxes of different heights")
        z0, z1 = next(iter(slabs[k]["z"]))
        if abs(z0 - zb[-1]) > 1e-3:
            raise SystemExit(f"{model}: slab {k} starts at {z0}, the one below ends at {zb[-1]}")
        regions.append(GridRegion.from_rects(gx, gy, slabs[k]["rects"]))
        zb.append(z1)
    if not all(lo.within(hi) for lo, hi in zip(regions[:-1], regions[1:])):
        raise NotImplementedError(f"{model}: a storey that is smaller than the one below it")
    return regions, zb


def add_shell(scene: Scene, bid: str, block: Block, walls0: list, doors_by_edge: dict, floor_u: float) -> list:
    """Floor, walls and roof as three nodes. Returns why an upper storey's walls are not clean ([] if they are)."""
    t_floor, t_walls, t_roof, problems = TriList(), TriList(), TriList(), []
    regions, zb, h = block.regions, block.zb, block.height
    regions[0].slab(t_floor, 0.0, floor_u)
    for k, reg in enumerate(regions):
        lo = floor_u if k == 0 else zb[k] + WALL_T
        hi = h - ROOF_T if k == len(regions) - 1 else zb[k + 1] + WALL_T
        walls, bad = (walls0, []) if k == 0 else wall_edges(reg.loops(), WALL_T)
        problems += bad
        build_walls(t_walls, walls, lo, hi, doors_by_edge if k == 0 else None)
        if k > 0:                                  # the underside of this storey where the one below is open
            reg.minus(regions[k - 1]).slab(t_walls, zb[k], zb[k] + WALL_T)
    regions[-1].slab(t_roof, h - ROOF_T, h)
    for part, tris, rgba in (("wall", t_walls, block.wall_rgba), ("roof", t_roof, block.roof_rgba), ("floor", t_floor, FLOOR_RGBA)):
        name = f"{bid}_walls" if part == "wall" else f"{bid}_{part}"
        scene.node("Buildings", name, f"building_{part}", True, "mesh", "building").add(tris.soup(), rgba)
    return problems


def add_details(scene: Scene, bid: str, model: str, shapes: list[Shape], block: Block) -> tuple[bool, list]:
    """What stands outside the block, as it is: columns, canopies (solid), floor pads and window bands (looks only).
    Returns (is any of it solid, the floor pads that were cut)."""
    replaced = block.names | {"c"} | {n + "_c" for n in block.names}          # the solid block itself: now the shell
    solid, visual_only, col_only = solid_and_visual([s for s in shapes if s.name not in replaced])
    pads = []
    for s in solid:
        scene.node("Buildings", f"{bid}_details", "building_detail", True, "mesh", "building").add(
            scene.soup_of(s), s.rgba, s.albedo, s.roughness)
    for s in visual_only:
        sp = None
        if re.fullmatch(r"floor\d+", s.name):            # a floor pad under the open ground floor: not into the shell
            pad = clip_pad(s, block.regions[0], model)
            if pad is not None:
                sp, _, _ = fix_winding(pad)
                pads.append(_pad_entry(bid, s, sp))
        scene.node("Buildings", f"{bid}_details_visual", "building_detail").add(
            sp if sp is not None else scene.soup_of(s), s.rgba, s.albedo, s.roughness)
    for s in col_only:
        scene.unseen(f"collision_{bid}_{s.name}", "building").add_unseen(scene.soup_of(s))
    return bool(solid), pads


def _pad_entry(bid: str, s: Shape, cut_pad) -> dict:
    sx, sy, sz = s.geom["size"]
    g = np.cross(cut_pad.P[:, 1] - cut_pad.P[:, 0], cut_pad.P[:, 2] - cut_pad.P[:, 0])
    kept = float(sum(0.5 * np.linalg.norm(n) for n in g if n[2] > 0))
    return {"building": bid, "name": s.name, "area_before_m2": round(sx * sy, 2), "area_after_m2": round(kept, 2),
            "top_u": round(float(s.T[2, 3] + sz / 2), 4)}


def pts(points) -> list:
    return [{"e": round(float(x), 3), "n": round(float(y), 3)} for x, y in points]


def _door_entry(d: dict, floor_u: float) -> dict:
    return {"name": d["name"], "e": round(d["e"], 3), "n": round(d["n"], 3), "width_m": d["width_m"], "height_m": DOOR_H,
            "sill_u": floor_u, "normal_e": round(d["wall"]["n_out"][0], 4), "normal_n": round(d["wall"]["n_out"][1], 4),
            "recorded_e": d["rec_e"], "recorded_n": d["rec_n"], "snap_m": round(d["snap_m"], 3),
            "shift_m": round(d["shift_m"], 3),
            "wall_along_noted_side": {None: "not stated", True: "yes", False: "no"}[d["along_facade"]],
            "kind": d["kind"], "source": d["source"]}


def _envelope(bid: str, block: Block) -> dict:
    """The space the building takes up, storey by storey: front panels are clipped out of it (clip_to_open_air)."""
    xs, ys = zip(*[q for reg in block.regions for lp in reg.loops() for q in lp])
    return {"id": bid, "zb": list(block.zb), "regions": block.regions, "bbox": (min(xs), min(ys), max(xs), max(ys))}


def add_building(scene: Scene, built: Built, world: World, bid: str, model: str, shapes: list[Shape], tb: dict) -> None:
    """One building: its shell, its details and its entry in the manifest."""
    block = read_block(model, shapes, tb, world.truth, world.roof_cover)
    name, h, zb = tb["name"], block.height, block.zb
    g_u = float(np.median(world.levels.inside(tb["pts"], block.regions[0].contains)))     # the ground under it
    floor_u = round(g_u + FLOOR_ABOVE_GROUND, 4)
    if h - ROOF_T <= floor_u + DOOR_H or (len(zb) > 2 and zb[1] + WALL_T - floor_u <= DOOR_H):
        raise SystemExit(f"{model}: too low for a {DOOR_H} m door under a {ROOF_T} m roof")

    walls0, problems = wall_edges(block.regions[0].loops(), WALL_T)
    placed, refused = place_doors([r for r in world.doors if r["building"] == name], walls0, world.door_snap)
    built.doors_refused += refused
    by_edge = {}
    for d in placed:
        half = d["width_m"] / 2
        by_edge.setdefault((d["wall"]["loop"], d["wall"]["k"]), []).append((d["s"] - half, d["s"] + half, floor_u + DOOR_H))
        built.openings.append(((d["e"], d["n"]), d["wall"]["n_out"], half, floor_u - 0.02, floor_u + DOOR_H))
    problems += add_shell(scene, bid, block, walls0, by_edge, floor_u)
    built.envelopes.append(_envelope(bid, block))
    has_details, pads = add_details(scene, bid, model, shapes, block)
    built.pads_cut += pads

    outline, *holes = block.regions[-1].loops()
    built.entries.append({
        "low_parts": world.low_parts.get(name, []),
        "sunken": world.sunken.get(name, []),
        "id": bid, "sdf_model": model, "name": name, "height_m": round(h, 3), "roof_u": round(h, 3),
        "roof_thickness_m": ROOF_T, "ground_u": round(g_u, 3), "floor_u": floor_u, "wall_thickness_m": WALL_T,
        "interior_empty": True, "offset_clean": not problems, "offset_notes": sorted(set(problems)),
        "footprint_area_m2": round(sum(area2d(lp) for lp in (outline, *holes) if area2d(lp) > 0), 2),
        "footprint": pts(outline),
        "courtyards": [{"outline": pts(lp[::-1])} for lp in holes],
        "open_ground_floor": [{"clear_height_m": r["clear_height_m"], "ceiling_u": round(g_u + r["clear_height_m"], 3),
                               "outline": pts(r["pts"])} for r in world.truth["roofed_areas"] if r["building"] == name],
        "doors": [_door_entry(d, floor_u) for d in placed],
        "wall_node": f"{bid}_walls", "roof_node": f"{bid}_roof", "floor_node": f"{bid}_floor",
        "detail_node": f"{bid}_details" if has_details else "", "approximate": "Calumet" in name,
        "source_notes": SOURCE_NOTES.get(name, ""),
        "entrances_noted": world.entrances.get(name, [])})
