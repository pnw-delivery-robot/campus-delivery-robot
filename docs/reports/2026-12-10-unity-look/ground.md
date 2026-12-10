# Ground layer: grass, walks, roads, curbs, ramps, trees (10 Dec 2026)

**Simulation only.** Built by `tools/unity_look/ground.py` and `ground_textures.py`; checked by
`tests/unity_look_ground_check.py` (all checks pass, `ground_verify.json`). Written up from the check's output
after the agent that built it was stopped by a server restart before writing this file.

| | |
| --- | --- |
| File | `campus_ground.glb`, 12.43 MB (budget 15), 22 mesh nodes, 14 PBR materials, 19 procedural textures |
| Triangles | 246,563 stored, 1,847,985 drawn (trees and tufts are GPU instances, `EXT_mesh_gpu_instancing`) |
| Trees | 1,100, one at every lidar trunk of the generator (worst offset 0.0000 m), 8 crown variants |
| Curb ramps | 102, with tactile warning domes |
| Paint | 224 stall lines read off the 2023 15 cm photo (route area only), crosswalks, the yellow walking lane west of the Student Union |
| On the truth surface | 511,161 points: worst 0.0080 m (limit 0.01); 0 walk points over lawn collision; 0 lawn points over road |
| Colliders | none: the truth layer's Collision group stays the ground the cart drives on |

Levels: the lawn is one surface at 0.1575 m, halfway between the generator's turf (0.165 m) and walk level (0.15 m),
so it is 7.5 mm from either; walks, plazas and curb tops at 0.15 m; car surfaces at 0 m; ramps 1:12 as the
collision; paint and warning strips 2 mm up. Textures are made in code: no photo, no Google imagery.

Pictures: `ground_eye_main_walk.jpg`, `ground_oblique_car_park.jpg`, `ground_top_down.jpg`.

Known gaps
- The grass tufts (2,117 instances) render as dark blobs in three.js; the web viewer hides them. Not checked in
  Unity. Fix their material (alpha cut-out, normals) in `ground.py`. Fixed later on 10 Dec (double-sided cards with
  up normals, and strips turned the wrong way): `docs/reports/2026-12-10-unity-tufts/`.
- `EXT_mesh_gpu_instancing` is required: three.js reads it; glTFast's support was not confirmed in a run. If
  Unity's import drops the trees, write plain nodes instead. Confirmed later on 10 Dec: glTFast 6.21.0 makes one
  object per instance (`docs/reports/2026-12-10-unity-tufts/`).
- Stall lines exist only around the route (where the 15 cm photo was read).
