# Campus layers: how the look is split (D-020)

Jih (9 Dec): "dont use gazebo as reference, that one sucks. build grass, paths, buildings, doors, etc add
animations, collisions". The measured data stays the source of every position, outline, height and level
(`worlds_src/`, the generator, `campus_manifest.json`). Everything a person sees on top is built new, in
layers, each its own GLB with its own manifest, so several people or agents can work at once.

## Files

All in `unity/com.pnw.campus-sim/Campus/`, generated, git-ignored.

| Layer | Files | Made by | Hides in `campus.glb` (render) | Replaces in `campus.glb` (colliders) |
| --- | --- | --- | --- | --- |
| truth | `campus.glb`, `campus_manifest.json`, `cart.json` | `tools/unity_export.py` | | |
| ground | `campus_ground.glb`, `campus_ground_manifest.json` | `tools/unity_look/ground.py` | Ground, Curbs, Trees | none: ground, curb and trunk colliders stay the truth layer's |
| buildings | `campus_buildings.glb`, `campus_buildings_manifest.json` | `tools/unity_look/buildings.py` | Buildings, Structures | Buildings, Structures (the layer brings its own, with every door opening) |
| props | `campus_props.glb`, `campus_props_manifest.json` | `tools/unity_look/props.py` | Furniture | Furniture |

A layer that is missing changes nothing: the scene builder and the viewer fall back to `campus.glb`.

## Frame and units

Same as `campus.glb`: 1 unit = 1 metre; glTF X = minus east, Y = up, Z = north, so Unity shows X east, Y up,
Z north. Each layer has one root node at identity named `Campus<Layer>` (`CampusGround`, `CampusBuildings`,
`CampusProps`), no node scale anywhere, an empty node `anchor_origin` at (0, 0, 0) under the root, and every
mesh node name unique across all layers (prefix with the layer: `ground_`, `bldg_`, `props_`).

## Layer manifest

JsonUtility-friendly: objects and flat arrays only, no dictionaries with dynamic keys, no nested arrays.

```json
{
  "schema": 1, "layer": "buildings", "units": "metres", "generator": "tools/unity_look/buildings.py",
  "generated": "2026-12-10T00:00:00Z", "source_commit": "<sha>", "simulation_only": true,
  "hides_render_groups": ["Buildings", "Structures"],
  "replaces_collider_groups": ["Buildings", "Structures"],
  "nodes": [
    {"name": "bldg_05_walls", "category": "building_wall", "render": true,
     "collider": "mesh", "surface": "building", "static": true, "building_id": "bldg_05"}
  ],
  "doors": [
    {"id": "door_bldg_05_c2", "building_id": "bldg_05", "leaf_nodes": ["door_bldg_05_c2_leaf_l", "door_bldg_05_c2_leaf_r"],
     "hinge_l": {"e": 0, "n": 0, "u": 0}, "hinge_r": {"e": 0, "n": 0, "u": 0},
     "open_deg": 90, "swing": "out", "normal_e": -1.0, "normal_n": 0.0, "width_m": 1.8, "height_m": 2.1,
     "approximate": true, "source": "worlds_src/street_view/entrances_2026-12-09.yaml: south end of the west wall"}
  ],
  "animations": [{"name": "door_bldg_05_c2_open", "seconds": 1.2, "nodes": ["door_bldg_05_c2_leaf_l"]}],
  "materials": [{"name": "brick_red_brown", "source": "procedural, tools/unity_look/building_textures.py"}]
}
```

- `collider`: `none`, `mesh` (MeshCollider), `convex` (convex MeshCollider) or `box` (BoxCollider fitted to
  the mesh bounds). `surface`: `walk`, `lawn`, `road`, `curb`, `building`, `structure`, `furniture`, `tree`,
  `door`, `vehicle`, `none`. Same words as `campus_manifest.json`.
- Doors: leaves are separate nodes whose local origin is the hinge, so the Unity side opens a door by turning
  the leaf about its local up axis (`DoorController`), with or without the glTF animation.
  `normal_e`, `normal_n`: the wall's outward normal at the door (unit, campus frame), so `swing: "out"` turns
  each leaf toward it; `swing: "up"` is an overhead door (garage) that lifts instead of turning.

## Rules every layer keeps

- **Positions come from data, looks are new.** Outlines, heights, levels, curb lines, trunk positions and
  furniture positions come from the generator's run and `campus_manifest.json`; nothing is moved to look nicer.
  A visual surface sits on the truth layer's collision surface within 0.01 m.
- **Doors:** those `pnw_hammond_building_details.yaml` places, plus the Street View entrances placed from their
  words ("south end of the west wall", "a third of the way from the west corner") on the measured outline,
  marked `approximate: true` with the words as `source`. The cart never goes indoors (D-018 notes), so an
  approximate door moves nothing the cart drives on. A survey with a tape replaces them.
- **Textures and meshes are ours:** made in code (procedural), or from a CC0 source named in the manifest.
  Never Google imagery, 3D tiles or anything traced from them; never assets with unclear licences.
- **Budget:** each layer GLB at most 15 MB, so the whole campus opens in a web viewer and on a phone.
- **Check:** each layer has `tests/unity_look_<layer>_check.py`, run with no simulator and no Unity: frame,
  anchor, unique names, manifest and GLB agree, the layer sits on the truth layer within 0.01 m where it must,
  budget. Pictures of each layer go in `docs/reports/2026-12-10-unity-look/`.
- Simulation only.
