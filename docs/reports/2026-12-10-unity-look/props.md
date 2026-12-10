# Props layer: street furniture and parked cars (10 Dec 2026)

Simulation only. `campus_props.glb` and `campus_props_manifest.json` (git-ignored build outputs in
`unity/com.pnw.campus-sim/Campus/`) are made by `tools/unity_look/props.py` and checked by
`tests/unity_look_props_check.py`. Contract: `docs/unity/layers.md`. The layer hides and replaces the truth layer's
`Furniture` group (render and colliders).

```
python tools/unity_look/props.py --truth unity/com.pnw.campus-sim/Campus --from /tmp/ue --out unity/com.pnw.campus-sim/Campus
python tests/unity_look_props_check.py --rebuild
PYOPENGL_PLATFORM=egl python docs/reports/2026-12-10-unity-look/props_pictures.py --kit /tmp/props_kit.glb   # kit: props.py --kit
```

## What is in it

`campus_props.glb` is 1.58 MB (budget 8 MB), 111 props, 31 meshes, about 70,000 triangles drawn. Each prop is one mesh
node under the root `CampusProps`; props of one kind share one mesh (cars: one mesh per type and paint). Collider
`box` and surface `furniture` for everything but cars (`convex`, `vehicle`).

| Kind | Placed | Typical size L x W x H (m), "typical, not measured" | Where the position comes from |
| --- | ---: | --- | --- |
| bench | 1 | 1.60 x 0.65 x 0.94 | `pnw_hammond_building_details.yaml` furniture (2023 photo, Jih 8 Dec) |
| slab bench | 17 | 1.40 x 0.50 x 0.45 | same file: Student Union covered walk (15), Gyte (2); positions estimated there |
| round table | 4 | 1.98 x 1.98 x 0.76 | same: Student Union covered walk |
| picnic table | 2 | 1.80 x 1.61 x 0.76 | same: under Gyte's roof |
| bin | 5 | 0.62 x 0.62 x 0.98 | same |
| lamp post | 6 | 1.28 x 0.39 x 4.51 (arm included) | 1 measured: dark mark on the 2023 15 cm photo at [-65.9, -134.3], satellite note sat-01 agrees; 5 from survey notes "at about [x, y]" (approximate, quoted in the manifest) |
| sign post | 14 | 0.14 x 0.31 x 2.15, blank panel | 13: one at the head of each accessible stall (satellite note sat-02; stalls found from their symbols in the photo); 1: campus map board "at about [-46, 196]" (northwest.yaml) |
| car-park light pole | 3 | 0.60 x 2.24 x 8.52 | the three square concrete islands in the car park that the 15 cm photo shows with a pole base (satellite note sat-03) |
| car, sedan / SUV / pickup | 29 / 21 / 9 | 4.85 x 1.96 x 1.42 / 4.75 x 2.06 x 1.70 / 5.20 x 2.12 x 1.80 | measured stalls, below |
| bollard, round planter, rectangular planter, bike rack | 0 | model only | no position in any data file ("only place a prop where the data has one") |

The 29 furniture items are exactly the 29 the truth layer's Furniture group had (checked by position and kind).
Nothing was skipped by the placement rules (inside a building, on the route, off the ground): `skipped` in the manifest
lists only two cars (below).

## Parked cars: where the stalls come from

The repo has no file of stall lines. They are painted on the 2023 IndianaMap photo of the route (15 cm, CC0), and the
car park east of the main walk (y -127 to -254) is the one lot along the SULB to Calumet Hall route that is car surface
in the truth layer (the old lot at Calumet Hall is lawn there). `props.py` reads the stall lines from the photo:

- brightness across each row of lines, peaks found, a straight pitch fitted through them: 2.73 m, residual 0.10 to
  0.12 m (south strip 0.06 m);
- the length of the lines (where the paint stops) and the head line (the kerb or the yellow centre line) give each
  stall's depth, 5.3 to 5.5 m; the nose points at the head ("nose in");
- hatched intervals (painted stripes, 4 of them) and the 13 accessible stalls (symbols) get no car;
- a stall takes a car only when the truth layer's ground in it is road level (0.00 m) and flat to 0.01 m under the car.

103 stalls measured in four rows (beside the walk 20, double row 37 + 37, south strip 9). 92 can take a car; 59 have one
(64 %, fixed seed 20261210; types 45 / 35 / 20 %; ten plain paints; no marks, logos or brand shapes). The photo shows an
empty lot: the cars are fill, not observation. `props_stalls_on_photo.jpg` draws the measured stalls and the cars over the
photo they came from; `props_carpark_oblique.jpg` and `props_carpark_north.jpg` are views from the GLB over the truth ground.

## Checks (`python tests/unity_look_props_check.py --rebuild`: all passed)

- 111 props, 0.00 mm worst offset between a prop's origin and the truth layer's collision ground (budget 10 mm), measured
  with a brute-force triangle search that shares no code with the generator; cars' footprint corners on the same level
  within 10 mm; lowest vertex of every model at its origin height;
- 59 cars in 59 different stalls, each inside its stall rectangle, noses at the head, no two overlap;
- 99 of 99 non-hatched stalls have paint on both side lines in the photo (independent re-read);
- 111 footprints against 17 building outlines (open ground floors and courtyards excepted) and 14 route segments:
  none inside, none on the centreline; frame, anchor `anchor_origin`, unique names across layers, manifest and GLB agree,
  JsonUtility-friendly manifest, 1.58 MB; a second run of the generator gives the identical GLB (sha256 50790e679e3f).

## Known gaps

- Cars exist only in this one lot. The 15 cm photo ends at x = -30: three more rows of stalls east of it, and the east ends
  of rows already used, are not measured (the 0.5 m photo is too coarse for lines).
- South strip: 7 of its 9 stalls are not car surface in the truth layer (the traced asphalt edge runs 0.5 to 1.5 m north of
  the painted head line there, so the ground under the nose is the 0.15 m raised level). That is a truth-layer edge
  question, not moved here. Two cars were dropped for it, five stalls never offered.
- The positions of five of the six lamp posts and the map board are "at about" coordinates from Street View notes
  (one view each); the two at [175, 305] and [190, 308] are far from the route.
- Box colliders are bounds: a bench, picnic table or round table is solid to the LiDAR where the truth layer's mesh collider
  had open legs, and a lamp or light pole's box is as wide as its arm. Sizes are typical, so are the proportions; the
  slab benches and the round tables follow the shapes seen in Jih's videos of 2 Dec with estimated sizes.
- Models are low-poly and plain: flat-shaded, opaque dark glass, no interiors, no texture, sedans a little wedge-shaped.
  No animation (nothing here moves).
- Instancing: glTFast reads `EXT_mesh_gpu_instancing`, but the instances come out unnamed, which would lose the manifest's
  per-prop names, colliders and surface marks, so props share a mesh and have their own nodes instead.
- A prop at the edge of a lawn stands on the walk's level and reaches 15 mm over the lawn lip (2 slab benches, 1 lamp post):
  the lawn is 1.5 cm above the walks in the truth layer.
