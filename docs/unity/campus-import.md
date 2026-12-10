# The campus in Unity: from Python to a scene

For a student new to Unity. **Simulation only**: the campus model is built from maps, aerial photos and
public lidar, not measured on site, and nothing a Unity run shows says anything about the real cart.

**Status, 10 Dec 2026: none of this has been run in Unity.** Nobody had a Unity Editor on the machine where
it was written. What was checked instead, and how, is in [What is verified](#what-is-verified-and-what-never-ran).
The first person to open the project is the first test; please write down what happened in `log/LOG.md`.

## 1. The path, in one picture

```
worlds_src/ + tools/gen_campus.py          the measured campus (the same source Gazebo was built from)
        |
        v   python tools/unity_export.py   (runs the generator into a temp folder, about 80 s, then exports)
unity/com.pnw.campus-sim/Campus/
        campus.glb               the campus as glTF 2.0, 1 unit = 1 metre, about 20 MB, textures inside
        campus_manifest.json     what every mesh node is, the buildings, the anchors, the route
        cart.json                the cart's numbers from params/cart.yaml
        |
        v   Unity opens unity/CampusSim; the glTFast package imports campus.glb as a model
        |
        v   menu PNW > Build Campus Scene
unity/CampusSim/Assets/Scenes/PnwHammondCampus.unity   (+ its NavMesh in Assets/Scenes/PnwHammondCampus/)
        |
        v   Test Runner, EditMode: CampusExportTests and CampusScaleTests
```

`Campus/` and the built scene are **not in git** (`unity/.gitignore`): run the exporter after every clone and
whenever `worlds_src/` changes, then rebuild the scene. Why the scene is not committed: it refers to
`campus.glb` by the GUID in `campus.glb.meta`, and that file is made afresh on each machine because the
`.glb` itself is not committed.

The exporter needs `numpy`, `pyyaml` and `pillow` (the repo's conda environment has them). It writes into the
package folder by default; `--out <dir>` writes elsewhere.

## 2. The frames

Three frames meet here. All are in metres, and none has a scale factor.

| Frame | East | North | Up | Handed | Where it is used |
| --- | --- | --- | --- | --- | --- |
| Campus | `e` | `n` | `u` | right | `tools/gen_campus.py`, the manifest, the route tools, ROS |
| glTF (inside `campus.glb`) | **-X** | +Z | +Y | right | the file on disk |
| Unity scene | **+X** | +Z | +Y | left | everything in Unity |

Why the file stores minus east: glTF is right-handed with Y up. With up on +Y and north on +Z, a right-handed
X has to point west. Unity is left-handed, so every glTF importer must flip one axis; glTFast flips X. It
negates node translations (`Runtime/Scripts/NodeExtension.cs`) and vertex positions and normals
(`Runtime/Scripts/Jobs.cs`, `ConvertVector3FloatToFloatInterleavedJob`), and swaps two indices of every
triangle (`Runtime/Scripts/byte3.cs`) so faces keep their outside. Minus east, negated, is east.

In code, use `CampusFrame` (`Runtime/Campus/CampusManifest.cs`) instead of reordering by hand:

| Campus | Unity |
| --- | --- |
| point `(e, n, u)` | `CampusFrame.ToUnity(e, n, u)` = `new Vector3(e, u, n)` |
| heading, radians, 0 = east, counter-clockwise (ROS) | `CampusFrame.YawToUnityDegrees(yaw)` = 90 - degrees(yaw); Unity yaw is 0 = north, clockwise seen from above |

The **anchors** are four empty nodes in `campus.glb` that prove all of this in Unity:

| Node | Campus `(e, n, u)` | In the glTF file | In Unity after import |
| --- | --- | --- | --- |
| `anchor_origin` | (0, 0, 0) | (0, 0, 0) | (0, 0, 0) |
| `anchor_east_100` | (100, 0, 0) | (-100, 0, 0) | (100, 0, 0) |
| `anchor_north_100` | (0, 100, 0) | (0, 0, 100) | (0, 0, 100) |
| `anchor_up_10` | (0, 0, 10) | (0, 10, 0) | (0, 10, 0) |

The campus origin is the centroid of the Student Union and Library outline in OpenStreetMap (lat, lon in the
manifest's `origin`). It is not surveyed and is not yet the SLAM map frame.

## 3. Opening `unity/CampusSim`

You need Unity **6000.3.30f1** (Unity 6.3 LTS) and the build module for your computer. Before building with
Unity for this project, settle which licence the lab may use
([`docs/unity/research/lidar-and-reconstruction.md`](research/lidar-and-reconstruction.md), section 1.7).

1. In the repo: `python tools/unity_export.py`. Check that `unity/com.pnw.campus-sim/Campus/campus.glb` exists.
2. Open the project, either
   * **Unity Hub**: Projects > Add > Add project from disk > choose `unity/CampusSim`, then click it; or
   * **Unity CLI** (from the repo root): `unity open unity/CampusSim`. Add `--until-ready` to wait until the
     Editor can take commands.
3. Wait. The first import builds `Library/` and imports the 20 MB `campus.glb`: minutes, not seconds.

What `unity/CampusSim` contains in git: `Packages/manifest.json`, `ProjectSettings/ProjectVersion.txt` and an
empty `Assets/Scenes/`. The manifest lists the campus package as `"file:../../com.pnw.campus-sim"`; a
`file:` path is relative to the project's `Packages` folder (Unity Manual 6000.3, "Local folder or tarball
paths"), so `../..` is `unity/`. It also lists Input System, URP and the Test Framework, and
`"testables": ["com.pnw.campus-sim"]`, without which the Test Runner does not show the tests of a package that
lives outside the project's `Packages` folder (Unity Manual 6000.3, "Add tests to your package").

**What Unity writes on first open**, and what to do with it:

| Written | Commit it? |
| --- | --- |
| `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `obj/`, `*.csproj`, `*.sln` | no (ignored) |
| `Packages/packages-lock.json` (the exact versions resolved) | yes |
| `ProjectSettings/*.asset` (Graphics, Quality, Player, Tag Manager, NavMesh areas, ...), and the revision line in `ProjectVersion.txt` | yes |
| a `.meta` file beside every file and folder in `unity/com.pnw.campus-sim/` (the package is a local, writable one) and in `Assets/` | yes, in one pull request, so the GUIDs stay the same for everyone |
| `.meta` files for `Campus/` and its files | no (ignored) |

Dialogs you may see: the Input System may offer to enable its new input backends and restart: say yes (the
cart's keyboard driving uses it). If scripts fail to compile, Unity offers Safe Mode: enter it, read the errors
in the Console, and report them.

**Render pipeline.** The project installs URP 17.3.0 (the version bound to Unity 6.3) but does not switch to it:
a project only renders with URP once a URP Asset is assigned in the Graphics settings, and making that asset
needs a running Editor. Until then it renders with the Built-in pipeline, which glTFast also supports. To
switch, once: Assets > Create > Rendering > URP Asset (with Universal Renderer); Edit > Project Settings >
Graphics > Default Render Pipeline = that asset; restart the Editor (glTFast decides which shaders to use when
it imports, and remembers the pipeline until the scripts reload: `Runtime/Scripts/RenderPipelineUtils.cs`);
right-click `campus.glb` > Reimport; rebuild the scene. Commit the URP assets and `GraphicsSettings.asset`.

**Python side.** ML-Agents' Python packages need **Python 3.10** (3.10.1 to 3.10.12: `ml-agents/setup.py` and
`ml-agents-envs/setup.py` of release 4.2.0, `python_requires`). See `unity_bridge/` and its `pyproject.toml`.

## 4. The menu commands

Both are in the Editor's menu bar under **PNW** (`Editor/CampusSceneBuilder.cs`).

**PNW > Build Campus Scene** makes a new scene and saves it to `Assets/Scenes/PnwHammondCampus.unity`. It
asks first if the open scene has unsaved changes. Nine steps, one `[CampusSim]` line each in the Console:

1. reads `Campus/campus_manifest.json` (schema 1, units "metres", or it stops);
2. loads `campus.glb` as imported by glTFast;
3. puts one copy in a new empty scene, named `PnwHammondCampus`;
4. measures the four anchors: 100, 100 and 10 m within 1 mm, at right angles, not a mirror image. If the
   model came in turned, it turns it so north is +Z and up is +Y (with glTFast it never needs to); a mirror
   image or a wrong scale stops the build, because no rotation can fix those;
5. for each manifest node: a `MeshCollider` (not convex) where the manifest says `"collider": "mesh"`, the
   renderer off where it says `"render": false` (the invisible collision meshes), a `CampusSurface` component
   saying what it is (walk, lawn, road, curb, building, structure, furniture, tree), and the static flags;
6. a directional light called `Sun` (an afternoon sun, not a measured one) and flat three-colour ambient light;
7. an empty `CartSpawn` at the route's first waypoint, facing along the route;
8. a NavMesh on the walk surfaces (`CampusNavMesh`), with lawns, buildings, structures, furniture and trees cut
   out. It is baked for the project's first agent type (Humanoid by default: a walking person, not the cart),
   and it stops at the curbs: roads are left out, so the route's stretch on the service drive is off it;
9. saves the scene and the NavMesh.

Any failed check stops the build with a message that says what to do, and leaves the half-built scene open
and unsaved to look at. From a shell, with the Editor closed:
`unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusSceneBuilder.Build`
(an exception makes the run exit non-zero).

A package cannot add layers or tags to a project (they live in `ProjectSettings/TagManager.asset`), which is
why surfaces are marked with the `CampusSurface` component: `CampusSurface.KindOf(hit)` after a raycast.

**PNW > Campus Report** prints what the open campus scene contains: node counts by category and surface, the
anchors, triangle and collider counts, the campus extent, how far each building's top is from `roof_u`, the
route length, the NavMesh area and the spawn point.

## 5. Running the tests

The tests are in `unity/com.pnw.campus-sim/Tests/EditMode/CampusScaleTests.cs`, assembly
`Pnw.CampusSim.Tests.EditMode`.

| Test | Needs | Proves |
| --- | --- | --- |
| `CampusExportTests.Manifest_IsSchema1InMetresAndSimulationOnly` | the export | the manifest is the format this package reads |
| `CampusExportTests.Route_WaypointsAddUpToTheRouteLength` | the export | the route's waypoints, height included, add up to `route.length_m` within 0.1 m (356.155 against 356.2 m in the export of 10 Dec) |
| `CampusExportTests.ImportedModel_AnchorsSitWhereTheContractPutsThem` | the export | glTFast's own conversion puts east on +X, north on +Z, up on +Y, within 1 mm, before anything is aligned |
| `CampusScaleTests.Scene_AnchorDistancesAre100And10Metres` | the built scene | 1:1: 100.000, 100.000 and 10.000 m within 1 mm |
| `CampusScaleTests.Scene_IsNotMirrored` | the built scene | handedness: `Dot(Cross(east, up), north)` is +1 (the comment on the test works out why +1 and not -1 in Unity's left-handed frame) |
| `CampusScaleTests.Scene_AnchorsAreOnTheWorldAxes` | the built scene | each anchor where X = east, Y = up, Z = north puts it, within 1 mm |
| `CampusScaleTests.Scene_EveryManifestNodeIsMarkedAsTheManifestSays` | the built scene | colliders, hidden renderers and surface marks as the manifest says |
| `CampusScaleTests.Scene_CartSpawnIsOnTheFirstWaypoint` | the built scene | `CartSpawn` within 1 mm of the first waypoint |
| `CampusScaleTests.Scene_EveryBuildingMatchesItsFootprintAndHeight` | the built scene | each building's walls, roof and floor fill its footprint's box, top at `roof_u`, `height_m` tall, within 2 cm |
| `CampusScaleTests.Scene_RayDownInsideEachHollowBuildingHitsItsFloorFirst` | the built scene | each building is hollow: a ray straight down from just under the roof, at the point furthest from every wall, hits that building's floor slab first, at `floor_u` within 2 cm |

**In the Editor**: Window > General > Test Runner, tab EditMode, Run All. Build the scene first; the scene
tests fail with "No scene at ..." otherwise. They open the campus scene and put the previous scene back
afterwards; save your open scene before running them.

**From the command line**, two ways:

* With the Editor open, through Unity's Pipeline package (the `unity-pipeline` skill). Add it once with
  `unity pipeline install --project-path unity/CampusSim` (this adds `com.unity.pipeline` to the manifest),
  then:
  ```
  unity status --until-ready --project-path unity/CampusSim
  unity command test run --mode editor --project-path unity/CampusSim
  unity command test run --mode editor --filter Pnw.CampusSim.Tests.CampusScaleTests --project-path unity/CampusSim
  ```
* With the Editor closed, `unity test` starts its own batch Editor and writes an NUnit report:
  ```
  unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusSceneBuilder.Build
  unity test unity/CampusSim --mode EditMode --output /tmp/campus-tests.xml
  ```
  Exit 0: all passed; 8: tests ran and some failed; 6: no verdict (compile error, licence, crash). Keep the
  report outside the repo.

## 6. What to check by eye on first import

1. **Console**: no red errors. Select `Packages/PNW Campus Sim/Campus/campus.glb` in the Project window; its
   Inspector lists glTFast's import messages.
2. **The model**: expand `campus.glb`. Under `PnwHammondCampus` there are eight groups: Anchors, Ground,
   Curbs, Trees, Buildings, Structures, Furniture, Collision.
3. **After PNW > Build Campus Scene**: the Hierarchy has `PnwHammondCampus`, `Sun`, `CartSpawn`,
   `CampusNavMesh`. Run PNW > Campus Report and read the anchors line: "1:1, X east, Z north".
4. **Scale**: select `anchor_east_100`; the Inspector shows Position X = 100. The tallest building is 16 m.
5. **Orientation**: Scene view, click the gizmo's Y to look straight down, the gizmo's Z arrow pointing up the
   screen. That is north. The Student Union is at the origin; the 169th St. parking garage is north-east of
   it (east 128 to 199 m, north 62 to 149 m); Calumet Hall, the route's end, is south-west (about -105, -288).
   If the parking garage is north-*west*, the model is mirrored, and the build would have refused it.
6. **Faces**: buildings look solid from outside, walls are not see-through, the ground picture is not upside
   down. See-through walls from outside would mean flipped triangles.
7. **Hidden collision**: nothing grey and boxy floats over the ground. The collision meshes (curbs, raised
   ground, turf, trunks) have their renderers off. Window > Analysis > Physics Debugger shows them.
8. **NavMesh**: with `CampusNavMesh` selected, the blue NavMesh lies on the walks, not on lawns, roads or
   inside buildings.
9. **Colours**: magenta materials mean the pipeline changed after `campus.glb` was imported: restart the
   Editor, reimport `campus.glb`, rebuild.

## What is verified and what never ran

Checked on 10 Dec 2026 without Unity. "Source" means read in the cloned repository named; "docs" means the
page was read.

| Claim | How it was checked |
| --- | --- |
| Unity **6000.3.30f1** exists and is a 6.3 release | UnityCsReference tag `6000.3.30f1` (3 Dec 2026); unity.com release page "Released on Dec 3, 2026" |
| **ML-Agents 4.2.0** exists and supports 6000.3 | release/4.2.0 branch of Unity-Technologies/ml-agents: `package.json` `"unity": "6000.0"`, CHANGELOG `[4.2.0] - 2026-10-30`, `Documentation~/Installation.md` "Unity 6000.0 or later"; package docs page "ML Agents 4.2.0" |
| **glTFast 6.19.0** exists | CHANGELOG `[6.19.0] - 2026-05-19` in com.unity.cloud.gltfast; package docs page "Unity glTFast 6.19.0". The source read is main after 6.19.0 (`fdb5805`); the import code used here is older than 6.19.0 |
| **AI Navigation 2.0.17** exists | its published package (needle-mirror tag `2.0.17`, `package.json` with the registry's `upmCi` footprint), `"unity": "6000.0"` |
| **Input System 1.20.1** exists | tag `1.20.1` of Unity-Technologies/InputSystem; ML-Agents 4.2.0's own `Project/Packages/manifest.json` uses it |
| **Test Framework 1.6.0**, **URP 17.3.0** are the 6000.3 versions | Unity Manual 6000.3 "Core packages" (test-framework @1.6, URP @17.3, fixed to the Editor version); URP 17.3 docs title 17.3.0; ML-Agents 4.2.0's project uses test-framework 1.6.0 |
| Python 3.10.1 to 3.10.12 for ML-Agents | `ml-agents/setup.py`, `ml-agents-envs/setup.py` at 4.2.0 |
| Assembly names `Unity.ML-Agents`, `Unity.InferenceEngine`, `Unity.AI.Navigation`, `Unity.InputSystem`, `UnityEngine.TestRunner`, `UnityEditor.TestRunner` | the `.asmdef` files of those packages (and ML-Agents' and glTFast's test assemblies) |
| A reference to an assembly that is not installed is skipped, not an error | UnityCsReference `Editor/Mono/Scripting/ScriptCompilation/EditorBuildRules.cs` (`TryGetValue` ... `continue`); glTFast's own asmdef references URP the same way |
| `file:../../com.pnw.campus-sim` is the right path; `testables` is needed | Unity Manual 6000.3 pages named in section 3 |
| glTFast imports `.glb` in a package, flips X, keeps node names and empty nodes, main object is `PnwHammondCampus` | glTFast source, files named in `CampusSceneBuilder.cs`'s header |
| Every Unity API call in `CampusSceneBuilder.cs`, `Runtime/Campus/*.cs`, `CampusScaleTests.cs` exists with that signature | UnityCsReference 6000.3.30f1 and AI Navigation 2.0.17 source, files named in the code |
| The C# parses | Roslyn 4.8 (C# 9, the language Unity 6 compiles) and tree-sitter-c-sharp, every `.cs` under `unity/` |
| The package's own C# binds | compiled with Roslyn against hand-written stubs with the signatures above (no errors, no warnings). Proves names and types only, not behaviour |
| The tests' numbers hold on the real export | a numpy emulation of glTFast's conversion on the export of 10 Dec: anchors where the contract says, all 17 buildings within 0.0000 m of their boxes, every ray meets its own floor slab first at u = 0.160, route 356.155 m against 356.2 m |

**Never run in Unity**: the package resolving in the Package Manager; any compile; glTFast importing
`campus.glb` (time, memory, materials, textures); the scene build, including the NavMesh bake and its time;
every test; the menus; the URP switch; the Bridge and the cart builder; anything at runtime. The first open
of `unity/CampusSim` is the first test of all of it.

## Files

| File | What |
| --- | --- |
| `tools/unity_export.py` | the exporter (frames in its header) |
| `unity/com.pnw.campus-sim/` | the package: `package.json`, `README.md`, `Runtime/`, `Editor/`, `Tests/` |
| `unity/CampusSim/` | the project that uses it |
| `unity/.gitignore` | Unity's standard ignores, the export and the built scene |
| `docs/unity/research/` | the research notes behind the Unity version, the pipeline and the LiDAR plan |
