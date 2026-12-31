"""The export, step by step."""
from __future__ import annotations

import datetime
import json
import re
import subprocess
from pathlib import Path

from truth_layer.buildings import Built, World, add_building
from truth_layer.cart import cart_json
from truth_layer.doors import DOOR_SNAP, collect_beside, collect_doors, collect_entrances_noted
from truth_layer.ground_cut import cut_ground_under_buildings, enclosed_regions, sunken_areas
from truth_layer.landscape import add_ground_levels, add_ground_pictures, add_things
from truth_layer.manifest import attribution, campus_manifest
from truth_layer.panels import clip_to_open_air, cut_facade_doors
from truth_layer.scene import Levels, Scene
from truth_layer.sdf import parse_world
from truth_layer.soup import Soup

ROOT = Path(__file__).resolve().parents[2]
NO_ROOF_COVER = (0.30, 0.30, 0.31, 1.0)


def source_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def cut_ground(scene: Scene, built: Built, walked_on: dict) -> None:
    """The ground's collision meshes, cut along the building outlines.
    No ground collision stands inside a building's enclosed outline in the shared nodes: the raised ground there is
    the building's own node, collision_ground_<id> (walk level, as before, so without the interiors nothing the cart
    or the people touch changes), which the interiors layer hides under a building it furnishes, as it hides the
    ground layer's slab (Editor/CampusInteriorsBuilder.cs): its own lowest slab is then the floor, and no ground
    collider passes through a storey below grade. The road plane and the turf inside are dropped (the raised ground
    covers them; any bare piece is filled at road level in the building's node). Courtyards and open ground floors
    are outdoors and keep their ground; so do the walks, steps and landings outside the walls. The openings in the ground
    against a building (`sunken`) have no ground collision at all: the landmark layer builds their floors and walls."""
    pits = sunken_areas(built.entries)
    walked_on = cut_ground_under_buildings(walked_on, {"sunken": pits}, (), "")[0] if not pits.is_empty else walked_on
    regions = enclosed_regions(built.entries)
    outside, inside, stats = cut_ground_under_buildings(walked_on, regions)
    for name, sp in outside.items():
        scene.nodes[name].add_unseen(sp)
    for b in built.entries:
        sp = inside.get(b["id"])
        b["ground_node"] = f"collision_ground_{b['id']}" if sp is not None and len(sp) else ""
        if b["ground_node"]:
            scene.unseen(b["ground_node"], "walk").add_unseen(sp)
    scene.notes["ground_under_buildings"] = dict(stats, buildings=len(inside), enclosed_m2=round(sum(g.area for g in regions.values()), 1))


def add_fronts(scene: Scene, built: Built, fronts: list, keep_door_panels: bool) -> tuple[dict, int]:
    """Building fronts: as generated, in open air only, minus the door openings. Returns (what was cut, panels opened)."""
    panels, by_building, opened = {"quads": 0, "quads_changed": 0, "area_m2": 0.0, "area_removed_m2": 0.0}, {}, 0

    def in_open_air(raw: Soup) -> Soup:
        nonlocal opened
        sp, st = clip_to_open_air(raw, built.envelopes)
        for k in panels:
            panels[k] += st[k]
        for k, v in st["by_building"].items():
            by_building[k] = by_building.get(k, 0.0) + v
        if not keep_door_panels:
            sp, cut = cut_facade_doors(sp, built.openings)
            opened += cut
        return sp
    for nd, s in fronts:
        nd.add(scene.soup_of(s, in_open_air), s.rgba, s.albedo, s.roughness)
    out = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in panels.items()}
    out["removed_inside"] = [{"building": k, "area_m2": round(v, 2)} for k, v in sorted(by_building.items())]
    return out, opened


def add_buildings(scene: Scene, by_model: dict, world: World) -> tuple[Built, list]:
    """Every building of the world. Returns what they leave for later, and their models' names."""
    truth = world.truth
    models = sorted((m for m in by_model if re.fullmatch(r"bldg_\d+", m)), key=lambda m: int(m[5:]))
    if len(models) != len(truth["buildings"]):
        raise SystemExit(f"{len(models)} bldg_* models in the SDF but {len(truth['buildings'])} buildings in truth.json")
    known = {b["name"] for b in truth["buildings"]}
    noted_elsewhere = sorted(set(world.entrances) - known)
    if noted_elsewhere:
        raise SystemExit(f"Street View notes name buildings the world does not have: {noted_elsewhere}")
    built = Built(doors_refused=[dict(r, reason="its building is not one of the world's buildings")
                                 for r in world.doors if r["building"] not in known])
    for i, (model, tb) in enumerate(zip(models, truth["buildings"], strict=True)):
        add_building(scene, built, world, f"bldg_{i:02d}", model, by_model[model], tb)
    return built, models


def export(work: Path, out: Path, crowns: str = "full", door_snap: float = DOOR_SNAP, keep_door_panels: bool = False) -> dict:
    """Read a finished generator run in `work`, write the truth layer into `out`, return a summary."""
    shapes, facts = parse_world(work / "campus.sdf", work / "models")
    truth, route = (json.loads((work / name).read_text()) for name in ("truth.json", "route.json"))
    levels, scene = Levels(work / "levels.npz", float(truth["ground"]["curb_height_m"])), Scene()
    by_model = {}
    for s in shapes:
        by_model.setdefault(s.model, []).append(s)
    ground_model = next((i["name"] for i in facts["includes"] if i["uri"] == "model://pnw_ground"), None)
    ground_shapes = by_model.get(ground_model, [])

    fronts = add_ground_pictures(scene, ground_shapes, crowns)
    walked_on = add_ground_levels(scene, by_model, levels.curb_h)
    add_things(scene, "furniture", by_model.get("furniture", []), "Furniture", "furniture", r"(.+)_\d+")
    add_things(scene, "structures", by_model.get("structures", []), "Structures", "structure", r"([a-z]+\d+)_\d+")
    door_sources, entrances = collect_doors(ROOT), collect_entrances_noted(ROOT)
    roof_cover = next((s.rgba for s in ground_shapes if s.name == "roofs"), NO_ROOF_COVER)
    world = World(truth, levels, door_sources["records"], collect_beside("low_parts"), collect_beside("sunken"), entrances["by_building"], roof_cover, door_snap)
    built, building_models = add_buildings(scene, by_model, world)
    cut_ground(scene, built, walked_on)
    panels, panels_opened = add_fronts(scene, built, fronts, keep_door_panels)
    for m in sorted(set(by_model) - {ground_model, "ground", "surfaces", "ground_levels", "furniture", "structures", *building_models}):
        scene.skip(f"model {m}: not exported (no rule for it)")

    credits_ = attribution(json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text()).get("osm_base", "?"))
    glb, size, listed, stats = scene.write_glb(out / "campus.glb", "; ".join(credits_[:3]))
    stamp = {"sha": source_commit(), "now": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "attribution": credits_}
    manifest = campus_manifest(stamp, facts, listed, built, door_sources, entrances, panels, route, levels)
    (out / "campus_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    (out / "cart.json").write_text(json.dumps(cart_json(stamp["sha"], stamp["now"]), indent=1) + "\n")

    return {"out": str(out), "campus_glb_bytes": size, "campus_glb_mb": round(size / 1e6, 2),
            "manifest_bytes": (out / "campus_manifest.json").stat().st_size, "cart_bytes": (out / "cart.json").stat().st_size,
            "groups": stats, "triangles": sum(v["triangles"] for v in stats.values()),
            "mesh_nodes": len(listed), "materials": len(glb.j["materials"]), "textures": len(glb.j.get("images", [])),
            "buildings": len(built.entries), "buildings_with_a_door": sum(1 for b in built.entries if b["doors"]),
            "doors_cut": len(built.openings), "doors_not_cut": len(built.doors_refused), "facade_panels_opened": panels_opened,
            "entrances_noted": manifest["entrances_noted_total"], "front_panels": panels, "floor_pads_cut": built.pads_cut,
            "offset_not_clean": [b["id"] for b in built.entries if not b["offset_clean"]],
            "crowns": crowns, "notes": scene.notes, "source_commit": stamp["sha"]}
