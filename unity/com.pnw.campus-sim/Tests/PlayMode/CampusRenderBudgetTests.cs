// SPDX-License-Identifier: Apache-2.0
//
// Play mode: what the campus costs to draw, held to budgets so it cannot slip again (docs/unity/life.md,
// "Performance"). In the scene PNW > Build Campus Scene saved, the clock is run through the 10:50 class change (the
// busiest walks of the day) and a 1280 x 720 camera renders three fixed views: the class change at cart height, the
// car park the screenshots show, and the main walk at 21:30 with every lamp lit. At each it counts batches and shadow
// casters (Unity's render counters, per render) and fails when one is over its budget; the budgets are about 20 %
// above what was reached on 18 Dec 2026 (GPU Resident Drawer on), with and without the private interiors layer
// (CampusInteriorCulling draws a building's interior only near the camera). The milliseconds are logged, never
// asserted: they depend on the machine. The other cameras are switched off while it renders. Simulation only.

using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using NUnit.Framework;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using Debug = UnityEngine.Debug;

namespace Pnw.CampusSim.Tests
{
    public sealed class CampusRenderBudgetTests
    {
        const string ScenePath = "Assets/Scenes/PnwHammondCampus.unity";
        const int Width = 1280, Height = 720, Renders = 20;

        /// <summary>A fixed view and its budgets (without, with the interiors layer).</summary>
        struct View
        {
            public string name;
            public Vector3 eye, look;
            public float fov;
            public long batches, casters, batchesInteriors, castersInteriors;
        }

        // Reached on 18 Dec 2026 (scratch project, Apple M-series, Metal), budgets about 20 % above:
        //   class_change      batches 3110, casters 2159 (with the 976k-triangle interiors 4479, 2822)
        //   car_park          batches 3102, casters 1669 (with interiors 4937, 2314)
        //   main_walk_night   batches  973, casters    0 (with interiors 1335,    0)
        static readonly View ClassChange = new View
        {
            name = "class_change", eye = new Vector3(-17f, 1.0f, 6f), look = new Vector3(-22f, 1.0f, 18f), fov = 70f,
            batches = 3700, casters = 2600, batchesInteriors = 5400, castersInteriors = 3400,
        };

        static readonly View MainWalkNight = new View
        {
            name = "main_walk_night", eye = new Vector3(-68f, 1.75f, -78.1f), look = new Vector3(-68f, 0.75f, -98.1f), fov = 60f,
            batches = 1200, casters = 100, batchesInteriors = 1600, castersInteriors = 100,
        };

        static readonly string[] Counters = { "Batches Count", "Shadow Casters Count", "SetPass Calls Count", "Draw Calls Count" };

        [UnityTest]
        public IEnumerator ThreeViews_StayWithinTheirBudgets()
        {
#if UNITY_EDITOR
            if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(ScenePath) == null)
            {
                Assert.Ignore("No scene at " + ScenePath + ": run CampusBatch.BuildAll first.");
            }

            AsyncOperation load = UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
            while (!load.isDone) yield return null;
            for (int i = 0; i < 5; i++) yield return null;

            CampusClock clock = CampusClock.Active;
            ParkingLots lots = Object.FindFirstObjectByType<ParkingLots>();
            if (!CampusLife.DecorOn || clock == null || lots == null || lots.StallCount == 0)
            {
                Assert.Ignore("No decoration, clock or car park in this scene: nothing to hold to the budgets.");
            }

            bool interiors = Object.FindFirstObjectByType<CampusInteriorCulling>() != null;
            List<string> over = new List<string>();

            // Through the 10:50 class change, ten times faster, to 10:52.
            clock.SetNow(10f + 49.5f / 60f, 10f);
            double day;
            float scale;
            while (CampusClock.TryGetSecondsOfDay(out day, out scale) && day < 10.0 * 3600.0 + 52.0 * 60.0) yield return null;
            clock.SetNow(10f + 52f / 60f, 1f);
            yield return Measure(ClassChange, interiors, over);
            yield return Measure(CarPark(lots), interiors, over);

            clock.SetNow(21.5f, 1f);
            double start = CampusLife.SimTime;
            while (CampusLife.SimTime - start < 4.0) yield return null;     // the lamps' groups switch within a few seconds
            yield return Measure(MainWalkNight, interiors, over);

            Assert.That(over, Is.Empty, string.Join("; ", over.ToArray()));
#else
            Assert.Ignore("Editor only.");
            yield break;
#endif
        }

        /// <summary>The screenshots' car park view (CampusBatch.Views): over the corner of every stall, 6 m up.</summary>
        static View CarPark(ParkingLots lots)
        {
            Bounds stalls = new Bounds(lots.Stall(0).centre, Vector3.zero);
            for (int i = 1; i < lots.StallCount; i++) stalls.Encapsulate(lots.Stall(i).centre);
            Vector3 e = stalls.center + new Vector3(stalls.extents.x + 14f, 0f, -stalls.extents.z - 10f);
            RaycastHit hit;
            float ground = Physics.Raycast(new Vector3(e.x, 300f, e.z), Vector3.down, out hit, 400f) ? hit.point.y : 0f;
            return new View
            {
                name = "car_park", eye = new Vector3(e.x, ground + 6f, e.z), look = stalls.center + Vector3.up * 0.5f, fov = 60f,
                batches = 3700, casters = 2000, batchesInteriors = 5900, castersInteriors = 2800,
            };
        }

        static IEnumerator Measure(View view, bool interiors, List<string> over)
        {
            List<Camera> others = new List<Camera>();
            foreach (Camera c in Camera.allCameras)
            {
                c.enabled = false;
                others.Add(c);
            }

            GameObject holder = new GameObject("BudgetCamera");
            holder.transform.SetPositionAndRotation(view.eye, Quaternion.LookRotation(view.look - view.eye));
            Camera cam = holder.AddComponent<Camera>();
            RenderTexture rt = new RenderTexture(Width, Height, 24);
            cam.fieldOfView = view.fov;
            cam.farClipPlane = 2000f;
            cam.targetTexture = rt;
            CampusInteriorCulling culling = Object.FindFirstObjectByType<CampusInteriorCulling>();
            if (culling != null) culling.RefreshNow();
            yield return null;                       // renderer changes reach the GPU Resident Drawer at the frame's start

            List<ProfilerRecorder> rec = new List<ProfilerRecorder>();
            foreach (string c in Counters) rec.Add(ProfilerRecorder.StartNew(ProfilerCategory.Render, c));
            Texture2D one = new Texture2D(1, 1, TextureFormat.RGB24, false);
            for (int i = 0; i < 3; i++) cam.Render();
            yield return null;
            Stopwatch watch = Stopwatch.StartNew();
            for (int i = 0; i < Renders; i++)
            {
                cam.Render();
                RenderTexture.active = rt;
                one.ReadPixels(new Rect(0, 0, 1, 1), 0, 0);     // waits for the GPU: the time is the whole render
            }

            double ms = watch.Elapsed.TotalMilliseconds / Renders;
            RenderTexture.active = null;
            yield return null;
            long[] per = new long[Counters.Length];
            for (int i = 0; i < rec.Count; i++)
            {
                per[i] = rec[i].Valid ? rec[i].LastValue / Renders : -1;
                rec[i].Dispose();
            }

            long batchBudget = interiors ? view.batchesInteriors : view.batches;
            long casterBudget = interiors ? view.castersInteriors : view.casters;
            Debug.Log("[Budget] " + view.name + (interiors ? " (interiors)" : "") + ": " + ms.ToString("0.00") + " ms a render (logged only); batches "
                + per[0] + " of " + batchBudget + ", shadow casters " + per[1] + " of " + casterBudget + "; SetPass " + per[2] + ", draw calls " + per[3]
                + (culling != null ? "; interior storeys drawn " + culling.ShownCount + " of " + culling.GroupCount : ""));
            if (per[0] < 0 || per[1] < 0) over.Add(view.name + ": no render counters");
            if (per[0] > batchBudget) over.Add(view.name + ": " + per[0] + " batches, budget " + batchBudget);
            if (per[1] > casterBudget) over.Add(view.name + ": " + per[1] + " shadow casters, budget " + casterBudget);

            cam.targetTexture = null;
            Object.Destroy(holder);
            rt.Release();
            Object.Destroy(rt);
            Object.Destroy(one);
            foreach (Camera c in others) if (c != null) c.enabled = true;
        }
    }
}
