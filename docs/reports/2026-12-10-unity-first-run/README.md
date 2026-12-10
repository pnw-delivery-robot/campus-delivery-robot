# The campus in Unity, first run (10 Dec 2026)

**Simulation only.** This is the campus model inside Unity, not the real campus.

The first time the campus was built inside Unity, through the Unity CLI with no menu clicking (the `unity-campus`
skill). Machine: Jih's Mac (Apple Silicon), Unity 6000.3.30f1, Unity CLI 1.0.1, Unity Personal licence already
active and the Editor terms already accepted on that machine. Branch `feat/unity-campus-look` at `e3900b7` plus
the fixes below.

Resolved packages: URP 17.3.0, glTFast 6.21.0 (the package asks for 6.19.0), ML-Agents 4.2.0, AI Navigation
2.0.17, Input System 1.20.1, Test Framework 1.6.0.

## What was run

```
python tools/unity_look/build_all.py --work <scratch>      # all checks pass: truth, ground, buildings 14/14, props
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll   # exit 2 (URP switched on), as documented
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll   # exit 0
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir <this folder>
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report -outDir <this folder>
unity test unity/CampusSim --mode EditMode
```

The package compiled on the first try: no C# compile error in any run.

## Results

| Check | Result |
| --- | --- |
| `BuildAll` | exit 0: 11 scene steps, cart, walk-around camera, scene saved |
| Anchors | 100 / 100 / 10 m, east +X, north +Z, up +Y, worst anchor 0.000 mm, not mirrored |
| Layers | ground (22 nodes on 4,329 mesh objects), buildings (273 nodes, 254 colliders), props (111 nodes, 111 colliders) |
| Doors | 76 in the manifest, 76 `DoorController`s, 109 leaves, 0 hinges off by more than 0.01 m |
| NavMeshes | people 51,128 m2 on the walks (12 of 15 route waypoints on it); cart 1,002,239 m2 on walks and roads (15 of 15) |
| `Report` | `campus_report.json`: ok, no errors, no warnings |
| EditMode tests | 44 of 44 pass (`editmode_tests.txt`), after the test fix below; 43 of 44 before it |
| Screenshots | `overview.jpg`, `main_walk_south.jpg`, `student_union_west.jpg`: no pink (shaders), no black (light) |

## Fixed on the way (four problems that only Unity could show)

1. **Ground and props layers were skipped** ("has no node named CampusGround"). glTFast makes the single root
   node of a GLB with no animation the imported object, and Unity names that object after the file
   (`campus_ground`), as it names the truth layer `campus`. The buildings layer has door animations, so it keeps
   a scene object above its root and was found. `CampusLayerLoader` now takes the imported object as the root
   when every manifest node is under it, and renames it, as `CampusSceneBuilder` does for the truth layer.
2. **A new "PNW Cart" NavMesh agent type on every build.** Unity gives agent types negative ids
   (-1372625422 here), and `CampusNavMeshAgents` read a negative id as "none yet". It now keeps a found flag,
   and removes the duplicates the earlier builds left in `ProjectSettings/NavMeshAreas.asset`.
3. **`Scene_RayDownInsideEachHollowBuildingHitsItsFloorFirst` failed for every building.** The test starts its
   ray under the truth layer's roof slab, but the buildings layer replaces it with a roof one parapet lower
   (`roof_membrane_u`, 9.1 m on the 10.2 m garage), so the ray started above that roof. The test now starts
   under the lowest roof collider the building has. The model was right; the test was wrong.

4. **The Editor opened on an empty scene.** It reopens the scenes of its last session, and batch runs leave
   none, so `unity open unity/CampusSim` showed nothing. `Editor/CampusSceneAutoOpen.cs` now opens
   `Assets/Scenes/PnwHammondCampus.unity` when the Editor starts on an empty, untitled scene (never in batch mode,
   never over a scene that is open or changed, once per Editor session). Seen working: "[CampusSim] opened
   Assets/Scenes/PnwHammondCampus.unity because the Editor started on an empty scene."

## What looks wrong

- Grass tufts along the lawn edges show as dark clumps (`main_walk_south.jpg`), as in the web viewer.
- In `student_union_west.jpg` the nearest 11 m is a flat, plain grey surface with no markings. Not yet
  checked which surface it is (the service drive should have a yellow walking lane painted on it).
- The cart's NavMesh covers about 1 km2: it includes `collision_road_plane`, a 2-triangle road-level plane far
  larger than the campus. Planning is not affected on the route (15 of 15 waypoints on it), but a planner could
  route off campus.
- The overview's background is a flat grey, not a sky (the camera looks down; no skybox set up).

## Not done

Play mode (people walking, doors opening, the cart driving), the walk-around camera by hand, and the Python
ML-Agents link (`docs/unity/python-bridge.md`) were not run: this run stopped at the screenshots, the report and
the EditMode tests.
