# Grass tufts along the lawn edges read as grass in Unity (10 Dec 2026)

**Simulation only.** Looks only: no collider, no height and no surface the cart drives on changed.

The ground layer (`tools/unity_look/ground.py`) puts a fringe of grass cards along every lawn edge within 30 m of
the route. In the first Unity run (`docs/reports/2026-12-10-unity-first-run/main_walk_south.jpg`) and in the web
viewer they showed as dark green blobs. Three things were wrong; two of them only show in numbers.

## What was wrong

1. **Lighting: double-sided cards with up normals.** The tuft material was `doubleSided` and every card's normal
   pointed straight up ("lit like the lawn under it"). A renderer reverses the normal on a back face of a
   double-sided material (glTF 2.0; glTFast's shader graphs do it with an Is Front Face node in
   `Runtime/Shader/SubGraphs/Normal.shadersubgraph`, three.js the same), so on every back face the normal pointed
   straight down and the card was lit like the underside of the lawn. Crossed cards always show some back faces:
   dark clumps, in Unity and in three.js alike.
2. **Placement: the strips were turned the wrong way.** Each instance is a 1 m strip turned by
   `yaw_quat(-yaw)`. glTF's X is -east, so that turn mirrors the yaw: the strip ran along the edge only on edges
   running north-south or east-west, and stood across the edge on a 45-degree one. Measured with the new check on
   the old file: **9,954 of 33,872 blade bases (29 %) stood off the lawn** (6,822 on walks, 2,845 on plazas, 274 on
   curbs, 12 on ramps, 1 on a road). In the old picture some clumps stand out on the concrete.
3. **Shape.** 4 small clumps a metre with gaps between them, cut-off 0.5 on thin blades: at a few metres the
   blades fell out of the coarser mip levels and what was left was a solid lower half, a blob.

`EXT_mesh_gpu_instancing` was not the problem: glTFast 6.21.0 makes one object per instance (with the first fix
the ground layer loaded as 22 nodes on 4,201 mesh objects: 1,100 trunks, 1,100 crowns, 1,989 tufts and 12 others;
the first run's 4,329 objects were the same with its 2,117 tufts).
The alpha cut-off reaches Unity too (`ShaderGraphMaterialGenerator.SetAlphaModeMask` sets `alphaCutoff`).

## What changed

| | Before | After |
| --- | --- | --- |
| Material | double-sided, cut-off 0.5, white | single-sided, cut-off 0.4, coloured by the lawn's own tint where the strips stand (median, linear 0.853, 0.846, 0.839) |
| Cards | 8 per metre, written once | 16 per metre (4 fringe cards along the edge, 6 crossed clumps), each written in both windings, normal straight up on both: both sides lit like the lawn |
| Turn | `yaw_quat(-yaw)`: mirrored | `yaw_quat(yaw + pi)`, along the chord of the edge the strip covers, lawn on its left, local +z out over the walk |
| Where | 8 cm inside the edge (the middle only tested) | the strip's line 6 cm inside the edge; every blade base at least 2.5 cm inside; blades lean out, tips up to about 3 cm over the walk; a strip with any base off the lawn is left out |
| Strips | 2,117 of 1 m | 1,989 of 1 m and 212 of 0.5 m where a 1 m strip did not fit (bends, ends): about 2,095 of the 2,137 m of lawn edge within 30 m of the route; 130 and 66 places left out |
| Texture | 256 x 256, 260 single blades | 512 x 256, 0.25 m a tile, repeating along a card; low thatch and fans of 5 to 11 blades, darker at the root, lighter at the tip, the lawn's palette; the blades' colour spread under the transparent pixels so mip levels do not darken their edges |
| Drawn | 33,872 triangles (16 x 2,117) | 134,080 (64 x 1,989 + 32 x 212) |
| `campus_ground.glb` | 12.43 MB | 12.48 MB (budget 15) |

`build(..., tufts=False)` (`--no-tufts`) still leaves them out.

## Checks

`tests/unity_look_ground_check.py` has two new checks for every `grass_tuft` node, and the tufts leave the
generic winding check (an up normal on a leaning card is wound against it by design, as the crowns' bent foliage
normals are):

- lit as the lawn: single-sided alpha-cut material, cut-off at most 0.5, every normal within 10 degrees of up,
  every card in both windings;
- stand on the lawn: every blade base of every instance over the lawn visual, within 5 mm of its height.

| | Old file (`ground_verify_before.json`) | New file (`ground_verify.json`) |
| --- | --- | --- |
| Ground check | 26 of 28 pass: both tuft checks fail (double-sided, 16 of 16 cards one way; 9,954 bases off the lawn) | 30 of 30 pass (two tuft nodes, two checks each): 0 bases off the lawn |

`python tools/unity_look/build_all.py`: every check passes (truth, ground 30/30, buildings 14/14, props).

## In Unity

Jih's Mac, Unity 6000.3.30f1, Unity CLI 1.0.1, glTFast 6.21.0, URP 17.3.0, in this branch's own worktree (its
`Library/` cloned from the main checkout's to save the first import):

```
python tools/unity_look/build_all.py --work <scratch>
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir <scratch>
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir <scratch> -width 3840 -height 2160
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report -outDir <scratch>
unity test --mode EditMode unity/CampusSim
```

| | Result |
| --- | --- |
| `BuildAll` | exit 0, 11 of 11 steps; ground layer 23 nodes on 4,413 mesh objects (1,100 trunks, 1,100 crowns, 1,989 + 212 tuft strips, 12 others), 0 colliders |
| `Report` | `campus_report.json`: ok, no errors, no warnings |
| EditMode tests | 44 of 44 pass |
| Screenshots | no pink, no black; the lawn edges show a fringe of grass in the lawn's colour, no dark clumps |

## Pictures

- `main_walk_south.jpg`: `CampusBatch.Screenshot`'s main walk view, 1.6 m above the walk, after. The same view
  before is `docs/reports/2026-12-10-unity-first-run/main_walk_south.jpg`.
- `compare_main_walk.jpg`: the same two stretches of lawn edge from that view, before (upper of each pair) and
  after (lower), enlarged.
- `lawn_edge_near.jpg`, `lawn_edge_trapezoid.jpg`: the same view rendered at 3840 x 2160, cropped to the nearest
  lawn edges (about 6 to 12 m away).
- `overview.jpg`, `student_union_west.jpg`: the other two standard views, after.

## Limits

- Looks only, and procedural: blade colours and sizes are chosen, nothing is measured. The fringe reads a little
  lighter than the lawn beside it (vertical blades lit as flat lawn, no normal map on them); a real uncut edge
  often is lighter too, but that was not the reason.
- Only within 30 m of the route, as before; no tufts round trees, posts or buildings.
- Not tried in Play mode, at night or at dusk, or through the cart's 640 x 360 camera.
- The web viewer (three.js) had hidden the tufts because of the same dark look; it has not been changed or
  re-checked here.
- The tree crowns' leaf cards use the same kind of material (double-sided, normals bent outward from the crown's
  middle), so their back faces are lit with the normal pointing into the crown. Not changed here (outside this
  task); worth a look if crowns seem darker than they should.
