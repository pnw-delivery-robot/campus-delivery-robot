// SPDX-License-Identifier: Apache-2.0
//
// The campus built by an agent through the Unity CLI instead of a person clicking menus. Every public method is a
// static void with no parameters, so it can be run three ways (docs/unity/life.md, "Driving it from the CLI"):
//
//   unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll
//       a batch Editor that runs the method and exits; arguments after the method's name are read with
//       System.Environment.GetCommandLineArgs() (Unity Manual 6000.3, "Unity Editor command line arguments
//       reference", -executeMethod: "To pass parameters, add them to the command line and retrieve them inside the
//       function using System.Environment.GetCommandLineArgs ... The method you execute must be defined as static",
//       and the script must be in an Editor folder: this file's assembly is Editor-only).
//   unity command script eval "Pnw.CampusSim.Editor.CampusBatch.BuildAll(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;"
//       a running Editor with com.unity.pipeline (unity-pipeline skill, section 5); a failure throws, so eval exits 6.
//   PNW menu items do the same by hand.
//
// EXIT CODES, only when this Editor was started in batch mode with -executeMethod naming a CampusBatch method
// (so an agent's eval in a resident Editor never closes it): 0 done; 1 a step failed (the Console and the log
// say which); 2 BuildAll switched the project to URP in this process and stopped: run it again (glTFast picks
// shaders on import and has already imported the GLBs under the old pipeline in this process). Exits go through
// EditorApplication.Exit(int) (UnityCsReference 6000.3.30f1 Editor/Mono/EditorApplication.bindings.cs).
// Every step logs one line starting "[CampusBatch]".
//
// Arguments: -outDir <folder> (Screenshot, Report; default <project>/Screenshots), -width <px> -height <px>
// (Screenshot, default 1920 x 1080), -reportFile <path> (Report; default <outDir>/campus_report.json).
//
// NEVER RUN IN UNITY. Unity API checked in UnityCsReference 6000.3.30f1: EditorApplication.Exit(int);
// Application.isBatchMode, dataPath (Runtime/Export/Application/Application.bindings.cs); Camera.Render(),
// targetTexture (Runtime/Export/Camera/Camera.bindings.cs); RenderTexture(int, int, int), RenderTexture.active,
// Release() (Runtime/Export/Graphics/Texture.cs, Texture.bindings.cs); Texture2D(int, int, TextureFormat, bool),
// ReadPixels(Rect, int, int), Apply() (Texture.cs); ImageConversion.EncodeToPNG(this Texture2D)
// (Modules/ImageConversion/ScriptBindings/ImageConversion.bindings.cs); JsonUtility.ToJson(object, bool)
// (Modules/JSONSerialize/Public/JsonUtility.bindings.cs); Object.FindObjectsByType<T>(FindObjectsSortMode)
// (Runtime/Export/Scripting/UnityEngineObject.bindings.cs); EditorSceneManager OpenScene, SaveScene; NavMesh
// CalculateTriangulation. Simulation only.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    public static class CampusBatch
    {
        const string Prefix = "[CampusBatch] ";
        public const int ExitOk = 0;
        public const int ExitFailed = 1;
        public const int ExitRunAgain = 2;

        /// <summary>What the last method did, in one line: for `unity command script eval ... return LastResult;`.</summary>
        public static string LastResult { get; private set; }

        // ------------------------------------------------------------------ entry points

        /// <summary>PNW > Set Up URP without dialogs. In batch mode the reimport is left to the next process.</summary>
        public static void SetUpUrp()
        {
            Run("SetUpUrp", () => DoSetUpUrp(1, 1));
        }

        /// <summary>PNW > Build Campus Scene: reimports the GLBs first when a URP switch asked for it.</summary>
        public static void BuildCampusScene()
        {
            Run("BuildCampusScene", () => DoBuildScene(1, 1));
        }

        /// <summary>PNW > Add Cart To Scene on the campus scene, saved.</summary>
        public static void AddCart()
        {
            Run("AddCart", () => DoAddCart(1, 1));
        }

        /// <summary>PNW > Add Walk-Around Camera on the campus scene, saved.</summary>
        public static void AddWalkAroundCamera()
        {
            Run("AddWalkAroundCamera", () => DoAddWalker(1, 1));
        }

        /// <summary>The four above in order, then the scene saved. Exit 2 when it had to switch to URP first: run again.</summary>
        public static void BuildAll()
        {
            Run("BuildAll", () =>
            {
                if (DoSetUpUrp(1, 5))
                {
                    LastResult = "URP was switched on in this Editor process; the campus GLBs must be reimported under it before "
                        + "the scene is built. Run BuildAll again (a new batch run, or after the script reload in a running Editor).";
                    Log("BuildAll stopped: " + LastResult);
                    return ExitRunAgain;
                }

                DoBuildScene(2, 5);
                DoAddCart(3, 5);
                DoAddWalker(4, 5);
                SaveActiveScene();
                Log("BuildAll step 5/5: saved " + SceneManager.GetActiveScene().path);
                return ExitOk;
            });
        }

        /// <summary>Three PNG views of the campus scene into -outDir: overview, main walk looking south, Student Union west side.</summary>
        public static void Screenshot()
        {
            Run("Screenshot", () =>
            {
                OpenCampusScene();
                string dir = OutDir();
                int width = IntArg("-width", 1920), height = IntArg("-height", 1080);
                CampusManifest manifest = CampusSceneBuilder.LoadManifest();
                List<string> problems = new List<string>();
                List<string> written = new List<string>();
                View[] views = Views(manifest, problems);
                for (int i = 0; i < views.Length; i++)
                {
                    string path = Path.Combine(dir, views[i].name + ".png");
                    Capture(views[i], width, height, path);
                    written.Add(path);
                    Log("Screenshot " + (i + 1) + "/" + views.Length + ": " + views[i].name + " from " + views[i].position + " -> " + path);
                }

                LastResult = written.Count + " screenshot(s) in " + dir + (problems.Count > 0 ? "; " + string.Join("; ", problems.ToArray()) : "");
                if (problems.Count > 0) throw new CampusBuildException(LastResult);
                return ExitOk;
            });
        }

        /// <summary>A JSON report of the campus scene (-reportFile, default -outDir/campus_report.json). Fails when it finds errors.</summary>
        public static void Report()
        {
            Run("Report", () =>
            {
                OpenCampusScene();
                BatchReport report = MakeReport();
                string file = StringArg("-reportFile", Path.Combine(OutDir(), "campus_report.json"));
                Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(file)));
                File.WriteAllText(file, JsonUtility.ToJson(report, true));
                LastResult = "report " + file + ": " + (report.ok ? "no errors" : report.errors.Length + " error(s): " + string.Join("; ", report.errors));
                Log("Report: " + LastResult);
                if (!report.ok) throw new CampusBuildException(LastResult);
                return ExitOk;
            });
        }

        // ------------------------------------------------------------------ steps

        /// <summary>Returns true when it switched the pipeline in this process (the GLBs then need a new process).</summary>
        static bool DoSetUpUrp(int step, int of)
        {
#if PNW_CAMPUS_SIM_URP
            bool wasActive = CampusUrpSetup.IsCampusUrpActive();
            string report = CampusUrpSetup.SetUp(!Application.isBatchMode);
            Log("step " + step + "/" + of + " URP: " + report);
            LastResult = report;
            return !wasActive;
#else
            throw new CampusBuildException("com.unity.render-pipelines.universal is not installed, so this assembly has no PNW_CAMPUS_SIM_URP: "
                + "install URP 17.3 in the project, or skip SetUpUrp and run BuildCampusScene, AddCart and AddWalkAroundCamera.");
#endif
        }

        static void DoBuildScene(int step, int of)
        {
            int reimported = CampusUrpSetup.ReimportIfPending();
            if (reimported > 0) Log("step " + step + "/" + of + " reimported " + reimported + " campus GLB(s) after the URP switch");
            CampusSceneBuilder.Build();   // logs its own 11 "[CampusSim]" lines; throws CampusBuildException on a failed check
            LastResult = "built and saved " + CampusSceneBuilder.ScenePath;
            Log("step " + step + "/" + of + " scene: " + LastResult);
        }

        static void DoAddCart(int step, int of)
        {
            OpenCampusScene();
            GameObject cart = CartBuilder.Build();
            SaveActiveScene();
            LastResult = "cart \"" + cart.name + "\" at " + cart.transform.position + ", scene saved";
            Log("step " + step + "/" + of + " cart: " + LastResult);
        }

        static void DoAddWalker(int step, int of)
        {
            OpenCampusScene();
            GameObject walker = WalkAroundCameraMenu.Add();
            SaveActiveScene();
            LastResult = "walk-around camera at " + walker.transform.position + ", scene saved";
            Log("step " + step + "/" + of + " walker: " + LastResult);
        }

        // ------------------------------------------------------------------ running and exiting

        static void Run(string name, Func<int> body)
        {
            Log(name + ": start (batch mode " + Application.isBatchMode + ")");
            int code;
            try
            {
                code = body();
            }
            catch (Exception e)
            {
                LastResult = name + " FAILED: " + e.Message;
                Debug.LogError(Prefix + LastResult + (e is CampusBuildException ? "" : "\n" + e));
                if (ExitWhenDone(name))
                {
                    EditorApplication.Exit(ExitFailed);
                    return;
                }

                throw;
            }

            Log(name + ": " + (code == ExitOk ? "done" : "stopped with exit code " + code) + ". " + LastResult);
            if (ExitWhenDone(name))
            {
                EditorApplication.Exit(code);
            }
        }

        static void Run(string name, Action body)
        {
            Run(name, () =>
            {
                body();
                return ExitOk;
            });
        }

        /// <summary>
        /// True only in a batch Editor started with -executeMethod naming this method: then the process ends here with
        /// the method's exit code. A resident Editor driven by `unity command` is never closed.
        /// </summary>
        static bool ExitWhenDone(string method)
        {
            if (!Application.isBatchMode) return false;
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
            {
                if (string.Equals(args[i], "-executeMethod", StringComparison.OrdinalIgnoreCase)
                    && args[i + 1].EndsWith("CampusBatch." + method, StringComparison.Ordinal))
                {
                    return true;
                }
            }

            return false;
        }

        static void Log(string line)
        {
            Debug.Log(Prefix + line);
        }

        static string StringArg(string flag, string fallback)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
            {
                if (string.Equals(args[i], flag, StringComparison.OrdinalIgnoreCase)) return args[i + 1];
            }

            return fallback;
        }

        static int IntArg(string flag, int fallback)
        {
            int value;
            return int.TryParse(StringArg(flag, ""), NumberStyles.Integer, CultureInfo.InvariantCulture, out value) && value > 0 ? value : fallback;
        }

        /// <summary>-outDir, else &lt;project&gt;/Screenshots (the folder above Assets).</summary>
        static string OutDir()
        {
            string projectRoot = Path.GetDirectoryName(Application.dataPath);
            string dir = Path.GetFullPath(StringArg("-outDir", Path.Combine(projectRoot, "Screenshots")));
            Directory.CreateDirectory(dir);
            return dir;
        }

        /// <summary>Makes the campus scene the open scene (a batch Editor starts with an empty one).</summary>
        static void OpenCampusScene()
        {
            if (CampusSceneBuilder.FindCampusRoot(SceneManager.GetActiveScene()) != null) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(CampusSceneBuilder.ScenePath) == null)
            {
                throw new CampusBuildException("No scene at " + CampusSceneBuilder.ScenePath + ": run BuildCampusScene first.");
            }

            EditorSceneManager.OpenScene(CampusSceneBuilder.ScenePath, OpenSceneMode.Single);
            if (CampusSceneBuilder.FindCampusRoot(SceneManager.GetActiveScene()) == null)
            {
                throw new CampusBuildException(CampusSceneBuilder.ScenePath + " has no campus in it: run BuildCampusScene again.");
            }
        }

        static void SaveActiveScene()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!EditorSceneManager.SaveScene(scene, scene.path))
            {
                throw new CampusBuildException("Unity did not save " + scene.path + ".");
            }

            AssetDatabase.SaveAssets();
        }

        // ------------------------------------------------------------------ screenshots

        struct View
        {
            public string name;
            public Vector3 position;
            public Vector3 lookAt;
            public float fieldOfView;
        }

        /// <summary>
        /// The three views, placed from the manifest: an overview from the south over the buildings' box; the main walk
        /// at 1.6 m eye height at the start of the route's longest southward run, looking along it; the Student Union's
        /// west front from 30 m west of it, at 1.7 m, looking at its middle.
        /// </summary>
        static View[] Views(CampusManifest manifest, List<string> problems)
        {
            List<View> views = new List<View>();

            float minE = float.MaxValue, maxE = float.MinValue, minN = float.MaxValue, maxN = float.MinValue;
            CampusBuildingEntry union = null;
            for (int i = 0; i < manifest.BuildingCount; i++)
            {
                float a, b, c, d;
                if (!manifest.buildings[i].TryGetFootprintBounds(out a, out b, out c, out d)) continue;
                minE = Mathf.Min(minE, a); maxE = Mathf.Max(maxE, b); minN = Mathf.Min(minN, c); maxN = Mathf.Max(maxN, d);
                string name = manifest.buildings[i].name ?? "";
                if (union == null && name.IndexOf("Student Union", StringComparison.OrdinalIgnoreCase) >= 0) union = manifest.buildings[i];
            }

            if (minE < maxE)
            {
                float ce = 0.5f * (minE + maxE), cn = 0.5f * (minN + maxN), size = Mathf.Max(maxE - minE, maxN - minN);
                views.Add(new View { name = "overview", position = CampusFrame.ToUnity(ce, cn - 0.6f * size, 0.55f * size),
                    lookAt = CampusFrame.ToUnity(ce, cn, 0f), fieldOfView = 55f });
            }
            else
            {
                problems.Add("overview: the manifest has no building footprints to frame");
            }

            Vector3 walkFrom, walkTowards;
            if (TryMainWalkSouth(manifest, out walkFrom, out walkTowards))
            {
                Vector3 eye = Ground(walkFrom) + Vector3.up * 1.6f;
                views.Add(new View { name = "main_walk_south", position = eye, lookAt = eye + walkTowards * 20f - Vector3.up * 1.0f, fieldOfView = 60f });
            }
            else
            {
                problems.Add("main_walk_south: the route has no stretch heading south");
            }

            float ue, uw, us, un;
            if (union != null && union.TryGetFootprintBounds(out uw, out ue, out us, out un))
            {
                float mid = 0.5f * (us + un);
                Vector3 eye = Ground(CampusFrame.ToUnity(uw - 30f, mid)) + Vector3.up * 1.7f;
                views.Add(new View { name = "student_union_west", position = eye, lookAt = CampusFrame.ToUnity(uw, mid, 5f), fieldOfView = 60f });
            }
            else
            {
                problems.Add("student_union_west: no building named Student Union in the manifest");
            }

            return views.ToArray();
        }

        /// <summary>The start and direction of the longest run of route segments heading within 25 deg of south.</summary>
        static bool TryMainWalkSouth(CampusManifest manifest, out Vector3 start, out Vector3 direction)
        {
            start = Vector3.zero;
            direction = Vector3.back;
            CampusPoint3[] w = manifest.route != null ? manifest.route.waypoints : null;
            if (w == null || w.Length < 2) return false;
            float best = 0f;
            int runStart = -1;
            float runLength = 0f;
            for (int i = 1; i <= w.Length; i++)
            {
                bool south = false;
                float length = 0f;
                if (i < w.Length)
                {
                    float de = w[i].e - w[i - 1].e, dn = w[i].n - w[i - 1].n;
                    length = Mathf.Sqrt(de * de + dn * dn);
                    south = length > 1e-3f && dn < 0f && Mathf.Abs(de) <= Mathf.Tan(25f * Mathf.Deg2Rad) * -dn;
                }

                if (south)
                {
                    if (runStart < 0) { runStart = i - 1; runLength = 0f; }
                    runLength += length;
                }
                else if (runStart >= 0)
                {
                    if (runLength > best)
                    {
                        best = runLength;
                        start = w[runStart].ToUnity();
                        Vector3 end = w[i - 1].ToUnity();
                        Vector3 flat = end - start;
                        flat.y = 0f;
                        direction = flat.normalized;
                    }

                    runStart = -1;
                }
            }

            return best > 0f;
        }

        /// <summary>The first collider straight below a point, from 300 m up (u = 0 when there is none).</summary>
        static Vector3 Ground(Vector3 at)
        {
            RaycastHit hit;
            Vector3 from = new Vector3(at.x, 300f, at.z);
            return Physics.Raycast(from, Vector3.down, out hit, 400f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                ? hit.point
                : new Vector3(at.x, 0f, at.z);
        }

        static void Capture(View view, int width, int height, string path)
        {
            GameObject holder = new GameObject("CampusBatchCamera");
            RenderTexture target = new RenderTexture(width, height, 24);
            Texture2D picture = new Texture2D(width, height, TextureFormat.RGB24, false);
            RenderTexture previous = RenderTexture.active;
            try
            {
                holder.transform.SetPositionAndRotation(view.position, Quaternion.LookRotation(view.lookAt - view.position, Vector3.up));
                Camera camera = holder.AddComponent<Camera>();
                camera.nearClipPlane = 0.05f;
                camera.farClipPlane = 2000f;
                camera.fieldOfView = view.fieldOfView;
                CampusUrpSetup.EnablePostProcessing(camera);
                camera.targetTexture = target;
                camera.Render();
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0f, 0f, width, height), 0, 0);
                picture.Apply();
                File.WriteAllBytes(path, picture.EncodeToPNG());
                camera.targetTexture = null;
            }
            finally
            {
                RenderTexture.active = previous;
                target.Release();
                Object.DestroyImmediate(target);
                Object.DestroyImmediate(picture);
                Object.DestroyImmediate(holder);
            }
        }

        // ------------------------------------------------------------------ report

        [Serializable]
        public sealed class NameCount
        {
            public string name;
            public int count;
        }

        [Serializable]
        public sealed class LayerReport
        {
            public string layer;
            public bool filesPresent;
            public bool inScene;
            public string manifestProblem;
            public int manifestNodes;
            public int markedObjects;
        }

        [Serializable]
        public sealed class AnchorReport
        {
            public bool bound;
            public float eastMetres;
            public float northMetres;
            public float upMetres;
            public float handedness;
            public float worstAnchorErrorMetres;
            public bool scaleAndAxesOk;
        }

        [Serializable]
        public sealed class DoorReport
        {
            public int inManifest;
            public int controllers;
            public int leaves;
            public string[] withoutController;
        }

        [Serializable]
        public sealed class NavMeshReport
        {
            public bool peopleBaked;
            public bool cartBaked;
            public string cartAgentType;
            public double totalAreaSquareMetres;
        }

        [Serializable]
        public sealed class BatchReport
        {
            public string generated;
            public string scene;
            public string renderPipeline;
            public string note = "Simulation only: this describes the model in Unity, not the real campus.";
            public bool ok;
            public string[] errors;
            public string[] warnings;
            public AnchorReport anchors;
            public LayerReport[] layers;
            public NameCount[] markedObjectsBySurface;
            public NameCount[] collidersByType;
            public DoorReport doors;
            public NavMeshReport navmesh;
            public int people;
            public bool cartInScene;
            public bool walkAroundCameraInScene;
        }

        public static BatchReport MakeReport()
        {
            List<string> errors = new List<string>();
            List<string> warnings = new List<string>();
            BatchReport r = new BatchReport();
            Scene scene = SceneManager.GetActiveScene();
            r.generated = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture);
            r.scene = scene.path;
            r.renderPipeline = CampusUrpSetup.DescribePipeline();
            GameObject campus = CampusSceneBuilder.FindCampusRoot(scene);
            GameObject[] roots = scene.GetRootGameObjects();

            // Anchors: 1:1 and the axes, as the scene builder measures them.
            r.anchors = new AnchorReport();
            CampusAnchors anchors = campus != null ? campus.GetComponent<CampusAnchors>() : null;
            if (anchors != null && anchors.IsBound)
            {
                CampusAxesMeasurement m = anchors.Measure();
                r.anchors.bound = true;
                r.anchors.eastMetres = m.eastMetres;
                r.anchors.northMetres = m.northMetres;
                r.anchors.upMetres = m.upMetres;
                r.anchors.handedness = m.handedness;
                r.anchors.worstAnchorErrorMetres = m.MaxPositionErrorMetres;
                r.anchors.scaleAndAxesOk = m.MaxDistanceErrorMetres <= CampusSceneBuilder.AnchorToleranceMetres
                    && m.MaxPositionErrorMetres <= CampusSceneBuilder.AnchorToleranceMetres && !m.IsMirrored;
            }

            if (!r.anchors.scaleAndAxesOk) errors.Add("anchors: scale or axes wrong, or not bound");

            // Layers.
            List<LayerReport> layers = new List<LayerReport>();
            for (int l = 0; l < CampusLayerManifest.KnownLayers.Length; l++)
            {
                LayerReport lr = new LayerReport();
                lr.layer = CampusLayerManifest.KnownLayers[l];
                string problem;
                CampusLayerManifest manifest = CampusLayerLoader.TryLoadManifest(lr.layer, out lr.filesPresent, out problem);
                lr.manifestProblem = problem ?? "";
                lr.manifestNodes = manifest != null ? manifest.NodeCount : 0;
                string rootName = CampusLayerManifest.RootNodeName(lr.layer);
                for (int i = 0; i < roots.Length && !lr.inScene; i++)
                {
                    lr.inScene = roots[i].name == rootName || CampusAnchors.FindDeep(roots[i].transform, rootName) != null;
                }

                layers.Add(lr);
                if (lr.filesPresent && !lr.inScene) errors.Add("layer " + lr.layer + " is in Campus/ but not in the scene" + (problem != null ? ": " + problem : ""));
                if (!lr.filesPresent) warnings.Add("layer " + lr.layer + " is not in Campus/ (the truth layer stands for it)");
            }

            // Marks and colliders.
            SortedDictionary<string, int> bySurface = new SortedDictionary<string, int>(StringComparer.Ordinal);
            SortedDictionary<string, int> byType = new SortedDictionary<string, int>(StringComparer.Ordinal);
            for (int i = 0; i < roots.Length; i++)
            {
                CampusSurface[] marks = roots[i].GetComponentsInChildren<CampusSurface>(true);
                for (int k = 0; k < marks.Length; k++)
                {
                    string key = marks[k].Layer + "/" + marks[k].Kind;
                    int n;
                    bySurface.TryGetValue(key, out n);
                    bySurface[key] = n + 1;
                    LayerReport owner = layers.Find(x => x.layer == marks[k].Layer);
                    if (owner != null) owner.markedObjects++;
                }

                Collider[] colliders = roots[i].GetComponentsInChildren<Collider>(true);
                for (int k = 0; k < colliders.Length; k++)
                {
                    MeshCollider mc = colliders[k] as MeshCollider;
                    string type = colliders[k].isTrigger ? "trigger " + colliders[k].GetType().Name
                        : mc != null ? (mc.convex ? "MeshCollider convex" : "MeshCollider") : colliders[k].GetType().Name;
                    int n;
                    byType.TryGetValue(type, out n);
                    byType[type] = n + 1;
                }
            }

            r.layers = layers.ToArray();
            r.markedObjectsBySurface = ToCounts(bySurface);
            r.collidersByType = ToCounts(byType);

            // Doors.
            r.doors = new DoorReport();
            Dictionary<string, DoorController> controllers = new Dictionary<string, DoorController>(StringComparer.Ordinal);
            for (int i = 0; i < roots.Length; i++)
            {
                DoorController[] found = roots[i].GetComponentsInChildren<DoorController>(true);
                for (int k = 0; k < found.Length; k++)
                {
                    controllers[found[k].DoorId] = found[k];
                    r.doors.leaves += found[k].LeafCount;
                }
            }

            r.doors.controllers = controllers.Count;
            bool present;
            string doorProblem;
            CampusLayerManifest buildings = CampusLayerLoader.TryLoadManifest(CampusLayerManifest.Buildings, out present, out doorProblem);
            List<string> missingDoors = new List<string>();
            if (buildings != null && buildings.doors != null)
            {
                r.doors.inManifest = buildings.DoorCount;
                for (int d = 0; d < buildings.doors.Length; d++)
                {
                    if (!controllers.ContainsKey(buildings.doors[d].id)) missingDoors.Add(buildings.doors[d].id);
                }
            }

            r.doors.withoutController = missingDoors.ToArray();
            if (missingDoors.Count > 0) errors.Add(missingDoors.Count + " door(s) of the buildings manifest have no DoorController");

            // NavMeshes.
            r.navmesh = new NavMeshReport();
            for (int i = 0; i < roots.Length; i++)
            {
                NavMeshSurface surface = roots[i].GetComponent<NavMeshSurface>();
                if (surface == null) continue;
                if (roots[i].name == CampusSceneBuilder.NavMeshObjectName) r.navmesh.peopleBaked = surface.navMeshData != null;
                if (roots[i].name == CampusSceneBuilder.CartNavMeshObjectName)
                {
                    r.navmesh.cartBaked = surface.navMeshData != null;
                    r.navmesh.cartAgentType = NavMesh.GetSettingsNameFromID(surface.agentTypeID);
                }
            }

            r.navmesh.totalAreaSquareMetres = Math.Round(TriangulationArea(NavMesh.CalculateTriangulation()), 1);
            if (!r.navmesh.peopleBaked) errors.Add("the people's NavMesh is not baked");
            if (!r.navmesh.cartBaked) errors.Add("the cart's NavMesh is not baked");

            // What else stands in the scene.
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].GetComponentInChildren<CartAgent>(true) != null) r.cartInScene = true;
                if (roots[i].GetComponentInChildren<WalkAroundCamera>(true) != null) r.walkAroundCameraInScene = true;
                if (roots[i].GetComponentInChildren<Pedestrians>(true) != null) r.people++;
            }

            if (campus == null) errors.Add("no campus in the active scene");
            r.errors = errors.ToArray();
            r.warnings = warnings.ToArray();
            r.ok = errors.Count == 0;
            return r;
        }

        static NameCount[] ToCounts(SortedDictionary<string, int> counts)
        {
            List<NameCount> list = new List<NameCount>();
            foreach (KeyValuePair<string, int> pair in counts)
            {
                list.Add(new NameCount { name = pair.Key, count = pair.Value });
            }

            return list.ToArray();
        }

        static double TriangulationArea(NavMeshTriangulation triangulation)
        {
            if (triangulation.vertices == null || triangulation.indices == null) return 0.0;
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
    }
}
