// SPDX-License-Identifier: Apache-2.0
//
// PNW > Set Up URP: switches the project to the Universal Render Pipeline in one go.
//   1. Assets/Settings/PnwCampus_Renderer.asset   a Universal Renderer, Forward+ (lamps), post-processing on
//   2. Assets/Settings/PnwCampus_URP.asset        the URP asset with that renderer: HDR on, soft shadows on,
//                                                 main-light shadows to 150 m in 4 cascades on a 4096 map, the
//                                                 GPU Resident Drawer on (instanced drawing; BRG variants kept)
//   3. Graphics > Default Render Pipeline and every Quality level's Render Pipeline Asset = that asset
//   4. Assets/Settings/PnwCampus_VolumeProfile.asset   Tonemapping, Neutral (mild); a global Volume with it is added
//      to the open campus scene now, and by PNW > Build Campus Scene from then on
//   5. reloads the scripts, then reimports campus.glb and every layer GLB: glTFast picks its shaders when it
//      imports, by the pipeline it detected once per script domain (com.unity.cloud.gltfast
//      Runtime/Scripts/RenderPipelineUtils.cs: a static set on first use, reset only on load), so a reimport in the
//      same domain would still make Built-in materials (magenta under URP)
//   6. says to rebuild the scene (PNW > Build Campus Scene).
// Run it again at any time: it reuses the assets and rewrites their settings.
//
// Shadow distance: the campus is about 600 m across, but one 4096 shadow map spread over 600 m gives 15 cm texels
// at best; 150 m in 4 cascades keeps shadows crisp around the camera and the cart, and buildings further off
// still cast them inside 150 m of the viewer. URP 17.3's shadowDistance has a setter; soft shadows do not
// (supportsSoftShadows is get only), so that one is written to the serialized field m_SoftShadowsSupported, and
// the Console says so if the field is not found.
//
// Runs in Unity 6000.3.30f1 since 10 Dec 2026 (log/LOG.md). URP was checked against the URP 17.3 API reference on docs.unity3d.com (the package's
// source could not be downloaded here): UniversalRenderPipelineAsset.Create(ScriptableRendererData rendererData = null),
// shadowDistance { get; set; }, shadowCascadeCount { get; set; }, mainLightShadowmapResolution { get; set; },
// supportsHDR { get; set; }, supportsSoftShadows { get; } (no setter); UniversalRendererData : ScriptableRendererData,
// field postProcessData (PostProcessData : ScriptableObject, no public default getter); Tonemapping : VolumeComponent,
// field mode (TonemappingModeParameter), enum TonemappingMode { None, Neutral, ACES }; UniversalAdditionalCameraData
// renderPostProcessing { get; set; }. SRP Core 17.3 reference: VolumeProfile.Add<T>(bool overrides = false),
// Has<T>(), TryGet<T>(out T); VolumeParameter<T>.Override(T); Volume isGlobal { get; set; }, fields priority,
// sharedProfile. Unity's own urp-postprocessing skill: a component added to a profile ASSET must also be stored in
// it with AssetDatabase.AddObjectToAsset. The serialized names m_SoftShadowsSupported and the default
// Runtime/Data/PostProcessData.asset path are NOT verified (no URP source here). Unity API in UnityCsReference
// 6000.3.30f1: Runtime/Export/Graphics/GraphicsSettings.bindings.cs defaultRenderPipeline { get; set; };
// GraphicsManagers.bindings.cs QualitySettings.renderPipeline { get; set; }, ForEach(Action) (each level in turn,
// SetQualityLevel(i, false), the old level put back), GetRenderPipelineAssetAt(int), names, count;
// Modules/AssetDatabase/Editor/ScriptBindings/AssetDatabase.bindings.cs CreateAsset, AddObjectToAsset(Object, Object),
// ImportAsset(string, ImportAssetOptions) with ForceUpdate, LoadAssetAtPath<T>, SaveAssets;
// Editor/Mono/EditorUtility.bindings.cs RequestScriptReload(); Editor/Mono/EditorAssemblies.cs
// InitializeOnLoadMethodAttribute; SessionState.GetString / SetString / EraseString (as used by
// Modules/MultiplayerEditor/.../SessionStateRepository.cs).

using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
#if PNW_CAMPUS_SIM_URP
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
#endif

namespace Pnw.CampusSim.Editor
{
    public static class CampusUrpSetup
    {
        public const string MenuPath = "PNW/Set Up URP";
        public const string Folder = "Assets/Settings";
        public const string RendererPath = Folder + "/PnwCampus_Renderer.asset";
        public const string PipelinePath = Folder + "/PnwCampus_URP.asset";
        public const string VolumeProfilePath = Folder + "/PnwCampus_VolumeProfile.asset";
        public const string VolumeObjectName = "PostProcessVolume";
        public const float ShadowDistanceMetres = 150f;
        public const int ShadowCascades = 4;
        public const int ShadowMapResolution = 4096;

        const string ReimportFlag = "Pnw.CampusSim.ReimportAfterUrp";

        /// <summary>The same request on disk, for the next Editor process (batch mode exits before any reload):
        /// Library/PnwCampusSim.reimport-after-urp. Application.dataPath is the project's Assets folder
        /// (Runtime/Export/Application/Application.bindings.cs).</summary>
        public static string ReimportMarkerPath
        {
            get { return System.IO.Path.Combine(System.IO.Path.GetDirectoryName(Application.dataPath), "Library", "PnwCampusSim.reimport-after-urp"); }
        }

        /// <summary>True when Graphics' default pipeline is already the campus URP asset (nothing to switch).</summary>
        public static bool IsCampusUrpActive()
        {
            UnityEngine.Rendering.RenderPipelineAsset current = UnityEngine.Rendering.GraphicsSettings.defaultRenderPipeline;
            return current != null && AssetDatabase.GetAssetPath(current) == PipelinePath;
        }

        /// <summary>
        /// Reimports the campus GLBs when PNW > Set Up URP asked for it (in this session or a previous process) and
        /// clears the request. Returns how many were reimported. Called after a script reload and by CampusBatch
        /// before it builds the scene.
        /// </summary>
        public static int ReimportIfPending()
        {
            bool pending = SessionState.GetString(ReimportFlag, "") == "1" || System.IO.File.Exists(ReimportMarkerPath);
            if (!pending) return 0;
            SessionState.EraseString(ReimportFlag);
            if (System.IO.File.Exists(ReimportMarkerPath)) System.IO.File.Delete(ReimportMarkerPath);
            List<string> paths = CampusGlbPaths();
            int done = 0;
            for (int i = 0; i < paths.Count; i++)
            {
                if (AssetImporter.GetAtPath(paths[i]) == null) continue;
                AssetDatabase.ImportAsset(paths[i], ImportAssetOptions.ForceUpdate);
                done++;
            }

            Debug.Log(LogPrefix + "URP: reimported " + done + " campus GLB(s) with the pipeline now active (" + DescribePipeline() + ").");
            return done;
        }
        const string LogPrefix = "[CampusSim] ";

        [MenuItem(MenuPath, false, 30)]
        static void SetUpFromMenu()
        {
#if PNW_CAMPUS_SIM_URP
            try
            {
                string report = SetUp();
                Debug.Log(LogPrefix + report);
                if (!Application.isBatchMode)
                {
                    EditorUtility.DisplayDialog("Set Up URP", report, "OK");
                }
            }
            catch (CampusBuildException e)
            {
                Debug.LogError(LogPrefix + "Set Up URP failed: " + e.Message);
                if (!Application.isBatchMode) EditorUtility.DisplayDialog("Set Up URP failed", e.Message, "OK");
            }
#else
            string message = "The Universal Render Pipeline package (com.unity.render-pipelines.universal) is not installed in this "
                + "project, so this assembly was built without PNW_CAMPUS_SIM_URP. Install it (Window > Package Management > "
                + "Package Manager) and run PNW > Set Up URP again.";
            Debug.LogError(LogPrefix + message);
            if (!Application.isBatchMode) EditorUtility.DisplayDialog("Set Up URP", message, "OK");
#endif
        }

        /// <summary>The campus GLBs in the package: campus.glb and every layer GLB that is there.</summary>
        public static List<string> CampusGlbPaths()
        {
            List<string> paths = new List<string>();
            paths.Add(CampusSceneBuilder.GlbPath);
            for (int i = 0; i < CampusLayerManifest.KnownLayers.Length; i++)
            {
                string path = CampusLayerLoader.GlbPath(CampusLayerManifest.KnownLayers[i]);
                if (AssetImporter.GetAtPath(path) != null) paths.Add(path);
            }

            return paths;
        }

        /// <summary>After the script reload SetUp asked for: reimport the campus GLBs with URP's shaders.</summary>
        [InitializeOnLoadMethod]
        static void ReimportIfAsked()
        {
            // Only the request of this session (the menu's reload); a request left on disk by a batch run is taken
            // up by CampusBatch, or by this when the GUI Editor is opened next.
            if (SessionState.GetString(ReimportFlag, "") != "1" && (Application.isBatchMode || !System.IO.File.Exists(ReimportMarkerPath))) return;

            // After the domain has finished loading, not during it.
            EditorApplication.delayCall += () =>
            {
                int count = ReimportIfPending();
                string done = "URP: reimported " + count + " campus GLB(s) with the pipeline now active ("
                    + DescribePipeline() + "). Now rebuild the scene: PNW > Build Campus Scene.";
                if (!Application.isBatchMode) EditorUtility.DisplayDialog("Set Up URP", done, "OK");
            };
        }

        public static string DescribePipeline()
        {
            UnityEngine.Rendering.RenderPipelineAsset current = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            return current == null ? "Built-in" : current.GetType().Name + " " + AssetDatabase.GetAssetPath(current);
        }

#if PNW_CAMPUS_SIM_URP
        /// <summary>Does steps 1 to 5 and returns what it did. Throws CampusBuildException when a step fails.
        /// requestReload false (CampusBatch): leave the reload to the next process; the reimport request stays on disk.</summary>
        public static string SetUp()
        {
            return SetUp(true);
        }

        public static string SetUp(bool requestReload)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                throw new CampusBuildException("Leave Play mode first.");
            }

            CampusSceneBuilder.EnsureFolder(Folder);
            List<string> notes = new List<string>();

            // 1. The renderer.
            UniversalRendererData renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
            if (renderer == null)
            {
                renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                AssetDatabase.CreateAsset(renderer, RendererPath);
            }

            if (renderer.postProcessData == null)
            {
                renderer.postProcessData = FindDefaultPostProcessData();
                if (renderer.postProcessData == null)
                {
                    notes.Add("no PostProcessData asset found in the URP package: select " + RendererPath
                        + " and tick Post-processing by hand, or the tonemapping does nothing");
                }
            }

            // Forward+: no limit of four extra lights per object, so the lamps (CampusLamps) light the big ground and car
            // park meshes under them, not four chosen across the whole mesh.
            renderer.renderingMode = RenderingMode.ForwardPlus;
            EditorUtility.SetDirty(renderer);

            // 2. The pipeline asset.
            UniversalRenderPipelineAsset pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            if (pipeline == null)
            {
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                AssetDatabase.CreateAsset(pipeline, PipelinePath);
            }

            pipeline.supportsHDR = true;
            pipeline.shadowDistance = ShadowDistanceMetres;
            pipeline.shadowCascadeCount = ShadowCascades;
            pipeline.mainLightShadowmapResolution = ShadowMapResolution;
            SerializedObject serialized = new SerializedObject(pipeline);
            serialized.Update();
            if (!SetBool(serialized, "m_SoftShadowsSupported", true))
            {
                notes.Add("soft shadows: field m_SoftShadowsSupported not found; tick Shadows > Soft Shadows on " + PipelinePath + " by hand");
            }

            if (!SetBool(serialized, "m_MainLightShadowsSupported", true))
            {
                notes.Add("main light shadows: field m_MainLightShadowsSupported not found; check Lighting > Main Light > Cast Shadows on " + PipelinePath);
            }

            // GPU Resident Drawer (URP 17.3, needs Forward+ above): renderers of one mesh and material are drawn as one
            // instanced draw (the ground's 1742 trunks and crowns and 2000 tufts, the parked cars, the people's parts).
            // Same pictures; 16 to 39 % less frame time at the views of docs/unity/life.md, Performance. Its GPU
            // occlusion culling is left off: on this open campus its depth passes cost more than they cull (measured).
            // Small-mesh culling stays 0 (nothing small is dropped). The serialized names are URP 17.3's
            // (Runtime/Data/UniversalRenderPipelineAsset.cs).
            if (!SetInt(serialized, "m_GPUResidentDrawerMode", 1)) notes.Add("GPU Resident Drawer: field m_GPUResidentDrawerMode not found; set Rendering > GPU Resident Drawer to Instanced Drawing on " + PipelinePath);
            SetBool(serialized, "m_GPUResidentDrawerEnableOcclusionCullingInCameras", false);
            SerializedProperty smallMesh = serialized.FindProperty("m_SmallMeshScreenPercentage");
            if (smallMesh != null) smallMesh.floatValue = 0f;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(pipeline);

            // The drawer needs the BatchRendererGroup shader variants kept (Graphics > Shader Stripping > Keep All),
            // or it switches itself off with a warning (SRP Core 17.3 GPUResidentDrawer.Validator.cs).
            SerializedObject graphics = new SerializedObject(GraphicsSettings.GetGraphicsSettings());
            if (SetInt(graphics, "m_BrgStripping", (int)UnityEditor.Rendering.BatchRendererGroupStrippingMode.KeepAll)) graphics.ApplyModifiedPropertiesWithoutUndo();
            else notes.Add("BatchRendererGroup Variants: field m_BrgStripping not found; set Graphics > BatchRendererGroup Variants to Keep All");

            // 3. Graphics and every Quality level.
            GraphicsSettings.defaultRenderPipeline = pipeline;
            QualitySettings.ForEach(() => QualitySettings.renderPipeline = pipeline);
            int assigned = 0;
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                if (QualitySettings.GetRenderPipelineAssetAt(i) == pipeline) assigned++;
            }

            if (assigned != QualitySettings.names.Length)
            {
                notes.Add(assigned + " of " + QualitySettings.names.Length + " Quality levels took the asset; set the rest in "
                    + "Edit > Project Settings > Quality > Render Pipeline Asset");
            }

            // 4. The volume profile, and a Volume in the open campus scene.
            VolumeProfile profile = EnsureVolumeProfile();
            string volume = AddSceneVolume();

            AssetDatabase.SaveAssets();

            // 5. Reload scripts so glTFast detects URP afresh, then reimport (ReimportIfAsked, or CampusBatch in the
            // next process: the marker file).
            System.IO.File.WriteAllText(ReimportMarkerPath, "PNW > Set Up URP asked for the campus GLBs to be reimported\n");
            if (requestReload)
            {
                SessionState.SetString(ReimportFlag, "1");
                EditorUtility.RequestScriptReload();
            }

            return "URP is set up: " + PipelinePath + " (renderer " + RendererPath + ", HDR, soft shadows, shadows to "
                + ShadowDistanceMetres + " m in " + ShadowCascades + " cascades, GPU Resident Drawer on) is the default pipeline and the pipeline of "
                + assigned + " of " + QualitySettings.names.Length + " Quality levels; tonemapping Neutral in " + AssetDatabase.GetAssetPath(profile)
                + "; " + (volume ?? "no campus scene open, so no Volume added now (PNW > Build Campus Scene adds one)")
                + ". The scripts reload now and the campus GLBs are reimported after that (glTFast picks shaders on import). "
                + "THEN REBUILD THE SCENE: PNW > Build Campus Scene. Commit Assets/Settings/ and ProjectSettings/GraphicsSettings.asset "
                + "and QualitySettings.asset."
                + (notes.Count > 0 ? " To check: " + string.Join("; ", notes.ToArray()) + "." : "");
        }

        static bool SetInt(SerializedObject so, string field, int value)
        {
            SerializedProperty p = so.FindProperty(field);
            if (p == null || (p.propertyType != SerializedPropertyType.Integer && p.propertyType != SerializedPropertyType.Enum)) return false;
            p.intValue = value;
            return true;
        }

        static bool SetBool(SerializedObject so, string field, bool value)
        {
            SerializedProperty p = so.FindProperty(field);
            if (p == null || p.propertyType != SerializedPropertyType.Boolean) return false;
            p.boolValue = value;
            return true;
        }

        /// <summary>
        /// URP's own post-processing data: the asset at Runtime/Data/PostProcessData.asset in the URP package (the
        /// path URP's editor has used for years; not verified here), else the first PostProcessData in the package.
        /// </summary>
        static PostProcessData FindDefaultPostProcessData()
        {
            const string package = "Packages/com.unity.render-pipelines.universal";
            PostProcessData data = AssetDatabase.LoadAssetAtPath<PostProcessData>(package + "/Runtime/Data/PostProcessData.asset");
            if (data != null) return data;
            string[] guids = AssetDatabase.FindAssets("t:PostProcessData", new[] { package });
            for (int i = 0; i < guids.Length; i++)
            {
                data = AssetDatabase.LoadAssetAtPath<PostProcessData>(AssetDatabase.GUIDToAssetPath(guids[i]));
                if (data != null) return data;
            }

            return null;
        }

        static VolumeProfile EnsureVolumeProfile()
        {
            VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeProfilePath);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, VolumeProfilePath);
            }

            Tonemapping tonemapping;
            if (!profile.TryGet(out tonemapping))
            {
                tonemapping = profile.Add<Tonemapping>(true);
                AssetDatabase.AddObjectToAsset(tonemapping, profile);
            }

            tonemapping.mode.Override(TonemappingMode.Neutral);
            EditorUtility.SetDirty(tonemapping);
            EditorUtility.SetDirty(profile);
            return profile;
        }
#endif

        /// <summary>
        /// When URP is set up (the volume profile exists) and the active scene has the campus: a global Volume with the
        /// campus profile, made once. Returns what it did, or null when it did nothing. Called by PNW &gt; Build Campus Scene.
        /// </summary>
        public static string AddSceneVolume()
        {
#if PNW_CAMPUS_SIM_URP
            VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeProfilePath);
            Scene scene = SceneManager.GetActiveScene();
            if (profile == null || CampusSceneBuilder.FindCampusRoot(scene) == null) return null;
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == VolumeObjectName) Object.DestroyImmediate(roots[i]);
            }

            GameObject holder = new GameObject(VolumeObjectName);
            Volume volume = holder.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 0f;

            // sharedProfile is the saved reference to the asset (the profile setter makes a runtime copy).
            volume.sharedProfile = profile;
            EditorSceneManager.MarkSceneDirty(scene);
            return "a global Volume \"" + VolumeObjectName + "\" with " + VolumeProfilePath + " (tonemapping Neutral)";
#else
            return null;
#endif
        }

        /// <summary>Turns URP post-processing on for a camera when URP is active. False when it is not.</summary>
        public static bool EnablePostProcessing(Camera camera)
        {
#if PNW_CAMPUS_SIM_URP
            if (camera == null || !(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset)) return false;
            UniversalAdditionalCameraData data = camera.GetComponent<UniversalAdditionalCameraData>();
            if (data == null) data = camera.gameObject.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = true;
            EditorUtility.SetDirty(data);
            return true;
#else
            return false;
#endif
        }
    }
}
