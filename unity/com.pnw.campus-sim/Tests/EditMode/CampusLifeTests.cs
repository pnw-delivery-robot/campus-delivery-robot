// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests for the second pass (docs/unity/life.md): the lawn's force law, the layer manifests, the physic
// material table, and, on the scene PNW > Build Campus Scene saves, the look layers (hidden groups, replaced
// colliders, every layer node's collider) and the doors (a DoorController per door, its hinges where the manifest
// says, its leaves swinging to the side the manifest says).
//
// NEVER RUN IN UNITY: written on 10 Dec 2026 on a machine without a Unity Editor. Compiled with Roslyn (C# 9)
// against stand-ins whose signatures were read in UnityCsReference 6000.3.30f1, com.unity.ai.navigation 2.0.17
// and NUnit 3; the expected numbers of LawnDragLawTests were worked out in numpy from cart.json of 10 Dec 2026 and
// cart_gazebo/plugins/terrain_drag.py's own formula (tag gazebo-final) (docs/unity/life.md, "Lawn drag"). Simulation only.
//
// The layer and door tests need the built scene and the layer files; a layer that is not in Campus/ makes its tests
// Ignored, not failed, because a missing layer is allowed (docs/unity/layers.md: "A layer that is missing changes
// nothing").

using System;
using System.Collections.Generic;
using NUnit.Framework;
using Pnw.CampusSim.Editor;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Tests
{
    /// <summary>The lawn's rolling resistance, checked against the table in docs/unity/life.md. No physics, no scene.</summary>
    [TestFixture]
    public sealed class LawnDragLawTests
    {
        // cart.json of 10 Dec 2026 (params/cart.yaml): 16.88 kg; centre of mass x = -0.16361 m (body at -0.162 plus
        // wheels and casters, CartConfig.TryTotalMassAndCom); driven wheels at x 0, y +-0.24; casters at
        // x = pin_x - trail = -0.43, y +-0.155. g = 9.81.
        const float Mass = 16.88f;
        const float G = 9.81f;
        const float ComX = -0.16361137f;
        static readonly float[] WheelX = { 0f, 0f, -0.43f, -0.43f };
        static readonly float[] WheelY = { 0.24f, -0.24f, 0.155f, -0.155f };

        // terrain_drag.py printed 51 N per driven wheel and 31 N per caster of 165 N for the Gazebo cart.
        const float DrivenLoad = 51.2931f;
        const float CasterLoad = 31.5033f;

        [Test]
        public void StandingLoads_AreTheGazeboShares()
        {
            float[] loads = LawnDragLaw.StandingLoads(Mass * G, ComX, 0f, WheelX, WheelY);
            Assert.That(loads.Length, Is.EqualTo(4), "one load per wheel");
            Assert.That(loads[0], Is.EqualTo(DrivenLoad).Within(0.01f), "left driven wheel, N");
            Assert.That(loads[1], Is.EqualTo(DrivenLoad).Within(0.01f), "right driven wheel, N");
            Assert.That(loads[2], Is.EqualTo(CasterLoad).Within(0.01f), "left caster, N");
            Assert.That(loads[3], Is.EqualTo(CasterLoad).Within(0.01f), "right caster, N");
            Assert.That(loads[0] + loads[1] + loads[2] + loads[3], Is.EqualTo(Mass * G).Within(0.01f), "the loads add up to the weight");
        }

        /// <summary>The table of docs/unity/life.md: (0.2 + 0.2 per m/s) x load, faded to zero under 0.05 m/s.</summary>
        [TestCase(DrivenLoad, 0.0f, 0.0f)]
        [TestCase(DrivenLoad, 0.025f, 5.258f)]
        [TestCase(DrivenLoad, 0.05f, 10.772f)]
        [TestCase(DrivenLoad, 0.3f, 13.336f)]
        [TestCase(DrivenLoad, 0.6f, 16.414f)]
        [TestCase(DrivenLoad, 0.8f, 18.466f)]
        [TestCase(DrivenLoad, -0.6f, 16.414f)]
        [TestCase(CasterLoad, 0.6f, 10.081f)]
        [TestCase(CasterLoad, 0.8f, 11.341f)]
        public void Force_MatchesTheTable(float load, float speed, float expected)
        {
            Assert.That(LawnDragLaw.Force(load, speed), Is.EqualTo(expected).Within(0.005f),
                "lawn force on a wheel carrying " + load + " N at " + speed + " m/s");
        }

        [Test]
        public void Force_UsesTheGazeboNumbers()
        {
            Assert.That(LawnDragLaw.DefaultCrr, Is.EqualTo(0.2f), "ground.turf crr in worlds_src/pnw_hammond_extra.yaml");
            Assert.That(LawnDragLaw.DefaultCrrPerMps, Is.EqualTo(0.2f), "ground.turf crr_per_mps");
            Assert.That(LawnDragLaw.DefaultFadeBelowMps, Is.EqualTo(0.05f), "terrain_drag.py FADE_BELOW_MPS");
        }

        /// <summary>Where a side settles with both its wheels on lawn: drag = torque cap / wheel radius.</summary>
        [TestCase(2.29f, 0.383f)]
        [TestCase(2.26f, 0.365f)]
        [TestCase(4.59f, 1.772f)]
        public void SustainedSpeed_MatchesTheTable(float torqueNm, float expected)
        {
            float side = DrivenLoad + CasterLoad;
            Assert.That(LawnDragLaw.SustainedSpeed(torqueNm / 0.1f, side, 0.2f, 0.2f), Is.EqualTo(expected).Within(0.002f),
                "sustained speed at " + torqueNm + " N.m on a 0.1 m wheel");
        }

        /// <summary>
        /// The drive's ramp (DiffDrive.Ramp, 1 m/s2 up) and the lawn together, stepped at 0.02 s for 20 s: on lawn a
        /// side asked for 0.8 m/s settles at the sustained speed; on a walk it gets the full 0.8 m/s.
        /// </summary>
        [Test]
        public void StepSideSpeed_SettlesWhereTheMotorMeetsTheDrag()
        {
            float sideMass = 0.5f * Mass;
            float cap = 2.29f / 0.1f;
            float onLawn = Run(sideMass, cap, true);
            float onWalk = Run(sideMass, cap, false);
            float expected = LawnDragLaw.SustainedSpeed(cap, DrivenLoad + CasterLoad, 0.2f, 0.2f);
            Assert.That(onLawn, Is.EqualTo(expected).Within(0.01f), "on lawn, m/s");
            Assert.That(onWalk, Is.EqualTo(0.8f).Within(1e-4f), "on a walk, m/s (the cap never binds there)");
        }

        static float Run(float sideMass, float cap, bool lawn)
        {
            const float dt = 0.02f;
            float v = 0f;
            for (int step = 0; step < 1000; step++)
            {
                float wanted = DiffDrive.Ramp(v, 0.8f, 1.0f, 2.5f, dt);
                float drag = lawn ? LawnDragLaw.Force(DrivenLoad, v) + LawnDragLaw.Force(CasterLoad, v) : 0f;
                v = LawnDragLaw.StepSideSpeed(v, wanted, drag, cap, sideMass, dt);
            }

            return v;
        }

        [Test]
        public void StepSideSpeed_DragStopsButNeverReverses()
        {
            float v = LawnDragLaw.StepSideSpeed(0.01f, 0f, 1000f, 22.9f, 8.44f, 0.02f);
            Assert.That(v, Is.EqualTo(0f), "a huge drag stops a slow side, it does not turn it round");
            float back = LawnDragLaw.StepSideSpeed(-0.01f, 0f, 1000f, 22.9f, 8.44f, 0.02f);
            Assert.That(back, Is.EqualTo(0f), "the same backwards");
        }

        [Test]
        public void StepSideSpeed_WithoutACapGivesWhatTheDriveAsked()
        {
            Assert.That(LawnDragLaw.StepSideSpeed(0.5f, 0.52f, 50f, 0f, 8.44f, 0.02f), Is.EqualTo(0.52f));
        }

        /// <summary>The same loads from the package's own cart.json, when the export is there.</summary>
        [Test]
        public void StandingLoads_FromCartJson()
        {
            TextAsset json = AssetDatabase.LoadAssetAtPath<TextAsset>(CartBuilder.CartJsonPath);
            if (json == null)
            {
                Assert.Ignore("No " + CartBuilder.CartJsonPath + ": run python tools/unity_export.py.");
            }

            CartConfig config;
            string problem;
            Assert.IsTrue(CartConfig.TryParse(json, out config, out problem), problem);
            float total;
            Vector3 com;
            Assert.IsTrue(config.TryTotalMassAndCom(out total, out com, out problem), problem);
            float half = 0.5f * config.drivetrain.track_width;
            float cx = config.caster.pin_x - config.caster.trail;
            float[] loads = LawnDragLaw.StandingLoads(total * G, com.x, com.y,
                new[] { 0f, 0f, cx, cx }, new[] { half, -half, config.caster.pin_y, -config.caster.pin_y });
            Debug.Log("[CampusSim test] standing loads from cart.json: " + string.Join(", ", Array.ConvertAll(loads, x => x.ToString("F2"))) + " N");
            Assert.Greater(loads[0], loads[2], "the driven wheels carry more than the casters (gen_model.py wants 50 to 80 %)");
            Assert.That(loads[0] + loads[1] + loads[2] + loads[3], Is.EqualTo(total * G).Within(0.01f), "they add up to the weight");
        }
    }

    /// <summary>The layer manifest reader on the contract's own example (docs/unity/layers.md). No files, no scene.</summary>
    [TestFixture]
    public sealed class CampusLayerManifestTests
    {
        const string Example = "{\"schema\": 1, \"layer\": \"buildings\", \"units\": \"metres\", \"generator\": \"tools/unity_look/buildings.py\","
            + "\"generated\": \"2026-12-10T00:00:00Z\", \"source_commit\": \"abc\", \"simulation_only\": true,"
            + "\"hides_render_groups\": [\"Buildings\", \"Structures\"], \"replaces_collider_groups\": [\"Buildings\", \"Structures\"],"
            + "\"nodes\": [{\"name\": \"bldg_05_walls\", \"category\": \"building_wall\", \"render\": true, \"collider\": \"mesh\","
            + "\"surface\": \"building\", \"static\": true, \"building_id\": \"bldg_05\"},"
            + "{\"name\": \"door_bldg_05_c2_leaf_l\", \"category\": \"door_leaf\", \"render\": true, \"collider\": \"box\","
            + "\"surface\": \"door\", \"static\": false, \"building_id\": \"bldg_05\"}],"
            + "\"doors\": [{\"id\": \"door_bldg_05_c2\", \"building_id\": \"bldg_05\", \"leaf_nodes\": [\"door_bldg_05_c2_leaf_l\", \"door_bldg_05_c2_leaf_r\"],"
            + "\"hinge_l\": {\"e\": -46.9, \"n\": 12.2, \"u\": 0.16}, \"hinge_r\": {\"e\": -45.1, \"n\": 12.2, \"u\": 0.16},"
            + "\"open_deg\": 90, \"swing\": \"out\", \"width_m\": 1.8, \"height_m\": 2.1, \"approximate\": true, \"source\": \"words\"}],"
            + "\"animations\": [{\"name\": \"door_bldg_05_c2_open\", \"seconds\": 1.2, \"nodes\": [\"door_bldg_05_c2_leaf_l\"]}],"
            + "\"materials\": [{\"name\": \"brick_red_brown\", \"source\": \"procedural\"}]}";

        [Test]
        public void Example_ParsesAsTheContractSays()
        {
            string error;
            CampusLayerManifest m = CampusLayerManifest.FromJson(Example, CampusLayerManifest.Buildings, out error);
            Assert.IsNotNull(m, error);
            Assert.That(m.NodeCount, Is.EqualTo(2), "nodes");
            Assert.That(m.hides_render_groups.Length, Is.EqualTo(2), "hides_render_groups");
            Assert.IsTrue(m.nodes[0].@static, "\"static\": true reaches the field written @static");
            Assert.IsFalse(m.nodes[1].@static, "a door leaf is not static");
            Assert.That(m.nodes[1].collider, Is.EqualTo(CampusLayerManifest.ColliderBox), "collider");
            Assert.That(CampusSurface.ParseKind(m.nodes[1].surface), Is.EqualTo(CampusSurfaceKind.Door), "surface door");
            Assert.That(m.DoorCount, Is.EqualTo(1), "doors");
            Assert.That(m.OpenSecondsFor("door_bldg_05_c2"), Is.EqualTo(1.2f), "the door's own animation length");

            CampusLayerDoorEntry door = m.doors[0];
            CampusPoint3 h;
            Assert.IsTrue(door.TryGetHinge(0, out h), "left hinge");
            Assert.That(h.e, Is.EqualTo(-46.9f).Within(1e-4f), "a leaf ending _l takes hinge_l");
            Assert.IsTrue(door.TryGetHinge(1, out h), "right hinge");
            Assert.That(h.e, Is.EqualTo(-45.1f).Within(1e-4f), "a leaf ending _r takes hinge_r");
            Assert.IsFalse(door.SwingsIn, "swing out");
        }

        [Test]
        public void Manifest_IsRefusedForAnotherLayerOrAnUnknownCollider()
        {
            string error;
            Assert.IsNull(CampusLayerManifest.FromJson(Example, CampusLayerManifest.Props, out error), "a buildings manifest read as props");
            string bad = Example.Replace("\"collider\": \"box\"", "\"collider\": \"capsule\"");
            Assert.IsNull(CampusLayerManifest.FromJson(bad, CampusLayerManifest.Buildings, out error), "collider capsule is not in the contract");
            Assert.IsNull(CampusLayerManifest.FromJson(Example.Replace("\"metres\"", "\"feet\""), CampusLayerManifest.Buildings, out error), "units feet");
        }

        [Test]
        public void Names_FollowTheContract()
        {
            Assert.That(CampusLayerManifest.RootNodeName("ground"), Is.EqualTo("CampusGround"));
            Assert.That(CampusLayerManifest.RootNodeName("buildings"), Is.EqualTo("CampusBuildings"));
            Assert.That(CampusLayerManifest.RootNodeName("props"), Is.EqualTo("CampusProps"));
            Assert.That(CampusLayerManifest.GlbFileName("props"), Is.EqualTo("campus_props.glb"));
            Assert.That(CampusLayerManifest.ManifestFileName("props"), Is.EqualTo("campus_props_manifest.json"));
        }

        /// <summary>Every surface word of the contract except none has a friction row; every row is plausible.</summary>
        [Test]
        public void PhysicMaterialTable_CoversEverySurface()
        {
            string[] words = { "walk", "lawn", "road", "curb", "building", "structure", "furniture", "tree", "door", "vehicle" };
            for (int i = 0; i < words.Length; i++)
            {
                CampusFriction row;
                Assert.IsTrue(CampusPhysicsMaterials.TryGet(CampusSurface.ParseKind(words[i]), out row), "no friction row for \"" + words[i] + "\"");
                Assert.That(row.dynamicFriction, Is.GreaterThan(0f), words[i] + " dynamic friction");
                Assert.That(row.staticFriction, Is.GreaterThan(row.dynamicFriction - 1e-6f), words[i] + ": static friction is at least the dynamic");
                Assert.That(row.staticFriction, Is.LessThanOrEqualTo(1f), words[i] + " static friction");
            }

            CampusFriction none;
            Assert.IsFalse(CampusPhysicsMaterials.TryGet(CampusSurfaceKind.None, out none), "\"none\" gets no material");
        }

        [Test]
        public void OpenSign_TurnsTheFreeEdgeTowardsTheSwingSide()
        {
            // A leaf hinged at the origin, its free edge east (+X), in a wall running east-west; outside is north (+Z).
            float sign = DoorController.OpenSignFor(Vector3.zero, new Vector3(0.9f, 1f, 0f), Vector3.up, Vector3.forward);
            Vector3 opened = Quaternion.AngleAxis(sign * 90f, Vector3.up) * new Vector3(0.9f, 0f, 0f);
            Assert.That(opened.z, Is.GreaterThan(0.5f), "opened 90 deg, the free edge stands north of the hinge (outside)");
            float inward = DoorController.OpenSignFor(Vector3.zero, new Vector3(0.9f, 1f, 0f), Vector3.up, Vector3.back);
            Assert.That(inward, Is.EqualTo(-sign), "swinging in turns the other way");
        }
    }

    /// <summary>
    /// The look layers and doors in the scene PNW &gt; Build Campus Scene saved. Opens it, checks, and puts the previously
    /// open scenes back.
    /// </summary>
    [TestFixture]
    public sealed partial class CampusLayerSceneTests
    {
        const float HingeTolerance = CampusDoorBuilder.HingeTolerance;

        GameObject m_Campus;
        SceneSetup[] m_PreviousScenes;

        [OneTimeSetUp]
        public void OpenTheBuiltScene()
        {
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(CampusSceneBuilder.ScenePath) == null)
            {
                Assert.Fail("No scene at " + CampusSceneBuilder.ScenePath + ". Run PNW > Build Campus Scene first.");
            }

            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                if (SceneManager.GetSceneAt(i).isDirty)
                {
                    Assert.Fail("The open scene \"" + SceneManager.GetSceneAt(i).name + "\" has unsaved changes. Save or discard them first.");
                }
            }

            // Editor/Mono/EditorSceneManager.bindings.cs: GetSceneManagerSetup, OpenScene(string, OpenSceneMode).
            m_PreviousScenes = EditorSceneManager.GetSceneManagerSetup();
            EditorSceneManager.OpenScene(CampusSceneBuilder.ScenePath, OpenSceneMode.Single);
            m_Campus = CampusSceneBuilder.FindCampusRoot(SceneManager.GetActiveScene());
            Assert.IsNotNull(m_Campus, CampusSceneBuilder.ScenePath + " has no campus. Rebuild it with PNW > Build Campus Scene.");
        }

        [OneTimeTearDown]
        public void PutTheOldScenesBack()
        {
            if (m_PreviousScenes == null) return;
            bool allSaved = m_PreviousScenes.Length > 0;
            for (int i = 0; i < m_PreviousScenes.Length; i++)
            {
                if (string.IsNullOrEmpty(m_PreviousScenes[i].path)) allSaved = false;
            }

            if (allSaved) EditorSceneManager.RestoreSceneManagerSetup(m_PreviousScenes);
            else EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        }

        /// <summary>The layer's manifest and its root in the open scene, or Ignore when the layer is not there.</summary>
        CampusLayerManifest LayerOrIgnore(string layer, out Transform root)
        {
            bool present;
            string problem;
            CampusLayerManifest manifest = CampusLayerLoader.TryLoadManifest(layer, out present, out problem);
            root = null;
            if (!present)
            {
                Assert.Ignore("Layer " + layer + " is not in Campus/ (allowed: the truth layer stands for it).");
            }

            Assert.IsNotNull(manifest, "layer " + layer + " is there but cannot be read: " + problem);
            root = FindInScene(CampusLayerManifest.RootNodeName(layer));
            Assert.IsNotNull(root, "layer " + layer + " is in Campus/ but its root " + CampusLayerManifest.RootNodeName(layer)
                + " is not in the scene: rebuild the scene (PNW > Build Campus Scene) and read step 6 in the Console");
            return manifest;
        }

        static Transform FindInScene(string name)
        {
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == name) return roots[i].transform;
                Transform deep = CampusAnchors.FindDeep(roots[i].transform, name);
                if (deep != null) return deep;
            }

            return null;
        }

        static Dictionary<string, Transform> Index(Transform root)
        {
            Dictionary<string, Transform> byName = new Dictionary<string, Transform>(StringComparer.Ordinal);
            Transform[] all = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                if (!byName.ContainsKey(all[i].name)) byName.Add(all[i].name, all[i]);
            }

            return byName;
        }

        [TestCase("ground")]
        [TestCase("buildings")]
        [TestCase("props")]
        [TestCase("landmarks")]
        [TestCase("interiors")]
        public void Layer_HidesTheTruthGroupsItNames(string layer)
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(layer, out root);
            List<string> problems = new List<string>();
            string[] groups = manifest.hides_render_groups ?? new string[0];
            for (int g = 0; g < groups.Length; g++)
            {
                Transform group = CampusLayerLoader.TruthGroup(m_Campus.transform, groups[g]);
                if (group == null)
                {
                    problems.Add("campus.glb has no group " + groups[g]);
                    continue;
                }

                Renderer[] renderers = group.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    if (renderers[r].enabled) problems.Add(groups[g] + "/" + renderers[r].name + " is still drawn");
                }
            }

            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", problems.ToArray()));
        }

        [TestCase("ground")]
        [TestCase("buildings")]
        [TestCase("props")]
        [TestCase("landmarks")]
        [TestCase("interiors")]
        public void Layer_ReplacesTheTruthCollidersItNames(string layer)
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(layer, out root);
            List<string> problems = new List<string>();
            string[] groups = manifest.replaces_collider_groups ?? new string[0];
            for (int g = 0; g < groups.Length; g++)
            {
                Transform group = CampusLayerLoader.TruthGroup(m_Campus.transform, groups[g]);
                if (group == null)
                {
                    problems.Add("campus.glb has no group " + groups[g]);
                    continue;
                }

                Collider[] colliders = group.GetComponentsInChildren<Collider>(true);
                for (int c = 0; c < colliders.Length; c++)
                {
                    problems.Add(groups[g] + "/" + colliders[c].name + " still has a " + colliders[c].GetType().Name);
                }
            }

            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", problems.ToArray()));
        }

        /// <summary>Every node of the layer has the collider its manifest asks for, a CampusSurface, and its physic material.</summary>
        [TestCase("ground")]
        [TestCase("buildings")]
        [TestCase("props")]
        [TestCase("landmarks")]
        [TestCase("interiors")]
        public void Layer_EveryNodeHasItsCollider(string layer)
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(layer, out root);
            Dictionary<string, Transform> byName = Index(root);
            List<string> problems = new List<string>();
            CampusLayerManifest landmarks = LandmarksInScene();
            for (int i = 0; i < manifest.nodes.Length; i++)
            {
                CampusLayerNodeEntry entry = manifest.nodes[i];
                // A node the landmarks layer stands in for has lost its collider on purpose (Landmarks_ tests check it).
                if (landmarks != null && landmarks.Replaces(entry.name)) continue;
                Transform node;
                if (!byName.TryGetValue(entry.name, out node))
                {
                    problems.Add(entry.name + ": not in the scene");
                    continue;
                }

                CampusSurface mark = node.GetComponent<CampusSurface>();
                if (mark == null || mark.NodeName != entry.name || mark.Layer != layer)
                {
                    problems.Add(entry.name + ": no CampusSurface naming it and its layer");
                }

                // This node's colliders: on it or on its own mesh objects, not on a child that is another manifest node.
                Collider[] found = node.GetComponentsInChildren<Collider>(true);
                List<Collider> colliders = new List<Collider>();
                for (int c = 0; c < found.Length; c++)
                {
                    CampusSurface owner = found[c].GetComponentInParent<CampusSurface>();
                    if (!found[c].isTrigger && owner != null && owner.NodeName == entry.name) colliders.Add(found[c]);
                }

                int meshColliders = 0, convex = 0, boxes = 0, other = 0;
                for (int c = 0; c < colliders.Count; c++)
                {
                    MeshCollider mc = colliders[c] as MeshCollider;
                    if (mc != null)
                    {
                        if (mc.convex) convex++; else meshColliders++;
                    }
                    else if (colliders[c] is BoxCollider) boxes++;
                    else other++;
                }

                bool ok;
                switch (entry.collider)
                {
                    case CampusLayerManifest.ColliderMesh: ok = meshColliders > 0 && convex + boxes + other == 0; break;
                    case CampusLayerManifest.ColliderConvex: ok = convex > 0 && meshColliders + boxes + other == 0; break;
                    case CampusLayerManifest.ColliderBox: ok = boxes == 1 && meshColliders + convex + other == 0; break;
                    default: ok = meshColliders + convex + boxes + other == 0; break;
                }

                if (!ok)
                {
                    problems.Add(entry.name + ": collider \"" + entry.collider + "\" in the manifest, in the scene " + meshColliders + " mesh, "
                        + convex + " convex, " + boxes + " box, " + other + " other");
                }

                CampusFriction row;
                if (entry.collider != CampusLayerManifest.ColliderNone && CampusPhysicsMaterials.TryGet(CampusSurface.ParseKind(entry.surface), out row))
                {
                    for (int c = 0; c < colliders.Count; c++)
                    {
                        PhysicsMaterial material = colliders[c].sharedMaterial;
                        if (material == null || Math.Abs(material.dynamicFriction - row.dynamicFriction) > 1e-4f)
                        {
                            problems.Add(entry.name + ": collider without the " + row.name + " physic material");
                            break;
                        }
                    }
                }
            }

            if (problems.Count > 0) Assert.Fail(problems.Count + " node(s) wrong:\n" + string.Join("\n", Head(problems, 40)));
        }

        /// <summary>
        /// Every door of the buildings manifest has a DoorController whose leaves are the manifest's leaf nodes, each with
        /// its origin within 1 cm of its hinge, a kinematic Rigidbody, and a trigger zone.
        /// </summary>
        [Test]
        public void Doors_EveryDoorHasAControllerWithItsHingesWhereTheManifestSays()
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(CampusLayerManifest.Buildings, out root);
            if (manifest.DoorCount == 0)
            {
                Assert.Ignore("The buildings manifest lists no doors.");
            }

            Dictionary<string, DoorController> controllers = new Dictionary<string, DoorController>(StringComparer.Ordinal);
            DoorController[] all = root.GetComponentsInChildren<DoorController>(true);
            if (all.Length == 0)
            {
                // The controllers hang under the layer's instance, which may be the glTF scene object above the root.
                Transform top = root;
                while (top.parent != null) top = top.parent;
                all = top.GetComponentsInChildren<DoorController>(true);
            }

            for (int i = 0; i < all.Length; i++) controllers[all[i].DoorId] = all[i];

            List<string> problems = new List<string>();
            int leaves = 0;
            CampusLayerManifest landmarks = LandmarksInScene();
            for (int d = 0; d < manifest.doors.Length; d++)
            {
                CampusLayerDoorEntry door = manifest.doors[d];
                // A landmark stands in for the building: its doors are the landmark's shut panes (Landmarks_ tests).
                if (landmarks != null && landmarks.ReplacesDoor(door)) continue;
                DoorController controller;
                if (!controllers.TryGetValue(door.id, out controller))
                {
                    problems.Add(door.id + ": no DoorController");
                    continue;
                }

                BoxCollider zone = controller.GetComponent<BoxCollider>();
                if (zone == null || !zone.isTrigger) problems.Add(door.id + ": its zone is not a trigger BoxCollider");
                if (controller.LeafCount != door.LeafCount) problems.Add(door.id + ": " + controller.LeafCount + " leaves, the manifest lists " + door.LeafCount);

                for (int i = 0; i < controller.LeafCount && i < door.LeafCount; i++)
                {
                    Transform leaf = controller.GetLeaf(i);
                    leaves++;
                    if (leaf == null || leaf.name != door.leaf_nodes[i])
                    {
                        problems.Add(door.id + ": leaf " + i + " is not " + door.leaf_nodes[i]);
                        continue;
                    }

                    CampusPoint3 hinge;
                    if (door.TryGetHinge(i, out hinge))
                    {
                        float off = Vector3.Distance(leaf.position, root.TransformPoint(hinge.ToUnity()));
                        if (off > HingeTolerance)
                        {
                            problems.Add(door.id + ": " + leaf.name + " turns about " + CampusTestKit.V(leaf.position) + ", "
                                + CampusTestKit.F(off, 3) + " m from the manifest's hinge " + CampusTestKit.V(root.TransformPoint(hinge.ToUnity())));
                        }
                    }

                    Rigidbody body = leaf.GetComponent<Rigidbody>();
                    if (body == null || !body.isKinematic) problems.Add(door.id + ": " + leaf.name + " has no kinematic Rigidbody");
                }
            }

            Debug.Log("[CampusSim test] doors: " + manifest.DoorCount + " in the manifest, " + all.Length + " controllers, " + leaves + " leaves checked");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }

        /// <summary>
        /// Opened all the way (DoorController.Apply(1), no Play mode), every leaf's free edge stands on the side the
        /// manifest's swing names, as judged by the wall's outward normal when the manifest gives one. Closed again
        /// afterwards (Apply(0)), so the scene is as it was.
        /// </summary>
        [Test]
        public void Doors_OpenToTheSideTheManifestSays()
        {
            Transform root;
            CampusLayerManifest manifest = LayerOrIgnore(CampusLayerManifest.Buildings, out root);
            Transform top = root;
            while (top.parent != null) top = top.parent;
            DoorController[] all = top.GetComponentsInChildren<DoorController>(true);
            Dictionary<string, CampusLayerDoorEntry> entries = new Dictionary<string, CampusLayerDoorEntry>(StringComparer.Ordinal);
            for (int d = 0; d < manifest.DoorCount; d++) entries[manifest.doors[d].id] = manifest.doors[d];

            List<string> problems = new List<string>();
            int judged = 0;
            for (int c = 0; c < all.Length; c++)
            {
                CampusLayerDoorEntry door;
                if (!entries.TryGetValue(all[c].DoorId, out door) || !door.HasNormal) continue;
                Vector3 outward = root.TransformDirection(CampusFrame.ToUnity(door.normal_e, door.normal_n));
                Vector3 towards = door.SwingsIn ? -outward : outward;
                Vector3[] closed = new Vector3[all[c].LeafCount];
                for (int i = 0; i < all[c].LeafCount; i++) closed[i] = CampusDoorBuilder.LeafCentre(all[c].GetLeaf(i));
                try
                {
                    all[c].Apply(1f);
                    for (int i = 0; i < all[c].LeafCount; i++)
                    {
                        Vector3 moved = CampusDoorBuilder.LeafCentre(all[c].GetLeaf(i)) - closed[i];
                        judged++;
                        if (Vector3.Dot(moved, towards) <= 0.05f)
                        {
                            problems.Add(door.id + ": " + all[c].GetLeaf(i).name + " opened " + CampusTestKit.V(moved) + ", not towards "
                                + (door.SwingsIn ? "the inside" : "the outside"));
                        }
                    }
                }
                finally
                {
                    all[c].Apply(0f);
                }
            }

            if (judged == 0) Assert.Ignore("No door in the manifest gives normal_e / normal_n to judge by.");
            if (problems.Count > 0) Assert.Fail(problems.Count + " leaf/leaves open the wrong way:\n" + string.Join("\n", Head(problems, 40)));
        }

        static string[] Head(List<string> items, int n)
        {
            if (items.Count <= n) return items.ToArray();
            List<string> head = items.GetRange(0, n);
            head.Add("... and " + (items.Count - n) + " more");
            return head.ToArray();
        }
    }
}
