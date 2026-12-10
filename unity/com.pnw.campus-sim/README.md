# com.pnw.campus-sim

The PNW Hammond campus at 1:1 scale for Unity 6.3, and the delivery cart's ML-Agents bridge.
**Simulation only**: nothing in this package is measured on site, and no result from it says anything
about the real cart until it is checked on the real cart.

How the campus gets from Python into a scene, the frames, the menus and the tests:
[`docs/unity/campus-import.md`](../../docs/unity/campus-import.md). The project that uses this package is
[`unity/CampusSim/`](../CampusSim/).

## What is in it

| Folder | Assembly | What |
| --- | --- | --- |
| `Campus/` | (assets, git-ignored) | `campus.glb`, `campus_manifest.json`, `cart.json`, written by `python tools/unity_export.py`. Not in git: run the exporter after cloning. |
| `Runtime/Campus/` | `Pnw.CampusSim` | `CampusManifest` (the manifest as C# classes, and `CampusFrame`: campus east/north/up to Unity X/Y/Z), `CampusAnchors` (scale and axes measured from four empty nodes), `CampusSurface` (what a collider is: walk, lawn, road, curb, building ...). |
| `Runtime/Bridge/` | `Pnw.CampusSim` | The cart as an ML-Agents agent, its camera, drive and side channel. See `docs/unity/python-bridge.md`. |
| `Editor/` | `Pnw.CampusSim.Editor` | `PNW > Build Campus Scene`, `PNW > Campus Report` (`CampusSceneBuilder.cs`); the cart builder. |
| `Tests/EditMode/` | `Pnw.CampusSim.Tests.EditMode` | `CampusScaleTests`: scale, handedness, building sizes, hollow buildings, route length. |

## Dependencies

| Package | Version | Why |
| --- | --- | --- |
| `com.unity.ml-agents` | 4.2.0 | the bridge (`Unity.ML-Agents`; it brings `com.unity.ai.inference` 2.6.1, `Unity.InferenceEngine`) |
| `com.unity.cloud.gltfast` | 6.19.0 | imports `campus.glb` (its `ScriptedImporter` claims `.glb`) |
| `com.unity.ai.navigation` | 2.0.17 | `NavMeshSurface` and `NavMeshModifier` for the walk NavMesh (`Unity.AI.Navigation`) |
| built-in modules | 1.0.0 | `ai` (NavMesh), `jsonserialize` (the manifest), `physics` (colliders, raycasts) and `imageconversion`: glTFast decodes the PNG and JPEG textures inside `campus.glb` with it and drops them without it (glTFast `Runtime/Scripts/GltfImport.cs`, `#if UNITY_IMAGECONVERSION`) |
| `com.unity.inputsystem` | optional | keyboard driving in the bridge. When the project has it, the runtime assembly gets the define `PNW_CAMPUS_SIM_INPUT_SYSTEM` (a version define in `Pnw.CampusSim.asmdef`); without it the reference to `Unity.InputSystem` is skipped. |

Where each version was checked is in `docs/unity/campus-import.md`, "Verified against source or docs".
Unity 6.3 (6000.3) or later; ML-Agents' Python side needs Python 3.10 (3.10.1 to 3.10.12).

## A package cannot add layers or tags

Layers and tags live in the project's `ProjectSettings/TagManager.asset`. This package marks what a collider
is with a component, `CampusSurface`, instead: `CampusSurface.KindOf(hit)` after a raycast.

## Licence

Apache-2.0, as the rest of the repository. The campus data carries its own attribution (OpenStreetMap ODbL,
IndianaMap and USGS public data): `campus_manifest.json`, key `attribution`.
