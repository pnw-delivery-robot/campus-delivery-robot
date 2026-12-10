# Life on the Unity campus: layers, doors, people, lawn drag, a walk-around camera, URP

**Simulation only.** Nothing here is measured on PNW's campus. It was written on 10 Dec 2026 on a machine
without a Unity Editor; what was checked then, and how, is in
[Verified against source, and never run](#verified-against-source-and-never-run). Later that day it was built
inside Unity on Jih's Mac (`docs/reports/2026-12-10-unity-first-run/`): it compiles, the layers load, 76 doors
have controllers, both NavMeshes bake and the EditMode tests pass. **Not run yet: Play mode**, so no door has
opened, no person has walked and no lawn drag has acted on the cart in Unity (README, First run, step 7).

Jih (9 Dec): "dont use gazebo as reference, that one sucks. build grass, paths, buildings, doors, etc add
animations, collisions". Jih (9 Dec, on grass): "the cart stay on path, if it deviates then yes, it should
struggle." This page covers the Unity side of that: how the look layers of [layers.md](layers.md) get into the
scene, and what moves in it.

## Menus

| Menu | What it does | Code |
| --- | --- | --- |
| **PNW > Build Campus Scene** | the campus scene, now with the look layers, physic materials, doors, two NavMeshes and walking people (11 steps, below) | `Editor/CampusSceneBuilder.cs` |
| **PNW > Campus Report** | what the open scene holds; now also which layers are in it, the door count and the cart's NavMesh | same |
| **PNW > Add Cart To Scene** | the cart, now with `LawnDrag` and a `NavMeshObstacle` | `Editor/CartBuilder.cs` |
| **PNW > Add Walk-Around Camera** | a person-height camera to walk the campus in Play mode | `Editor/WalkAroundCameraMenu.cs` |
| **PNW > Set Up URP** | switches the project to URP in one go | `Editor/CampusUrpSetup.cs` |
| (no menu) | the same, run by an agent from the Unity CLI, plus screenshots and a JSON report: [Driving it from the CLI](#driving-it-from-the-cli) | `Editor/CampusBatch.cs` |

## PNW > Build Campus Scene, step by step

Steps 1 to 5 are as before ([campus-import.md](campus-import.md) section 4), with a physic material on every
truth-layer collider. New:

**6. Layers** (`Editor/CampusLayerLoader.cs`). For ground, buildings and props, in that order, when both
`Campus/campus_<layer>.glb` and `campus_<layer>_manifest.json` are there: instantiate the GLB beside the truth
layer at the same pose; check its `anchor_origin` is on the truth layer's within 1 mm; turn off any Animator or
Animation glTFast added; for every manifest node put a `CampusSurface` (with the layer and `building_id`), the
renderer on or off, the collider the manifest asks for, the physic material of its surface, and static flags
when `"static": true`; then turn off the truth layer's renderers in `hides_render_groups` and remove its
colliders in `replaces_collider_groups`.

| `collider` | What the node gets |
| --- | --- |
| `mesh` | a `MeshCollider` on each of its mesh objects, not convex |
| `convex` | a convex `MeshCollider` on each mesh object (cars) |
| `box` | one `BoxCollider` on the node, fitted to all its meshes in the node's own frame (benches, posts, door leaves) |
| `none` | no collider (looks only: the ground layer, trim, paving) |

A missing layer (neither file) changes nothing: the truth layer stands for it. A half-present or broken layer is
skipped with a red line in the Console, and the truth layer stands for it too. glTFast imports a GLB that has
animations (the buildings layer has one per door) with the glTF scene as the main object and the root node
under it, plus an Animator (`GltfImporter.cs`, `GameObjectInstantiator.AddAnimation`), so the root is found by
name.

**7. Doors** (`Editor/CampusDoorBuilder.cs`, `Runtime/Life/DoorController.cs`): below.

**8. Light**, and a global `PostProcessVolume` with the campus tonemapping profile once PNW > Set Up URP has been
run.

**9. CartSpawn** as before.

**10. NavMeshes and people.** Two `NavMeshSurface`s and a `CampusPeople` object with `Pedestrians`:

| Surface | Agent type | Walkable | Cut out |
| --- | --- | --- | --- |
| `CampusNavMesh` | Humanoid (id 0, Unity's default: radius 0.5 m, height 2 m) | walks | lawns, buildings, structures, furniture, trees, parked cars |
| `CampusNavMeshCart` | **PNW Cart** (made by the builder) | walks **and roads** | the same, and curb faces |

How the cart's agent type is made (`Editor/CampusNavMeshAgents.cs`): exactly as the AI Navigation package's own
Navigation window does it (`Editor/NavigationWindow.cs` of 2.0.17, `AddAgentType`): `NavMesh.CreateSettings()`,
then the project's `NavMeshProjectSettings` (from `Unsupported.GetSerializedAssetInterfaceSingleton`) edited as
a SerializedObject: name "PNW Cart" in `m_SettingNames`, and in `m_Settings`: radius = half the envelope width +
0.02 m (0.30 m), height = envelope height (0.875 m), step 0.05 m (a third of a curb: curbs stay walls, the 1:12
ramps are followed), max slope 10 deg (a 1:12 ramp is 4.8 deg). An existing "PNW Cart" is reused and rewritten.
It lives in `ProjectSettings/NavMeshAreas.asset`: **commit that file** after the first build.
How roads reach only the cart's mesh: each road and curb object gets a `NavMeshModifier` whose affected-agents
list (`m_AffectedAgents`, no public setter in 2.0.17, written through SerializedObject) holds only the cart's id;
both surfaces collect only marked objects, so the people's bake never sees roads (it stops at every curb, as
before) and the cart's does. Step 10's Console line says how many route waypoints lie within 0.5 m of each mesh:
the route's stretch on the service drive should be on the cart's and off the people's. The cart is not a
NavMeshAgent; this mesh is for planning and for checking the route. Simulation only.

**11. Save.**

## Physic materials

One `PhysicsMaterial` per surface kind, in `Assets/Settings/CampusPhysics/Campus_<Name>.asset`, rewritten from the
table in `Runtime/Campus/CampusPhysicsMaterials.cs` on every build (so that table is the only place the numbers
live), and put on every collider of that kind in every layer. **Every number is chosen, not measured.** Combine
mode Average, bounciness 0.

| Surface | Dynamic | Static | What |
| --- | --- | --- | --- |
| walk | 0.70 | 0.80 | concrete walkway, dry |
| lawn | 0.35 | 0.45 | mown grass, dry |
| road | 0.70 | 0.80 | asphalt, dry |
| curb | 0.70 | 0.80 | concrete curb face and top |
| building (and structure) | 0.50 | 0.60 | brick, concrete and glass walls, roofs, floors |
| door | 0.30 | 0.40 | glass and aluminium door leaf |
| vehicle | 0.30 | 0.40 | painted steel and glass of a parked car |
| furniture | 0.45 | 0.55 | painted metal, wood and concrete benches, bins, posts |
| tree | 0.60 | 0.70 | tree bark |

What they do **not** touch: the cart's drive. Its wheel colliders carry a frictionless material with Combine =
Minimum (`CartAgent.ConfigureBody`), its speed comes from its drive model, and the lawn's hold on it is
`LawnDrag` below, not the lawn's friction. People are kinematic and the walk-around camera is a
CharacterController: neither uses friction. What they do touch: the cart's body box scraping a wall, a bench or a
car, and anything dynamic added later.

## Doors

`DoorController`, one per door of `campus_buildings_manifest.json` (76 doors, 109 leaves in the file of 10 Dec,
67 swinging, 9 overhead). Built in step 7:

- leaves: the manifest's `leaf_nodes`; each leaf's hinge is `hinge_l` or `hinge_r` (by the `_l` / `_r` at the end
  of its name, else by place); a leaf whose origin is more than 1 cm from its hinge is reported (the contract
  makes the origin the hinge: it turns about it);
- outside: the door's `normal_e` / `normal_n` when the manifest gives them (the buildings generator does), else
  the building's footprint in `campus_manifest.json`, else the nearest door the truth layer cut;
- which way each leaf turns: the sign that moves its free edge to the outside for `swing` "out" or "up"
  (overhead doors tilt up and out about their head), to the inside for "in";
- a trigger `BoxCollider` across the opening, 0.3 m wider on each side, 1 m taller, reaching 1.5 m out of the
  wall and 1.5 m in;
- each leaf: a kinematic Rigidbody and no static flags, so its box collider moves with it.

In Play mode a door opens when a non-kinematic Rigidbody (the cart), a `PedestrianFigure` or a
`WalkAroundCamera` is in its zone, over `open_deg` (90) in the length of the layer's own animation (1.2 s
default), eased at both ends, and closes 2 s after the last one has left. The leaves turn with
`Rigidbody.MoveRotation`, so a leaf pushes the cart instead of jumping through it. The glTF animation is never
played (the builder turns the Animator off). Door positions are estimates (`approximate: true` with the words
they came from); the cart never goes indoors (D-018).

## People

`Pedestrians` on `CampusPeople`, `PedestrianFigure` per person (`Runtime/Life/`).

- **How many, how fast.** ML-Agents environment parameters when the Academy is running (CartAgent starts it):
  `people_count`, `people_speed` (m/s, everyone). The professor's IndustryNav sends `human_speed_mps` (one speed
  for all its people) and `dynamic_objects_enabled` (0 freezes moving things): both are read too, so its harness
  works unchanged; `people_speed` wins. Otherwise the inspector: 12 people (as the Gazebo campus had), each
  drawing a speed between 1.0 and 1.5 m/s. Every Academy reset (Python's `env.reset()`, and the first step)
  puts everyone back on new random points with the values of that moment. The spawner never starts the Academy.
- **Where.** Uniform over the walk NavMesh's area (its triangles weighted by area, kept when they belong to the
  Humanoid mesh); each trip goes 15 to 150 m to a random walk point with a complete path, stands up to 4 s, and
  goes on. A person stuck for 6 s picks a new trip.
- **Avoiding.** NavMeshAgent avoidance between people (high quality, random priority 30 to 70); the cart has a
  `NavMeshObstacle` (box of the envelope, not carving, its velocity copied from the cart's body every physics
  step). People also **step aside**: when the cart moves towards someone less than 5 m ahead and within 1.2 m of
  its line, they walk 1.6 m sideways to the side of the lane they are on, wait until it has passed, and go on.
- **Body.** Built from Unity primitives at the Drillis and Contini proportions (Winter, *Biomechanics and Motor
  Control of Human Movement*, figure 4.1; quoted from memory, not checked against the book here): hip 0.530 H,
  knee 0.285 H, shoulder 0.818 H, chin 0.870 H, shoulder width 0.259 H, upper arm 0.186 H, forearm 0.146 H; H from
  1.58 to 1.85 m. Plain colours (12 shirts, 6 trousers, 7 skin tones, 6 hair colours, 4 shoes), short or long
  sleeves. One material per colour, made from the pipeline's default material (URP's Lit under URP). No
  third-party assets.
- **Walk cycle.** Phase advances with distance walked (one cycle per 0.8 H), so feet do not slide; hips up to
  25 deg, knees up to 45 deg in the swing phase, arms 18 deg opposite, all scaled by speed / 1.4 m/s.
- **Sensors.** One capsule collider per person (height H, radius 0.22 m) on a kinematic Rigidbody: the cart's
  camera, LiDARs (when built) and rays see it, and door triggers notice it.

## Lawn drag

`LawnDrag` on the cart (`Runtime/Life/LawnDrag.cs`; added by PNW > Add Cart To Scene). The law of the Gazebo
simulator finalized at `gazebo-final` (`cart_gazebo/plugins/terrain_drag.py`, `docs/reports/2026-12-09-grass/`),
now kept here: every wheel whose contact is on lawn is
pushed back with **(0.2 + 0.2 per m/s x speed) x the weight that wheel carries**, against its motion, fading to zero
below 0.05 m/s. **0.2 and 0.2 are chosen, not measured** (`worlds_src/pnw_hammond_extra.yaml` ground.turf). The
weight per wheel is its standing share, the minimum-norm least-squares loads that balance about the centre of mass.
Lawn is what a ray down from each wheel's centre meets first marked "lawn" (the truth layer's `collision_turf`,
1.5 cm above the walks).

**All four wheels, not only the driven ones**, as in Gazebo. With the driven wheels alone each side would carry
51 N of drag, which the 22.9 N a motor sustains (2.29 N.m on a 0.1 m wheel) holds up to 1.23 m/s, above the
cart's top speed: the lawn would cost nothing. (`includeCasters` off shows that.)

**How it slows the cart.** `CartAgent` sets the body's speed and turn rate every physics step from two wheel
speeds, so a force on the Rigidbody would be undone a step later. Instead each side (driven wheel and caster)
goes through a motor with a torque cap: the side's speed changes by (motor force + lawn force) / (the side's mass)
x dt, the motor force at most torque / wheel radius. The cap is `drivetrain.motor.continuous_torque` from
cart.json (2.29 N.m; `cart.json` gained `drivetrain.motor` in `CartConfig`). On a walk nothing changes (the drive's
own limits ask at most 2.5 m/s2 x 8.4 kg = 21 N of a side). One side on grass pulls the cart towards the lawn.
Without a CartAgent the law is applied as forces at the wheels, exactly as the Gazebo plugin did.

The numbers, from cart.json of 10 Dec (16.88 kg, 165.6 N), checked by `LawnDragLawTests` and by a harness run
outside Unity (below):

| | value |
| --- | --- |
| standing load, each driven wheel | 51.29 N (Gazebo printed 51 N) |
| standing load, each caster | 31.50 N (Gazebo: 31 N) |
| force on a driven wheel at 0 / 0.025 / 0.05 / 0.3 / 0.6 / 0.8 m/s | 0 / 5.26 / 10.77 / 13.34 / 16.41 / 18.47 N |
| force on a caster at 0.6 / 0.8 m/s | 10.08 / 11.34 N |
| where a side with both wheels on lawn settles, cap 2.29 N.m | 0.383 m/s |
| the same at 2.26 N.m (the Gazebo route drive's setting) | 0.365 m/s |
| the same at 4.59 N.m (Gazebo's default flat cap) | 1.77 m/s: no slowing, as Gazebo's report says |
| 10 s at 0.6 m/s commanded, 2.26 N.m: on a walk / on lawn | 5.83 m / 3.48 m (Gazebo: 5.91 m / 2.92 m) |

The last row is the drive model's arithmetic, not a Unity run; Gazebo's 2.92 m came out of a physics engine with
the turf's 1.5 cm lip and wheel slip, which this model does not have. The motor cap is flat; the real gearmotor's
torque falls with speed (issue #39 in `log/BLOCKERS.md`).

## Walk-around camera

PNW > Add Walk-Around Camera puts a `WalkAroundCamera` 3 m behind `CartSpawn`, facing along the route, feet on the
ground, eyes 1.7 m up. Press Play, click in the Game view to capture the mouse (Esc frees it):

| Key | Walking | Flying |
| --- | --- | --- |
| W A S D | walk 1.4 m/s | fly where you look, 10 m/s |
| Shift | run 4 m/s | 30 m/s |
| mouse | look | look |
| F | take off | land on the ground below |
| Space / E, Q / Left Ctrl | | up, down |
| C | give W A S D to the cart (it drives from the keyboard when Python is not connected) and back | same |

Walking uses a CharacterController (0.3 m radius, 1.8 m, steps up to 0.35 m: a curb is 0.15 m) and gravity; off a
curb a short ray puts the feet on the ground below. Flying has no collisions. Doors open for you. While the walker
has the keys the cart reads no W A S D (`WalkAroundCamera.OwnsKeyboard`, checked in `CartAgent.ReadKeyboard`).
Input: the Input System when the project uses it (`ENABLE_INPUT_SYSTEM` and `PNW_CAMPUS_SIM_INPUT_SYSTEM`, set by
the package's asmdef when `com.unity.inputsystem` is installed), the old Input Manager otherwise
(`ENABLE_LEGACY_INPUT_MANAGER`), as in CartAgent. The camera is tagged MainCamera, sees 1.5 km, and gets URP
post-processing when URP is on.

## PNW > Set Up URP

1. `Assets/Settings/PnwCampus_Renderer.asset`: a Universal Renderer with URP's post-processing data;
2. `Assets/Settings/PnwCampus_URP.asset`: `UniversalRenderPipelineAsset.Create(renderer)`, HDR on, soft shadows on,
   main-light shadows to 150 m in 4 cascades on a 4096 map (the campus is about 600 m across; one map over 600 m
   gives 15 cm texels at best, so shadows stay crisp near the camera and the cart);
3. Graphics > Default Render Pipeline and every Quality level = that asset (`QualitySettings.ForEach`, then checked
   with `GetRenderPipelineAssetAt`);
4. `Assets/Settings/PnwCampus_VolumeProfile.asset` with Tonemapping Neutral (mild), and a global Volume with it in
   the open campus scene (and in every scene the builder makes from then on);
5. reloads the scripts, then reimports `campus.glb` and every layer GLB: glTFast picks its shaders when it imports,
   by the pipeline it detected once per script domain (`Runtime/Scripts/RenderPipelineUtils.cs`), so a reimport
   before the reload would still make Built-in materials (magenta under URP);
6. then **rebuild the scene** (PNW > Build Campus Scene). Commit `Assets/Settings/`, `ProjectSettings/GraphicsSettings.asset`
   and `QualitySettings.asset`.

Run it again at any time: it reuses the assets and rewrites their settings. URP 17.3 has no setter for soft
shadows (`supportsSoftShadows` is get only), so that one is written to the serialized field
`m_SoftShadowsSupported`; if the field has another name the Console says to tick it by hand.

## Driving it from the CLI

Jih wants the campus built by an agent driving the Unity CLI, not by someone clicking menus. `Editor/CampusBatch.cs`
(namespace `Pnw.CampusSim.Editor`) has seven static methods with no parameters:

| Method | Does |
| --- | --- |
| `SetUpUrp` | PNW > Set Up URP without dialogs. In batch mode it leaves the reload to the next process and writes `Library/PnwCampusSim.reimport-after-urp`, which the next `BuildCampusScene` takes up |
| `BuildCampusScene` | reimports the campus GLBs if a URP switch asked for it, then PNW > Build Campus Scene |
| `AddCart` | opens the campus scene, PNW > Add Cart To Scene, saves |
| `AddWalkAroundCamera` | opens the campus scene, PNW > Add Walk-Around Camera, saves |
| `BuildAll` | the four above in order, then saves the scene. If it had to switch the project to URP in this process it stops after that step with exit code 2: run it again (glTFast has already imported the GLBs under the old pipeline in this process) |
| `Screenshot` | three PNGs from the campus scene, placed from the manifest: `overview.png` (from the south over the buildings' box), `main_walk_south.png` (1.6 m eye height at the start of the route's longest southward stretch, looking along it), `student_union_west.png` (30 m west of the Student Union, 1.7 m up, looking at its west front). `-outDir <folder>` (default `unity/CampusSim/Screenshots`), `-width`, `-height` (default 1920 x 1080). Needs a graphics device: no `-nographics` |
| `Report` | `campus_report.json` in `-outDir`, or `-reportFile <path>`: layers (files there, in the scene, nodes, marked objects), marked objects by layer and surface, colliders by type, doors (in the manifest, with a controller, leaves, ids without one), both NavMeshes baked and the total area, the anchor check (100 / 100 / 10 m, handedness, worst anchor error, ok), people, cart, walker, the render pipeline, errors and warnings. It fails when there are errors |

Every method logs one `[CampusBatch]` line per step (and the scene builder its 11 `[CampusSim]` lines). In a batch
Editor started with `-executeMethod` naming a CampusBatch method, it ends the process with `EditorApplication.Exit`:
**0** done, **1** a step failed, **2** run BuildAll again. In any other Editor (one driven through `unity command`)
it never exits: a failure throws, so the command fails, and `CampusBatch.LastResult` holds a one-line summary.

One-shot batch runs, the Editor closed (the CLI adds `-batchmode`, `-quit` and `-projectPath` itself and refuses
them after `--`; `build-run-test.md` of the unity-cli skill). From the repo root:

```
unity run unity/CampusSim --log-file /tmp/campus-build.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll
# exit 2 the first time on a fresh project (URP was just switched on): run the same line again
unity run unity/CampusSim --log-file /tmp/campus-shots.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir /tmp/campus-shots
unity run unity/CampusSim --log-file /tmp/campus-report.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report -outDir /tmp/campus-shots
unity test unity/CampusSim --mode EditMode --output /tmp/campus-tests.xml
grep "\[CampusBatch\]\|\[CampusSim\]" /tmp/campus-build.log
```

Without the Unity CLI, the Editor binary itself:
`<Unity> -batchmode -quit -projectPath unity/CampusSim -logFile /tmp/campus-build.log -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll`.

A running Editor with `com.unity.pipeline` (add it once: `unity pipeline install --project-path unity/CampusSim`;
unity-pipeline skill, section 5). The URP switch reloads the scripts, so run `SetUpUrp` alone first and wait:

```
unity status --until-ready --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.SetUpUrp(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
unity status --until-ready --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.BuildAll(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --timeout 1800 --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.Screenshot(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.Report(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
```

In a running Editor the arguments of `Screenshot` and `Report` are the Editor's own command line, so they fall
back to their defaults (`unity/CampusSim/Screenshots/`). A failed eval exits 6 with the exception's message.

Checked: `-executeMethod` takes a static method in an Editor folder, and its arguments are read with
`System.Environment.GetCommandLineArgs` (Unity Manual 6000.3, "Unity Editor command line arguments reference";
the call itself is native, not in the C# reference); `EditorApplication.Exit(int)` in
`Editor/Mono/EditorApplication.bindings.cs`; the CLI's `unity run` forwarding and reserved flags in the unity-cli
skill's `references/build-run-test.md`; `script eval` and its `--timeout` in the unity-pipeline skill. Never run.

## Python

`people_count`, `people_speed`, `human_speed_mps`, `dynamic_objects_enabled` are plain ML-Agents float parameters:
`EnvironmentParametersChannel.set_float_parameter(name, value)` before `env.reset()`. `unity_bridge/` does not set
them yet (not changed here).

## Verified against source, and never run

"Source" is the cloned repository named, read on 10 Dec 2026: UnityCsReference tag 6000.3.30f1 (`1f5017e`; files
read through the partial clone), com.unity.ml-agents release/4.2.0 (`82ce499`), com.unity.inputsystem 1.20.1
(`a934411`), com.unity.ai.navigation 2.0.17, com.unity.cloud.gltfast main (`fdb5805`, after 6.19.0). The comment
above each call in the code names its file.

| Claim | How it was checked |
| --- | --- |
| Every C# file under `unity/` parses | Roslyn 4.8 (C# 9) with four define sets, and tree-sitter-c-sharp: 0 errors |
| The package binds: Runtime, Editor and Tests compile as the asmdefs split them (Runtime cannot see the Editor) | Roslyn, against stand-in assemblies written from the sources; four define sets (Input System + URP, legacy input, both inputs, none): 0 errors. Proves names and types only |
| Every stand-in member exists in the source | a script looked each of 381 members up in the file that declares its type: 370 found that way, the other 11 by hand (SessionState.GetString/SetString/EraseString in `Editor/Mono/EditorGUIUtility.bindings.cs`, `EditorSceneManager.SaveScene(Scene, string)` in `Editor/Mono/EditorSceneManager.cs`; Volume and VolumeProfile from the SRP Core 17.3 API reference). It checks that a member of that name is declared there; the signatures were read by hand at the call sites |
| The lawn law and its table | `LawnDragLaw` and `DiffDrive` compiled with Unity's own `Mathf` bodies (copied from `Runtime/Export/Math/Mathf.cs`) and run under .NET 8: every row of the table above, 22 checks pass |
| Doors open to the outside | numpy emulation of glTFast's conversion (translation (-x, y, z), rotation (x, -y, -z, w)) on `campus_buildings.glb` of 10 Dec 03:22: all 109 leaves open towards their swing side with the builder's sign, and that sign is minus the generator's own glTF sign for all 109 (the generator says Unity's mirror flips it); every leaf origin within 0.0001 m of its manifest hinge |
| The layer files pass the builder's rules | a script running `FindProblem`'s rules and the loader's checks on the files of 10 Dec: buildings (273 nodes, 76 doors) and props (111 nodes) pass: root node named right, `anchor_origin` at (0, 0, 0), every node in the GLB, no repeated names, no name shared with `campus.glb`, every group they hide or replace exists. Ground was not written yet |
| URP calls | the URP 17.3 and SRP Core 17.3 API reference on docs.unity3d.com (the package source could not be downloaded here): `UniversalRenderPipelineAsset.Create(ScriptableRendererData = null)`, `shadowDistance`, `shadowCascadeCount`, `mainLightShadowmapResolution`, `supportsHDR` (get; set), `supportsSoftShadows` (get only), `UniversalRendererData.postProcessData` (field), `Tonemapping.mode`, `TonemappingMode`, `VolumeProfile.Add<T>/TryGet<T>`, `VolumeParameter<T>.Override`, `Volume.isGlobal/sharedProfile/priority`, `UniversalAdditionalCameraData.renderPostProcessing`. Assembly names `Unity.RenderPipelines.Universal.Runtime` and `Unity.RenderPipelines.Core.Runtime`: glTFast's own asmdefs |
| `GraphicsSettings.defaultRenderPipeline`, `QualitySettings.renderPipeline`, `ForEach`, `GetRenderPipelineAssetAt` | UnityCsReference 6000.3 `GraphicsSettings.bindings.cs`, `GraphicsManagers.bindings.cs` |
| The cart's agent type is made the way the AI Navigation package makes one | its `Editor/NavigationWindow.cs` (2.0.17); `NavMesh.CreateSettings` in `Modules/AI/NavMesh/NavMesh.bindings.cs`; `Unsupported.GetSerializedAssetInterfaceSingleton` in `Editor/Mono/Unsupported.bindings.cs` |
| `Academy.IsInitialized`, `OnEnvironmentReset` (raised at the first step and every reset), `EnvironmentParameters.GetWithDefault` | ML-Agents 4.2.0 `Runtime/Academy.cs`, `Runtime/EnvironmentParameters.cs`; IndustryNav's parameter names in its `nav/harness/motion.py` and `env_setup.py` |

**NOT verified:** the serialized field names `m_SoftShadowsSupported` and `m_MainLightShadowsSupported` and the
path `Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset` (no URP source here; the
code falls back and says so); NUnit's attributes (from NUnit 3's documented shape, no source here); the body
proportions (from memory).

**Never run in Unity:** any compile; every `CampusBatch` method, its exit codes and its screenshots (whether
`Camera.Render()` into a RenderTexture gives URP's post-processing in a batch Editor is not checked); the layer import and how long it takes; every collider, physic material and
NavMesh bake; the cart's agent type; doors opening in Play mode (triggers, `MoveRotation`); people spawning,
walking, avoiding and stepping aside; the walk cycle's look; LawnDrag on the real campus colliders; the
walk-around camera; the URP switch, the reload and reimport, the Volume; every test. Simulation only.
