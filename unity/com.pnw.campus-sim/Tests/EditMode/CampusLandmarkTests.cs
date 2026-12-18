// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests for the landmarks layer (docs/unity/layers.md, "Landmarks") and what moves on the campus
// (docs/unity/life.md): the manifest's replaces_nodes and motions, how a replaced node is put away, LandmarkMotion's
// swing, spin and ring (deterministic from simulation time, no allocation per frame), the clock, the decoration
// switch, and, on the scene PNW > Build Campus Scene saves, that every replaced node is off and hits nothing, every
// collision-only node is hit and not drawn, every motion has its component about the manifest's axis, no replaced
// door has a controller, every alpha MASK material of the GLB clips, and nothing decorative carries a collider.
// The scene tests are Ignored when the landmarks layer is not in Campus/ (a missing layer is allowed).
// Simulation only.

using System;
using System.Collections.Generic;
using NUnit.Framework;
using Pnw.CampusSim.Editor;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Tests
{
    /// <summary>The landmarks manifest's own keys, read as the contract says. No scene.</summary>
    [TestFixture]
    public sealed class LandmarkManifestTests
    {
        const string Example = "{\"schema\": 1, \"layer\": \"landmarks\", \"units\": \"metres\", \"generator\": \"tools/unity_look/landmarks.py\","
            + "\"simulation_only\": true, \"hides_render_groups\": [], \"replaces_collider_groups\": [],"
            + "\"replaces_nodes\": [\"bldg_b13_walls\", \"door_bldg_13_a_leaf_l\", \"bldg_structure_bell_tower\"],"
            + "\"replaced_by\": [{\"node\": \"bldg_b13_walls\", \"part\": \"nelson\"}],"
            + "\"parts\": [\"bell_tower\", \"nelson\"],"
            + "\"nodes\": [{\"name\": \"lmk_bell_tower_steel\", \"category\": \"bell_tower\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": true, \"part\": \"bell_tower\"},"
            + "{\"name\": \"lmk_bell_tower_collision\", \"category\": \"landmark_collision\", \"render\": false, \"collider\": \"mesh\", \"surface\": \"structure\", \"static\": true, \"part\": \"bell_tower\"},"
            + "{\"name\": \"lmk_bell_tower_bell\", \"category\": \"bell\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": false, \"part\": \"bell_tower\"},"
            + "{\"name\": \"lmk_signs_flag_0\", \"category\": \"flag\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": false, \"part\": \"signs\"}],"
            + "\"doors\": [], \"animations\": [],"
            + "\"motions\": [{\"node\": \"lmk_bell_tower_bell\", \"kind\": \"swing\", \"axis_e\": -1.0, \"axis_n\": 0.0, \"axis_u\": 0.0, \"degrees\": 9.0, \"seconds\": 2.2},"
            + "{\"node\": \"lmk_signs_flag_0\", \"kind\": \"swing\", \"axis_e\": 0.0, \"axis_n\": 0.0, \"axis_u\": 1.0, \"degrees\": 14.0, \"seconds\": 5.0}],"
            + "\"materials\": [{\"name\": \"bell_tower_bell\", \"source\": \"flat PBR colour\"}],"
            + "\"notes\": [{\"part\": \"bell_tower\", \"what\": \"heights\", \"source\": \"2018 lidar\", \"confidence\": \"measured\"}]}";

        static CampusLayerManifest Read(string json)
        {
            string error;
            CampusLayerManifest m = CampusLayerManifest.FromJson(json, CampusLayerManifest.Landmarks, out error);
            Assert.IsNotNull(m, error);
            return m;
        }

        [Test]
        public void Example_ParsesAsTheContractSays()
        {
            CampusLayerManifest m = Read(Example);
            Assert.That(m.ReplacedNodeCount, Is.EqualTo(3), "replaces_nodes");
            Assert.IsTrue(m.Replaces("bldg_structure_bell_tower"), "one structure of the buildings layer, by its own name");
            Assert.IsFalse(m.Replaces("bldg_b13_roof"), "only the names listed");
            Assert.That(m.MotionCount, Is.EqualTo(2), "motions");
            Assert.That(m.motions[0].AxisUnity, Is.EqualTo(Vector3.left), "axis_e -1 is Unity -X");
            Assert.That(m.motions[1].AxisUnity, Is.EqualTo(Vector3.up), "axis_u is Unity +Y");
            Assert.That(m.parts.Length, Is.EqualTo(2), "parts");
            Assert.That(m.FindNode("lmk_bell_tower_collision").render, Is.False, "a collision-only node");
            CampusLayerNoteEntry[] notes = CampusLayerNotes.FromJson(Example);
            Assert.That(notes.Length, Is.EqualTo(1), "notes, read apart from the manifest");
            Assert.That(notes[0].confidence, Is.EqualTo("measured"));
        }

        [Test]
        public void Example_GroundNotesAsPlainStringsDoNotBreakIt()
        {
            Assert.DoesNotThrow(() => CampusLayerNotes.FromJson("{\"notes\": [\"a\", \"b\"]}"));
        }

        [TestCase("\"kind\": \"swing\", \"axis_e\": -1.0", "\"kind\": \"wobble\", \"axis_e\": -1.0", "an unknown kind")]
        [TestCase("\"degrees\": 9.0, \"seconds\": 2.2", "\"degrees\": 9.0, \"seconds\": 0", "a period of zero")]
        [TestCase("\"axis_e\": -1.0, \"axis_n\": 0.0, \"axis_u\": 0.0", "\"axis_e\": 0.0, \"axis_n\": 0.0, \"axis_u\": 0.0", "no axis")]
        [TestCase("{\"node\": \"lmk_bell_tower_bell\"", "{\"node\": \"lmk_nowhere\"", "a node that is not in the layer")]
        [TestCase("\"bldg_b13_walls\", \"door", "\"\", \"door", "an empty replaced name")]
        public void Manifest_IsRefused(string from, string to, string why)
        {
            string error;
            Assert.IsTrue(Example.Contains(from), "the test's own example has " + from);
            Assert.IsNull(CampusLayerManifest.FromJson(Example.Replace(from, to), CampusLayerManifest.Landmarks, out error), why);
            Assert.IsNotNull(error, why + ": says why");
        }

        [Test]
        public void ReplacesDoor_WhenAnyOfItsLeavesIsReplaced()
        {
            CampusLayerManifest m = Read(Example);
            CampusLayerDoorEntry door = new CampusLayerDoorEntry { id = "door_bldg_13_a", leaf_nodes = new[] { "door_bldg_13_a_leaf_l", "door_bldg_13_a_leaf_r" } };
            CampusLayerDoorEntry other = new CampusLayerDoorEntry { id = "door_bldg_05_c", leaf_nodes = new[] { "door_bldg_05_c_leaf" } };
            Assert.IsTrue(m.ReplacesDoor(door));
            Assert.IsFalse(m.ReplacesDoor(other));
            Assert.IsFalse(m.ReplacesDoor(null));
        }

        [Test]
        public void MotionWhen_BellRingsOnTheHourAndAnythingElseAlwaysMoves()
        {
            CampusLayerManifest m = Read(Example);
            Assert.That(CampusLayerLoader.MotionWhen(m.motions[0], m.FindNode("lmk_bell_tower_bell")), Is.EqualTo(LandmarkMotionWhen.OnTheHour));
            Assert.That(CampusLayerLoader.MotionWhen(m.motions[1], m.FindNode("lmk_signs_flag_0")), Is.EqualTo(LandmarkMotionWhen.Always));
            CampusLayerMotionEntry demand = new CampusLayerMotionEntry { node = "x", kind = "swing", when = "demand" };
            Assert.That(CampusLayerLoader.MotionWhen(demand, m.FindNode("lmk_bell_tower_bell")), Is.EqualTo(LandmarkMotionWhen.OnDemand), "the manifest's when wins");
        }
    }

    /// <summary>How a node another layer stands in for is put away. Objects made here, destroyed after.</summary>
    [TestFixture]
    public sealed class LandmarkReplaceTests
    {
        readonly List<Object> m_Made = new List<Object>();

        [TearDown]
        public void Clean()
        {
            for (int i = 0; i < m_Made.Count; i++)
            {
                if (m_Made[i] != null) Object.DestroyImmediate(m_Made[i]);
            }

            m_Made.Clear();
        }

        [Test]
        public void HideReplaced_SwitchesItOffAndTakesEveryColliderAway()
        {
            GameObject node = new GameObject("bldg_b13_walls");
            m_Made.Add(node);
            GameObject mesh = GameObject.CreatePrimitive(PrimitiveType.Cube);
            mesh.transform.SetParent(node.transform, false);
            node.AddComponent<BoxCollider>();
            GameObjectUtility.SetStaticEditorFlags(mesh, StaticEditorFlags.BatchingStatic | StaticEditorFlags.ContributeGI);
            Assert.IsFalse(CampusLayerLoader.IsHiddenReplaced(node.transform), "before");

            int removed = CampusLayerLoader.HideReplaced(node.transform);
            Assert.That(removed, Is.EqualTo(2), "the node's box and the cube's own collider");
            Assert.IsFalse(node.activeSelf, "switched off");
            Assert.IsFalse(mesh.GetComponent<MeshRenderer>().enabled, "not drawn");
            Assert.That(node.GetComponentsInChildren<Collider>(true).Length, Is.EqualTo(0), "hits nothing");
            Assert.That(GameObjectUtility.GetStaticEditorFlags(mesh), Is.EqualTo((StaticEditorFlags)0), "baked into nothing");
            Assert.IsTrue(CampusLayerLoader.IsHiddenReplaced(node.transform), "after");
        }

        [Test]
        public void AlphaClip_IsSeenAndCanBeSwitchedOn()
        {
            Material basis = GraphicsSettingsMaterial();
            Material material = new Material(basis);
            m_Made.Add(material);
            material.DisableKeyword(CampusLayerLoader.AlphaTestKeyword);
            material.renderQueue = 2000;
            Assert.IsFalse(CampusLayerLoader.ClipsAlpha(material), "an opaque material does not clip");
            Assert.IsTrue(CampusLayerLoader.MakeClip(material, 0.5f), "switched on");
            Assert.IsTrue(CampusLayerLoader.ClipsAlpha(material), "now it clips");
            Assert.IsTrue(CampusLayerLoader.IsAlphaMask(material), "and reads as a MASK material");
            Assert.IsFalse(CampusLayerLoader.MakeClip(material, 0.5f), "a second time changes nothing");
        }

        static Material GraphicsSettingsMaterial()
        {
            UnityEngine.Rendering.RenderPipelineAsset pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            if (pipeline != null && pipeline.defaultMaterial != null) return pipeline.defaultMaterial;
            return new Material(Shader.Find("Standard"));
        }
    }

    /// <summary>LandmarkMotion, the clock and the decoration switch. No scene.</summary>
    [TestFixture]
    public sealed class LandmarkMotionTests
    {
        readonly List<Object> m_Made = new List<Object>();

        [TearDown]
        public void Clean()
        {
            for (int i = 0; i < m_Made.Count; i++)
            {
                if (m_Made[i] != null) Object.DestroyImmediate(m_Made[i]);
            }

            m_Made.Clear();
        }

        LandmarkMotion Make(LandmarkMotionKind kind, LandmarkMotionWhen when, Vector3 axis, float degrees, float seconds)
        {
            GameObject go = new GameObject("lmk_test_" + kind + "_" + when);
            m_Made.Add(go);
            go.transform.localRotation = Quaternion.Euler(0f, 30f, 0f);
            LandmarkMotion motion = go.AddComponent<LandmarkMotion>();
            motion.Configure(kind, when, axis, degrees, seconds, 20f);
            return motion;
        }

        [Test]
        public void Swing_IsASineOfTheGivenAmplitudeAndPeriod()
        {
            Assert.That(LandmarkMotion.SwingAngle(0.0, 9f, 2.2f), Is.EqualTo(0f).Within(1e-5f));
            Assert.That(LandmarkMotion.SwingAngle(0.55, 9f, 2.2f), Is.EqualTo(9f).Within(1e-4f), "a quarter period: full swing");
            Assert.That(LandmarkMotion.SwingAngle(1.65, 9f, 2.2f), Is.EqualTo(-9f).Within(1e-4f), "three quarters: the other way");
            Assert.That(LandmarkMotion.SwingAngle(1000.0 * 2.2 + 0.55, 9f, 2.2f), Is.EqualTo(9f).Within(1e-3f), "the same a thousand periods later");
        }

        [Test]
        public void Spin_TurnsRoundAndWraps()
        {
            Assert.That(LandmarkMotion.SpinAngle(1.0, 0f, 4f), Is.EqualTo(90f).Within(1e-4f), "0 degrees means a full turn per period");
            Assert.That(LandmarkMotion.SpinAngle(5.0, 0f, 4f), Is.EqualTo(90f).Within(1e-3f), "wraps at 360");
            Assert.That(LandmarkMotion.SpinAngle(2.0, 60f, 1f), Is.EqualTo(120f).Within(1e-4f), "60 degrees a second");
        }

        [Test]
        public void RingEnvelope_BuildsUpHoldsAndDiesAway()
        {
            Assert.That(LandmarkMotion.RingEnvelope(-0.1, 20f), Is.EqualTo(0f));
            Assert.That(LandmarkMotion.RingEnvelope(0.0, 20f), Is.EqualTo(0f));
            Assert.That(LandmarkMotion.RingEnvelope(10.0, 20f), Is.EqualTo(1f).Within(1e-5f));
            Assert.That(LandmarkMotion.RingEnvelope(19.0, 20f), Is.GreaterThan(0f).And.LessThan(1f));
            Assert.That(LandmarkMotion.RingEnvelope(20.0, 20f), Is.EqualTo(0f));
        }

        [Test]
        public void RingingSince_OnTheHourOfTheClockAndOnDemand()
        {
            double since;
            double nineOClock = 9 * 3600.0;
            Assert.IsTrue(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnTheHour, 100.0, double.NegativeInfinity, 20f, true, nineOClock + 5.0, 1f, out since));
            Assert.That(since, Is.EqualTo(5.0).Within(1e-9), "five seconds past nine");
            Assert.IsFalse(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnTheHour, 100.0, double.NegativeInfinity, 20f, true, nineOClock + 25.0, 1f, out since),
                "twenty-five seconds past: done");
            Assert.IsFalse(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnTheHour, 100.0, double.NegativeInfinity, 20f, false, nineOClock, 1f, out since),
                "no clock in the scene: never on the hour");
            Assert.IsTrue(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnTheHour, 100.0, 97.0, 20f, true, nineOClock + 1800.0, 1f, out since), "on demand too");
            Assert.That(since, Is.EqualTo(3.0).Within(1e-9));
            Assert.IsFalse(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnDemand, 100.0, double.NegativeInfinity, 20f, true, nineOClock, 1f, out since),
                "on demand ignores the hour");
            Assert.IsTrue(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnDemand, 100.0, 90.0, 20f, true, nineOClock, 1f, out since));
            Assert.IsFalse(LandmarkMotion.RingingSince(LandmarkMotionWhen.Always, 100.0, 90.0, 20f, true, nineOClock, 1f, out since), "always never rings");
            Assert.IsTrue(LandmarkMotion.RingingSince(LandmarkMotionWhen.OnTheHour, 100.0, double.NegativeInfinity, 20f, true, nineOClock + 30.0, 2f, out since),
                "a clock twice as fast: 30 campus seconds are 15 simulated");
            Assert.That(since, Is.EqualTo(15.0).Within(1e-9));
        }

        [Test]
        public void Pose_IsAFunctionOfSimulationTimeAlone()
        {
            LandmarkMotion a = Make(LandmarkMotionKind.Swing, LandmarkMotionWhen.Always, Vector3.right, 14f, 5f);
            LandmarkMotion b = Make(LandmarkMotionKind.Swing, LandmarkMotionWhen.Always, Vector3.right, 14f, 5f);
            a.Apply(3.7);
            for (int i = 0; i < 50; i++) b.Apply(0.13 * i);
            b.Apply(3.7);
            Assert.That(Quaternion.Angle(a.transform.localRotation, b.transform.localRotation), Is.LessThan(1e-3f), "the same time, the same pose, whatever came before");
            float angle;
            double since;
            Assert.IsTrue(a.TryAngle(1.25, out angle, out since));
            Assert.That(angle, Is.EqualTo(14f).Within(1e-3f));
            a.Apply(1.25);
            Quaternion expected = Quaternion.Euler(0f, 30f, 0f) * Quaternion.AngleAxis(14f, Vector3.right);
            Assert.That(Quaternion.Angle(a.transform.localRotation, expected), Is.LessThan(1e-3f), "about the axis in its own frame, from its rest pose");
        }

        [Test]
        public void OnDemand_RestsUntilRungThenComesBackToRest()
        {
            LandmarkMotion bell = Make(LandmarkMotionKind.Swing, LandmarkMotionWhen.OnDemand, Vector3.right, 9f, 2.2f);
            Quaternion rest = bell.transform.localRotation;
            double now = CampusLife.SimTime;
            bell.Apply(now + 1.0);
            Assert.That(Quaternion.Angle(bell.transform.localRotation, rest), Is.LessThan(1e-4f), "not rung: at rest");
            bell.Ring();
            bell.Apply(now + 10.55);
            Assert.That(Quaternion.Angle(bell.transform.localRotation, rest), Is.GreaterThan(5f), "rung: swinging");
            bell.Apply(now + 25.0);
            Assert.That(Quaternion.Angle(bell.transform.localRotation, rest), Is.LessThan(1e-4f), "twenty seconds later: at rest again");
        }

        [Test]
        public void Apply_AllocatesNothing()
        {
            LandmarkMotion swing = Make(LandmarkMotionKind.Swing, LandmarkMotionWhen.Always, Vector3.right, 9f, 2.2f);
            LandmarkMotion spin = Make(LandmarkMotionKind.Spin, LandmarkMotionWhen.Always, Vector3.up, 0f, 4f);
            LandmarkMotion bell = Make(LandmarkMotionKind.Swing, LandmarkMotionWhen.OnTheHour, Vector3.right, 9f, 2.2f);
            for (int i = 0; i < 10; i++)
            {
                swing.Apply(i * 0.02);
                spin.Apply(i * 0.02);
                bell.Apply(i * 0.02);
            }

            long before = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 2000; i++)
            {
                swing.Apply(i * 0.02);
                spin.Apply(i * 0.02);
                bell.Apply(i * 0.02);
            }

            long after = GC.GetAllocatedBytesForCurrentThread();
            Assert.That(after - before, Is.EqualTo(0L), "bytes allocated by 6000 Apply calls");
        }

        [Test]
        public void Clock_RunsWithSimulationTime()
        {
            Assert.That(CampusClock.SecondsOfDayAt(9.8167f, 1f, 0.0), Is.EqualTo(35340.1).Within(0.5), "09:49:00");
            Assert.That(CampusClock.SecondsOfDayAt(23.5f, 1f, 3600.0), Is.EqualTo(1800.0).Within(1e-3), "wraps past midnight");
            Assert.That(CampusClock.SecondsIntoHour(9 * 3600.0 + 61.0), Is.EqualTo(61.0).Within(1e-9));
            Assert.That(CampusClock.Format(9 * 3600.0 + 58 * 60 + 30), Is.EqualTo("09:58:30"));
            double ofDay = CampusClock.SecondsOfDayAt(9.8167f, 1f, 660.0);
            Assert.That(CampusClock.SecondsIntoHour(ofDay), Is.LessThan(1.0), "the scene's clock reaches ten eleven minutes after Play");
        }

        [Test]
        public void Decoration_IsOffWithoutGraphicsAndForATrainer()
        {
            Assert.IsFalse(CampusLife.Decide(false, false, float.NaN), "no graphics device: off");
            Assert.IsFalse(CampusLife.Decide(false, false, 1f), "no graphics device: off even when asked");
            Assert.IsFalse(CampusLife.Decide(true, true, float.NaN), "a trainer connected: off");
            Assert.IsTrue(CampusLife.Decide(true, true, 1f), "a trainer that sent campus_decor = 1: on");
            Assert.IsFalse(CampusLife.Decide(true, false, 0f), "campus_decor = 0: off");
            Assert.IsTrue(CampusLife.Decide(true, false, float.NaN), "a person in the Editor: on");
            Assert.That(Traffic.DecideCount(10, 16, false, float.NaN), Is.EqualTo(0), "no cars in training unless vehicle_count is sent");
            Assert.That(Traffic.DecideCount(10, 16, false, 4f), Is.EqualTo(4), "vehicle_count wins");
            Assert.That(Traffic.DecideCount(10, 16, true, float.NaN), Is.EqualTo(10));
            Assert.That(Traffic.DecideCount(10, 16, true, 40f), Is.EqualTo(16), "never more than the pool");
        }

        [Test]
        public void Flag_WaveGrowsFromTheHoistAndRepeats()
        {
            Assert.That(FlagWave.Offset(0f, 2f, 0.16f, 1.15f, 3.3), Is.EqualTo(0f).Within(1e-6f), "the hoist stays on the pole");
            Assert.That(FlagWave.Offset(2f, 2f, 0.16f, 1.15f, 3.3), Is.EqualTo(FlagWave.Offset(2f, 2f, 0.16f, 1.15f, 3.3)), "the same time, the same shape");
            float most = 0f;
            for (int i = 0; i < 200; i++) most = Mathf.Max(most, Mathf.Abs(FlagWave.Offset(2f, 2f, 0.16f, 1.15f, i * 0.05)));
            Assert.That(most, Is.GreaterThan(0.1f).And.LessThan(0.16f * 2f * 1.35f + 1e-4f), "the fly end swings, within its bound");
        }
    }

    /// <summary>The landmarks layer in the built scene (the fixture's setup is in CampusLifeTests.cs).</summary>
    public sealed partial class CampusLayerSceneTests
    {
        /// <summary>The landmarks manifest when that layer is in the open scene, else null.</summary>
        static CampusLayerManifest LandmarksInScene()
        {
            bool present;
            string problem;
            CampusLayerManifest m = CampusLayerLoader.TryLoadManifest(CampusLayerManifest.Landmarks, out present, out problem);
            return m != null && FindInScene(CampusLayerManifest.RootNodeName(CampusLayerManifest.Landmarks)) != null ? m : null;
        }

        static Dictionary<string, Transform> SceneIndex()
        {
            Dictionary<string, Transform> byName = new Dictionary<string, Transform>(StringComparer.Ordinal);
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                Transform[] all = roots[r].GetComponentsInChildren<Transform>(true);
                for (int i = 0; i < all.Length; i++)
                {
                    if (!byName.ContainsKey(all[i].name)) byName.Add(all[i].name, all[i]);
                }
            }

            return byName;
        }

        [Test]
        public void Landmarks_EveryReplacedNodeIsOffAndHitsNothing()
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(CampusLayerManifest.Landmarks, out root);
            if (manifest.ReplacedNodeCount == 0) Assert.Ignore("The landmarks layer replaces nothing.");
            Dictionary<string, Transform> byName = SceneIndex();
            List<string> problems = new List<string>();
            for (int i = 0; i < manifest.replaces_nodes.Length; i++)
            {
                Transform node;
                if (!byName.TryGetValue(manifest.replaces_nodes[i], out node)) problems.Add(manifest.replaces_nodes[i] + ": in no layer of the scene");
                else if (!CampusLayerLoader.IsHiddenReplaced(node)) problems.Add(manifest.replaces_nodes[i] + ": still on, drawn or hit");
            }

            Debug.Log("[CampusSim test] landmarks: " + manifest.ReplacedNodeCount + " replaced nodes checked");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        [Test]
        public void Landmarks_CollisionOnlyNodesAreHitAndNotDrawn()
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(CampusLayerManifest.Landmarks, out root);
            Dictionary<string, Transform> byName = Index(root);
            List<string> problems = new List<string>();
            int checkedNodes = 0;
            for (int i = 0; i < manifest.NodeCount; i++)
            {
                CampusLayerNodeEntry entry = manifest.nodes[i];
                Transform node;
                if (entry.render || !byName.TryGetValue(entry.name, out node)) continue;
                checkedNodes++;
                Renderer[] renderers = node.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    if (renderers[r].enabled) problems.Add(entry.name + ": render false, but " + renderers[r].name + " is drawn");
                }

                if (entry.collider != CampusLayerManifest.ColliderNone && node.GetComponentsInChildren<Collider>(true).Length == 0)
                {
                    problems.Add(entry.name + ": collision only, but it has no collider");
                }
            }

            if (checkedNodes == 0) Assert.Ignore("The landmarks layer has no collision-only node.");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        [Test]
        public void Landmarks_EveryMotionTurnsAboutTheManifestsAxis()
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(CampusLayerManifest.Landmarks, out root);
            if (manifest.MotionCount == 0) Assert.Ignore("Nothing moves in the landmarks layer.");
            Dictionary<string, Transform> byName = Index(root);
            List<string> problems = new List<string>();
            for (int i = 0; i < manifest.motions.Length; i++)
            {
                CampusLayerMotionEntry motion = manifest.motions[i];
                Transform node;
                if (!byName.TryGetValue(motion.node, out node))
                {
                    problems.Add(motion.node + ": not in the scene");
                    continue;
                }

                LandmarkMotion mover = node.GetComponent<LandmarkMotion>();
                if (mover == null)
                {
                    problems.Add(motion.node + ": no LandmarkMotion");
                    continue;
                }

                Vector3 world = node.TransformDirection(mover.LocalAxis).normalized;
                Vector3 want = root.TransformDirection(motion.AxisUnity).normalized;
                if (Vector3.Angle(world, want) > 0.5f) problems.Add(motion.node + ": turns about " + CampusTestKit.V(world) + ", the manifest says " + CampusTestKit.V(want));
                if (Mathf.Abs(mover.Degrees - motion.degrees) > 1e-4f || Mathf.Abs(mover.Seconds - motion.seconds) > 1e-4f) problems.Add(motion.node + ": amplitude or period differ");
                if (GameObjectUtility.GetStaticEditorFlags(node.gameObject) != 0) problems.Add(motion.node + ": moves but is marked static");
                if (node.GetComponentsInChildren<Collider>(true).Length > 0) problems.Add(motion.node + ": moves and has a collider (looks never change a collider)");
            }

            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        [Test]
        public void Landmarks_NoReplacedDoorHasAController()
        {
            Transform root;
            LayerOrIgnore(CampusLayerManifest.Landmarks, out root);
            CampusLayerManifest landmarks = LandmarksInScene();
            bool present;
            string problem;
            CampusLayerManifest buildings = CampusLayerLoader.TryLoadManifest(CampusLayerManifest.Buildings, out present, out problem);
            if (buildings == null || buildings.DoorCount == 0) Assert.Ignore("No buildings layer doors.");
            HashSet<string> controlled = new HashSet<string>(StringComparer.Ordinal);
            DoorController[] all = Object.FindObjectsByType<DoorController>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++) controlled.Add(all[i].DoorId);
            List<string> problems = new List<string>();
            int replaced = 0;
            for (int d = 0; d < buildings.DoorCount; d++)
            {
                if (!landmarks.ReplacesDoor(buildings.doors[d])) continue;
                replaced++;
                if (controlled.Contains(buildings.doors[d].id)) problems.Add(buildings.doors[d].id + ": replaced, yet it has a DoorController");
            }

            if (replaced == 0) Assert.Ignore("The landmarks layer replaces no door.");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        [Test]
        public void Landmarks_EveryAlphaMaskMaterialClips()
        {
            Transform root;
            LayerOrIgnore(CampusLayerManifest.Landmarks, out root);
            Dictionary<string, float> masks = CampusLayerLoader.GlbMaskMaterials(CampusLayerLoader.GlbPath(CampusLayerManifest.Landmarks));
            if (masks.Count == 0) Assert.Ignore("The landmarks GLB has no alpha MASK material.");
            Dictionary<string, Material> used = new Dictionary<string, Material>(StringComparer.Ordinal);
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                Material[] materials = renderers[i].sharedMaterials;
                for (int m = 0; m < materials.Length; m++)
                {
                    if (materials[m] != null && !used.ContainsKey(materials[m].name)) used.Add(materials[m].name, materials[m]);
                }
            }

            List<string> problems = new List<string>();
            int seen = 0;
            foreach (KeyValuePair<string, float> mask in masks)
            {
                Material material;
                if (!used.TryGetValue(mask.Key, out material)) continue;
                seen++;
                if (!CampusLayerLoader.ClipsAlpha(material))
                {
                    problems.Add(mask.Key + ": MASK in the GLB, in Unity keyword " + material.IsKeywordEnabled(CampusLayerLoader.AlphaTestKeyword)
                        + ", queue " + material.renderQueue + ", shader " + material.shader.name);
                }
            }

            Debug.Log("[CampusSim test] landmarks: " + masks.Count + " MASK materials in the GLB, " + seen + " used in the scene");
            Assert.That(seen, Is.GreaterThan(0), "no MASK material of the GLB is on any landmark renderer (names changed on import?)");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        [Test]
        public void Life_NothingDecorativeHasACollider()
        {
            List<string> problems = new List<string>();
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                CampusDecor[] decor = roots[r].GetComponentsInChildren<CampusDecor>(true);
                for (int i = 0; i < decor.Length; i++)
                {
                    if (decor[i].GetComponentsInChildren<Collider>(true).Length > 0) problems.Add(decor[i].name + ": decoration with a collider");
                }

                FlagWave[] flags = roots[r].GetComponentsInChildren<FlagWave>(true);
                for (int i = 0; i < flags.Length; i++)
                {
                    if (flags[i].GetComponentsInChildren<Collider>(true).Length > 0) problems.Add(flags[i].name + ": a waving flag with a collider");
                }
            }

            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }
    }
}
