# The campus exported for Unity at 1:1, hollow buildings (9 to 10 Dec 2026)

**Simulation only.** Nothing here was measured on site, and nothing here has been opened in Unity yet: every
number below is read back from the exported files in Python.

`tools/unity_export.py` reads a finished run of the campus generator (`tools/gen_campus.py`, the source of truth
since D-018) and writes three generated files into `unity/com.pnw.campus-sim/Campus/`:

| file | what it is | size (source: `ls -l` after the final run) |
| --- | --- | --- |
| `campus.glb` | glTF 2.0 binary, 9 textures embedded, 112 mesh nodes, 31 materials | 20,125,396 bytes (20.13 MB) |
| `campus_manifest.json` | what each node is, the 17 buildings (outline, doors, entrances noted), the route; JsonUtility-friendly | 90,321 bytes |
| `cart.json` | the cart's numbers from `params/cart.yaml` | 2,877 bytes |

These three are build outputs (to be git-ignored); this folder holds the evidence: `verify.json` (the check's
full output on those files), three pictures drawn from `campus.glb` itself, and `pictures.py`, which draws them.

## What is built

- **Frame and scale.** 1 unit = 1 metre; no node is scaled, turned or moved (the four anchors aside). glTF X =
  minus east, Y = up, Z = north, so a standard glTF import shows Unity X = east, Y = up, Z = north. The anchors
  `anchor_east_100`, `anchor_north_100`, `anchor_up_10` sit exactly 100 m, 100 m and 10 m from `anchor_origin`
  (the Student Union's centroid, the generator's origin).
- **Groups** under `PnwHammondCampus`: Anchors, Ground, Curbs, Trees, Buildings, Structures, Furniture,
  Collision (invisible meshes the cart drives on: raised ground, curb faces, trunks, turf, road plane).
- **17 buildings, all hollow**: 0.30 m walls on the inside of the outline, a 0.30 m roof slab with its top at the
  generator's height, a floor slab 10 mm above the local ground, nothing inside. Above the three open ground
  floors (Student Union, Lawshe, Gyte) the upper storeys close underneath with a 0.30 m soffit at the generator's
  clear height. Columns, canopies and the 6 Lawshe piers stay as the generator built them.
- **169th St. Parking Garage** is a shell like the others. It was hollow already (see failure 1). The Street View
  notes say it is an open parking structure (decks, open sides with grilles, stair towers, car lanes on the north
  side); none of that has a measured height or place, so none of it is built. The manifest says so in the
  building's `source_notes`.
- **Doors: 6 cut, in 2 buildings**, each 1.8 m x 2.1 m, all from `worlds_src/pnw_hammond_building_details.yaml`
  (`doors` with `at`): Student Union C-2, C-1 and the east end wall door; Gyte west end, G-3 and east end. Each of
  those entries says "seen: Street View Jul 2011; position estimated": the place is a person's estimate written
  into the details file, not a measurement. Not cut: the Calumet Hall delivery endpoint
  (`worlds_src/pnw_hammond_extra.yaml`, "estimated until surveyed"), 6.0 m from the nearest wall (limit 0.75 m).
- **Street View entrances: 70 listed, 0 cut.** Every door or entrance in `worlds_src/street_view/*.yaml`
  (including `entrances_2026-12-09.yaml`) is in the manifest under its building's `entrances_noted`: side, where
  along it in words, kind, leaves, steps, capture month, confidence, note file. 21 of them had a coordinate in
  their words; it is replaced by "(position left out)". The full list is at the end of this file.
- **Front panels clipped to open air.** The generator's building fronts are thin panels a few cm off each wall,
  made for Gazebo's solid blocks. 263 of 1,934 panel quads reached into a building's storey outline; those parts
  (1,055.0 m2 of 55,555.2 m2) are left out (manifest `front_panels`). By building outline (m2): Potter 198.0,
  Gyte 202.6, Gyte Annex 180.4, Classroom Office 171.1, Student Union 87.4, Powers 74.4, Anderson 47.4,
  Lawshe 31.7, Porter 31.0, garage 30.9, three slivers under 0.2. Where buildings abut (Gyte and its annex,
  Powers, Potter, CLO and Anderson with their links, Porter's link to the garage) each one's panels were buried
  in the other's wall; at the three open ground floors the back walls' panels ran 0.6 to 1.1 m up past the
  ceiling into the storey above. Nothing visible from outside changed: every removed part was inside a wall,
  a slab or a storey.
- **Gyte's floor pad cut back.** The generator draws the pad under Gyte's open floor as the bounding box of an
  L-shaped area, so it ran 1.5 m x 10.5 m into the east wing at the shell floor's own height (0.160 m): 762.50 m2
  before, 746.75 after. Lawshe's pad lost a 5 mm sliver (SDF rounding): 122.61 to 122.47 m2.

## The four failures: what was wrong, what changed

| | what the check said | what it was | changed | why |
| --- | --- | --- | --- | --- |
| 1 | garage: 2000 of 2000 inside points in a solid | **the check**. The garage was already hollow. The check kept only the triangles of other meshes that touch the building's box; that cut Porter Hall's closed shell open where its link meets the garage, and the open piece gave every garage point a winding number of about -0.0002 (threshold 1e-6). The same cut gave the 936 to 1,880 "inside" counts of bldg_05 to 10, 15 and 16. | check: every solid node near the building is taken whole | winding numbers only mean "inside" for closed surfaces |
| 2a | rays not meeting their own shell first: Peregrine 8, Lawshe 2, CLO 8, SULB 36, Gyte 52 | Peregrine, Lawshe, CLO: rays leaving through **doors cut from Street View notes**, which the team rule does not allow; Peregrine's then met the front of the wing across the court. SULB 36 and Gyte 48: rays leaving through the listed doors. Gyte 4: the floor pad inside the east wing | exporter: no door from Street View (8 removed); the pad cut back (geometry). Check: a ray that leaves through a listed door opening is not a failure; the openings themselves are tested by the doors check | a door is supposed to let a ray out |
| 2b | Gyte wall 0.25 m | **the check**. The sample at (-22, 88.75) is 0.25 m from the ground floor's corner (-22, 88.5): the ray meets the mitre between two wall prisms and then runs along the wall that meets it. The wall is 0.30 m | check: samples within 0.35 m of a corner of the outline, a courtyard or an open-floor outline are not used (13 of 1,668; counted) | a square ray reads a wall's thickness only away from corners |
| 2c | (found on the way) Lawshe still failed once 1 and 2a were fixed, with every number shown in range | **the check**. Its "low" rays at the two 4.2 m end edges of the west covered walk ran the length of the open walk and met nothing | check: no "low" sample in or on an open-floor outline; the "high" ones above it stay | below an open floor's ceiling the outline is not a wall |
| 2d | (found on the way, not reported by the old check) | **geometry**: 130 front-panel triangles had their middle inside a shell's wall or roof slab (mostly a neighbour's, where buildings abut), and more poked into the storeys above open floors | exporter: panels clipped to open air; check: a new test that nothing of the looks lies in a wall, slab or empty inside (34,048 points) | a hollow shell no longer hides them |
| 3 | 2 of 1500 car cells have raised ground | **the generator**, not the export. On those two cells (154.25, 231.25) and (76.25, 246.25) the generator's own `collision.obj` has a curb ramp's foot at 0.0208 and 0.0439 m, the same as the export, while `levels.npz` says 0 m. Cause in `tools/campus_ground.py`: along a ramp the level grid is lowered with `min()`, so a cell that is already at road level stays at 0, and the ramp surface is built 0.4 m wider each side than the cut it records | check: raised ground on a car cell passes only where the generator's own mesh has the same surface there, and those cells are listed; the export now also equals the generator's mesh on all 3,000 sampled cells | the exporter is faithful; the gap is recorded below, not hidden |
| 4 | ground picture: step 0.15 m measured, still failing | **the check**: the same two ramp-foot cells, where the generator's own picture mesh slopes too (0.0278 and 0.0509 m), broke "every road cell flat within 0.1 mm" | check: the step (0.150 m) and the flatness are tested away from listed ramp feet, and the picture equals the generator's `ground.obj` (with its 3 mm pose) on all 3,000 cells | same cells, same cause as 3 |

No tolerance was widened. The two changes that let something through (door rays, ramp-foot cells) each name what
they let through and count it in `verify.json`.

**Does the check still catch what it should?** Four broken exports, made on purpose in `/tmp` (not kept): the
garage filled with a solid block (fails: 2000 of 2000 points in a solid); the doors cut but left out of the
manifest (fails: SULB and Gyte rays); the panels and pads not clipped (fails: 514 points in a wall or slab, 110
in an empty inside); and the export as it stood before this work (fails: 8 Street View doors, the panels, the
Gyte pad).

## The check's numbers (final run, `python tests/unity_export_check.py`, 57 checks, all pass)

Every value is in `verify.json`; the column "source" says what the check read it from.

| what | value | source |
| --- | --- | --- |
| glTF version, root node, groups | 2.0, PnwHammondCampus, the 8 groups in order | campus.glb, read with pygltflib |
| file size | 20.13 MB (limit 40) | campus.glb on disk |
| triangles | 408,335; trimesh counts the same | pygltflib and trimesh, independently |
| nodes scaled, turned or moved (anchors aside) | 0 | campus.glb node transforms |
| anchors from the origin | east 100.0, north 100.0, up 10.0 m; glTF east = (-100, 0, 0), north = (0, 0, 100), up = (0, 10, 0); right-handed | campus.glb anchor translations |
| after a glTF import (X negated) | east +X, up +Y, north +Z | arithmetic on the anchors, NOT run in Unity |
| normals off unit length; triangles wound against their normals | 4.8e-8; 0 of 408,335 | campus.glb NORMAL and index accessors |
| buildings: box vs. source outline, worst | 0.0 m (limit 0.01) | truth.json outlines vs. campus.glb shells |
| roof area vs. source, worst | 0.0486 % (Lawshe, its slanted west edge on a grid; limit 0.1 %) | truth.json vs. campus.glb roof tops |
| heights | equal to the SDF on all 17 (worst 0.0 m) | campus.sdf bldg_* vs. campus.glb |
| roof thickness, worst deviation | 1e-6 m | campus.glb roof nodes |
| wall thickness, worst deviation | 9.2e-5 m over 1,655 rays (13 near corners or under open floors not used) | rays through campus.glb walls |
| points inside the 17 buildings in a solid | 0 of 29,606 | winding numbers, every nearby solid node whole |
| rays from those points not meeting their own shell first | 0 of 177,636; 84 leave through a listed door (SULB 36, Gyte 48) | campus.glb, 6 axis rays per point |
| doors | 6 cut, each open across its 1.8 x 2.1 m, wall all round it, front panel open, with a source | rays 2 cm inside and outside each opening |
| doors from Street View | 0; entrances noted 70 = 70 in the notes; with a coordinate 0 | worlds_src/street_view/*.yaml counted by the check |
| looks inside a shell | 0 of 34,048 points (front panels, details, structures, furniture) | campus.glb vs. every building's walls, roof, floor |
| curb faces | 38,916 triangles, all vertical, rise exactly 0.150 m | campus.glb curb_faces; truth.json curb height |
| curb feet off the generator's level field's half line | 0.0006 (limit 0.02) | levels.npz raised field |
| raised ground on 1,500 raised cells | 1,500 at 0.150 m | levels.npz, seed 0; campus.glb collision_raised_ground |
| raised ground on 1,500 car cells | 2, both the generator's own ramp feet (known gap) | the same; generator's collision.obj |
| export = generator mesh, collision / picture | 3,000 / 3,000 cells | generator's collision.obj and ground.obj |
| ground picture step | 0.150 m (raised 0.153, road 0.003) | campus.glb ground_aerial |
| lawn (turf) collision | at 0.165 m | campus.glb collision_turf |
| route | 15 waypoints, 356.155 m from the waypoints, 356.2 m in route.json; heights the level grid's | route.json, levels.npz |
| cart.json | repeats params/cart.yaml (envelope 0.68 x 0.56 x 0.875 m, track 0.48 m, wheel radius 0.10 m, top speed 0.85 m/s) | params/cart.yaml |

Per building (`verify.json` summary.buildings): every wall reads 0.300 m (to 0.1 mm) and no inside point is in a
solid.

| id | building | height m | wall rays | inside points | rays out through a door | doors |
| --- | --- | --- | --- | --- | --- | --- |
| bldg_00 | 169th St. Parking Garage | 10.2 | 52 | 2000 | 0 | 0 |
| bldg_01 | Purdue Fitness & Recreation Center | 12.0 | 104 | 1892 | 0 | 0 |
| bldg_02 | Peregrine Hall | 12.0 | 342 | 1708 | 0 | 0 |
| bldg_03 | Griffin Hall | 12.0 | 342 | 1760 | 0 | 0 |
| bldg_04 | C.H. Lawshe Hall | 12.9 | 87 | 1774 | 0 | 0 |
| bldg_05 | Student Union and Library | 13.3 | 33 | 1828 | 36 | 3 |
| bldg_06 | Donald S. Powers Computer Education Building | 8.7 | 98 | 1824 | 0 | 0 |
| bldg_07 | Andrey A. Potter Laboratory Building | 11.7 | 70 | 1660 | 0 | 0 |
| bldg_08 | Classroom Office Building | 14.2 | 150 | 1880 | 0 | 0 |
| bldg_09 | Edward D. Anderson Building | 12.0 | 72 | 1876 | 0 | 0 |
| bldg_10 | Gene Stratton Porter Hall | 8.5 | 108 | 1772 | 0 | 0 |
| bldg_11 | Purdue University Police | 7.0 | 36 | 1624 | 0 | 0 |
| bldg_12 | University Services | 12.0 | 30 | 1920 | 0 | 0 |
| bldg_13 | Nils K. Nelson Bioscience Innovation Building | 16.0 | 24 | 1856 | 0 | 0 |
| bldg_14 | Calumet Hall | 10.2 | 48 | 1848 | 0 | 0 |
| bldg_15 | Millard E. Gyte Science Building | 8.3 | 35 | 1448 | 48 | 3 |
| bldg_16 | Gyte Annex | 5.3 | 24 | 936 | 0 | 0 |

## Triangles per group (source: `verify.json` summary.groups, counted by the check)

| group | mesh nodes | triangles |
| --- | --- | --- |
| Anchors | 4 (empty) | 0 |
| Ground | 4 | 52,485 |
| Curbs | 1 | 38,916 |
| Trees | 4 | 174,168 |
| Buildings | 63 | 17,848 |
| Structures | 6 | 252 |
| Furniture | 29 | 2,160 |
| Collision | 5 | 122,506 |
| **all** | 112 | **408,335** |

Textures (pixels): aerial 2440 x 2892, route strip 1600 x 3714, leaves 256 x 256, six fronts 512 x 2176 each.
`--crowns none` leaves the tree crowns out: 16.29 MB, 251,719 triangles.

## Pictures (drawn from campus.glb with pyrender; labels and route from the manifest, same projection)

- `campus_top_down.jpg` (659 KB): the whole ground picture, north up. The labels sit on their buildings and the
  E100 / N100 anchor marks are 100 m from the origin on the scale bar, so the campus is neither mirrored nor
  shifted. Griffin Hall's outline runs past the east edge of the ground picture, as in the generator.
- `route_top_down.jpg` (302 KB): SULB to Calumet Hall, the route.json waypoints in red, the 6 cut doors' places
  in green (3 visible here; Gyte's are north of the frame).
- `garage_cut_open.jpg` (112 KB): the garage cut on a north-south plane through its middle, east half left out
  of the picture only. Red is the section through walls, roof slab and floor slab, traced from the GLB; inside
  there is nothing but the shell's own faces. The building stands on the ground, not floating or sunk.

## Known gaps

- **Ramp feet in the level grid (generator).** `levels.npz` says 0 m on car cells where the generator's own
  collision mesh has a curb ramp's foot. On 1,500 sampled car cells: 2 (0.0208 and 0.0439 m). Over the whole
  campus (my count on the `/tmp/ue` run, every car cell within 1 m of the 102 ramps, against the generator's
  `collision.obj`): 205 of 434,810 car cells, median 0.021 m, up to 0.150 m. Anything that stands things on
  `levels.npz` (pedestrians) will put them a few cm low there. Fix belongs in `tools/campus_ground.py` (not
  touched here: tracked file).
- **Doors are estimates.** All 6 cut doors' positions are "position estimated" in the details file; none is
  measured. The 70 Street View entrances need a measured position (survey, 15 cm photo) before they can be cut.
- **The garage** is a closed box; the real one is open decks.
- **Calumet Hall** is traced about +/- 5 m; its delivery door is 6 m from the modelled wall and not cut.
- **The panels removed at abutting buildings** leave those walls plain where the generator had (hidden) fronts;
  nobody can see them from outside, but an indoor scene in a link corridor would see plain wall.
- **Not run in Unity.** The axis claim is arithmetic on the anchors; the manifest's JsonUtility rules are checked
  by a Python imitation (objects and flat arrays, field-name keys, one shape per array), not by Unity itself.
  The import settings (scale factor 1, no axis conversion beyond the importer's X flip) are not verified.
- `source_commit` in the manifest is the repository HEAD (279700c); the exporter and check themselves are not yet
  committed, so that hash does not pin their version.

## How to regenerate

```
python tools/unity_export.py          # runs the generator into a temp folder (about 70 s), writes unity/com.pnw.campus-sim/Campus/
python tests/unity_export_check.py --json docs/reports/2026-12-09-unity-export/verify.json   # runs the generator again (about 2 min), exits 0 if all pass
```

To reuse one generator run, give both `--from <folder>`; make that run with explicit output paths only, as its
defaults overwrite tracked files:

```
python tools/gen_campus.py --world /tmp/ue/campus.sdf --graph /tmp/ue/g.geojson --no-map --no-cart --truth-json /tmp/ue/truth.json --ground-model-out /tmp/ue/models --levels-out /tmp/ue/levels.npz --route-json /tmp/ue/route.json
```

Pictures: `pip install pyrender "PyOpenGL>=3.1.7"`, then `PYOPENGL_PLATFORM=egl python docs/reports/2026-12-09-unity-export/pictures.py`.

## Street View entrances listed, not cut (manifest `entrances_noted`)

Eight of these were cut by the earlier version of the exporter from coordinates written into the notes' words
(Peregrine 2 at the wing's inner corners, Griffin's arched west entrance, Lawshe's north inside corner, Powers'
south end of the east face, CLO's three link entrance blocks); they are not cut now. Some rows describe the same
doors as the 6 cut ones (Student Union C-1 and C-2, Gyte G-3); they cannot be matched by place, as the notes have
none.

**bldg_00 169th St. Parking Garage** (4)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| south (faces 171st St) | base of the south-west stair tower, reached by a concrete walk from the 171st St sidewalk | pedestrian door (not seen closely) | 2024-05 | east_south.yaml |
| east (faces Wicker Ave) | base of the north-east stair tower | pedestrian door, a concrete walk runs to it from the Wicker Ave sid... | 2011-07, 2024-05 | east_south.yaml |
| west (faces Porter Hall and the car park) | the glazed link from Porter Hall joins this face (position left out) | indoor connection through the link; link has its own double door on... | 2011-07 | east_south.yaml |
| north | about the middle of the north face: THE CAR ENTRANCE AND EXIT | open vehicle lanes. One lane is signed no-entry and has a barrier a... | 2011-07 | entrances_2026-12-09.yaml |

**bldg_01 Purdue Fitness & Recreation Center** (7)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west (faces the street; main entrance) | back of the porch, facing west | bank of dark-framed glass doors, about 4 leaves | 2011-07, 2024-05 | pass2_buildings.yaml |
| north | back of the porch, facing north | dark-framed glass doors, 2 leaves with glazed side panels, a door-n... | 2011-07 | pass2_buildings.yaml |
| east (the tall hall) | north part, (position left out) | 2 dark service openings (roll-up or double doors) side by side | 2011-07, 2024-05 | pass2_buildings.yaml |
| east (the tall hall) | south part, (position left out) | dark double service door | 2011-07, 2024-05 | pass2_buildings.yaml |
| east (the tall hall) | south-east corner (position left out) | glazed door at ground level (2024) | 2011-07, 2024-05 | pass2_buildings.yaml |
| south | back wall of the service bay, east half, facing south | 2 pairs of dark-framed glazed double doors side by side | 2011-07, 2024-05 | pass2_buildings.yaml |
| north-east corner notch (the entrance) | under the canopy, facing north-east | double glass doors in a dark frame, door tag K-1 | 2011-07, 2024-06 | peregrine_path.yaml |

**bldg_02 Peregrine Hall** (5)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west end | under a porch at the west end | single door with a small window | 2011-07, 2024-05 | peregrine_path.yaml |
| east end | under a porch at the east end | single door | 2011-07, 2024-05 | peregrine_path.yaml |
| south side of the bar, west of the wing (s... | inner corner where the wing meets the bar, (position left out) | plain dark door, no canopy | 2011-07, 2024-05 | peregrine_path.yaml |
| south side of the bar, east of the wing (s... | inner corner where the wing meets the bar, (position left out) | door at the end of a flared concrete walk from the parking lot: kin... | 2011-07, 2024-05 | peregrine_path.yaml |
| south end of the wing | under a porch at the south end of the wing | not seen clearly | 2011-07, 2024-05 | peregrine_path.yaml |

**bldg_03 Griffin Hall** (3)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| east end | at the north-east corner of the hall, on its east end | unclear: the door stands in shade at the back of the porch | 2024-05 | entrances_2026-12-09.yaml |
| west (facing the drive between the halls) | north end of the west side, (position left out): main entrance | two glass doors with side lights, set back inside a brick arch abou... | 2011-07, 2024-05 | peregrine_path.yaml |
| south end of the north-south wing | under a porch at the south end | not seen | 2011-07, 2024-05 | peregrine_path.yaml |

**bldg_04 C.H. Lawshe Hall** (4)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| north | west end of the north side, in the inside corner where the footprint steps north (position left out) | dark door with a narrow glass slot, in a brick wall, under the over... | 2011-07, 2024-06 | pass2_sulb_route.yaml |
| south | west end of the south side, in the recess between the brick block and the main wall (position left out) | dark single door under the overhanging upper floor | 2011-07, 2024-06 | pass2_sulb_route.yaml |
| west | about the middle of the west front, behind the piers | glass doors (seen in the Jun 2024 view) | 2011-07, 2024-06 | pass2_sulb_route.yaml |
| east | main entrance about the middle of the east side, at the end of the wide walkway from (position left out) | double glass, recessed under the upper storeys | 2011-07 | route.yaml |

**bldg_05 Student Union and Library** (9)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west | side by side in the back wall, each with a small number sign above | large roll-up dock door, dark | 2011-07 | pass2_sulb_route.yaml |
| west | right (south) end of the back wall, beside the south pier | single flush door, light coloured | 2011-07 | pass2_sulb_route.yaml |
| south | west end of the low roof, first bay east of the corner pier (position left out), facing south | two double doors side by side (4 leaves), dark metal with glass; a ... | 2011-07 | pass2_sulb_route.yaml |
| south | east end of the bump (position left out), between two piers, facing south; the building-name plate on the f... | two double doors side by side (4 leaves), dark metal with glass | 2011-07 | pass2_sulb_route.yaml |
| north | west end of the walkway, in the back wall, facing north; a few metres in from the open west end (first bay) | double door, dark metal, one narrow glass slot per leaf, glazed tra... | 2011-07 | sulb.yaml |
| north | easternmost bay = main entrance bay, back wall, facing north, under the building name | two double doors side by side (4 leaves), dark metal, narrow glass ... | 2011-07 | sulb.yaml |
| north | east end wall of the walkway, facing west | single flush dark door without glass, in the middle of five wall pa... | 2011-07 | sulb.yaml |
| east | north end of the east facade, beyond the north end of the lean-to | door under a flat concrete canopy, hidden by a tree: kind not seen | 2011-07 | sulb.yaml |
| west | some way south of the north-west corner | doorway under a flat concrete canopy slab on two supports: kind not... | 2011-07 | sulb.yaml |

**bldg_06 Donald S. Powers Computer Education Building** (5)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west | south end of the west side, in the short west-facing wall between the last cream bay and the angled faces o... | solid, light grey metal | 2024-05 | entrances_2026-12-09.yaml |
| west | two doors, one either side of the cream pier between the first and the second bay counted from the south en... | solid, dark, flush; a small plate over the northern one | 2024-05 | entrances_2026-12-09.yaml |
| north, east part (with the entrance notch) | back of the porch, facing north | glass door with side lights and transom in a dark metal frame; dayl... | 2011-07 | northwest.yaml |
| north, east part (with the entrance notch) | near the east end of this wall | single grey metal service door on a small concrete pad | 2011-07 | northwest.yaml |
| south-east single-storey link wing, east face | south end of the east face, (position left out) | glass door in a dark bronze frame with a glazed side panel | 2011-07 | northwest.yaml |

**bldg_07 Andrey A. Potter Laboratory Building** (2)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| east | north end of the east side, in the small block at the north-east corner; it faces east | dark leaves, mostly solid, each with a narrow glass pane | 2011-07 | entrances_2026-12-09.yaml |
| south | middle of the wall, under a flat projecting concrete canopy with brick side walls | service or loading entrance, dark opening | 2011-07 | northwest.yaml |

**bldg_08 Classroom Office Building** (7)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| east | about the middle of the east side, in a one-storey brick block that stands out just north of the pointed bay | glass, dark bronze frame | 2011-07 | entrances_2026-12-09.yaml |
| link to Anderson, west face | middle of the link's west face, in the doorway block | glass, dark bronze frame, with a glazed transom over | 2011-07 | entrances_2026-12-09.yaml |
| south | east half, the more westerly of the two | double grey metal door, flush with the wall | 2011-07 | northwest.yaml |
| south | east half, the more easterly, straight north of (position left out) | single grey metal door, flush with the wall; a concrete walk runs t... | 2011-07 | northwest.yaml |
| Potter-CLO link, west face | entrance block at (position left out), facing west | double glass doors with a transom, dark bronze frames; a door-numbe... | 2011-07 | northwest.yaml |
| Potter-CLO link, east face | entrance block at (position left out), facing east, at the end of the walk along Potter's north wall | double glass doors with a transom | 2011-07 | northwest.yaml |
| CLO-Anderson link, east face | entrance block at (position left out), facing east into the court between CLO and Anderson | double glass doors with a transom | 2011-07 | northwest.yaml |

**bldg_09 Edward D. Anderson Building** (4)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west | south end of the west wall, close to the south-west corner | glass, dark frame | 2011-07, 2024-05 | entrances_2026-12-09.yaml |
| west | north end of the long west wall, just before the wall steps back to the east; it faces west | dark-framed leaves with a tall glass pane in each, set back between... | 2011-07, 2024-05 | entrances_2026-12-09.yaml |
| east, south part (loading side) | toward the north end of this wall | loading dock under a flat projecting canopy, with dock doors | 2011-07 | northwest.yaml |
| east end of the east wing | north half | grey roll-up service door at grade | 2011-07 | northwest.yaml |

**bldg_10 Gene Stratton Porter Hall** (6)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west (the named main entrance) | west wall under the canopy, facing west | double glass door in a dark frame, sidelights and transom | 2011-07 | east_south.yaml |
| west (the named main entrance) | under the canopy on the south-facing wall, beside the stone relief panels | glazed dark-framed door or vestibule with transom; the glazing stan... | 2011-07 | east_south.yaml |
| link to the parking garage (south face of ... | about the middle of the link's south face | double glass door, exit sign over it | 2011-07 | east_south.yaml |
| north | east end of the middle section | single grey service door | 2011-07 | east_south.yaml |
| north | west end of the middle part, in the corner where it meets the wing that stands out to the north | solid, grey metal | 2011-07 | entrances_2026-12-09.yaml |
| south-west entrance canopy (west and south... | glass vestibule on the west side under the canopy | dark-framed glass doors with a transom and a door-number plate abov... | 2011-07 | pass2_buildings.yaml |

**bldg_11 Purdue University Police** (3)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| north | along the west half of the north wall | unclear: at least 4 dark door-height openings in pale frames and on... | 2011-07 | entrances_2026-12-09.yaml |
| west (entrance side, faces a car park) | a little south of the middle: north end of a one-door-high pale concrete frame set flush in the wall | single glazed door with a red door-number plate above; 7 narrow tal... | 2011-07 | pass2_buildings.yaml |
| west (entrance side, faces a car park) | north end, beside the north-west corner | dark single door | 2011-07 | pass2_buildings.yaml |

**bldg_12 University Services** (3)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| south (faces a car park) | a little east of the middle of the part seen (position left out) | single glazed door with a side light and transom, dark frame | 2024-05, 2024-07 | pass2_buildings.yaml |
| east (faces Wicker Ave across a car park) | middle and north part | 2 large grey overhead (roll-up) doors; a third may be hidden by a tree | 2024-05, 2024-07 | pass2_buildings.yaml |
| east (faces Wicker Ave across a car park) | south of the overhead doors | single glazed door | 2024-05, 2024-07 | pass2_buildings.yaml |

**bldg_15 Millard E. Gyte Science Building** (7)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| west | a little south of the middle of the west wall | glass, dark frame, with a glazed side panel | 2024-05 | entrances_2026-12-09.yaml |
| south | west end of the open floor, facing east down the aisle | dark glass entrance wall of the west block, double doors with side ... | 2011-07 | gyte.yaml |
| south | north-west corner of the open floor, glass lobby facing south, red number sign G-3 and the building's name ... | glass | 2011-07 | gyte.yaml |
| south | north side of the open floor, about one bay in from the east mouth, facing south | double glass doors with side lights and top lights, dark metal fram... | 2011-07 | gyte.yaml |
| north | near the west end, (position left out): two-storey-high glazed bay in a light stone surround, facing north,... | double glass doors, wall lamp each side | 2011-07 | gyte.yaml |
| north | (position left out): door on the upper level reached by an outside steel stair | single door in a stone-framed opening | 2011-07 | gyte.yaml |
| west | a little south-east of the camera, (position left out) | dark double glass doors in a pale stone surround, red door-number p... | 2011-07 | pass2_buildings.yaml |

**bldg_16 Gyte Annex** (1)

| side | where along it (words only) | kind | imagery | note file |
| --- | --- | --- | --- | --- |
| north | north-west corner area, facing the asphalt yard, name sign above | glass door | 2011-07 | gyte.yaml |
