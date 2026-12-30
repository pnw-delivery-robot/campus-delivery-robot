# com.pnw.campus-sim

The PNW Hammond campus at 1:1 scale for Unity 6.3, and the delivery cart's ML-Agents bridge.
**Simulation only**: nothing in this package is measured on site, and no result from it says anything
about the real cart until it is checked on the real cart.

How the campus gets from Python into a scene, the frames, the menus and the tests:
[`docs/unity/campus-import.md`](../../docs/unity/campus-import.md). The look layers, doors, people, lawn drag, the
walk-around camera and the URP menu: [`docs/unity/life.md`](../../docs/unity/life.md). The project that uses this package is
[`unity/CampusSim/`](../CampusSim/).

## What is in it

| Folder | Assembly | What |
| --- | --- | --- |
| `Campus/` | (assets, git-ignored) | `campus.glb`, `campus_manifest.json`, `cart.json`, written by `python tools/unity_export.py`; the look layers `campus_ground.glb`, `campus_buildings.glb`, `campus_props.glb`, `campus_landmarks.glb` with their `*_manifest.json` (`docs/unity/layers.md`). Not in git: run the generators after cloning. |
| `Runtime/Campus/` | `Pnw.CampusSim` | `CampusManifest` (the manifest as C# classes, and `CampusFrame`: campus east/north/up to Unity X/Y/Z), `CampusAnchors` (scale and axes measured from four empty nodes), `CampusSurface` (what a collider is: walk, lawn, road, curb, building, door, vehicle ...), `CampusLayerManifest` (the layer manifests), `CampusPhysicsMaterials` (the friction table, chosen not measured). |
| `Runtime/Life/` | `Pnw.CampusSim` | Everything that moves on the campus, and the lawn's drag on the cart. See `docs/unity/life.md`. |
| `Runtime/Bridge/` | `Pnw.CampusSim` | The cart as an ML-Agents agent, its camera, drive and side channel. See `docs/unity/python-bridge.md`. |
| `Editor/` | `Pnw.CampusSim.Editor` | `PNW > Build Campus Scene`, `PNW > Campus Report` (`CampusSceneBuilder.cs`, with `CampusLayerLoader`, `CampusDoorBuilder`, `CampusPhysicsMaterialAssets`, `CampusNavMeshAgents`); `PNW > Add Cart To Scene` (`CartBuilder.cs`); `PNW > Add Walk-Around Camera`; `PNW > Set Up URP` (`CampusUrpSetup.cs`); `CampusBatch.cs`: the same steps, screenshots and a JSON report for `-executeMethod` and the Unity CLI. |
| `Tests/EditMode/` | `Pnw.CampusSim.Tests.EditMode` | `CampusScaleTests`: scale, handedness, building sizes, hollow buildings, route length. `CampusLifeTests`: the lawn law, layer manifests, layers and doors in the built scene. The other files test the landmarks, the day, its rhythm and the interiors. |
| `Tests/PlayMode/` | `Pnw.CampusSim.Tests.PlayMode` | The cart and campus drives, people and traffic, and the render budget. Which ones fail: `docs/unity/README.md`. |

## Dependencies

| Package | Version | Why |
| --- | --- | --- |
| `com.unity.ml-agents` | 4.2.0 | the bridge (`Unity.ML-Agents`; it brings `com.unity.ai.inference` 2.6.1, `Unity.InferenceEngine`) |
| `com.unity.cloud.gltfast` | 6.19.0 | imports `campus.glb` (its `ScriptedImporter` claims `.glb`) |
| `com.unity.ai.navigation` | 2.0.17 | `NavMeshSurface` and `NavMeshModifier` for the walk NavMesh (`Unity.AI.Navigation`) |
| built-in modules | 1.0.0 | `ai` (NavMesh, people, the cart's obstacle), `animation` (the layer loader turns off the Animator glTFast adds), `audio` (the walk-around camera's AudioListener), `imgui` (its help line), `jsonserialize` (the manifests), `physics` (colliders, raycasts) and `imageconversion`: glTFast decodes the PNG and JPEG textures inside `campus.glb` with it and drops them without it (glTFast `Runtime/Scripts/GltfImport.cs`, `#if UNITY_IMAGECONVERSION`) |
| `com.unity.inputsystem` | optional | keyboard driving in the bridge and the walk-around camera. When the project has it, the runtime assembly gets the define `PNW_CAMPUS_SIM_INPUT_SYSTEM` (a version define in `Pnw.CampusSim.asmdef`); without it the reference to `Unity.InputSystem` is skipped. |
| `com.unity.render-pipelines.universal` | optional (17.3.0 in `unity/CampusSim`) | `PNW > Set Up URP` and the scene's tonemapping Volume. When the project has it, the Editor assembly gets `PNW_CAMPUS_SIM_URP` (a version define in `Pnw.CampusSim.Editor.asmdef`, which references `Unity.RenderPipelines.Core.Runtime` and `Unity.RenderPipelines.Universal.Runtime`, skipped when absent). |

Where each version was checked is in `docs/unity/campus-import.md`, "What is verified and what never ran".
Unity 6.3 (6000.3) or later; ML-Agents' Python side needs Python 3.10 (3.10.1 to 3.10.12).

## A package cannot add layers or tags

Layers and tags live in the project's `ProjectSettings/TagManager.asset`. This package marks what a collider
is with a component, `CampusSurface`, instead: `CampusSurface.KindOf(hit)` after a raycast.

## Licence

Apache-2.0, as the rest of the repository. The campus data carries its own attribution (OpenStreetMap ODbL,
IndianaMap and USGS public data): `campus_manifest.json`, key `attribution`.
