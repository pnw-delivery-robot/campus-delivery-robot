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
| landmarks | `campus_landmarks.glb`, `campus_landmarks_manifest.json` | `tools/unity_look/landmarks.py` (one part per file in `landmark_parts/`) | none: it hides single nodes of the layers above (`replaces_nodes`) | none: the same nodes lose their colliders; its own `render: false` nodes collide instead |

Unity loads them in that order (ground, buildings, props, landmarks): the landmarks layer comes after the
others because it stands in for single nodes of the ones before it. An optional fifth, private layer, interiors,
loads last when it is there ([below](#interiors-optional-private-17-dec-2026)). `tools/unity_life.py` writes one more file beside them,
`campus_life.json` (streets, crossings, the walkway graph, doors; no mesh, [life.md](life.md)).

A layer that is missing changes nothing: the scene builder and the viewer fall back to `campus.glb`.

## Frame and units

Same as `campus.glb`: 1 unit = 1 metre; glTF X = minus east, Y = up, Z = north, so Unity shows X east, Y up,
Z north. Each layer has one root node at identity named `Campus<Layer>` (`CampusGround`, `CampusBuildings`,
`CampusProps`, `CampusLandmarks`), no node scale anywhere, an empty node `anchor_origin` at (0, 0, 0) under the root, and every
mesh node name unique across all layers (prefix with the layer: `ground_`, `bldg_`, `props_`, `lmk_`). The buildings layer has one node per
structure, `bldg_structure_<name>` (the bell tower was `bldg_structures` with every structure in it until 16 Dec),
so a landmark can stand in for one structure.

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

## Landmarks (16 Dec 2026)

A landmark is a building or object modelled in detail by its own part file (`tools/unity_look/landmark_parts/`),
when the rule-built look of the buildings or props layer is not good enough. Its manifest has the keys above
(`hides_render_groups` and `replaces_collider_groups` empty) and these:

| Key | What Unity does (`Editor/CampusLayerLoader.cs`, steps 7 to 9) |
| --- | --- |
| `replaces_nodes` | every named node of an earlier layer (a building's `bldg_bNN_walls/roof/floor/trim/canopy/columns`, one `bldg_structure_<name>`, a door's frame and leaves, a prop) is switched off, its renderers off, every collider under it removed, its static flags cleared. A door any of whose leaves is listed gets no `DoorController`: the landmark's doors are shut panes. A name in no earlier layer is a warning (rebuild every layer in one run) |
| `replaced_by` | the same names, each with the part that replaces it (for people reading the file) |
| node `"render": false` | collision only: its renderer off, its collider as `collider` says. A landmark gives its detailed looks `collider: none` and one simple `_collision` shell |
| `motions` | `{node, kind: swing or spin, axis_e, axis_n, axis_u, degrees, seconds, when?, ring_seconds?}`: a `LandmarkMotion` on the node, turning about the axis (campus frame, through the node's own origin) `degrees x sin(2 pi t / seconds)` (swing) or round (spin). `when`: `always`, `hour` (for `ring_seconds`, default 20, from every full hour of the scene's clock, and on demand) or `demand`; left out, a node of category `bell` rings on the hour and anything else always moves. A moving node loses its static flags and must have no collider |
| node category `flag`, not static | a `FlagWave` on each of its meshes: a thin sheet, origin on the hoist, the fly level away from it, cut into at least eight strips, no collider (`Runtime/Life/FlagWave.cs`) |
| `parts`, `notes`, `budget` | not used by Unity (`notes` is a list of objects here and of strings in the ground layer; `CampusLayerNotes.FromJson` reads it) |
| material `alphaMode: MASK` | lettering and grilles: glTFast's URP generator gives them `_ALPHATEST_ON`, `_AlphaClip` 1, the cutoff and the alpha-test queue (`UniveralRPMaterialGenerator.SetAlphaModeMask`); `CampusBatch.Report` and the test `Landmarks_EveryAlphaMaskMaterialClips` check every MASK material of the GLB clips in the scene |

A landmark's blocks that touch are one hollow volume: where two are joined side by side, the end walls each
draws on the join are left out, seen and collided, wherever the block in front is drawn round (`landmark_kit.py`,
`_open_joins` and `hollow`, 19 Dec 2026), also when two blocks of one building are in two colliders that touch (a hall and its entrance block); seen from outside nothing changes. A collider counts as a solid only where it is closed above and below.

The truth layer is not touched by a landmark: its ground and curbs stay. A landmark's hollow shell has no floor
slab, so inside one the ground layer's slab under it is the floor (1 cm lower than the buildings layer's slab; the
cart never goes indoors, D-018; [below](#under-buildings-a-concrete-slab-18-dec-2026)). Checks: `tests/unity_look_landmarks_check.py` (no Unity), and in Unity `CampusBatch.Report`
(every replaced node off and hit by nothing, motions, MASK materials) and the EditMode tests in
`Tests/EditMode/CampusLandmarkTests.cs`.

## Under buildings: a concrete slab (18 Dec 2026)

Jih asked "why do some floors have grass?": until 18 Dec the ground layer drew lawn under every building outline,
at walk level, so the lawn showed through a hollow shell's doors and windows, inside every landmark (no floor of its
own), and with the interiors under stairs, at half-level entrances and through a storey below grade. A building
stands on a concrete slab, so since 18 Dec the ground inside each outline is its own node:

| Node | Category, surface | What it is |
| --- | --- | --- |
| `ground_slab_<building id>` (`ground_slab_bldg_05`, ...) | `building_slab`, `building`; the node's `building_id` | plain concrete slab-on-grade (material `ground_building_slab`, chosen grey) inside the truth manifest's footprint (the outline the buildings layer uses), less its courtyards and open ground floors; at walk level (0.15 m), at the lawn's 0.1575 m where the generator's turf reaches in under the outline; collider none |
| `ground_slab_open_floors` | `open_floor_slab`, `walk` | the few square metres of lawn under open ground floors (Lawshe, the Student Union, Gyte), concrete too; their walks stay walks |

Courtyards are open to the sky and keep their lawn and walks; covered walkways and canopies are not buildings. The
lawn is as before everywhere else. Every ground node now carries `building_id` (`""` but on the slabs), so the
manifest's node array keeps one shape (JsonUtility). The truth layer (`campus.glb`: colliders, heights) is
unchanged. `tests/unity_look_ground_check.py` holds it: no lawn point and no grass tuft inside an outline (less
courtyards), one slab node per building inside its own outline covering it, and the slab may stand in for turf and
pavement under a building in the reverse checks.

With the interiors layer loaded, `CampusInteriorsBuilder` hides the slab of every building that has interior nodes
(matched by `building_id`), as a replaced node is hidden (not drawn, inactive, its `CampusSurface` kept), so the
interiors' own lowest slab is the floor and nothing at walk level cuts through a storey below grade. Buildings with
no interiors keep their slab. `CampusBatch.Report` (`interiors.groundSlabsHidden`, an error for a slab drawn under
a furnished building or hidden without interiors) and the EditMode test
`Room_HidesTheGroundSlabUnderItsBuildingOnly` check it. Simulation only.

The slab hid only what is drawn. On 22 Dec a walk-through found the raised ground's collider inside a building's
lower level: the truth layer's `collision_raised_ground` (and the road plane under it) covered every building
outline, invisible, at head height in a storey half below grade. Since 22 Dec `tools/unity_export.py` cuts the
ground's shared collision nodes (`collision_raised_ground`, `collision_road_plane`, `collision_turf`) along the same
outlines (footprint less courtyards and open ground floors, the slab's rule), and the raised ground inside each
outline is the building's own node, `collision_ground_<building id>` (group `Collision`, surface `walk`, named in the
truth manifest's `buildings[].ground_node`), at exactly the heights it had: without the interiors nothing the cart or
the people touch changes, and a landmark with no floor of its own still stands on it. With the interiors loaded,
`CampusInteriorsBuilder` hides that node of every furnished building together with its slab (`HideReplaced`: no
collider, inactive; `interiors.groundCollidersHidden`), so the interiors' own floors are the only floors there.
Courtyards, open ground floors and every walk, step and landing outside the walls keep their ground; a door's sill
meets the building's node at the outline. `tests/unity_export_check.py` holds it (no shared ground face more than
0.05 m inside an outline, no curb face deeper than the wall; each building's node covers its outline at the
generator's heights), and `GroundSlabProblems` (Report) and the same EditMode test check the hiding. The landmarks'
own collision floors (the Student Union's and Gyte's, 0.16 m) are part of their envelopes and are not hidden by this.
Simulation only.

### Openings beside a building (31 Dec 2026)

Window wells, sunken yards and the stair down to a basement door lie below the ground outside a building's outline. They are the
building's `sunken` list in `worlds_src/pnw_hammond_building_details.yaml` (`pts`, `depth_m` below the ground beside it, `source`),
and the truth manifest repeats them. The truth layer cuts all ground collision out along `pts`, the ground layer leaves lawn and
walks out there, and the building's landmark part builds floor, walls and rails inside. An opening without a landmark part would be a hole:
`tests/unity_look_landmarks_check.py` fails when no floor is under one, `tests/unity_export_check.py` when ground collision is left over one. The cart keeps out: every open edge has a rail.

## Interiors (optional, private; 17 Dec 2026)

The insides of the buildings (interior walls, interior glass, doors, floor slabs, ceilings, stairs, columns,
furniture and ceiling lights) are built from Purdue's facilities floor plans (read with a team member's Purdue
sign-in; the plans are not public) by the team's private repository and are **never in this one** (D-026, D-027).
This public repo has no interiors: its buildings are hollow shells. Its Unity package loads a fifth layer,
`interiors` (`campus_interiors.glb`, `campus_interiors_manifest.json`, root `CampusInteriors`), after the
landmarks when a team member has copied those two files into `Campus/`; without them the scene is exactly the
same, `CampusBatch.Report` says `"interiors": {"status": "not present"}` and the Console has one info line.
`.gitignore` and `tests/unity_export_check.py` (`--private-only` for just this) stop any `campus_interiors*`
file, or text naming a plan sheet number, from being committed here. No room, room name or use is written here.

The manifest is schema 1 with the landmarks layer's keys (`replaces_nodes` included), node categories
`interior_wall`, `interior_glass`, `interior_door`, `floor_slab`, `ceiling`, `stair`, `column`, `furniture`,
`light_fixture`, node names starting `interiors_`, and three more keys:

| Key | What Unity does (`Editor/CampusInteriorsBuilder.cs`, step 10) |
| --- | --- |
| node `storey` | an integer (0 the ground floor); with `building_id`, the groups `CampusInteriorCulling` draws near the camera only ([life.md](life.md), "Performance") |
| `furnishes` | building ids: every outline the rooms fill (one building may cover two, its nodes carrying one `building_id`). The ground layer's slab and the truth layer's ground collider under each are put away, as for the nodes' own `building_id`s |
| `see_through_materials` | material names of the buildings and landmarks layers (`glass_dark`, ...): every slot using one gets a see-through glass instead (URP Lit, transparent, a light tint of its colour, smoothness 0.95, no shadow; saved in `Assets/Settings/CampusInteriors/`, git-ignored). Only the material changes: shells, glass doors and their `DoorController`s keep every collider |
| `doors` | as the buildings layer's: a `DoorController` per door, which the walk-around camera, people and the cart open. Without `normal_e` / `normal_n` an interior door swings to the side its hinge gives, with no warning. A leaf drawn standing open should have `collider: none` |
| category `light_fixture` | glows warm white all day (an emissive material; no `Light`, no shadow) |
| categories `furniture`, `interior_door` | cast no shadow (the walls, slabs, stairs and columns still do) |
| node `building_id` | the ground layer's `ground_slab_<building id>` of every building named here is hidden ([above](#under-buildings-a-concrete-slab-18-dec-2026)) |

The interiors are in neither NavMesh (the cart never goes indoors, D-018; people walk the outside walks), and the
hollow-building test (`Scene_RayDownInsideEachHollowBuildingHitsItsFloorFirst`) steps over their colliders, so
both are the same with and without them. The loader is tested on a synthetic room built in code
(`Tests/EditMode/CampusInteriorsTests.cs`); `tests/unity_interiors_fixture.py` writes the same kind of made-up
room as a GLB into a scratch copy of `Campus/` to try a whole build. Simulation only.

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
  `build_all.py` ends with each GLB's size against its check's limit and the headroom. The look layers store
  normals as bytes (`KHR_mesh_quantization`, declared used and required; read by glTFast and Blender): 2.5 MB less
  ground (14.48 to 11.98 MB) and 2.4 MB less landmarks (14.15 to 11.76 MB) in the build of 18 Dec, the same
  pictures; the truth layer `campus.glb` is unchanged (byte for byte).
- **Check:** each layer has `tests/unity_look_<layer>_check.py`, run with no simulator and no Unity: frame,
  anchor, unique names, manifest and GLB agree, the layer sits on the truth layer within 0.01 m where it must,
  budget. Pictures of each layer go in `docs/reports/2026-12-10-unity-look/`.
- Simulation only.
