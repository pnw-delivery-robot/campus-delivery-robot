---
name: campus-landmarks
description: Model a PNW Hammond building, the bell tower, a sign, lamp or sculpture so that someone who walks the campus daily recognises it one to one - the landmarks layer (tools/unity_look/landmark_parts/, the kit, the check), the evidence to use (2018 lidar, 15 cm 2023 aerial, photos to look at, Purdue's floor plans for the exterior only per D-026), the photo-versus-render review loop ("gauntlet") and what it must pass. Use for "make building X look right", "add the missing building", "the bell tower is wrong", or any change under tools/unity_look/landmark*.
---

# Campus landmarks: one-to-one buildings and objects

The campus is built in layers (`docs/unity/layers.md`): truth (the generator's blocks, colliders, doors), ground,
buildings (styled blocks), props, and last **landmarks**: hand-modelled parts that stand in for a block or a prop.
A part hides what it replaces (`replaces_nodes` in its manifest; Unity drops their colliders and doors) and brings
its own looks and a simple collision shell. Everything here is "simulation only".

## Words (so a request means one thing)

| Said | Means here |
|---|---|
| one to one, "can't tell the difference" | as-built exterior at LOD3: massing, rooflines, fenestration (window rhythm), entrances, canopies, parapets, penthouses, colours, signs. Not photoreal: no 4K textures, no interiors |
| the paths | the hardscape: walks, plazas, kerbs, curb ramps, junction fillets (`campus-replica`, `tools/campus_*.py`) |
| signs, lamps, benches | wayfinding and site furniture: `signs.py`, `lamps.py`, `campus_items.py` |
| animations, life | ambient life: traffic, people on the walkway graph, flags, the bell (`docs/unity/life.md`, `tools/unity_life.py`) |
| gauntlet | the review loop below: our render beside a real photo from the same place, every difference listed, fixed, again |
| schematics, fire exit plans | Purdue's facilities floor plans: exterior facts only (D-026) |

## Files

- `tools/unity_look/landmark_kit.py`: the Kit. `kit.building(name)`, `kit.replaces_building(b)`, `kit.shell(...)` (walls
  on an outline with parapet and roof), `kit.facade(m, mat, p0, p1, z0, z1, openings)` (outside on the RIGHT going
  p0 to p1), `row`, `hip_roof`, `gable_roof`, `prism`, `slab`, `cyl`, `lathe`, `beam` (box or I), `sign` (lettering
  as an alpha-mask picture), `node`, `collider` (render false), `motion` (swing/spin), `note(what, source, confidence)`.
  Texture names: `tools/unity_look/building_textures.py`, tinted as `"brick_red_brown@1.1,0.9,0.85"`.
- `tools/unity_look/landmark_parts/<part>.py`: one file per landmark, `build(kit)`. Files starting with `_` are shared
  helpers (`_halls.py` for Peregrine and Griffin, `_between.py`). `bell_tower.py` is the worked example.
- `tools/unity_look/landmarks.py --truth <layers> --out <dir> [--only part] [--quick]`: writes
  `campus_landmarks.glb` and its manifest. `build_all.py` runs it after the other layers.
- `tests/unity_look_landmarks_check.py --dir <dir>`: 11 checks (frame, names, manifest, replaced nodes exist, a replaced
  building's collision walls within 0.5 m of every metre of its outline and its height within 0.3 m, the delivery
  route's corridor clear, motions, a note per part, 15 MB budget).
- `tools/blender/look.py --glb <layers...> --view name:ex,ey,ez:tx,ty,tz[:fov] --out <dir>`: headless Blender render of
  the built layers from a point (eye 1.7 m above ground), with replaced and collision-only nodes hidden.

## Evidence, best first

1. **Heights: the 2018 IndianaMap lidar** (CC0), per roof part, read with a tool, never by eye. Nothing built after 2018
   is in it (Nelson 2023, Calumet Hall 2026, the bell tower's walk).
2. **Positions: the 2023 15 cm aerial** (CC0) and the 2025 NAIP for newer buildings. Roofs in the aerial lean away from
   the camera: wall feet, not roof edges, give the outline (deep eaves: walls inside the outline, `kit.eaves`, as on the halls); check roof plant against the lidar.
3. **Outlines, outer doors and windows: Purdue's facilities floor plans** (Purdue sign-in, D-026). Only what anyone can
   see from outside goes in this repo, labelled `"floor plan, exterior only"`. Never rooms, room names or numbers, uses,
   interior walls, people, the plans' facility or sheet numbers, nor a picture or trace of a plan. The plan geometry is
   in the private repository `pnw-delivery-robot/campus-private`. In public say: "outlines and outer doors and windows
   were checked against Purdue's facilities floor plans (Purdue sign-in)", never "public".
4. **Looks: photos and videos** (PNW pages, news, tours, Street View): look, don't take. No picture is copied into the
   repo, used as a texture or traced; no identifiable people or plates. Street View gives counts and kinds, never lengths
   (`street-view-survey`). pnw.edu shows a human check to scripts: do not get around it. The campus map's data
   service (api.concept3d.com) is off limits (`docs/campus-sources.md`).

Every group of sizes gets `kit.note(what, source, confidence)` with confidence measured | stated | seen | guess. An
invented detail is worse than a plain wall.

## The gauntlet

1. Build the layers once (`build_all.py --out <dir> --work <dir>`), then only your part:
   `landmarks.py --truth <dir> --out <dir> --only <part>`.
2. Render from where each reference photo was taken; put render and photo side by side.
3. List every difference a daily visitor would notice, worst first: massing and roofline, entrances, window rhythm,
   colour of brick and panels, signs, then details. Fix what the evidence supports.
4. From straight above against the 15 cm aerial: every roof edge, ridge and plant block.
5. Repeat. Two rounds at least for a whole building; stop when what is left has no evidence, and list it.
6. Build **all** parts together (no `--only`) and run the landmarks check: it must pass with every part in.

## Rules that bite

- Looks never move a collider or a height the truth layer has, except a part's own collision shell, which must follow
  the truth outline (the check). A doorway the cart may use must exist in the truth layer first.
- Open ground floors (Lawshe, the Student Union walk) stay open and clear to their ceiling.
- Budget: all parts together under 15 MB. Draw window frames as front faces, share meshes, few segments on round
  things, no new image textures beyond lettering. About 12,000 to 25,000 triangles per building is enough.
- Shells are hollow, outside faces only; doors are shut panes.
- No shapely or matplotlib in repo code; lines under 125 columns.
- After a change: `build_all.py` (all its checks), then in Unity (`unity-campus`): `CampusBatch.BuildAll`, `Report`
  with no errors, the EditMode tests (`CampusLandmarkTests`), and look at `CampusBatch.Screenshot`'s pictures.

Method and first results: `docs/reports/2026-12-16-campus-one-to-one/`.
