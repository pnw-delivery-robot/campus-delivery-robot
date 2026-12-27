"""campus_buildings_manifest.json: what each node, door, material and building is, and where it came from."""
from __future__ import annotations

import datetime

from building_parts.defaults import DEFAULTS
from building_parts.layer import Layer
from building_parts.site import Building
from building_parts.writer import GEN, open_degrees
from truth_layer.export import source_commit


def _enu(p) -> dict:
    return {"e": round(float(p[0]), 4), "n": round(float(p[1]), 4), "u": round(float(p[2]), 4)}


def _door(d: dict) -> dict:
    leaves, w = d["leaves"], d["wall"]
    return {"id": d["id"], "building_id": d["building_id"], "leaf_nodes": [leaf.name for leaf in leaves],
            "hinge_l": _enu(leaves[0].hinge), "hinge_r": _enu(leaves[-1].hinge), "open_deg": 90,
            "swing": "up" if d["units"]["style"] == "overhead" else "out",
            "width_m": round(d["s1"] - d["s0"], 3), "height_m": round(d["z1"] - d["z0"], 3),
            "approximate": d["approximate"], "source": d["source"],
            "placed_from": d["from"], "placement": d["placement"], "shift_m": round(float(d["shift"]), 3),
            "kind": d["units"]["style"], "leaves": len(leaves),
            "leaf_open_deg_gltf": [round(open_degrees(leaf), 1) for leaf in leaves],
            "centre": _enu(w.P(d["s"], d["z0"], 0)), "normal_e": round(w.n_out[0], 4), "normal_n": round(w.n_out[1], 4), "wall_side": w.side,
            "frame_node": f"{d['id']}_frame", "canopy_node": f"{d['id']}_canopy" if d.get("canopy") else "",
            "animation": f"{d['id']}_open"}


def _material(name: str, d: dict) -> dict:
    w, h = d["tile"] or (0.0, 0.0)
    return {"name": name, "source": d["source"], "tile_w_m": round(w, 4), "tile_h_m": round(h, 4), "tile_note": d.get("size", "")}


def _windows_source(b: Building) -> str:
    parts = []
    if b.walls_counted:
        parts.append(f"counts from the notes on {b.walls_counted} wall pieces")
    if b.walls_default:
        parts.append(f"default bays on {b.walls_default} wall pieces ({', '.join(sorted(b.defaults))})")
    return ", ".join(parts) or "no windows (blank walls in the notes)"


def _building(b: Building) -> dict:
    st = b.style
    blocks = [{"z0": round(b.block_span(k)[0], 4), "z1": round(b.block_span(k)[1], 4),
               "loops": [{"outline": [{"e": round(q[0], 4), "n": round(q[1], 4)} for q in lp]} for lp in reg.loops()]}
              for k, reg in enumerate(b.regions)]
    return {"id": b.id, "name": b.plan["name"], "height_m": round(b.h, 3), "roof_membrane_u": round(b.roof_top, 3),
            "parapet_m": round(b.parapet, 3), "floor_u": b.floor_u, "storeys": len(b.storeys),
            "storey_breaks_u": [round(a, 3) for a, _ in b.storeys] + [round(b.storeys[-1][1], 3)],
            "storeys_source": st["src"].get("levels", ""), "wall_material": st["wall"], "wall_source": st["src"].get("wall", ""),
            "roof_material": st.get("roof", "roof_membrane"), "roof_source": st.get("roof_src", ""),
            "roof_edge": st.get("edge", {}).get("mat", "stone_pale"), "windows": b.windows, "windows_source": _windows_source(b),
            "doors_from_position": sum(d["from"] == "position" for d in b.doors), "doors_from_words": sum(d["from"] == "words" for d in b.doors),
            "survey_files_used": sorted({o["src"] for o in st["survey"].values()}),
            "survey_words": [f"{side}: {words}" for side, o in sorted(st["survey"].items()) for words in o["words"]],
            "note": st.get("note", ""), "plan_blocks": blocks}


def layer_manifest(layer: Layer, nodes: list, materials: set, size: int) -> dict:
    return {
        "schema": 1, "layer": "buildings", "units": "metres", "generator": GEN,
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": source_commit(),
        "simulation_only": True,
        "hides_render_groups": ["Buildings", "Structures"], "replaces_collider_groups": ["Buildings", "Structures"],
        "frame": "same as campus.glb: glTF X = -east, Y = up, Z = north; root CampusBuildings at identity; anchor_origin at (0, 0, 0)",
        "nodes": nodes, "doors": [_door(d) for d in layer.doors],
        "animations": layer.animations(),
        "materials": [_material(name, d) for name, d in sorted(layer.site.mats.defs.items()) if name in materials],
        "door_convention": ("Each leaf node's local origin is its hinge. Swing leaves: local +Y is up; the leaf opens outward by "
                            "turning about local +Y by leaf_open_deg_gltf (glTF frame, right-handed; Unity's glTF import mirrors X, "
                            "which flips the sign: use the animation, or measure the sign in Unity once). Overhead leaves (swing 'up'): "
                            "local +Y runs along the door head, the leaf tilts up and out about it, like an up-and-over door."),
        "doors_not_placed": [{"building_id": q["building_id"], "what": q["name"], "reason": q["reason"]} for q in layer.not_placed],
        "buildings": [_building(b) for b in layer.buildings],
        "defaults": [{"name": k, "value": v[0], "unit": v[1], "note": v[2]} for k, v in DEFAULTS.items()],
        "notes_read": ["worlds_src/pnw_hammond_extra.yaml", "worlds_src/pnw_hammond_building_details.yaml (through the truth manifest)",
                       "worlds_src/street_view/*.yaml (through the truth manifest's entrances_noted and STYLES in " + GEN + ")",
                       *layer.site.notes["survey_files"]],
        "budget": {"glb_bytes": size, "limit_bytes": 15_000_000, "triangles": sum(n["triangles"] for n in nodes)},
        "attribution": ["Outlines, heights, storeys, open floors, columns, canopies: the truth layer (campus_manifest.json)",
                        "Textures and meshes: procedural, " + GEN + " and tools/unity_look/building_textures.py",
                        "Street View: counts and kinds only, as our own words; no Google imagery or geometry",
                        "Simulation only"],
    }
