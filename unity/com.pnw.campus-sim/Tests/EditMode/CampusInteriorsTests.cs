// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests for the optional interiors layer (docs/unity/layers.md, "interiors (optional, private)").
// The real interiors are built from Purdue's floor plans in the team's private repository and are NEVER in this
// one (D-026, D-027). Everything here is SYNTHETIC: a made-up box room (one wall, one door, a slab, a table, a
// ceiling light) built in code in an empty scene, beside a made-up building with a glass window and a glass door.
// It checks what the loader does with any interiors layer: it loads, the listed glass of the earlier layers turns
// transparent (and nothing else does), every node gets the collider its manifest asks for and keeps the earlier
// layers' colliders, static flags follow "static", the lights glow, the walk-around camera opens an interior door,
// and a ray that steps over the interiors still finds the shell's floor. On the scene PNW > Build Campus Scene
// saved, it checks the layer is either cleanly absent (every public build: nothing see-through, no interiors root)
// or cleanly loaded. Simulation only.

using System;
using System.Collections.Generic;
using NUnit.Framework;
using Pnw.CampusSim.Editor;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Tests
{
    /// <summary>The interiors manifest's keys, read as the contract says. No files, no scene.</summary>
    [TestFixture]
    public sealed class InteriorsManifestTests
    {
        public const string Example = "{\"schema\": 1, \"layer\": \"interiors\", \"units\": \"metres\", \"generator\": \"synthetic test room\","
            + "\"simulation_only\": true, \"hides_render_groups\": [], \"replaces_collider_groups\": [], \"replaces_nodes\": [],"
            + "\"see_through_materials\": [\"glass_dark\"],"
            + "\"nodes\": ["
            + "{\"name\": \"interiors_fx_slab\", \"category\": \"floor_slab\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"walk\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0, \"triangles\": 12, \"bottom_u\": 0.0, \"top_u\": 0.05},"
            + "{\"name\": \"interiors_fx_wall\", \"category\": \"interior_wall\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"building\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"interiors_fx_door_leaf_l\", \"category\": \"interior_door\", \"render\": true, \"collider\": \"convex\", \"surface\": \"door\", \"static\": false, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"interiors_fx_table\", \"category\": \"furniture\", \"render\": true, \"collider\": \"box\", \"surface\": \"furniture\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"interiors_fx_ceiling\", \"category\": \"ceiling\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"interiors_fx_light\", \"category\": \"light_fixture\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": true, \"building_id\": \"fx\", \"storey\": 1}],"
            + "\"doors\": [{\"id\": \"interiors_fx_door\", \"building_id\": \"fx\", \"leaf_nodes\": [\"interiors_fx_door_leaf_l\"],"
            + "\"hinge_l\": {\"e\": 1.0, \"n\": 2.0, \"u\": 0.05}, \"open_deg\": 90, \"swing\": \"in\", \"width_m\": 0.9, \"height_m\": 2.1,"
            + "\"normal_e\": 0.0, \"normal_n\": 1.0, \"approximate\": true, \"source\": \"synthetic\"}],"
            + "\"animations\": [], \"motions\": []}";

        [Test]
        public void Example_ParsesAsTheContractSays()
        {
            string error;
            CampusLayerManifest m = CampusLayerManifest.FromJson(Example, CampusLayerManifest.Interiors, out error);
            Assert.IsNotNull(m, error);
            Assert.That(m.NodeCount, Is.EqualTo(6), "nodes");
            Assert.That(m.see_through_materials, Is.EqualTo(new[] { "glass_dark" }), "see_through_materials");
            Assert.That(m.FindNode("interiors_fx_light").storey, Is.EqualTo(1), "storey is an int per node");
            Assert.That(m.FindNode("interiors_fx_slab").storey, Is.EqualTo(0), "storey 0");
            Assert.That(m.DoorCount, Is.EqualTo(1), "doors, the same keys as the buildings layer's");
            for (int i = 0; i < m.NodeCount; i++)
            {
                Assert.That(CampusLayerManifest.InteriorCategories, Does.Contain(m.nodes[i].category), m.nodes[i].name + " category");
            }
        }

        [Test]
        public void Names_AndOrder_FollowTheContract()
        {
            Assert.That(CampusLayerManifest.RootNodeName(CampusLayerManifest.Interiors), Is.EqualTo("CampusInteriors"));
            Assert.That(CampusLayerManifest.GlbFileName(CampusLayerManifest.Interiors), Is.EqualTo("campus_interiors.glb"));
            Assert.That(CampusLayerManifest.ManifestFileName(CampusLayerManifest.Interiors), Is.EqualTo("campus_interiors_manifest.json"));
            string[] known = CampusLayerManifest.KnownLayers;
            Assert.That(known[known.Length - 1], Is.EqualTo(CampusLayerManifest.Interiors), "interiors load last, after landmarks");
            Assert.IsTrue(CampusLayerManifest.IsOptional(CampusLayerManifest.Interiors), "its absence is normal");
            Assert.IsFalse(CampusLayerManifest.IsOptional(CampusLayerManifest.Buildings), "only interiors is optional");
        }

        [Test]
        public void Manifest_ForAnotherLayerIsRefused()
        {
            string error;
            Assert.IsNull(CampusLayerManifest.FromJson(Example, CampusLayerManifest.Landmarks, out error), "an interiors manifest read as landmarks");
        }
    }

    /// <summary>
    /// The loader on a synthetic room built in code (no file, no plan data), in a new empty scene. The open scenes are
    /// put back afterwards.
    /// </summary>
    [TestFixture]
    public sealed class InteriorsSyntheticRoomTests
    {
        const string BuildingsManifest = "{\"schema\": 1, \"layer\": \"buildings\", \"units\": \"metres\", \"generator\": \"synthetic\","
            + "\"hides_render_groups\": [], \"replaces_collider_groups\": [],"
            + "\"nodes\": ["
            + "{\"name\": \"bldg_fx_walls\", \"category\": \"building_wall\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"building\", \"static\": true, \"building_id\": \"fx\"},"
            + "{\"name\": \"bldg_fx_floor\", \"category\": \"building_floor\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"building\", \"static\": true, \"building_id\": \"fx\"},"
            + "{\"name\": \"door_fx_a_leaf_l\", \"category\": \"door_leaf\", \"render\": true, \"collider\": \"box\", \"surface\": \"door\", \"static\": false, \"building_id\": \"fx\"}],"
            + "\"doors\": [{\"id\": \"door_fx_a\", \"building_id\": \"fx\", \"leaf_nodes\": [\"door_fx_a_leaf_l\"],"
            + "\"hinge_l\": {\"e\": -1.0, \"n\": -0.15, \"u\": 0.0}, \"open_deg\": 90, \"swing\": \"out\", \"width_m\": 0.9, \"height_m\": 2.1,"
            + "\"normal_e\": 0.0, \"normal_n\": -1.0, \"approximate\": true, \"source\": \"synthetic\"}]}";

        SceneSetup[] m_Previous;
        readonly List<Object> m_Made = new List<Object>();
        GameObject m_Truth;
        CampusLayerResult m_Buildings;
        Material m_Brick, m_GlassDark, m_Glass;
        Mesh m_Cube;

        [OneTimeSetUp]
        public void RememberTheOpenScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                if (SceneManager.GetSceneAt(i).isDirty)
                {
                    Assert.Fail("The open scene \"" + SceneManager.GetSceneAt(i).name + "\" has unsaved changes. Save or discard them first.");
                }
            }

            m_Previous = EditorSceneManager.GetSceneManagerSetup();
        }

        [SetUp]
        public void NewEmptyScene()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            GameObject primitive = GameObject.CreatePrimitive(PrimitiveType.Cube);
            m_Cube = primitive.GetComponent<MeshFilter>().sharedMesh;
            Object.DestroyImmediate(primitive);
            Shader shader = Shader.Find(CampusInteriorsBuilder.UrpLit) ?? Shader.Find("Standard");
            m_Brick = Keep(new Material(shader) { name = "brick_red_brown" });
            m_GlassDark = Keep(new Material(shader) { name = "glass_dark" });
            m_Glass = Keep(new Material(shader) { name = "glass" });

            // The truth layer: just its origin.
            m_Truth = new GameObject("PnwHammondCampus");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(m_Truth.transform, false);

            // A made-up building 6 m by 4 m: a wall mesh with a brick slot and a dark glass slot, a floor, a glass door.
            GameObject buildings = new GameObject("CampusBuildings");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(buildings.transform, false);
            Box("bldg_fx_walls", buildings.transform, new Vector3(0f, 1.5f, 2f), new Vector3(6f, 3f, 0.3f), m_Brick, m_GlassDark);
            Box("bldg_fx_floor", buildings.transform, new Vector3(0f, -0.1f, 0f), new Vector3(6f, 0.2f, 4.6f), m_Brick);
            Leaf("door_fx_a_leaf_l", buildings.transform, new Vector3(-1f, 0f, -0.15f), m_Glass, m_GlassDark);
            m_Buildings = Load(CampusLayerManifest.Buildings, BuildingsManifest, buildings, new List<CampusLayerResult>());
            CampusDoorBuilder.Build(m_Buildings, null);
            Physics.SyncTransforms();
        }

        [TearDown]
        public void DestroyTheRoom()
        {
            for (int i = 0; i < m_Made.Count; i++)
            {
                if (m_Made[i] != null && !AssetDatabase.Contains(m_Made[i])) Object.DestroyImmediate(m_Made[i]);
            }

            m_Made.Clear();
        }

        [OneTimeTearDown]
        public void PutTheOldScenesBack()
        {
            bool allSaved = m_Previous != null && m_Previous.Length > 0;
            for (int i = 0; m_Previous != null && i < m_Previous.Length; i++)
            {
                if (string.IsNullOrEmpty(m_Previous[i].path)) allSaved = false;
            }

            if (allSaved) EditorSceneManager.RestoreSceneManagerSetup(m_Previous);
            else EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        }

        T Keep<T>(T o) where T : Object
        {
            m_Made.Add(o);
            return o;
        }

        /// <summary>A node with a cube mesh and the given material slots, no collider (the loader adds them).</summary>
        GameObject Box(string name, Transform parent, Vector3 centre, Vector3 size, params Material[] materials)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = centre;
            go.transform.localScale = size;
            Mesh mesh = m_Cube;
            if (materials.Length > 1)
            {
                // One sub-mesh per material: the same cube's triangles split in two.
                mesh = Keep(Object.Instantiate(m_Cube));
                int[] all = m_Cube.triangles;
                int half = all.Length / 2 / 3 * 3;
                mesh.subMeshCount = materials.Length;
                mesh.SetTriangles(new List<int>(all).GetRange(0, half), 0);
                mesh.SetTriangles(new List<int>(all).GetRange(half, all.Length - half), 1);
            }

            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = materials;
            return go;
        }

        /// <summary>A door leaf: its origin is the hinge, its panel a child 0.9 m wide.</summary>
        GameObject Leaf(string name, Transform parent, Vector3 hinge, params Material[] materials)
        {
            GameObject leaf = new GameObject(name);
            leaf.transform.SetParent(parent, false);
            leaf.transform.localPosition = hinge;
            Box(name + "_panel", leaf.transform, new Vector3(0.45f, 1.05f, 0f), new Vector3(0.9f, 2.1f, 0.04f), materials);
            return leaf;
        }

        CampusLayerResult Load(string layer, string json, GameObject template, List<CampusLayerResult> earlier)
        {
            string error;
            CampusLayerManifest manifest = CampusLayerManifest.FromJson(json, layer, out error);
            Assert.IsNotNull(manifest, error);
            CampusLayerResult result = CampusLayerLoader.LoadInstance(layer, manifest, template, "synthetic " + layer, m_Truth, null,
                new Dictionary<CampusSurfaceKind, PhysicsMaterial>(), earlier, false);
            Object.DestroyImmediate(template);   // the loader works on its copy, as on an imported GLB
            Assert.IsTrue(result.loaded, layer + ": " + result.problem);
            Keep(result.instance);
            earlier.Add(result);
            return result;
        }

        /// <summary>A made-up ground layer: the slab under the made-up building (fx), the slab under a building with no
        /// interiors (other) and a lawn beside them, as tools/unity_look/ground.py writes them (collider none).</summary>
        const string GroundManifest = "{\"schema\": 1, \"layer\": \"ground\", \"units\": \"metres\", \"generator\": \"synthetic\","
            + "\"hides_render_groups\": [], \"replaces_collider_groups\": [],"
            + "\"nodes\": ["
            + "{\"name\": \"ground_lawn\", \"category\": \"lawn\", \"render\": true, \"collider\": \"none\", \"surface\": \"lawn\", \"static\": true, \"building_id\": \"\"},"
            + "{\"name\": \"ground_slab_fx\", \"category\": \"building_slab\", \"render\": true, \"collider\": \"none\", \"surface\": \"building\", \"static\": true, \"building_id\": \"fx\"},"
            + "{\"name\": \"ground_slab_other\", \"category\": \"building_slab\", \"render\": true, \"collider\": \"none\", \"surface\": \"building\", \"static\": true, \"building_id\": \"other\"}]}";

        /// <summary>The made-up ground layer, loaded first (as the scene builder does) and put before the buildings.</summary>
        CampusLayerResult LoadGround()
        {
            GameObject ground = new GameObject("CampusGround");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(ground.transform, false);
            Box("ground_lawn", ground.transform, new Vector3(0f, -0.01f, -6f), new Vector3(10f, 0.02f, 6f), m_Brick);
            Box("ground_slab_fx", ground.transform, new Vector3(0f, -0.01f, 0f), new Vector3(6f, 0.02f, 4.6f), m_Brick);
            Box("ground_slab_other", ground.transform, new Vector3(12f, -0.01f, 0f), new Vector3(6f, 0.02f, 4.6f), m_Brick);
            CampusLayerResult result = Load(CampusLayerManifest.Ground, GroundManifest, ground, new List<CampusLayerResult>());
            Assert.That(result.colliders, Is.EqualTo(0), "the ground layer has no collider");
            return result;
        }

        /// <summary>A truth-layer ground collision node: a thin box collider 6 m by 4.6 m, nothing drawn.</summary>
        static Transform TruthGround(string name, Transform parent, Vector3 centre)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = centre;
            go.AddComponent<BoxCollider>().size = new Vector3(6f, 0.02f, 4.6f);
            return go.transform;
        }

        /// <summary>The synthetic room, inside the made-up building, loaded after it.</summary>
        CampusLayerResult LoadRoom(string json, CampusLayerResult ground = null)
        {
            GameObject room = new GameObject("CampusInteriors");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(room.transform, false);
            Box("interiors_fx_slab", room.transform, new Vector3(0f, 0.025f, 0f), new Vector3(5.4f, 0.05f, 3.6f), m_Brick);
            Box("interiors_fx_wall", room.transform, new Vector3(2f, 1.4f, 0f), new Vector3(0.12f, 2.7f, 3.6f), m_Brick);
            Leaf("interiors_fx_door_leaf_l", room.transform, new Vector3(1f, 0.05f, 2f), m_Brick);
            Box("interiors_fx_table", room.transform, new Vector3(-0.5f, 0.4f, 0f), new Vector3(1.6f, 0.75f, 0.8f), m_Brick);
            Box("interiors_fx_ceiling", room.transform, new Vector3(0f, 2.8f, 0f), new Vector3(5.4f, 0.02f, 3.6f), m_Brick);
            Box("interiors_fx_light", room.transform, new Vector3(0f, 2.78f, 0f), new Vector3(0.6f, 0.02f, 0.6f), m_Brick);
            List<CampusLayerResult> earlier = new List<CampusLayerResult> { m_Buildings };
            if (ground != null) earlier.Insert(0, ground);
            CampusLayerResult interiors = Load(CampusLayerManifest.Interiors, json, room, earlier);
            CampusDoorBuilder.Build(interiors, null, true);
            Physics.SyncTransforms();
            return interiors;
        }

        static int CountColliders(Transform root)
        {
            int n = 0;
            Collider[] all = root.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < all.Length; i++) if (!all[i].isTrigger) n++;
            return n;
        }

        [Test]
        public void Room_LoadsWithItsRootAndEveryNode()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            Assert.That(room.root.name, Is.EqualTo("CampusInteriors"));
            Assert.That(room.nodes, Is.EqualTo(6), "every manifest node found");
            Assert.That(room.warnings, Is.Empty, "no warning: " + string.Join("; ", room.warnings.ToArray()));
            CampusSurface mark = room.Find("interiors_fx_table").GetComponent<CampusSurface>();
            Assert.That(mark.Layer, Is.EqualTo(CampusLayerManifest.Interiors), "marked as the interiors layer");
            Assert.That(mark.BuildingId, Is.EqualTo("fx"));
        }

        [Test]
        public void Room_TheListedGlassTurnsTransparentAndNothingElse()
        {
            Renderer walls = m_Buildings.Find("bldg_fx_walls").GetComponent<Renderer>();
            Assert.That(walls.sharedMaterials[1], Is.SameAs(m_GlassDark), "before: the window is the dark glass");
            LoadRoom(InteriorsManifestTests.Example);

            Material[] after = walls.sharedMaterials;
            Assert.That(after[0], Is.SameAs(m_Brick), "the brick slot is not touched");
            Assert.IsTrue(CampusInteriorsBuilder.IsSeeThrough(after[1]), "the glass_dark slot became " + after[1].name);
            Assert.IsTrue(CampusInteriorsBuilder.IsTransparent(after[1]), "and draws transparent (queue " + after[1].renderQueue + ")");
            Assert.That(CampusInteriorsBuilder.BaseColour(after[1]).a, Is.EqualTo(CampusInteriorsBuilder.GlassAlpha).Within(1e-3f));

            Renderer door = m_Buildings.Find("door_fx_a_leaf_l_panel").GetComponent<Renderer>();
            Assert.That(door.sharedMaterials[0], Is.SameAs(m_Glass), "\"glass\" is not listed: it stays as it was");
            Assert.IsTrue(CampusInteriorsBuilder.IsSeeThrough(door.sharedMaterials[1]), "the door's dark glass is see-through too");
            Assert.That(door.sharedMaterials[1], Is.SameAs(after[1]), "one glass per listed material");
        }

        [Test]
        public void Room_EveryNodeHasItsColliderAndTheShellKeepsItsOwn()
        {
            int shellBefore = CountColliders(m_Buildings.instance.transform);
            DoorController entrance = m_Buildings.instance.GetComponentInChildren<DoorController>(true);
            Assert.IsNotNull(entrance, "the made-up entrance has its DoorController");
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);

            Assert.That(CountColliders(m_Buildings.instance.transform), Is.EqualTo(shellBefore), "the shell's colliders are kept");
            Assert.That(entrance.GetLeaf(0).GetComponentInChildren<BoxCollider>(), Is.Not.Null, "the glass entrance door keeps its collider");
            Assert.That(entrance.GetLeaf(0).GetComponent<Rigidbody>().isKinematic, Is.True, "and its kinematic body");

            Assert.That(room.Find("interiors_fx_slab").GetComponent<MeshCollider>(), Is.Not.Null, "slab: mesh");
            Assert.That(room.Find("interiors_fx_slab").GetComponent<MeshCollider>().convex, Is.False, "slab: not convex");
            Assert.That(room.Find("interiors_fx_wall").GetComponent<MeshCollider>(), Is.Not.Null, "wall: mesh");
            Assert.That(room.Find("interiors_fx_table").GetComponent<BoxCollider>(), Is.Not.Null, "table: box");
            MeshCollider leaf = room.Find("interiors_fx_door_leaf_l_panel").GetComponent<MeshCollider>();
            Assert.That(leaf != null && leaf.convex, Is.True, "door leaf: convex");
            Assert.That(room.Find("interiors_fx_ceiling").GetComponentsInChildren<Collider>(true), Is.Empty, "ceiling: none");
            Assert.That(room.Find("interiors_fx_light").GetComponentsInChildren<Collider>(true), Is.Empty, "light: none");
        }

        [Test]
        public void Room_StaticFlagsFollowTheManifest()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            List<string> problems = new List<string>();
            for (int i = 0; i < room.manifest.NodeCount; i++)
            {
                CampusLayerNodeEntry entry = room.manifest.nodes[i];
                Transform[] all = room.Find(entry.name).GetComponentsInChildren<Transform>(true);
                for (int k = 0; k < all.Length; k++)
                {
                    StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(all[k].gameObject);
                    bool isStatic = flags != 0;
                    if (isStatic != entry.@static) problems.Add(all[k].name + ": static " + flags + ", the manifest says " + entry.@static);
                }
            }

            Assert.That(problems, Is.Empty, string.Join("\n", problems.ToArray()));
            Assert.That(CampusInteriorsBuilder.NavMeshModifiersUnder(room.instance.transform), Is.EqualTo(0), "nothing of the interiors is marked for a NavMesh");
        }

        [Test]
        public void Room_LightsGlowAndCastNoShadow()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            Renderer light = room.Find("interiors_fx_light").GetComponent<Renderer>();
            Assert.IsTrue(CampusInteriorsBuilder.Glows(light.sharedMaterial), "light fixture: " + light.sharedMaterial.name);
            Assert.That(light.shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off));
            Assert.IsFalse(CampusInteriorsBuilder.Glows(room.Find("interiors_fx_table").GetComponent<Renderer>().sharedMaterial), "the table does not glow");
            Assert.That(room.interiors.lightFixtures, Is.EqualTo(1));
        }

        [Test]
        public void Room_SmallThingsCastNoShadowAndTheShellStillDoes()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            Assert.That(room.Find("interiors_fx_table").GetComponent<Renderer>().shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "furniture");
            Assert.That(room.Find("interiors_fx_door_leaf_l").GetComponentInChildren<Renderer>().shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "door");
            Assert.That(room.Find("interiors_fx_wall").GetComponent<Renderer>().shadowCastingMode, Is.Not.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "wall");
            Assert.That(room.Find("interiors_fx_slab").GetComponent<Renderer>().shadowCastingMode, Is.Not.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off), "slab");
        }

        [Test]
        public void Room_IsDrawnOnlyNearTheCameraAndOnItsStorey()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            CampusInteriorCulling culling = room.root.GetComponent<CampusInteriorCulling>();
            Assert.IsNotNull(culling, "the loader puts CampusInteriorCulling on the layer's root");
            Assert.That(culling.GroupCount, Is.EqualTo(2), "one group per building and storey (fx 0, fx 1)");
            Assert.That(room.interiors.cullGroups, Is.EqualTo(2));
            int ground = culling.GroupAt(0).storey == 0 ? 0 : 1;
            Assert.That(culling.GroupAt(ground).nodes.Length, Is.EqualTo(3), "storey 0: the wall, the door and the table are switched; the slab and ceiling are always drawn");
            culling.Prepare();

            Vector3 middle = room.root.TransformPoint(new Vector3(0f, 1.4f, 0f));
            GameObject holder = Keep(new GameObject("culling camera"));
            Camera camera = holder.AddComponent<Camera>();
            camera.fieldOfView = 60f;
            Place(camera, middle + new Vector3(0f, 0.2f, -12f), middle);
            Assert.IsTrue(culling.Sees(camera, ground), "12 m away, looking at it");
            Place(camera, middle + new Vector3(0f, 0.2f, 12f), middle + new Vector3(0f, 0.2f, 30f));
            Assert.IsFalse(culling.Sees(camera, ground), "looking away");
            Place(camera, middle + new Vector3(0f, 0.2f, -(CampusInteriorCulling.DefaultDrawWithinMetres + 10f)), middle);
            Assert.IsFalse(culling.Sees(camera, ground), "beyond the distance");
            Place(camera, middle + new Vector3(0f, 20f, -12f), middle);
            Assert.IsFalse(culling.Sees(camera, ground), "far above the storey");
            Place(camera, middle + new Vector3(0f, 0.2f, 0f), middle + new Vector3(1f, 0.2f, 0f));
            Assert.IsTrue(culling.Sees(camera, ground), "inside the room");
            Assert.IsTrue(CampusInteriorCulling.IsShown("no such building", 0), "a group it does not know is drawn");
        }

        static void Place(Camera camera, Vector3 eye, Vector3 at)
        {
            camera.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(at - eye));
        }

        [Test]
        public void Room_InteriorDoorOpensForTheWalker()
        {
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example);
            DoorController door = room.instance.GetComponentInChildren<DoorController>(true);
            Assert.IsNotNull(door, "the interior door has a DoorController");
            Assert.That(door.DoorId, Is.EqualTo("interiors_fx_door"));
            Assert.That(door.GetLeaf(0).name, Is.EqualTo("interiors_fx_door_leaf_l"));
            Assert.IsTrue(door.GetLeaf(0).GetComponent<Rigidbody>().isKinematic, "its leaf moves on a kinematic body");

            GameObject walker = Keep(new GameObject("walker"));
            walker.AddComponent<WalkAroundCamera>();
            Assert.IsTrue(door.IsOpener(walker.GetComponent<CharacterController>()), "the walk-around camera opens it");

            Vector3 closed = CampusDoorBuilder.LeafCentre(door.GetLeaf(0));
            door.Apply(1f);
            Vector3 moved = CampusDoorBuilder.LeafCentre(door.GetLeaf(0)) - closed;
            door.Apply(0f);
            Assert.That(Vector3.Dot(moved, Vector3.back), Is.GreaterThan(0.05f), "swing \"in\" with normal north opens it towards the south, moved " + moved);
        }

        [Test]
        public void Room_ARayThatStepsOverTheInteriorsFindsTheShellFloor()
        {
            LoadRoom(InteriorsManifestTests.Example);
            Vector3 start = new Vector3(-0.5f, 2.6f, 0f);   // above the table, under the ceiling
            RaycastHit first;
            Assert.IsTrue(Physics.Raycast(start, Vector3.down, out first, 5f, Physics.AllLayers, QueryTriggerInteraction.Ignore));
            Assert.IsTrue(CampusInteriorsBuilder.IsInteriors(first.collider), "a plain ray meets the table first: " + first.collider.name);
            RaycastHit shell;
            Assert.IsTrue(CampusInteriorsBuilder.RaycastSkippingInteriors(start, Vector3.down, 5f, out shell));
            Assert.That(shell.collider.name, Is.EqualTo("bldg_fx_floor"), "stepping over the interiors, the shell's floor");
            Assert.That(shell.point.y, Is.EqualTo(0f).Within(0.01f));
        }

        /// <summary>
        /// With the interiors loaded, the ground layer's slab under the furnished building is hidden as a replaced node
        /// (not drawn, inactive, no collider), so the room's own slab is the floor; the slab under a building with no
        /// interiors and the lawn stay drawn. The truth layer's own ground collider under that building
        /// (collision_ground_fx, tools/unity_export.py) is hidden with it, so no invisible ground passes through a storey
        /// below grade; the other building keeps its ground collider. The scene check agrees (GroundSlabProblems).
        /// </summary>
        [Test]
        public void Room_HidesTheGroundSlabUnderItsBuildingOnly()
        {
            // the truth layer's ground under each building: its own collision node, as tools/unity_export.py writes it
            GameObject collision = new GameObject("Collision");
            collision.transform.SetParent(m_Truth.transform, false);
            Transform groundFx = TruthGround("collision_ground_fx", collision.transform, new Vector3(0f, -0.01f, 0f));
            Transform groundOther = TruthGround("collision_ground_other", collision.transform, new Vector3(12f, -0.01f, 0f));
            CampusLayerResult ground = LoadGround();
            Transform slab = ground.Find("ground_slab_fx");
            Transform other = ground.Find("ground_slab_other");
            Transform lawn = ground.Find("ground_lawn");
            Assert.IsTrue(slab.gameObject.activeInHierarchy && slab.GetComponent<Renderer>().enabled, "before the interiors: the slab is drawn");
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            int hidden;
            Assert.That(CampusInteriorsBuilder.GroundSlabProblems(roots, ground.manifest, null, out hidden), Is.Empty, "no interiors: every slab drawn");

            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example, ground);
            Assert.That(room.warnings, Is.Empty, "no warning: " + string.Join("; ", room.warnings.ToArray()));
            Assert.That(room.interiors.groundSlabsHidden, Is.EqualTo(new List<string> { "ground_slab_fx" }), "the furnished building's slab only");
            Assert.IsTrue(CampusLayerLoader.IsHiddenReplaced(slab), "the slab under the furnished building is hidden");
            Assert.IsTrue(ground.replaced.Contains("ground_slab_fx"), "recorded as replaced in the ground layer");
            Assert.IsTrue(other.gameObject.activeInHierarchy && other.GetComponent<Renderer>().enabled, "a building with no interiors keeps its slab");
            Assert.IsTrue(lawn.gameObject.activeInHierarchy && lawn.GetComponent<Renderer>().enabled, "the lawn is untouched");
            Assert.That(slab.GetComponent<CampusSurface>(), Is.Not.Null, "the hidden slab keeps its CampusSurface");
            Assert.That(room.interiors.groundCollidersHidden, Is.EqualTo(new List<string> { "collision_ground_fx" }), "the furnished building's ground collider only");
            Assert.IsTrue(CampusLayerLoader.IsHiddenReplaced(groundFx), "no ground collider under the furnished building");
            Assert.That(groundFx.GetComponentInChildren<Collider>(true), Is.Null, "its collider is gone");
            Assert.IsTrue(groundOther.gameObject.activeInHierarchy && groundOther.GetComponent<Collider>() != null,
                "a building with no interiors keeps its ground collider");

            // Looking straight down inside the building, the highest thing drawn under the eye is the room's own slab,
            // and no ground slab is drawn there at all.
            Vector3 eye = new Vector3(0.5f, 2f, 0.5f);
            string floor = null;
            float top = float.NegativeInfinity;
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (!r.enabled || !r.gameObject.activeInHierarchy) continue;
                Bounds b = r.bounds;
                if (eye.x < b.min.x || eye.x > b.max.x || eye.z < b.min.z || eye.z > b.max.z || b.max.y > eye.y) continue;
                Assert.That(r.name, Does.Not.StartWith("ground_slab_fx"), "the ground slab is drawn under the room");
                if (b.max.y > top)
                {
                    top = b.max.y;
                    floor = r.name;
                }
            }

            Assert.That(floor, Is.EqualTo("interiors_fx_slab"), "the interiors' slab is the floor");

            roots = SceneManager.GetActiveScene().GetRootGameObjects();
            Assert.That(CampusInteriorsBuilder.GroundSlabProblems(roots, ground.manifest, room.manifest, out hidden), Is.Empty, "the scene check agrees");
            Assert.That(hidden, Is.EqualTo(1));
        }

        /// <summary>One building over two outlines (Gyte and its annex): its nodes carry the first id, furnishes both.</summary>
        [Test]
        public void Room_HidesTheGroundSlabUnderEveryOutlineItFurnishes()
        {
            GameObject collision = new GameObject("Collision");
            collision.transform.SetParent(m_Truth.transform, false);
            TruthGround("collision_ground_fx", collision.transform, new Vector3(0f, -0.01f, 0f));
            Transform groundOther = TruthGround("collision_ground_other", collision.transform, new Vector3(12f, -0.01f, 0f));
            CampusLayerResult ground = LoadGround();
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example.Replace("\"see_through_materials\":",
                "\"furnishes\": [\"fx\", \"other\"], \"see_through_materials\":"), ground);
            Assert.That(room.interiors.groundSlabsHidden, Is.EquivalentTo(new[] { "ground_slab_fx", "ground_slab_other" }), "both outlines' slabs");
            Assert.IsTrue(CampusLayerLoader.IsHiddenReplaced(ground.Find("ground_slab_other")), "the second outline's slab is hidden");
            Assert.IsTrue(CampusLayerLoader.IsHiddenReplaced(groundOther), "and its ground collider");
            int hidden;
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            Assert.That(CampusInteriorsBuilder.GroundSlabProblems(roots, ground.manifest, room.manifest, out hidden), Is.Empty, "the scene check agrees");
            Assert.That(hidden, Is.EqualTo(2));
        }

        [Test]
        public void NoInteriors_TheEarlierLayersAreUnchanged()
        {
            // An interiors layer that lists no glass changes nothing of the shells; no interiors at all is the scene above.
            Renderer walls = m_Buildings.Find("bldg_fx_walls").GetComponent<Renderer>();
            Material[] before = walls.sharedMaterials;
            int collidersBefore = CountColliders(m_Buildings.instance.transform);
            CampusLayerResult room = LoadRoom(InteriorsManifestTests.Example.Replace("\"see_through_materials\": [\"glass_dark\"],", ""));
            Assert.That(walls.sharedMaterials, Is.EqualTo(before), "no see_through_materials: no material changes");
            Assert.That(room.interiors.slotsSwapped, Is.EqualTo(0));
            Assert.That(CountColliders(m_Buildings.instance.transform), Is.EqualTo(collidersBefore));
        }
    }

    /// <summary>The interiors layer in the built scene (the fixture's setup is in CampusLifeTests.cs).</summary>
    public sealed partial class CampusLayerSceneTests
    {
        /// <summary>
        /// Either cleanly absent (every public build: no interiors root, no see-through glass, no saved glass material) or
        /// cleanly loaded (every listed glass see-through, every light glowing, a controller per door, static flags as the
        /// manifest says, nothing of it in a NavMesh).
        /// </summary>
        [Test]
        public void Interiors_AreCleanlyAbsentOrCleanlyLoaded()
        {
            bool present;
            string problem;
            CampusLayerManifest manifest = CampusLayerLoader.TryLoadManifest(CampusLayerManifest.Interiors, out present, out problem);
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            Transform root = CampusInteriorsBuilder.FindRoot(roots);
            List<string> problems = new List<string>();
            int seeThrough = 0;
            for (int r = 0; r < roots.Length; r++)
            {
                Renderer[] renderers = roots[r].GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    Material[] materials = renderers[i].sharedMaterials;
                    for (int m = 0; m < materials.Length; m++)
                    {
                        if (!CampusInteriorsBuilder.IsSeeThrough(materials[m])) continue;
                        seeThrough++;
                        if (!CampusInteriorsBuilder.IsTransparent(materials[m])) problems.Add(materials[m].name + " on " + renderers[i].name + " is not transparent");
                    }
                }
            }

            if (!present)
            {
                Assert.IsNull(root, "no interiors files in Campus/, but CampusInteriors is in the scene");
                Assert.That(seeThrough, Is.EqualTo(0), "no interiors, yet " + seeThrough + " see-through glass slot(s)");
                Assert.IsFalse(AssetDatabase.IsValidFolder(CampusInteriorsBuilder.Folder), CampusInteriorsBuilder.Folder + " is left from a build with interiors");
                Debug.Log("[CampusSim test] interiors: not present (the public build); the scene is the one without them");
                return;
            }

            Assert.IsNotNull(manifest, "campus_interiors is there but cannot be read: " + problem);
            Assert.IsNotNull(root, "campus_interiors is in Campus/ but CampusInteriors is not in the scene: rebuild it");
            Transform top = root;
            while (top.parent != null) top = top.parent;
            Dictionary<string, Transform> byName = Index(top);
            HashSet<string> listed = new HashSet<string>(manifest.see_through_materials ?? new string[0], StringComparer.Ordinal);
            for (int l = 0; l < CampusInteriorsBuilder.SeeThroughLayers.Length; l++)
            {
                Transform layerRoot = FindInScene(CampusLayerManifest.RootNodeName(CampusInteriorsBuilder.SeeThroughLayers[l]));
                if (layerRoot == null) continue;
                Renderer[] renderers = layerRoot.GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    Material[] materials = renderers[i].sharedMaterials;
                    for (int m = 0; m < materials.Length; m++)
                    {
                        if (listed.Contains(CampusInteriorsBuilder.BaseName(materials[m]))) problems.Add(renderers[i].name + " still draws " + materials[m].name + " opaque");
                    }
                }
            }

            for (int i = 0; i < manifest.NodeCount; i++)
            {
                CampusLayerNodeEntry entry = manifest.nodes[i];
                Transform node;
                if (!byName.TryGetValue(entry.name, out node))
                {
                    problems.Add(entry.name + ": not in the scene");
                    continue;
                }

                if (CampusInteriorsBuilder.NavMeshModifiersUnder(node) > 0) problems.Add(entry.name + ": part of a NavMesh bake");
                bool leafOfADoor = false;
                for (int d = 0; d < manifest.DoorCount && !leafOfADoor; d++) leafOfADoor = Array.IndexOf(manifest.doors[d].leaf_nodes, entry.name) >= 0;
                StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(node.gameObject);
                if ((flags != 0) != (entry.@static && !leafOfADoor)) problems.Add(entry.name + ": static flags " + flags + ", manifest static " + entry.@static);
                if (entry.category == CampusLayerManifest.CategoryLightFixture)
                {
                    Renderer light = node.GetComponentInChildren<Renderer>(true);
                    if (light != null && !CampusInteriorsBuilder.Glows(light.sharedMaterial)) problems.Add(entry.name + ": a light fixture that does not glow");
                }
            }

            int controllers = top.GetComponentsInChildren<DoorController>(true).Length;
            if (controllers != manifest.DoorCount) problems.Add(manifest.DoorCount + " interior door(s) in the manifest, " + controllers + " DoorController(s)");
            Debug.Log("[CampusSim test] interiors: loaded, " + manifest.NodeCount + " nodes, " + seeThrough + " see-through glass slot(s), "
                + controllers + " interior door(s)");
            if (problems.Count > 0) Assert.Fail(problems.Count + " problem(s):\n" + string.Join("\n", Head(problems, 40)));
        }
    }
}
