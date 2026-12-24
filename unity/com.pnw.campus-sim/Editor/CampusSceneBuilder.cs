// SPDX-License-Identifier: Apache-2.0
//
// PNW > Build Campus Scene: turns Campus/campus.glb and Campus/campus_manifest.json (written by
// tools/unity_export.py) into Assets/Scenes/PnwHammondCampus.unity at exactly 1:1 scale, with the look layers
// (campus_ground.glb, campus_buildings.glb, campus_props.glb, campus_landmarks.glb and their manifests, docs/unity/layers.md) on top
// when they are there (and the optional, private campus_interiors.glb when a team member has put it there: D-026, D-027), physic materials on every collider, a DoorController per door, and two NavMeshes (people
// on the walks; the cart on walks and roads).
// PNW > Campus Report: prints what the open campus scene contains and how big it measures.
//
// Since 10 Dec 2026 (second pass, docs/unity/life.md): steps 6 (layers, Editor/CampusLayerLoader.cs), 7 (doors,
// Editor/CampusDoorBuilder.cs), physic materials (Editor/CampusPhysicsMaterialAssets.cs, the table in
// Runtime/Campus/CampusPhysicsMaterials.cs), the URP Volume (Editor/CampusUrpSetup.cs) and the cart's NavMesh
// (Editor/CampusNavMeshAgents.cs). Never run in Unity either.
//
// NEVER COMPILED OR RUN IN UNITY (written 9 Dec, reviewed 10 Dec 2026): see docs/unity/campus-import.md
// for what was checked against source and what was not. Every step logs one "[CampusSim]" line and
// any failed check stops the build with a CampusBuildException that says what to do.
//
// The .glb is read through the AssetDatabase only; this file calls no glTFast API and would work with
// another importer, because orientation and scale are measured from the anchors, never assumed. What
// glTFast does with campus.glb, read in com.unity.cloud.gltfast (main at fdb5805, after 6.19.0):
//  * Editor/Scripts/GltfImporter.cs: [ScriptedImporter(1, new[] { "gltf", "glb" })], so a .glb in this
//    package imports as a model the moment the package is in a project. The importer sets
//    NodeNameMethod = OriginalUnique and keeps InstantiationSettings' default SceneObjectCreation
//    (WhenMultipleRootNodes, Runtime/Scripts/InstantiationSettings.cs). The file's one scene has one
//    root node, PnwHammondCampus, so ImportScene makes that node's GameObject the main object: the
//    prefab loaded below is PnwHammondCampus with the groups Anchors, Ground, ... under it.
//  * Runtime/Scripts/GltfImport.cs CreateUniqueNames / GetUniqueNodeName: names are made unique among
//    siblings only (a "_0" suffix on a repeat); the exporter writes no repeats. CreateHierarchy makes a
//    GameObject for every node, meshes or not, so the four empty anchor nodes survive.
//  * Runtime/Scripts/NodeExtension.cs GetTransform: translation (-x, y, z), rotation (x, -y, -z, w).
//    Runtime/Scripts/Jobs.cs ConvertVector3FloatToFloatInterleavedJob: vertex x *= -1; the triangle
//    index jobs swap the 2nd and 3rd index (byte3.cs GltfToUnityTriangleIndices), so faces keep their
//    outward side. glTF X is the axis that flips; the exporter writes glTF X = minus east, so Unity X
//    is east.
//  * Runtime/Scripts/MeshGenerator.cs: a new Mesh, never UploadMeshData(true), so the meshes stay
//    readable; bounds come from the POSITION accessor's min/max (Schema/Accessor.cs TryGetBounds).
//
// Unity APIs used here, each found with this signature in UnityCsReference tag 6000.3.30f1:
//   Editor/Mono/EditorSceneManager.bindings.cs   NewScene(NewSceneSetup, NewSceneMode)
//   Editor/Mono/EditorSceneManager.cs            SaveCurrentModifiedScenesIfUserWantsTo(), SaveScene(Scene, string)
//   Editor/Mono/EditorApplication.bindings.cs    isPlayingOrWillChangePlaymode
//   Editor/Mono/EditorUtility(.bindings).cs      DisplayDialog, DisplayProgressBar, ClearProgressBar, SetDirty
//   Editor/Mono/GameObjectUtility.bindings.cs    SetStaticEditorFlags(GameObject, StaticEditorFlags)
//   Editor/Mono/AssetPipeline/AssetImporter.bindings.cs   AssetImporter.GetAtPath(string)
//   Modules/AssetDatabase/Editor/ScriptBindings/AssetDatabase.bindings.cs   LoadAssetAtPath<T>,
//       LoadMainAssetAtPath, CreateAsset, DeleteAsset, SaveAssets, IsValidFolder, CreateFolder
//   Modules/Physics/ScriptBindings/Physics.bindings.cs   Raycast(origin, dir, out hit, dist, mask, trigger),
//       SyncTransforms(), AllLayers; MeshCollider.bindings.cs   convex, sharedMesh
//   Modules/AI/NavMesh/NavMesh.bindings.cs       GetAreaFromName, GetSettingsByID, GetSettingsNameFromID,
//       CalculateTriangulation, SamplePosition(pos, out hit, dist, areaMask), AllAreas
//   Modules/AI/Public/NavMeshBindingTypes.bindings.cs   NavMeshCollectGeometry.PhysicsColliders
//   Runtime/Export/Graphics/GraphicsManagers.bindings.cs   RenderSettings.sun, ambientMode, ambient*Color
//   Runtime/Export/Graphics/GraphicsSettings.bindings.cs   currentRenderPipeline
//   Runtime/Export/Graphics/GraphicsEnums.cs     UnityEngine.Rendering.AmbientMode.Trilight
//   Runtime/Export/Graphics/Mesh.cs              GetIndexCount(int) (returns uint)
// and in com.unity.ai.navigation 2.0.17: Runtime/NavMeshSurface.cs (collectObjects, useGeometry,
// defaultArea, agentTypeID, BuildNavMesh, navMeshData; [ExecuteAlways]), Runtime/NavMeshModifier.cs
// (overrideArea, area, ignoreFromBuild, applyToChildren), Editor/NavMeshAssetManager.cs (how the
// package's own Bake button saves the data as an asset).

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    /// <summary>A check failed while building the campus scene. The message says what to do.</summary>
    public sealed class CampusBuildException : Exception
    {
        public CampusBuildException(string message) : base(message)
        {
        }
    }

    public static class CampusSceneBuilder
    {
        public const string PackageName = "com.pnw.campus-sim";
        public const string PackageRoot = "Packages/" + PackageName;
        public const string GlbPath = PackageRoot + "/Campus/campus.glb";
        public const string ManifestPath = PackageRoot + "/Campus/campus_manifest.json";

        public const string SceneFolder = "Assets/Scenes";
        public const string SceneName = "PnwHammondCampus";
        public const string ScenePath = SceneFolder + "/" + SceneName + ".unity";

        /// <summary>Where the baked NavMesh is saved: the folder the AI Navigation package itself
        /// uses for a scene's NavMesh (a folder named after the scene, beside it).</summary>
        public const string NavMeshFolder = SceneFolder + "/" + SceneName;
        public const string NavMeshAssetPath = NavMeshFolder + "/NavMesh-" + NavMeshObjectName + ".asset";

        public const string RootName = "PnwHammondCampus";
        public const string SunName = "Sun";
        public const string NavMeshObjectName = "CampusNavMesh";
        public const string CartSpawnName = "CartSpawn";
        public const string PeopleObjectName = "CampusPeople";

        /// <summary>Anchor distances and positions must be right within this: 1 mm.</summary>
        public const float AnchorToleranceMetres = 0.001f;

        /// <summary>A measured misalignment smaller than this is not corrected (it moves a point
        /// 100 m away by under 0.2 mm).</summary>
        const float MinTurnDegrees = 1e-4f;

        // Where the sun stands. About one hour after solar noon at the equinox at 41.58 N (Hammond):
        // compass bearing 200 degrees (south-south-west), 46 degrees above the horizon. A plain
        // daytime default, not a measured lighting condition.
        const float SunAzimuthDegrees = 200f;
        const float SunElevationDegrees = 46f;

        /// <summary>The clock time the sun is put at (CampusSun): ten in the morning, early in the fall term,
        /// about 124 degrees (south-east) and 35 degrees up. It does not move while the clock runs.</summary>
        public const float SunClockHour = 10f;

        // The route's first segments can be shorter than the cart; the spawn faces the first
        // waypoint that is at least this far from the start on the ground plan.
        const float SpawnHeadingMinMetres = 0.25f;

        // "Static" in the Inspector minus three flags (UnityCsReference 6000.3 Editor/Mono/StaticEditorFlags.cs):
        // NavigationStatic and OffMeshLinkGeneration are obsolete there (the NavMesh is built from
        // NavMeshModifier marks instead), and ContributeGI is left off because glTFast imports no
        // lightmap UVs (Editor/Scripts/EditorImportSettings.cs, generateSecondaryUVSet is false by
        // default) and the scene's light needs no bake. Set it by hand before baking lighting.
        // BatchingStatic is left off too (18 Dec): the GPU Resident Drawer (CampusUrpSetup) draws every renderer of
        // the same mesh and material as one instanced draw, and skips renderers static batching has merged; with
        // it, 1.1 to 3.7 ms less a render than static batching at the same views (docs/unity/life.md, Performance).
        internal const StaticEditorFlags CampusStaticFlags =
            StaticEditorFlags.OccluderStatic
            | StaticEditorFlags.OccludeeStatic
            | StaticEditorFlags.ReflectionProbeStatic;

        const string LogPrefix = "[CampusSim] ";
        const int StepCount = 12;

        /// <summary>Where the cart's NavMesh is saved, beside the people's.</summary>
        public const string CartNavMeshObjectName = "CampusNavMeshCart";
        public const string CartNavMeshAssetPath = NavMeshFolder + "/NavMesh-" + CartNavMeshObjectName + ".asset";

        // ------------------------------------------------------------------ menus

        [MenuItem("PNW/Build Campus Scene", false, 10)]
        static void BuildFromMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
            {
                Debug.Log(LogPrefix + "Build Campus Scene cancelled: the open scene has unsaved changes.");
                return;
            }

            try
            {
                Build();
            }
            catch (CampusBuildException e)
            {
                Debug.LogError(LogPrefix + "BUILD FAILED, scene not saved. " + e.Message);
                if (!Application.isBatchMode)
                {
                    EditorUtility.DisplayDialog("Build Campus Scene failed", e.Message, "OK");
                }
            }
            finally
            {
                EditorUtility.ClearProgressBar();
            }
        }

        [MenuItem("PNW/Campus Report", false, 11)]
        static void ReportFromMenu()
        {
            try
            {
                Debug.Log(Report());
            }
            catch (CampusBuildException e)
            {
                Debug.LogError(LogPrefix + "REPORT FAILED. " + e.Message);
            }
        }

        // ------------------------------------------------------------------ build

        /// <summary>
        /// Builds and saves the campus scene. Throws <see cref="CampusBuildException"/> at the first
        /// failed check, leaving the half-built scene open and unsaved so it can be looked at.
        /// Discards unsaved changes in the open scene: the menu asks first, a script must not need to.
        /// </summary>
        /// <remarks>
        /// From a shell: <c>Unity -batchmode -quit -projectPath &lt;project&gt; -executeMethod
        /// Pnw.CampusSim.Editor.CampusSceneBuilder.Build</c>. An exception makes that run exit non-zero.
        /// </remarks>
        public static void Build()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                throw new CampusBuildException("Leave Play mode first: a scene cannot be built or saved while playing.");
            }

            // 1. The manifest.
            StepClock.Restart();
            CampusManifest manifest = LoadManifest();
            Step(1, "manifest: schema " + manifest.schema + ", units " + manifest.units + ", "
                + manifest.NodeCount + " nodes, " + manifest.BuildingCount + " buildings, generated "
                + Text(manifest.generated) + " by " + Text(manifest.generator) + " at commit " + Text(manifest.source_commit));

            // 2. The imported model.
            GameObject prefab = LoadCampusPrefab();
            AssetImporter importer = AssetImporter.GetAtPath(GlbPath);
            Step(2, "model: " + GlbPath + " imported by " + (importer == null ? "?" : importer.GetType().FullName)
                + ", root object \"" + prefab.name + "\"");

            // 3. A new scene with one copy of the model in it.
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            GameObject campus = Object.Instantiate(prefab);
            campus.name = RootName;
            campus.SetActive(true);
            Step(3, "scene: new empty scene, campus instantiated with "
                + campus.GetComponentsInChildren<Transform>(true).Length + " objects");

            // 4. Orientation and scale, measured.
            CampusAxesMeasurement axes = AlignAndCheckAnchors(campus, manifest);
            Step(4, "anchors: east " + F(axes.eastMetres, 4) + " m, north " + F(axes.northMetres, 4) + " m, up "
                + F(axes.upMetres, 4) + " m (want " + F(CampusAnchors.EastMetres, 3) + ", " + F(CampusAnchors.NorthMetres, 3)
                + ", " + F(CampusAnchors.UpMetres, 3) + " within " + F(AnchorToleranceMetres, 3) + "); east is +X, north is +Z, "
                + "up is +Y; worst anchor " + F(axes.MaxPositionErrorMetres * 1000f, 3) + " mm from its place; not mirrored");

            // 5. Colliders, hidden renderers, surface marks, physic materials, static flags.
            Dictionary<CampusSurfaceKind, PhysicsMaterial> materials = CampusPhysicsMaterialAssets.Ensure();
            NodeStats nodes = ApplyManifestNodes(campus, manifest, materials);
            Physics.SyncTransforms();
            Step(5, "nodes: " + nodes.nodes + " manifest nodes on " + nodes.objects + " mesh objects; "
                + nodes.colliders + " MeshColliders (" + nodes.colliderTriangles.ToString("N0", CultureInfo.InvariantCulture)
                + " triangles), " + nodes.withMaterial + " with a campus physic material (" + CampusPhysicsMaterialAssets.Folder + ", "
                + CampusPhysicsMaterials.Provenance + "); " + nodes.shown + " renderers shown, " + nodes.hidden
                + " hidden; all marked CampusSurface and static"
                + (nodes.unlisted > 0 ? "; " + nodes.unlisted + " meshes not in the manifest were left as imported" : ""));

            // 6. The look layers on top of the truth layer.
            List<CampusLayerResult> layers = CampusLayerLoader.LoadAll(campus, materials);
            Physics.SyncTransforms();
            Step(6, "layers: " + DescribeLayers(layers));

            // 7. Doors that open.
            CampusDoorBuilder.DoorStats doors = CampusDoorBuilder.Build(FindLayer(layers, CampusLayerManifest.Buildings), manifest);
            Physics.SyncTransforms();
            Step(7, "doors: " + doors.doors + " DoorController(s) with " + doors.leaves + " leaves; outside told by the manifest's normal for "
                + doors.sideFromManifest + ", by the footprint for "
                + doors.sideFromFootprint + ", by a truth-layer door for " + doors.sideFromTruthDoor + ", guessed for " + doors.sideGuessed
                + (doors.replacedByLandmark > 0 ? "; " + doors.replacedByLandmark + " door(s) left out, a landmark stands in for their building" : "")
                + "; " + doors.hingeMismatches + " leaf origin(s) more than " + F(CampusDoorBuilder.HingeTolerance, 2) + " m from the manifest's hinge"
                + (doors.doors == 0 ? " (no buildings layer, or it lists no doors: the truth layer's door openings stay open holes)" : ""));
            for (int i = 0; i < doors.warnings.Count; i++)
            {
                Debug.LogWarning(LogPrefix + "doors: " + doors.warnings[i]);
            }

            // 7a. Doors the landmarks layer lists itself (its doors key; empty so far, so a landmark's doors are shut panes).
            CampusLayerResult landmarkLayer = FindLayer(layers, CampusLayerManifest.Landmarks);
            if (landmarkLayer != null && landmarkLayer.loaded && landmarkLayer.manifest.DoorCount > 0)
            {
                CampusDoorBuilder.DoorStats own = CampusDoorBuilder.Build(landmarkLayer, manifest);
                Physics.SyncTransforms();
                Debug.Log(LogPrefix + "landmark doors: " + own.doors + " DoorController(s) with " + own.leaves + " leaves");
                for (int i = 0; i < own.warnings.Count; i++)
                {
                    Debug.LogWarning(LogPrefix + "landmark doors: " + own.warnings[i]);
                }
            }

            // 7b. The optional interiors layer's own doors (none in a public build).
            CampusLayerResult interiors = FindLayer(layers, CampusLayerManifest.Interiors);
            if (interiors != null && interiors.loaded)
            {
                CampusDoorBuilder.DoorStats inner = CampusDoorBuilder.Build(interiors, manifest, true);
                Physics.SyncTransforms();
                Debug.Log(LogPrefix + "interiors: " + interiors.interiors.Describe() + "; " + inner.doors + " interior DoorController(s) with "
                    + inner.leaves + " leaves");
                for (int i = 0; i < inner.warnings.Count; i++)
                {
                    Debug.LogWarning(LogPrefix + "interior doors: " + inner.warnings[i]);
                }
            }
            else if (interiors == null || !interiors.present)
            {
                // A build without interiors leaves no glass or light material of an earlier build behind.
                CampusInteriorsBuilder.DeleteSavedMaterials();
            }

            // 8. Light, and URP's Volume when PNW > Set Up URP has been run.
            AddLighting();
            string volume = CampusUrpSetup.AddSceneVolume();
            RenderPipelineAsset activePipeline = GraphicsSettings.currentRenderPipeline;
            float sunBearing, sunElevation;
            SunNow(out sunBearing, out sunElevation);
            Step(8, "light: directional \"" + SunName + "\" from compass bearing " + F(sunBearing, 0) + " deg at "
                + F(sunElevation, 0) + " deg elevation (" + F(SunClockHour, 1) + " h on the clock, CampusSun), soft shadows; three-colour ambient (no bake needed); render "
                + "pipeline: " + (activePipeline == null ? "Built-in (no pipeline asset assigned; PNW > Set Up URP switches)" : activePipeline.GetType().Name)
                + (volume != null ? "; " + volume : ""));

            // 9. Where the cart starts.
            Transform spawn = PlaceCartSpawn(manifest);
            Step(9, "spawn: \"" + CartSpawnName + "\" at " + V(spawn.position) + " (east " + F(spawn.position.x, 3)
                + ", north " + F(spawn.position.z, 3) + ", up " + F(spawn.position.y, 3) + "), facing Unity yaw "
                + F(spawn.eulerAngles.y, 1) + " deg (0 = north, 90 = east); " + DescribeGroundUnder(spawn.position));

            // 10. NavMeshes: people on the walks, the cart on walks and roads.
            NavMeshStats nav = BakeNavMesh(scene, manifest);

            // People who walk the walks in Play mode (Runtime/Life/Pedestrians.cs): 12 unless Python sends people_count.
            GameObject people = new GameObject(PeopleObjectName);
            people.AddComponent<Pedestrians>();
            Step(10, "navmesh (people): " + nav.areaSquareMetres.ToString("N1", CultureInfo.InvariantCulture) + " m2 on "
                + nav.walkObjects + " walk surfaces, " + nav.obstacleObjects + " objects cut out as obstacles; agent type \""
                + nav.agentName + "\" radius " + F(nav.agentRadius, 2) + " m, height " + F(nav.agentHeight, 2) + " m, step "
                + F(nav.agentClimb, 2) + " m; " + nav.routeWaypointsOnMesh + " of " + nav.routeWaypoints
                + " route waypoints within 0.5 m of it; saved to " + NavMeshAssetPath + ". Navmesh (cart): "
                + nav.cartAreaSquareMetres.ToString("N1", CultureInfo.InvariantCulture) + " m2 on " + nav.walkObjects + " walk and "
                + nav.roadObjects + " road surfaces, " + nav.curbObjects + " curb objects cut out; agent type \"" + CampusNavMeshAgents.CartAgentName
                + "\" (id " + nav.cartAgentTypeId + (nav.cartAgentCreated ? ", made now: commit ProjectSettings/NavMeshAreas.asset" : "") + ") radius "
                + F(nav.cartRadius, 2) + " m, height " + F(nav.cartHeight, 2) + " m, step " + F(CampusNavMeshAgents.CartStepHeight, 2)
                + " m; " + nav.routeWaypointsOnCartMesh + " of " + nav.routeWaypoints + " route waypoints within 0.5 m of it; saved to "
                + CartNavMeshAssetPath + ". People: \"" + PeopleObjectName + "\" (Pedestrians) spawns them in Play mode.");

            // 11. Life and looks: clock, streets and walkway graph, sky and haze, tree crowns, backdrop, cars.
            CampusLifeBuilder.Stats life = CampusLifeBuilder.Build(campus, manifest, layers);
            Step(11, "life: " + life.Describe());
            for (int i = 0; i < life.warnings.Count; i++)
            {
                Debug.LogWarning(LogPrefix + "life: " + life.warnings[i]);
            }

            // 12. Save.
            EnsureFolder(SceneFolder);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
            {
                throw new CampusBuildException("Unity did not save the scene to " + ScenePath
                    + ". Is the file locked or the folder read-only?");
            }

            AssetDatabase.SaveAssets();
            Step(12, "saved: " + ScenePath + ". Simulation only. Now run PNW > Campus Report and the EditMode tests "
                + "(Window > General > Test Runner, assembly Pnw.CampusSim.Tests.EditMode).");
        }

        // ------------------------------------------------------------------ loading

        /// <summary>Reads and checks Campus/campus_manifest.json from the package.</summary>
        public static CampusManifest LoadManifest()
        {
            TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(ManifestPath);
            if (text == null)
            {
                throw new CampusBuildException("No manifest at " + ManifestPath + ". Run `python tools/unity_export.py` in the "
                    + "repo (it writes campus.glb, campus_manifest.json and cart.json into unity/" + PackageName
                    + "/Campus/), make sure this project's Packages/manifest.json points at that package folder, then "
                    + "let Unity re-import (click into the Editor window).");
            }

            string error;
            CampusManifest manifest = CampusManifest.FromJson(text.text, out error);
            if (manifest == null)
            {
                throw new CampusBuildException(ManifestPath + " cannot be used: " + error + ". Re-run `python tools/unity_export.py`; "
                    + "if it still fails, the exporter and this package disagree about the manifest format.");
            }

            return manifest;
        }

        static GameObject LoadCampusPrefab()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(GlbPath);
            if (prefab != null)
            {
                return prefab;
            }

            AssetImporter importer = AssetImporter.GetAtPath(GlbPath);
            if (importer == null)
            {
                throw new CampusBuildException("No model at " + GlbPath + ". Run `python tools/unity_export.py` in the repo, "
                    + "then let Unity re-import (click into the Editor window).");
            }

            throw new CampusBuildException(GlbPath + " exists but did not import as a model (its importer is "
                + importer.GetType().FullName + "). The glTFast package (com.unity.cloud.gltfast) imports .glb files: check "
                + "that it is installed (Window > Package Management > Package Manager), then select campus.glb in the "
                + "Project window and read the errors in its Inspector.");
        }

        // ------------------------------------------------------------------ anchors

        static CampusAxesMeasurement AlignAndCheckAnchors(GameObject campus, CampusManifest manifest)
        {
            CampusAnchors anchors = campus.GetComponent<CampusAnchors>();
            if (anchors == null)
            {
                anchors = campus.AddComponent<CampusAnchors>();
            }

            string missing;
            if (!anchors.Bind(out missing))
            {
                throw new CampusBuildException("campus.glb has no node named \"" + missing + "\". The four anchors ("
                    + CampusAnchors.OriginName + ", " + CampusAnchors.EastName + ", " + CampusAnchors.NorthName + ", "
                    + CampusAnchors.UpName + ") are how scale and orientation are proved; without them nothing is built. "
                    + "Re-run `python tools/unity_export.py`.");
            }

            CampusAxesMeasurement imported = anchors.Measure();
            Debug.Log(LogPrefix + "anchors as imported: " + imported);

            if (imported.eastMetres < 0.001f || imported.northMetres < 0.001f || imported.upMetres < 0.001f)
            {
                throw new CampusBuildException("The anchors sit on top of each other (" + imported + "). The importer "
                    + "dropped the node positions, or the exporter wrote them all at zero.");
            }

            if (Mathf.Abs(imported.handedness) < 0.999f)
            {
                throw new CampusBuildException("The east, north and up anchors are not at right angles (" + imported
                    + "). The export is skewed; no rotation fixes that. Re-run `python tools/unity_export.py`.");
            }

            if (imported.IsMirrored)
            {
                throw new CampusBuildException("The imported campus is a mirror image: Cross(east, up) points south "
                    + "(handedness " + F(imported.handedness, 4) + "). A rotation cannot fix a mirror image. glTF is "
                    + "right-handed and Unity left-handed, so an importer must flip one axis; glTFast flips X "
                    + "(Runtime/Scripts/NodeExtension.cs). Check which importer handled " + GlbPath + " (select it, "
                    + "look at the Inspector header) and that the exporter wrote X = minus east.");
            }

            // Turn north onto +Z and up onto +Y, then put anchor_origin on the world origin. With
            // glTFast and a file written to the contract this is the identity and changes nothing.
            // A turn below MinTurnDegrees is float noise from LookRotation and is not applied, so the
            // root keeps an exact identity rotation (the tests read world boxes off it).
            Transform root = campus.transform;
            Quaternion fix = CampusAnchors.AlignmentRotation(imported);
            bool turn = RotationAngleDegrees(fix) > MinTurnDegrees;
            if (turn)
            {
                root.rotation = fix * root.rotation;
            }

            Vector3 shift = -anchors.Origin.position;
            bool move = shift.sqrMagnitude > 0f;
            if (move)
            {
                root.position = root.position + shift;
            }

            if (turn || move)
            {
                Debug.Log(LogPrefix + "anchors: root turned by " + F(RotationAngleDegrees(fix), 5) + " deg and moved by "
                    + V(shift) + " so that east is +X, north is +Z and anchor_origin is at the world origin");
            }

            CampusAxesMeasurement aligned = anchors.Measure();
            if (aligned.MaxDistanceErrorMetres > AnchorToleranceMetres)
            {
                throw new CampusBuildException("SCALE IS WRONG. Measured east " + F(aligned.eastMetres, 4) + " m (want "
                    + F(CampusAnchors.EastMetres, 3) + "), north " + F(aligned.northMetres, 4) + " m (want "
                    + F(CampusAnchors.NorthMetres, 3) + "), up " + F(aligned.upMetres, 4) + " m (want "
                    + F(CampusAnchors.UpMetres, 3) + "); allowed error " + F(AnchorToleranceMetres, 3) + " m. A ratio of "
                    + F(aligned.eastMetres / CampusAnchors.EastMetres, 6) + " means a scale factor crept in: look for a "
                    + "scale on a parent object, on the glTF nodes, or in the import settings of campus.glb.");
            }

            if (aligned.IsMirrored || aligned.MaxPositionErrorMetres > AnchorToleranceMetres)
            {
                throw new CampusBuildException("ORIENTATION IS WRONG after alignment: " + aligned + ". Expected "
                    + CampusAnchors.EastName + " at (100, 0, 0), " + CampusAnchors.NorthName + " at (0, 0, 100), "
                    + CampusAnchors.UpName + " at (0, 10, 0) and " + CampusAnchors.OriginName + " at (0, 0, 0), each within "
                    + F(AnchorToleranceMetres, 3) + " m.");
            }

            // The manifest lists the anchors too: the two files must agree with each other.
            for (int i = 0; i < manifest.anchors.Length; i++)
            {
                CampusAnchorEntry entry = manifest.anchors[i];
                if (entry == null || string.IsNullOrEmpty(entry.name))
                {
                    continue;
                }

                Transform node = CampusAnchors.FindDeep(root, entry.name);
                if (node == null)
                {
                    throw new CampusBuildException("The manifest lists anchor \"" + entry.name + "\" but campus.glb has no "
                        + "such node: the two files are not from the same export.");
                }

                float off = Vector3.Distance(node.position, entry.ToUnity());
                if (off > AnchorToleranceMetres)
                {
                    throw new CampusBuildException("Anchor \"" + entry.name + "\" is at " + V(node.position) + " in the scene "
                        + "but the manifest puts it at " + V(entry.ToUnity()) + " (east " + F(entry.e, 3) + ", north "
                        + F(entry.n, 3) + ", up " + F(entry.u, 3) + "): " + F(off, 4) + " m apart. The two files are not "
                        + "from the same export.");
                }
            }

            return aligned;
        }

        /// <summary>The angle of a rotation in degrees, exact for small angles too
        /// (Quaternion.Angle returns 0 for anything under about 0.16 degrees).</summary>
        static float RotationAngleDegrees(Quaternion q)
        {
            double vector = Math.Sqrt((double)q.x * q.x + (double)q.y * q.y + (double)q.z * q.z);
            return (float)(2.0 * Math.Atan2(vector, Math.Abs((double)q.w)) * 180.0 / Math.PI);
        }

        // ------------------------------------------------------------------ nodes

        struct NodeStats
        {
            public int nodes;
            public int objects;
            public int colliders;
            public int withMaterial;
            public long colliderTriangles;
            public int shown;
            public int hidden;
            public int unlisted;
        }

        static NodeStats ApplyManifestNodes(GameObject campus, CampusManifest manifest, Dictionary<CampusSurfaceKind, PhysicsMaterial> materials)
        {
            NodeStats stats = new NodeStats();
            List<string> problems = new List<string>();

            // Every object below the root, by name. glTFast keeps node names and only renames
            // siblings that share one (GltfImport.cs, GetUniqueNodeName), and the exporter promises
            // unique mesh node names, so a name finds exactly one object.
            Dictionary<string, Transform> byName = new Dictionary<string, Transform>(StringComparer.Ordinal);
            HashSet<string> repeated = new HashSet<string>(StringComparer.Ordinal);
            Transform[] all = campus.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                if (byName.ContainsKey(all[i].name))
                {
                    repeated.Add(all[i].name);
                }
                else
                {
                    byName.Add(all[i].name, all[i]);
                }
            }

            HashSet<string> manifestNames = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < manifest.nodes.Length; i++)
            {
                if (!manifestNames.Add(manifest.nodes[i].name))
                {
                    problems.Add("\"" + manifest.nodes[i].name + "\" is listed twice in the manifest");
                }
            }

            List<MeshFilter> targets = new List<MeshFilter>();
            for (int i = 0; i < manifest.nodes.Length; i++)
            {
                CampusNodeEntry node = manifest.nodes[i];

                Transform found;
                if (!byName.TryGetValue(node.name, out found))
                {
                    problems.Add("\"" + node.name + "\" is in the manifest but not in campus.glb");
                    continue;
                }

                if (repeated.Contains(node.name))
                {
                    problems.Add("\"" + node.name + "\" names more than one object in campus.glb");
                    continue;
                }

                bool wantsCollider;
                if (node.collider == CampusNodeEntry.ColliderMesh)
                {
                    wantsCollider = true;
                }
                else if (node.collider == CampusNodeEntry.ColliderNone)
                {
                    wantsCollider = false;
                }
                else
                {
                    problems.Add("\"" + node.name + "\" has collider \"" + node.collider + "\"; this code knows \"mesh\" and \"none\"");
                    continue;
                }

                CollectMeshObjects(found, manifestNames, targets);
                if (targets.Count == 0)
                {
                    problems.Add("\"" + node.name + "\" has no mesh in campus.glb");
                    continue;
                }

                stats.nodes++;
                for (int k = 0; k < targets.Count; k++)
                {
                    ApplyNode(targets[k], node, wantsCollider, materials, ref stats, problems);
                }
            }

            if (problems.Count > 0)
            {
                throw new CampusBuildException(problems.Count + " manifest node(s) do not match campus.glb: "
                    + JoinFirst(problems, 8) + ". The two files must come from the same run of tools/unity_export.py.");
            }

            // Meshes the manifest does not mention are left exactly as imported and reported.
            List<string> unlisted = new List<string>();
            MeshFilter[] filters = campus.GetComponentsInChildren<MeshFilter>(true);
            for (int i = 0; i < filters.Length; i++)
            {
                if (filters[i].GetComponent<CampusSurface>() == null)
                {
                    unlisted.Add("\"" + filters[i].name + "\"");
                }
            }

            stats.unlisted = unlisted.Count;
            if (unlisted.Count > 0)
            {
                Debug.LogWarning(LogPrefix + unlisted.Count + " mesh object(s) in campus.glb are not in the manifest: "
                    + JoinFirst(unlisted, 8) + ". They are drawn but have no collider and no CampusSurface.");
            }

            return stats;
        }

        /// <summary>
        /// The mesh objects that belong to one glTF node: the node's own object, plus the extra
        /// children glTFast creates when a glTF mesh does not fit in one Unity mesh
        /// (GameObjectInstantiator.cs: "Use Node GameObject for first Primitive", a child otherwise).
        /// </summary>
        internal static void CollectMeshObjects(Transform node, HashSet<string> manifestNames, List<MeshFilter> into)
        {
            into.Clear();
            MeshFilter own = node.GetComponent<MeshFilter>();
            if (own != null)
            {
                into.Add(own);
            }

            for (int i = 0; i < node.childCount; i++)
            {
                Transform child = node.GetChild(i);
                if (manifestNames.Contains(child.name))
                {
                    continue;
                }

                MeshFilter extra = child.GetComponent<MeshFilter>();
                if (extra != null)
                {
                    into.Add(extra);
                }
            }
        }

        static void ApplyNode(MeshFilter filter, CampusNodeEntry node, bool wantsCollider, Dictionary<CampusSurfaceKind, PhysicsMaterial> materials,
            ref NodeStats stats, List<string> problems)
        {
            GameObject go = filter.gameObject;
            Mesh mesh = filter.sharedMesh;
            if (mesh == null)
            {
                problems.Add("\"" + node.name + "\" has a MeshFilter with no mesh");
                return;
            }

            stats.objects++;

            CampusSurface mark = go.GetComponent<CampusSurface>();
            if (mark == null)
            {
                mark = go.AddComponent<CampusSurface>();
            }

            mark.Set(node.name, node.category, node.surface);
            if (mark.Kind == CampusSurfaceKind.Unknown)
            {
                Debug.LogWarning(LogPrefix + "\"" + node.name + "\" has surface \"" + node.surface
                    + "\", which this package does not know; it is marked Unknown.");
            }

            MeshCollider collider = go.GetComponent<MeshCollider>();
            if (wantsCollider)
            {
                if (collider == null)
                {
                    collider = go.AddComponent<MeshCollider>();
                }

                // Not convex: these are static shells and ground sheets. A ray from inside a
                // building must hit the floor it stands on, not a hull around the whole building.
                collider.convex = false;
                collider.isTrigger = false;
                collider.sharedMesh = mesh;
                collider.enabled = true;
                if (CampusPhysicsMaterialAssets.Apply(collider, mark.Kind, materials))
                {
                    stats.withMaterial++;
                }

                stats.colliders++;
                stats.colliderTriangles += TriangleCount(mesh);
            }
            else if (collider != null)
            {
                Object.DestroyImmediate(collider);
            }

            Renderer renderer = go.GetComponent<Renderer>();
            if (renderer != null)
            {
                renderer.enabled = node.render;
                if (node.render)
                {
                    stats.shown++;
                }
                else
                {
                    stats.hidden++;
                }
            }

            GameObjectUtility.SetStaticEditorFlags(go, CampusStaticFlags);
        }

        static long TriangleCount(Mesh mesh)
        {
            long indices = 0;
            for (int i = 0; i < mesh.subMeshCount; i++)
            {
                indices += mesh.GetIndexCount(i);
            }

            return indices / 3;
        }

        // ------------------------------------------------------------------ light

        static void AddLighting()
        {
            GameObject sunObject = new GameObject(SunName);
            Light sun = sunObject.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.color = new Color(1f, 0.957f, 0.839f);
            sun.intensity = 1f;
            float bearing, elevation;
            SunNow(out bearing, out elevation);
            sun.intensity = 1.2f;
            sunObject.transform.SetPositionAndRotation(new Vector3(0f, 50f, 0f), SunRotation(bearing, elevation));
            RenderSettings.sun = sun;

            // Three flat colours instead of the skybox: a new scene has no baked ambient probe, and
            // these need none. Change it in Window > Rendering > Lighting > Environment.
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.55f, 0.62f, 0.72f);
            RenderSettings.ambientEquatorColor = new Color(0.45f, 0.47f, 0.48f);
            RenderSettings.ambientGroundColor = new Color(0.25f, 0.24f, 0.22f);

            RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
            if (pipeline != null && pipeline.GetType().Name.Contains("HDRenderPipeline"))
            {
                Debug.LogWarning(LogPrefix + "This project renders with HDRP. HDRP measures a sun in lux and takes its ambient "
                    + "light from a Volume, so the \"" + SunName + "\" light (intensity 1) and the ambient colours set here will "
                    + "look almost black. Set the sun to about 100000 lux and add a sky Volume by hand.");
            }
        }

        /// <summary>Where the built scene's sun stands: CampusSun at SunClockHour, else the plain default when that is below 10 degrees.</summary>
        public static void SunNow(out float bearingDegrees, out float elevationDegrees)
        {
            CampusSun.AtClockHour(SunClockHour, out bearingDegrees, out elevationDegrees);
            if (elevationDegrees < 10f)
            {
                bearingDegrees = SunAzimuthDegrees;
                elevationDegrees = SunElevationDegrees;
            }
        }

        /// <summary>
        /// The rotation of a directional light for a sun at this compass bearing (degrees clockwise
        /// from north) and elevation. A light shines along its +Z, so it points away from the sun:
        /// yaw is the bearing plus 180, pitch is the elevation tilted down.
        /// </summary>
        public static Quaternion SunRotation(float azimuthDegrees, float elevationDegrees)
        {
            return Quaternion.Euler(elevationDegrees, azimuthDegrees + 180f, 0f);
        }

        // ------------------------------------------------------------------ spawn

        static Transform PlaceCartSpawn(CampusManifest manifest)
        {
            CampusRouteEntry route = manifest.route;
            if (route == null || route.WaypointCount < 2)
            {
                throw new CampusBuildException("The manifest's route has fewer than two waypoints, so there is nowhere to "
                    + "put the cart and no direction to face it.");
            }

            Vector3 start = route.waypoints[0].ToUnity();
            Vector3 heading = Vector3.zero;
            for (int i = 1; i < route.waypoints.Length; i++)
            {
                Vector3 along = route.waypoints[i].ToUnity() - start;
                along.y = 0f;
                if (along.magnitude >= SpawnHeadingMinMetres)
                {
                    heading = along.normalized;
                    break;
                }
            }

            if (heading.sqrMagnitude < 0.5f)
            {
                throw new CampusBuildException("Every route waypoint is within " + F(SpawnHeadingMinMetres, 2)
                    + " m of the first one on the ground plan: the route has no direction.");
            }

            GameObject spawn = new GameObject(CartSpawnName);
            spawn.transform.SetPositionAndRotation(start, Quaternion.LookRotation(heading, Vector3.up));
            return spawn.transform;
        }

        /// <summary>What a ray straight down finds under a point. A log line only, never a check.</summary>
        static string DescribeGroundUnder(Vector3 point)
        {
            RaycastHit hit;
            Vector3 from = point + Vector3.up * 1f;
            if (!Physics.Raycast(from, Vector3.down, out hit, 4f, Physics.AllLayers, QueryTriggerInteraction.Ignore))
            {
                return "no collider within 3 m under it (check the route's heights against the ground)";
            }

            CampusSurface mark;
            string what = CampusSurface.TryGet(hit.collider, out mark)
                ? "surface " + mark.SurfaceName + " (" + mark.NodeName + ")"
                : "\"" + hit.collider.name + "\"";
            return "ground under it: " + what + ", " + F(point.y - hit.point.y, 3) + " m below the spawn point";
        }

        // ------------------------------------------------------------------ navmesh

        struct NavMeshStats
        {
            public double areaSquareMetres;
            public int walkObjects;
            public int obstacleObjects;
            public int roadObjects;
            public int curbObjects;
            public string agentName;
            public float agentRadius;
            public float agentHeight;
            public float agentClimb;
            public int routeWaypoints;
            public int routeWaypointsOnMesh;
            public int cartAgentTypeId;
            public bool cartAgentCreated;
            public float cartRadius;
            public float cartHeight;
            public double cartAreaSquareMetres;
            public int routeWaypointsOnCartMesh;
        }

        /// <summary>
        /// What must leave a hole in both NavMeshes: solid things that stand on or beside a walk, parked cars, and the
        /// lawn. The lawn is cut out because the manifest's "walk" colliders, collision_raised_ground and each building's own
        /// collision_ground_<id> inside its outline, are the whole raised level, lawns included (tools/campus_ground.py: lawns and walkways one curb above the road);
        /// collision_turf ("lawn") lies 1.5 cm above it wherever the ground is lawn. AI Navigation
        /// Documentation~/AreasAndCosts.md: where objects of different areas overlap, "Not Walkable always takes
        /// precedence". Door leaves are left out of both bakes: they move.
        /// </summary>
        static bool IsNavMeshObstacle(CampusSurfaceKind kind)
        {
            return kind == CampusSurfaceKind.Building
                || kind == CampusSurfaceKind.Structure
                || kind == CampusSurfaceKind.Furniture
                || kind == CampusSurfaceKind.Tree
                || kind == CampusSurfaceKind.Vehicle
                || kind == CampusSurfaceKind.Lawn;
        }

        /// <summary>Every CampusSurface in the scene: the truth layer and every look layer.</summary>
        static List<CampusSurface> AllMarks(Scene scene)
        {
            List<CampusSurface> marks = new List<CampusSurface>();
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                marks.AddRange(roots[i].GetComponentsInChildren<CampusSurface>(true));
            }

            return marks;
        }

        static NavMeshModifier Modifier(CampusSurface mark, int area)
        {
            NavMeshModifier modifier = mark.GetComponent<NavMeshModifier>();
            if (modifier == null)
            {
                modifier = mark.gameObject.AddComponent<NavMeshModifier>();
            }

            modifier.ignoreFromBuild = false;
            modifier.applyToChildren = false;
            modifier.overrideArea = true;
            modifier.area = area;
            return modifier;
        }

        static NavMeshStats BakeNavMesh(Scene scene, CampusManifest manifest)
        {
            int walkable = NavMesh.GetAreaFromName("Walkable");
            int notWalkable = NavMesh.GetAreaFromName("Not Walkable");
            if (walkable < 0 || notWalkable < 0)
            {
                throw new CampusBuildException("This project has no NavMesh area called \"Walkable\" or \"Not Walkable\" "
                    + "(Window > AI > Navigation, Areas). They are Unity's built-in areas 0 and 1; restore them.");
            }

            // The cart's agent type (Editor/CampusNavMeshAgents.cs), sized from cart.json.
            NavMeshStats stats = new NavMeshStats();
            CartConfig cart = null;
            string problem;
            TextAsset cartJson = AssetDatabase.LoadAssetAtPath<TextAsset>(CartBuilder.CartJsonPath);
            if (cartJson != null && !CartConfig.TryParse(cartJson, out cart, out problem))
            {
                cart = null;
            }

            CampusNavMeshAgents.CartSize(cart, out stats.cartRadius, out stats.cartHeight);
            stats.cartAgentTypeId = CampusNavMeshAgents.EnsureCartAgentType(stats.cartRadius, stats.cartHeight, out stats.cartAgentCreated);

            // Only objects that carry a NavMeshModifier are baked (CollectObjects.MarkedWithModifier;
            // com.unity.ai.navigation Runtime/NavMeshSurface.cs CollectSources), and only by the surfaces whose agent
            // type the modifier affects (NavMeshModifier.AffectsAgentType). Walks: walkable for both. Lawns,
            // buildings, structures, furniture, trees and cars: "Not Walkable" for both, which cuts a hole. Roads:
            // walkable for the cart only. Curb faces: "Not Walkable" for the cart only. Everything else (doors, sky
            // things) is not part of either bake. The people's NavMesh therefore stops at every curb, as before.
            // The interiors layer is never part of either bake: the cart never goes indoors (D-018, D-027) and the people
            // walk the outside walks, so the NavMeshes are the same with and without it.
            List<CampusSurface> marks = AllMarks(scene);
            for (int i = 0; i < marks.Count; i++)
            {
                if (marks[i].Layer == CampusLayerManifest.Interiors)
                {
                    continue;
                }

                Collider collider = marks[i].GetComponent<Collider>();
                if (collider == null || !collider.enabled || collider.isTrigger)
                {
                    continue;
                }

                CampusSurfaceKind kind = marks[i].Kind;
                if (kind == CampusSurfaceKind.Walk)
                {
                    Modifier(marks[i], walkable);
                    stats.walkObjects++;
                }
                else if (IsNavMeshObstacle(kind))
                {
                    Modifier(marks[i], notWalkable);
                    stats.obstacleObjects++;
                }
                else if (kind == CampusSurfaceKind.Road)
                {
                    CampusNavMeshAgents.SetAffectedAgent(Modifier(marks[i], walkable), stats.cartAgentTypeId);
                    stats.roadObjects++;
                }
                else if (kind == CampusSurfaceKind.Curb)
                {
                    CampusNavMeshAgents.SetAffectedAgent(Modifier(marks[i], notWalkable), stats.cartAgentTypeId);
                    stats.curbObjects++;
                }
            }

            if (stats.walkObjects == 0)
            {
                throw new CampusBuildException("No manifest node has surface \"walk\" together with collider \"mesh\", so "
                    + "there is nothing to bake a NavMesh on. The NavMesh is built from colliders: the walk surface the cart "
                    + "drives on must have one.");
            }

            // The people's NavMesh: Unity's first agent type (Humanoid by default).
            NavMeshSurface surface = MakeSurface(NavMeshObjectName, 0, walkable);
            NavMeshBuildSettings settings = NavMesh.GetSettingsByID(surface.agentTypeID);
            stats.agentName = NavMesh.GetSettingsNameFromID(surface.agentTypeID);
            stats.agentRadius = settings.agentRadius;
            stats.agentHeight = settings.agentHeight;
            stats.agentClimb = settings.agentClimb;
            Bake(surface, "Baking the people's NavMesh on " + stats.walkObjects + " walk surfaces...", 0.8f, NavMeshAssetPath);
            stats.areaSquareMetres = TriangulationArea(NavMesh.CalculateTriangulation());
            if (stats.areaSquareMetres <= 0.0)
            {
                throw new CampusBuildException("The NavMesh bake produced no walkable area on " + stats.walkObjects
                    + " walk surfaces. Agent type \"" + stats.agentName + "\" has radius " + F(stats.agentRadius, 2)
                    + " m: a walk narrower than twice that bakes to nothing. Check Window > AI > Navigation, Agents.");
            }

            // The cart's NavMesh: walks and roads.
            NavMeshSurface cartSurface = MakeSurface(CartNavMeshObjectName, stats.cartAgentTypeId, walkable);
            Bake(cartSurface, "Baking the cart's NavMesh on walks and roads...", 0.9f, CartNavMeshAssetPath);
            stats.cartAreaSquareMetres = Math.Max(0.0, TriangulationArea(NavMesh.CalculateTriangulation()) - stats.areaSquareMetres);

            if (manifest.route != null && manifest.route.waypoints != null)
            {
                NavMeshQueryFilter people = new NavMeshQueryFilter();
                people.agentTypeID = surface.agentTypeID;
                people.areaMask = NavMesh.AllAreas;
                NavMeshQueryFilter cartFilter = new NavMeshQueryFilter();
                cartFilter.agentTypeID = stats.cartAgentTypeId;
                cartFilter.areaMask = NavMesh.AllAreas;
                stats.routeWaypoints = manifest.route.waypoints.Length;
                for (int i = 0; i < manifest.route.waypoints.Length; i++)
                {
                    NavMeshHit hit;
                    Vector3 at = manifest.route.waypoints[i].ToUnity();
                    if (NavMesh.SamplePosition(at, out hit, 0.5f, people))
                    {
                        stats.routeWaypointsOnMesh++;
                    }

                    if (NavMesh.SamplePosition(at, out hit, 0.5f, cartFilter))
                    {
                        stats.routeWaypointsOnCartMesh++;
                    }
                }
            }

            return stats;
        }

        static NavMeshSurface MakeSurface(string name, int agentTypeId, int defaultArea)
        {
            GameObject navObject = new GameObject(name);
            NavMeshSurface surface = navObject.AddComponent<NavMeshSurface>();
            surface.agentTypeID = agentTypeId;
            surface.collectObjects = CollectObjects.MarkedWithModifier;
            surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            surface.defaultArea = defaultArea;
            return surface;
        }

        /// <summary>Bakes a surface and saves its data as an asset (a NavMeshData that is not an asset is not saved
        /// with the scene; the AI Navigation Editor does the same in NavMeshAssetManager.CreateNavMeshAsset).</summary>
        static void Bake(NavMeshSurface surface, string progress, float fraction, string assetPath)
        {
            EditorUtility.DisplayProgressBar("Build Campus Scene", progress, fraction);
            try
            {
                surface.BuildNavMesh();
            }
            finally
            {
                EditorUtility.ClearProgressBar();
            }

            if (surface.navMeshData == null)
            {
                throw new CampusBuildException("The NavMesh bake of \"" + surface.name + "\" produced no data. Select it and press Bake "
                    + "in its Inspector to see Unity's own message.");
            }

            EnsureFolder(NavMeshFolder);
            if (AssetDatabase.LoadMainAssetAtPath(assetPath) != null)
            {
                AssetDatabase.DeleteAsset(assetPath);
            }

            AssetDatabase.CreateAsset(surface.navMeshData, assetPath);
            EditorUtility.SetDirty(surface);
        }

        static double TriangulationArea(NavMeshTriangulation triangulation)
        {
            if (triangulation.vertices == null || triangulation.indices == null)
            {
                return 0.0;
            }

            double area = 0.0;
            for (int i = 0; i + 2 < triangulation.indices.Length; i += 3)
            {
                Vector3 a = triangulation.vertices[triangulation.indices[i]];
                Vector3 b = triangulation.vertices[triangulation.indices[i + 1]];
                Vector3 c = triangulation.vertices[triangulation.indices[i + 2]];
                area += 0.5 * Vector3.Cross(b - a, c - a).magnitude;
            }

            return area;
        }

        // ------------------------------------------------------------------ report

        /// <summary>The campus root (the object with <see cref="CampusAnchors"/>) in a scene, or null.</summary>
        public static GameObject FindCampusRoot(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
            {
                return null;
            }

            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                CampusAnchors anchors = roots[i].GetComponentInChildren<CampusAnchors>(true);
                if (anchors != null)
                {
                    return anchors.gameObject;
                }
            }

            return null;
        }

        /// <summary>Counts and measured sizes of the campus in the active scene, as text.</summary>
        public static string Report()
        {
            CampusManifest manifest = LoadManifest();
            Scene scene = SceneManager.GetActiveScene();
            GameObject campus = FindCampusRoot(scene);
            if (campus == null)
            {
                throw new CampusBuildException("The active scene (" + Text(scene.path) + ") has no campus in it. Open "
                    + ScenePath + ", or run PNW > Build Campus Scene first.");
            }

            StringBuilder text = new StringBuilder();
            text.AppendLine(LogPrefix + "Campus report (simulation only: this describes the model, not the real campus)");
            text.AppendLine("  scene: " + Text(scene.path));
            text.AppendLine("  manifest: schema " + manifest.schema + ", units " + manifest.units + ", generated " + Text(manifest.generated)
                + " by " + Text(manifest.generator) + " at commit " + Text(manifest.source_commit));
            if (manifest.origin != null)
            {
                text.AppendLine("  origin: lat " + manifest.origin.lat.ToString("F6", CultureInfo.InvariantCulture) + ", lon "
                    + manifest.origin.lon.ToString("F6", CultureInfo.InvariantCulture) + " (" + Text(manifest.origin.note) + ")");
            }

            text.AppendLine("  manifest nodes: " + manifest.NodeCount + "; by category: " + CountBy(manifest.nodes, true));
            text.AppendLine("  manifest nodes by surface: " + CountBy(manifest.nodes, false));

            // Anchors.
            CampusAnchors anchors = campus.GetComponent<CampusAnchors>();
            if (anchors != null && anchors.IsBound)
            {
                CampusAxesMeasurement axes = anchors.Measure();
                bool good = axes.MaxDistanceErrorMetres <= AnchorToleranceMetres
                    && axes.MaxPositionErrorMetres <= AnchorToleranceMetres && !axes.IsMirrored;
                text.AppendLine("  anchors: east " + F(axes.eastMetres, 4) + " m, north " + F(axes.northMetres, 4) + " m, up "
                    + F(axes.upMetres, 4) + " m; handedness " + F(axes.handedness, 4) + "; worst anchor "
                    + F(axes.MaxPositionErrorMetres * 1000f, 3) + " mm from its place -> " + (good ? "1:1, X east, Z north" : "NOT RIGHT"));
            }
            else
            {
                text.AppendLine("  anchors: NOT BOUND (the CampusAnchors component has lost its four anchors)");
            }

            // Objects and sizes.
            int meshObjects = 0;
            int colliders = 0;
            int shown = 0;
            int hidden = 0;
            long triangles = 0;
            long colliderTriangles = 0;
            bool any = false;
            Bounds extent = new Bounds(Vector3.zero, Vector3.zero);
            MeshFilter[] filters = campus.GetComponentsInChildren<MeshFilter>(true);
            for (int i = 0; i < filters.Length; i++)
            {
                Mesh mesh = filters[i].sharedMesh;
                if (mesh == null)
                {
                    continue;
                }

                meshObjects++;
                long count = TriangleCount(mesh);
                triangles += count;

                MeshCollider collider = filters[i].GetComponent<MeshCollider>();
                if (collider != null && collider.enabled)
                {
                    colliders++;
                    colliderTriangles += count;
                }

                Renderer renderer = filters[i].GetComponent<Renderer>();
                if (renderer != null)
                {
                    if (renderer.enabled)
                    {
                        shown++;
                    }
                    else
                    {
                        hidden++;
                    }
                }

                Bounds box = WorldBox(filters[i]);
                if (any)
                {
                    extent.Encapsulate(box);
                }
                else
                {
                    extent = box;
                    any = true;
                }
            }

            text.AppendLine("  objects: " + campus.GetComponentsInChildren<Transform>(true).Length + " GameObjects, " + meshObjects
                + " with a mesh (" + triangles.ToString("N0", CultureInfo.InvariantCulture) + " triangles), " + colliders
                + " MeshColliders (" + colliderTriangles.ToString("N0", CultureInfo.InvariantCulture) + " triangles), "
                + shown + " renderers shown, " + hidden + " hidden");
            if (any)
            {
                text.AppendLine("  extent: east " + F(extent.min.x, 2) + " to " + F(extent.max.x, 2) + " (" + F(extent.size.x, 2)
                    + " m), north " + F(extent.min.z, 2) + " to " + F(extent.max.z, 2) + " (" + F(extent.size.z, 2)
                    + " m), up " + F(extent.min.y, 2) + " to " + F(extent.max.y, 2) + " (" + F(extent.size.y, 2) + " m)");
            }

            // Buildings.
            if (manifest.BuildingCount > 0)
            {
                float lowest = float.MaxValue;
                float tallest = float.MinValue;
                float worstTop = 0f;
                string worstName = "";
                int measured = 0;
                for (int i = 0; i < manifest.buildings.Length; i++)
                {
                    CampusBuildingEntry building = manifest.buildings[i];
                    lowest = Mathf.Min(lowest, building.height_m);
                    tallest = Mathf.Max(tallest, building.height_m);

                    Transform walls = CampusAnchors.FindDeep(campus.transform, building.wall_node);
                    Transform roof = CampusAnchors.FindDeep(campus.transform, building.roof_node);
                    float top = float.MinValue;
                    top = Mathf.Max(top, TopOf(walls));
                    top = Mathf.Max(top, TopOf(roof));
                    if (top > float.MinValue)
                    {
                        measured++;

                        // Buildings stand on u = 0 and the roof slab's top is at roof_u (= height_m),
                        // not at floor_u + height_m (tools/unity_export.py: "a roof slab ROOF_T thick with
                        // its top at the building height").
                        float off = Mathf.Abs(top - building.TopU);
                        if (off >= worstTop)
                        {
                            worstTop = off;
                            worstName = building.id + " " + building.name;
                        }
                    }
                }

                text.AppendLine("  buildings: " + manifest.BuildingCount + ", heights " + F(lowest, 2) + " to " + F(tallest, 2)
                    + " m; top of walls and roof measured on " + measured + ", furthest from roof_u by "
                    + F(worstTop, 3) + " m (" + worstName + ")");
            }

            // Route.
            if (manifest.route != null)
            {
                text.AppendLine("  route: \"" + Text(manifest.route.name) + "\", " + manifest.route.WaypointCount + " waypoints; manifest says "
                    + F(manifest.route.length_m, 2) + " m, the waypoints add up to "
                    + manifest.route.ComputeLengthMetres().ToString("F2", CultureInfo.InvariantCulture) + " m ("
                    + manifest.route.ComputePlanLengthMetres().ToString("F2", CultureInfo.InvariantCulture) + " m on the ground plan)");
            }

            // NavMesh and spawn.
            NavMeshSurface surface = null;
            Transform spawn = null;
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (surface == null && roots[i].name == NavMeshObjectName)
                {
                    surface = roots[i].GetComponent<NavMeshSurface>();
                }

                if (spawn == null && roots[i].name == CartSpawnName)
                {
                    spawn = roots[i].transform;
                }
            }

            if (surface != null && surface.navMeshData != null)
            {
                NavMeshBuildSettings settings = NavMesh.GetSettingsByID(surface.agentTypeID);
                text.AppendLine("  navmesh: " + TriangulationArea(NavMesh.CalculateTriangulation()).ToString("N1", CultureInfo.InvariantCulture)
                    + " m2 loaded (every NavMesh in the scene, the cart's too); people's agent type \"" + NavMesh.GetSettingsNameFromID(surface.agentTypeID) + "\" radius "
                    + F(settings.agentRadius, 2) + " m");
            }
            else
            {
                text.AppendLine("  navmesh: NONE (no NavMeshSurface with baked data in this scene)");
            }

            // Layers and doors.
            for (int l = 0; l < CampusLayerManifest.KnownLayers.Length; l++)
            {
                string layerName = CampusLayerManifest.KnownLayers[l];
                string rootNode = CampusLayerManifest.RootNodeName(layerName);
                GameObject layerRoot = null;
                for (int i = 0; i < roots.Length && layerRoot == null; i++)
                {
                    Transform found = roots[i].name == rootNode ? roots[i].transform : CampusAnchors.FindDeep(roots[i].transform, rootNode);
                    if (found != null) layerRoot = found.gameObject;
                }

                text.AppendLine("  layer " + layerName + ": " + (layerRoot == null
                    ? (CampusLayerManifest.IsOptional(layerName) ? "not present (optional, private)" : "not in the scene (the truth layer stands for it)")
                    : "in the scene, " + layerRoot.GetComponentsInChildren<CampusSurface>(true).Length + " marked objects"));
            }

            int doorCount = 0;
            for (int i = 0; i < roots.Length; i++)
            {
                doorCount += roots[i].GetComponentsInChildren<DoorController>(true).Length;
            }

            text.AppendLine("  doors: " + doorCount + " DoorController(s)");
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name != CartNavMeshObjectName) continue;
                NavMeshSurface cartSurface = roots[i].GetComponent<NavMeshSurface>();
                if (cartSurface != null)
                {
                    text.AppendLine("  cart navmesh: agent type \"" + NavMesh.GetSettingsNameFromID(cartSurface.agentTypeID) + "\" (id "
                        + cartSurface.agentTypeID + "), " + (cartSurface.navMeshData != null ? "baked" : "NOT baked"));
                }
            }

            if (spawn != null)
            {
                text.AppendLine("  cart spawn: east " + F(spawn.position.x, 3) + ", north " + F(spawn.position.z, 3) + ", up "
                    + F(spawn.position.y, 3) + ", Unity yaw " + F(spawn.eulerAngles.y, 1) + " deg (0 = north, 90 = east)");
            }
            else
            {
                text.AppendLine("  cart spawn: NONE (no root object called \"" + CartSpawnName + "\")");
            }

            return text.ToString();
        }

        static string CountBy(CampusNodeEntry[] nodes, bool byCategory)
        {
            SortedDictionary<string, int> counts = new SortedDictionary<string, int>(StringComparer.Ordinal);
            for (int i = 0; i < nodes.Length; i++)
            {
                string key = Text(byCategory ? nodes[i].category : nodes[i].surface);
                int count;
                counts.TryGetValue(key, out count);
                counts[key] = count + 1;
            }

            StringBuilder text = new StringBuilder();
            foreach (KeyValuePair<string, int> pair in counts)
            {
                if (text.Length > 0)
                {
                    text.Append(", ");
                }

                text.Append(pair.Key).Append(' ').Append(pair.Value);
            }

            return text.ToString();
        }

        /// <summary>
        /// The world box around a mesh object, from the eight corners of the mesh's own box. Exact
        /// while the object is not rotated, which is how the exporter writes the campus; a little
        /// too big otherwise. Good for a report; the tests measure vertices instead.
        /// </summary>
        static Bounds WorldBox(MeshFilter filter)
        {
            Bounds local = filter.sharedMesh.bounds;
            Transform transform = filter.transform;
            Vector3 min = local.min;
            Vector3 max = local.max;
            Bounds world = new Bounds(transform.TransformPoint(min), Vector3.zero);
            world.Encapsulate(transform.TransformPoint(new Vector3(min.x, min.y, max.z)));
            world.Encapsulate(transform.TransformPoint(new Vector3(min.x, max.y, min.z)));
            world.Encapsulate(transform.TransformPoint(new Vector3(min.x, max.y, max.z)));
            world.Encapsulate(transform.TransformPoint(new Vector3(max.x, min.y, min.z)));
            world.Encapsulate(transform.TransformPoint(new Vector3(max.x, min.y, max.z)));
            world.Encapsulate(transform.TransformPoint(new Vector3(max.x, max.y, min.z)));
            world.Encapsulate(transform.TransformPoint(max));
            return world;
        }

        /// <summary>The highest point of a node's meshes, or float.MinValue when it has none.</summary>
        static float TopOf(Transform node)
        {
            float top = float.MinValue;
            if (node == null)
            {
                return top;
            }

            MeshFilter[] filters = node.GetComponentsInChildren<MeshFilter>(true);
            for (int i = 0; i < filters.Length; i++)
            {
                if (filters[i].sharedMesh != null)
                {
                    top = Mathf.Max(top, WorldBox(filters[i]).max.y);
                }
            }

            return top;
        }

        // ------------------------------------------------------------------ layers

        static CampusLayerResult FindLayer(List<CampusLayerResult> layers, string name)
        {
            for (int i = 0; i < layers.Count; i++)
            {
                if (layers[i].layer == name) return layers[i];
            }

            return null;
        }

        static string DescribeLayers(List<CampusLayerResult> layers)
        {
            StringBuilder text = new StringBuilder();
            for (int i = 0; i < layers.Count; i++)
            {
                CampusLayerResult r = layers[i];
                if (text.Length > 0) text.Append("; ");
                text.Append(r.layer).Append(' ');
                if (!r.present && CampusLayerManifest.IsOptional(r.layer))
                {
                    text.Append("not present (optional, private)");
                }
                else if (!r.present)
                {
                    text.Append("not there (truth layer stands)");
                }
                else if (!r.loaded)
                {
                    text.Append("SKIPPED (").Append(r.problem).Append(")");
                }
                else
                {
                    text.Append("loaded: ").Append(r.nodes).Append(" nodes on ").Append(r.meshObjects).Append(" mesh objects, ")
                        .Append(r.colliders).Append(" colliders; truth renderers hidden ").Append(r.hiddenTruthRenderers)
                        .Append(", truth colliders removed ").Append(r.removedTruthColliders);
                    if (r.disabledAnimators > 0) text.Append(", ").Append(r.disabledAnimators).Append(" glTF animator(s) turned off");
                    if (r.replacedNodes > 0) text.Append(", stands in for ").Append(r.replacedNodes).Append(" node(s) of earlier layers (")
                        .Append(r.replacedColliders).Append(" colliders removed)");
                    if (r.motions > 0) text.Append(", ").Append(r.motions).Append(" moving node(s)");
                    if (r.flags > 0) text.Append(", ").Append(r.flags).Append(" waving flag(s)");
                    if (r.warnings.Count > 0) text.Append(", ").Append(r.warnings.Count).Append(" warning(s)");
                }
            }

            return text.ToString();
        }

        // ------------------------------------------------------------------ small things

        static readonly System.Diagnostics.Stopwatch StepClock = new System.Diagnostics.Stopwatch();

        /// <summary>Logs a step with the seconds it took (since the step before it, or since Build began).</summary>
        static void Step(int number, string message)
        {
            double seconds = StepClock.Elapsed.TotalSeconds;
            StepClock.Restart();
            Debug.Log(LogPrefix + number + "/" + StepCount + " " + message + " [" + seconds.ToString("0.0", CultureInfo.InvariantCulture) + " s]");
        }

        /// <summary>Creates an Assets/... folder, and its parents, when it is not there yet.</summary>
        internal static void EnsureFolder(string folder)
        {
            if (AssetDatabase.IsValidFolder(folder))
            {
                return;
            }

            int slash = folder.LastIndexOf('/');
            if (slash <= 0)
            {
                throw new CampusBuildException("Cannot create the folder \"" + folder + "\": it is not under Assets/.");
            }

            string parent = folder.Substring(0, slash);
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, folder.Substring(slash + 1));
        }

        static string JoinFirst(List<string> items, int limit)
        {
            StringBuilder text = new StringBuilder();
            for (int i = 0; i < items.Count && i < limit; i++)
            {
                if (i > 0)
                {
                    text.Append("; ");
                }

                text.Append(items[i]);
            }

            if (items.Count > limit)
            {
                text.Append("; and ").Append(items.Count - limit).Append(" more");
            }

            return text.ToString();
        }

        static string Text(string value)
        {
            return string.IsNullOrEmpty(value) ? "?" : value;
        }

        static string F(float value, int decimals)
        {
            return value.ToString("F" + decimals, CultureInfo.InvariantCulture);
        }

        static string V(Vector3 value)
        {
            return "(" + F(value.x, 4) + ", " + F(value.y, 4) + ", " + F(value.z, 4) + ")";
        }
    }
}
