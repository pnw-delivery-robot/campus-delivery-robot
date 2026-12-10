# Buildings layer: hollow buildings with facades, windows, roof edges and opening doors (10 Dec 2026)

**Simulation only.** Nothing here is measured on site and nothing has been opened in Unity yet. Every outline,
height, storey break, open ground floor, courtyard, column and canopy is the truth layer's; every look is new and
chosen from our own notes in words. Door places from Street View words are approximate.

```
python tools/unity_look/buildings.py --truth unity/com.pnw.campus-sim/Campus --from /tmp/ue --out unity/com.pnw.campus-sim/Campus
python tests/unity_look_buildings_check.py --json docs/reports/2026-12-10-unity-look/buildings_verify.json
PYOPENGL_PLATFORM=egl python docs/reports/2026-12-10-unity-look/buildings_pictures.py
```

Build about 6 s, check about 13 s, pictures about 20 s (this machine, 2 CPUs).

## What was built

| file | what | size |
| --- | --- | --- |
| `campus_buildings.glb` | 273 mesh nodes, 107,726 triangles, 40 PBR materials, 56 embedded JPEG textures, 76 animations | 9,866,704 bytes (9.87 MB, limit 15) |
| `campus_buildings_manifest.json` | nodes, doors, animations, materials, per-building sources and plans, defaults, doors not placed | 228 KB |

Both are generated into `unity/com.pnw.campus-sim/Campus/` (git-ignored, like the truth layer).

- **Shells, exactly the truth layer's plan.** The plans are rebuilt with `tools/unity_export.py`'s own functions
  (imported, not changed) from the same generator run, and the build stops if an outline or height differs from
  `campus_manifest.json`. Walls 0.30 m inside the outline, a floor slab, a roof slab, soffits over the three open
  ground floors, nothing inside. The roof membrane sits one parapet below the measured height; the coping is at
  the measured height (0.35 m parapet on low buildings, 0.6 m otherwise, 1.0 to 1.1 m where the notes describe a
  deep band, all defaults).
- **Walls** in procedural materials: red-brown, dark-brown and buff brick (US modular, running bond), cream
  exposed-aggregate precast (one panel per bay and storey), tan lap siding, tan / pale / grey-green ribbed metal,
  silver aluminium panels, pale stone bands, concrete. A small brick tint per building (not observed) so
  neighbours are not identical. Which material, which storeys and which window kind each wall gets is `STYLES`
  in `buildings.py`, one entry per building with the words it came from (`buildings[].wall_source`).
- **Windows** are geometry: a hole in the wall face, four reveals, glass 0.12 m back (dark tinted, a 2 x 2 atlas
  so panes differ), a frame ring and mullions, a stone sill. Kinds: punched (single, paired, grouped in stone
  surrounds), ribbon (with fins or stone piers), tall strips with spandrel panels, storefront, the Student
  Union's pier strips aligned with the generator's piers, garage openings (mesh screens, deck shadow). 2,599
  window openings. The glass is in the wall node, so it is part of the wall collider.
- **Roofs**: membrane (light or dark) or gravel, chosen per building as a default (no note describes a roof).
- **Columns, piers, canopies, floor pads, structures** (dock walls, loading platform, Gyte's stair, bell tower):
  the generator's shapes, re-dressed in brick or concrete.
- **Doors**: 76 door units. Each is an opening through the wall (a tall one continues into the wall piece above),
  a frame (with side lights and transom where the words say), one or two leaves as their own nodes with the
  hinge as local origin, a canopy where the words say canopy or porch (13; shortened so none enters another
  building), and one animation `<door>_open` that turns each leaf 90 degrees outward in 1.2 s (eased, 9 keys).
  Kinds: 37 glass, 26 solid, 4 solid with a vision slot, 9 overhead (roll-up and dock doors tilt up and out
  about their head, `swing: "up"`). Dock doors stand on the generator's loading platform.
- **Colliders** (manifest): walls, roofs, floors, columns, canopies, door frames, structures `mesh`; door leaves
  `box`, surface `door`; trim (sills, frames, coping lip) none.

## Doors per building

From a position = `worlds_src/pnw_hammond_building_details.yaml` doors as the truth layer cut them (same place
and 1.8 x 2.1 m opening). From words = Street View `entrances_noted`, placed on the measured wall by
`place_from_words` (side and facing, "X end", "a third of the way", "first bay", "inner corner", "link to X",
"back wall" behind the platform, "south of the other doors"). All 76 are `approximate: true`; each record keeps
the words as `source` and says how it was placed in `placement`. 13 of the word doors had no place along the
wall in their words and stand at the middle of their wall (said so in `placement`).

| id | building | storeys | wall | windows | doors from position | door units from words | roof | window spacing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bldg_00 | 169th St. Parking Garage | 3 | brick_red_brown | 145 | 0 | 2 | concrete_grey | default bay 6.10 m |
| bldg_01 | Purdue Fitness & Recreation Center | 1 | brick_red_brown | 71 | 0 | 10 | roof_membrane_dark | count on 1 wall piece, default 3.00 m elsewhere |
| bldg_02 | Peregrine Hall | 4 | siding_tan | 504 | 0 | 5 | roof_membrane | default 3.60 m |
| bldg_03 | Griffin Hall | 4 | siding_tan | 539 | 0 | 3 | roof_membrane_dark | count on 16 wall pieces, default 3.60 m |
| bldg_04 | C.H. Lawshe Hall | 3 | precast_cream | 50 | 0 | 4 | roof_gravel | count on 6 wall pieces, default 3.00 m |
| bldg_05 | Student Union and Library | 3 | brick_dark_brown | 59 | 3 | 9 | roof_gravel | the generator's piers (north, south), count on 4 wall pieces |
| bldg_06 | Donald S. Powers Computer Education Building | 2 | brick_red_brown | 75 | 0 | 6 | roof_membrane_dark | count on 3 wall pieces, default 3.00 / 4.50 m |
| bldg_07 | Andrey A. Potter Laboratory Building | 3 | brick_red_brown | 48 | 0 | 2 | roof_membrane_dark | default 3.00 m |
| bldg_08 | Classroom Office Building | 3 | brick_red_brown | 347 | 0 | 7 | roof_membrane | count on 6 wall pieces, default 2.50 / 3.00 / 4.00 m |
| bldg_09 | Edward D. Anderson Building | 3 | brick_red_brown | 82 | 0 | 4 | roof_membrane | default 4.00 m |
| bldg_10 | Gene Stratton Porter Hall | 2 | brick_buff | 207 | 0 | 6 | roof_membrane_dark | count on 4 wall pieces, default 4.00 m |
| bldg_11 | Purdue University Police | 1 | brick_red_brown | 14 | 0 | 3 | roof_membrane | count: about 8 bays (west) |
| bldg_12 | University Services | 1 | metal_ribbed_tan | 14 | 0 | 4 | roof_gravel | default 4.00 m |
| bldg_13 | Nils K. Nelson Bioscience Innovation Building | 3 | metal_panel_silver | 54 | 0 | 0 | roof_membrane_dark | default 3.00 m (not seen) |
| bldg_14 | Calumet Hall | 3 | brick_red_brown | 171 | 0 | 0 | roof_gravel | default 3.00 m (not seen) |
| bldg_15 | Millard E. Gyte Science Building | 2 | brick_red_brown | 198 | 3 | 4 | roof_membrane | the generator's columns, default 3.00 / 5.00 m |
| bldg_16 | Gyte Annex | 1 | brick_red_brown | 21 | 0 | 1 | roof_membrane | default 8.00 m (groups of three) |
| | **all** | | | **2,599** | **6** | **70** (62 entrances) | | |

Not placed (8 of 70 entrances, `doors_not_placed`): 6 are the same doors as the positioned ones (C-2, C-1 and the
east end wall door of the Student Union; west end, G-3 and east end of Gyte: by the sign in the words or within
6 m on the same wall; the positioned door keeps the place and takes the look from the words); the garage's car
entrance (open lanes, not a door) and the Porter link joining the garage (a link, not a door).

**Window counts.** `worlds_src/street_view/facades_2026-12-10.yaml` (read on every run) gives counts mostly as
"about N in view", which that file says means the view cut the count short. Those are used as "at least N"; a
plain number is used as the wall's count; "none" makes a storey blank. Where a wall has no count the bays are a
default width (named per building in `windows_source`), spread evenly between the wall's ends. No length from
Street View is used anywhere.

## The check (`tests/unity_look_buildings_check.py`, final run: 14 of 14 pass)

Full output in `buildings_verify.json`.

| check | result |
| --- | --- |
| frame | root `CampusBuildings` at identity, `anchor_origin` at (0, 0, 0), no node scaled |
| names | 275 nodes, no duplicates, none shared with `campus.glb` or `campus_props.glb`, all `bldg_` / `door_bldg_` |
| manifest = GLB | 273 = 273 mesh nodes with equal triangle counts; 109 leaves (box, door, not static); 76 animations = 76 doors; 40 materials |
| JSON shape | layer fields as `layers.md`; objects and flat arrays, one shape per array |
| plans = truth | 17 of 17: footprint, courtyard, open-floor outlines and heights equal `campus_manifest.json` |
| outer faces on the outline | 17,430 rays from 1 m outside every outline edge at 6 heights: 15,280 meet the wall at the outline (worst 0.00001 m), 2,000 the window recess, 150 pass through door openings, **0 elsewhere** |
| height | top of each building = truth height, worst 0.0 m |
| inside empty | 2,720 points (160 per building), 16,320 rays: every one meets its own shell from inside, 0 fail |
| doors | 76 openings go through the wall (6 rays each); 109 leaf origins = hinges (0 mm); closed leaves fill their opening; turned 45 and 90 deg no leaf enters the wall or the frame |
| animations | 76, each 1.2 s, rotation channels on existing leaves, start = rest pose, end 90 deg about local +Y |
| budget | 9.87 MB, 107,726 triangles |

Does it catch errors? A broken copy (all leaves opening inward, one hinge moved 0.2 m, one outline corner moved
0.5 m) fails 4 checks: plans, outer faces, hinge, clearance. Two fixes came from the check itself: side lights
and transoms were glazed on one side only (seen from inside, a back face), and one porch canopy of Powers reached
into Potter across the gap.

## Pictures (from the GLB with pyrender; ground, trees and furniture are the truth and props layers)

- `buildings_sulb_west.jpg`: the Student Union's west side from the service drive at 1.7 m: blank dark-brown
  brick as the notes say, the ribbed band at the top, two overhead dock doors and a light single door on the
  generator's loading platform, the covered walkway at the north-west corner, a canopy door at the north end.
- `buildings_gyte_walk.jpg`: Gyte from the walk north of the Student Union: upper ribbon windows grouped by stone
  piers over the open floor on round columns, glass doors at the back of the open floor.
- `buildings_door_half_open.jpg`: the glass double door with transom in the Potter-CLO link's west face, leaves
  at 45 degrees outward; the interior is empty.
- `buildings_north_oblique.jpg`: the north half from the south-west: Gyte and its courtyard, Powers, Potter, CLO,
  Anderson, Porter, the garage, Police and University Services; roofs differ.

Iterations on the look: (1) the first picture showed the walls inside out (my writer converted axes twice);
(2) every roof was the same grey from above and the brick looked flat and bright-jointed: roofs now vary,
mortar darker, more texture on each brick; the interior seen through a door was stark white, now a dim grey.

## Known gaps

- **Door places are words, not measurements.** 13 entrances give no place along their wall and stand at its
  middle; some wall choices are guesses between two candidates (Fitness porches, Porter's canopy doors, Powers'
  doors near the tower). A survey with a tape replaces them.
- **Shapes the outline does not have are not built**: Lawshe's set-back ground floor, porches recessed into the
  Fitness Center, Peregrine and Griffin's pitched roofs and gables, the garage's open decks (drawn as recessed
  openings in a closed shell), the dock canopy on two piers at the Student Union's west side (in the 10 Dec
  survey), louvres, signs, rooftop units, the outside stair to Gyte's upper north door (the door is there, the
  stair is not).
- **Window spacing is mostly default**: the survey counts are partial ("about N in view"), so most walls use a
  default bay width; Calumet Hall and the Nelson building were never seen (defaults throughout).
- **Roofs are defaults**: no note describes a roof surface.
- **Brick is the same pattern on every brick wall** (three colours and a small tint); no weathering per wall.
- Windows are opaque from inside (the wall behind the glass is closed so the shell and its collider stay whole);
  an indoor scene will want real openings.
- **Unity sign of the door turn**: leaves turn about local +Y by `leaf_open_deg_gltf` in glTF's right-handed frame;
  Unity's import mirrors X, which flips the sign. The glTF animations are unambiguous; a `DoorController` that
  turns leaves itself should take the sign from one door in Unity once. Not run in Unity.
- The pictures use pyrender's simple lighting (no sky reflections), so glass reads darker than it will in URP.
