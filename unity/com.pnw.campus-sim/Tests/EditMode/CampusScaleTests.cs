// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests that prove the campus is 1:1 and the right way round in Unity: once on campus.glb as
// glTFast imports it (CampusExportTests), once on the scene PNW > Build Campus Scene saves
// (CampusScaleTests). Run them in Window > General > Test Runner > EditMode, or from a shell (see
// docs/unity/campus-import.md, "Running the tests").
//
// Runs in Unity since 10 Dec 2026 (log/LOG.md). Written without a Unity Editor; what was checked
// then: every Unity and NUnit call against UnityCsReference tag 6000.3.30f1 (file named at the call
// or in CampusSceneBuilder.cs's header), the syntax with Roslyn (C# 9, the language Unity 6 compiles),
// and the numbers these tests expect with a numpy emulation of glTFast's conversion on the real export
// of 10 Dec 2026 (all 17 buildings within 0.0000 m of their boxes, every downward ray meets its own
// floor slab first, the waypoints of that day's route add up to 356.155 m against 356.2 m). Results are
// "simulation only": they prove the model, not the campus.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using NUnit.Framework;
using Pnw.CampusSim.Editor;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Tests
{
    /// <summary>Tolerances and helpers shared by the two fixtures.</summary>
    static class CampusTestKit
    {
        /// <summary>Anchor distances and positions: 1 mm.</summary>
        public const float AnchorTolerance = 0.001f;

        /// <summary>Building boxes against footprint and height: 2 cm.</summary>
        public const float BuildingTolerance = 0.02f;

        /// <summary>Route length from the waypoints against route.length_m: 0.1 m (length_m is rounded
        /// to 0.1 m by the route tools).</summary>
        public const double RouteTolerance = 0.1;

        public static string F(float value, int decimals)
        {
            return value.ToString("F" + decimals, CultureInfo.InvariantCulture);
        }

        public static string F(double value, int decimals)
        {
            return value.ToString("F" + decimals, CultureInfo.InvariantCulture);
        }

        public static string V(Vector3 value)
        {
            return "(" + F(value.x, 4) + ", " + F(value.y, 4) + ", " + F(value.z, 4) + ")";
        }

        /// <summary>The manifest, or a failed test that says how to get one.</summary>
        public static CampusManifest LoadManifest()
        {
            try
            {
                return CampusSceneBuilder.LoadManifest();
            }
            catch (CampusBuildException e)
            {
                Assert.Fail(e.Message);
                return null;
            }
        }

        /// <summary>The four anchors below root, or a failed test naming the one missing.</summary>
        public static void FindAnchors(Transform root, out Transform origin, out Transform east, out Transform north, out Transform up)
        {
            origin = CampusAnchors.FindDeep(root, CampusAnchors.OriginName);
            east = CampusAnchors.FindDeep(root, CampusAnchors.EastName);
            north = CampusAnchors.FindDeep(root, CampusAnchors.NorthName);
            up = CampusAnchors.FindDeep(root, CampusAnchors.UpName);
            Assert.IsNotNull(origin, "no node " + CampusAnchors.OriginName + " under " + root.name);
            Assert.IsNotNull(east, "no node " + CampusAnchors.EastName + " under " + root.name);
            Assert.IsNotNull(north, "no node " + CampusAnchors.NorthName + " under " + root.name);
            Assert.IsNotNull(up, "no node " + CampusAnchors.UpName + " under " + root.name);
        }
    }

    /// <summary>
    /// The manifest and campus.glb as glTFast imports it, before the scene builder touches anything.
    /// Needs Campus/ from tools/unity_export.py, not the built scene.
    /// </summary>
    [TestFixture]
    public sealed class CampusExportTests
    {
        CampusManifest m_Manifest;

        [OneTimeSetUp]
        public void LoadManifest()
        {
            m_Manifest = CampusTestKit.LoadManifest();
        }

        [Test]
        public void Manifest_IsSchema1InMetresAndSimulationOnly()
        {
            Assert.That(m_Manifest.schema, Is.EqualTo(CampusManifest.SupportedSchema));
            Assert.That(m_Manifest.units, Is.EqualTo(CampusManifest.MetresUnit));
            Assert.IsTrue(m_Manifest.simulation_only, "the exporter labels every export simulation_only: true");
            Assert.That(m_Manifest.anchors.Length, Is.EqualTo(4), "anchors");
            Assert.Greater(m_Manifest.BuildingCount, 0, "buildings");
        }

        /// <summary>
        /// The route's waypoints, added up segment by segment with their heights, give the route's
        /// length within 0.1 m. Proves the waypoints are in metres and none is missing or doubled.
        /// </summary>
        [Test]
        public void Route_WaypointsAddUpToTheRouteLength()
        {
            CampusRouteEntry route = m_Manifest.route;
            Assert.IsNotNull(route, "the manifest has no route");
            Assert.GreaterOrEqual(route.WaypointCount, 2, "route waypoints");

            double measured = route.ComputeLengthMetres();
            Debug.Log("[CampusSim test] route \"" + route.name + "\": " + route.WaypointCount + " waypoints add up to "
                + CampusTestKit.F(measured, 3) + " m (" + CampusTestKit.F(route.ComputePlanLengthMetres(), 3)
                + " m on the ground plan); length_m " + CampusTestKit.F(route.length_m, 3) + " m");
            Assert.That(measured, Is.EqualTo((double)route.length_m).Within(CampusTestKit.RouteTolerance),
                "route length from the waypoints (height included) against route.length_m");

            if (route.length_from_waypoints_m > 0f)
            {
                // The exporter's own sum, on the ground plan, written to 1 mm.
                Assert.That(route.ComputePlanLengthMetres(), Is.EqualTo((double)route.length_from_waypoints_m).Within(0.002),
                    "plan length against the exporter's length_from_waypoints_m");
            }
        }

        /// <summary>
        /// The anchors of the imported model, relative to its root, sit where the contract puts them in
        /// Unity: east 100 m on +X, north 100 m on +Z, up 10 m on +Y. Nothing has aligned anything yet,
        /// so this is glTFast's own conversion: the file has anchor_east_100 at glTF X = -100, and glTFast
        /// negates glTF X (com.unity.cloud.gltfast Runtime/Scripts/NodeExtension.cs, GetTransform).
        /// </summary>
        [Test]
        public void ImportedModel_AnchorsSitWhereTheContractPutsThem()
        {
            // Modules/AssetDatabase/Editor/ScriptBindings/AssetDatabase.bindings.cs: LoadAssetAtPath<T>.
            GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(CampusSceneBuilder.GlbPath);
            Assert.IsNotNull(model, CampusSceneBuilder.GlbPath + " did not import as a model: is com.unity.cloud.gltfast "
                + "installed, and was tools/unity_export.py run?");

            Transform root = model.transform;
            Transform origin, east, north, up;
            CampusTestKit.FindAnchors(root, out origin, out east, out north, out up);

            AssertAt(root, origin, Vector3.zero);
            AssertAt(root, east, new Vector3(CampusAnchors.EastMetres, 0f, 0f));
            AssertAt(root, north, new Vector3(0f, 0f, CampusAnchors.NorthMetres));
            AssertAt(root, up, new Vector3(0f, CampusAnchors.UpMetres, 0f));
        }

        static void AssertAt(Transform root, Transform anchor, Vector3 expected)
        {
            Vector3 local = root.InverseTransformPoint(anchor.position);
            Assert.That(Vector3.Distance(local, expected), Is.LessThanOrEqualTo(CampusTestKit.AnchorTolerance),
                anchor.name + " is at " + CampusTestKit.V(local) + " in the imported model, the contract says "
                + CampusTestKit.V(expected) + ". A sign flipped on X means the importer did not negate glTF X "
                + "or the exporter did not write X = minus east.");
        }
    }

    /// <summary>
    /// The scene PNW &gt; Build Campus Scene saved (Assets/Scenes/PnwHammondCampus.unity). Opens it,
    /// measures, and puts the previously open scenes back afterwards.
    /// </summary>
    [TestFixture]
    public sealed class CampusScaleTests
    {
        // The downward rays in the hollow buildings start this far under the roof slab's underside.
        const float UnderRoofGap = 0.05f;

        // Grid step for finding a point well inside a building, metres.
        const float InteriorStep = 0.5f;

        // A ray's start must be this much further from every wall than the wall is thick.
        const float InteriorMargin = 0.10f;

        CampusManifest m_Manifest;
        GameObject m_Campus;
        SceneSetup[] m_PreviousScenes;
        bool m_PreviousHitBackfaces;
        bool m_ChangedPhysics;

        [OneTimeSetUp]
        public void OpenTheBuiltScene()
        {
            m_Manifest = CampusTestKit.LoadManifest();

            // Editor/Mono/EditorUtility.cs: SceneAsset; AssetDatabase.bindings.cs: LoadAssetAtPath<T>.
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(CampusSceneBuilder.ScenePath) == null)
            {
                Assert.Fail("No scene at " + CampusSceneBuilder.ScenePath + ". Run PNW > Build Campus Scene first (or "
                    + "-executeMethod Pnw.CampusSim.Editor.CampusSceneBuilder.Build in batch mode), then run the tests again.");
            }

            // Runtime/Export/SceneManager/SceneManager.bindings.cs: sceneCount, GetSceneAt; Scene.cs: isDirty.
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene open = SceneManager.GetSceneAt(i);
                if (open.isDirty)
                {
                    Assert.Fail("The open scene \"" + open.name + "\" has unsaved changes. Save or discard them first: "
                        + "these tests open " + CampusSceneBuilder.ScenePath + " in its place.");
                }
            }

            // Editor/Mono/EditorSceneManager.bindings.cs: GetSceneManagerSetup, OpenScene(string, OpenSceneMode).
            m_PreviousScenes = EditorSceneManager.GetSceneManagerSetup();
            EditorSceneManager.OpenScene(CampusSceneBuilder.ScenePath, OpenSceneMode.Single);
            m_Campus = CampusSceneBuilder.FindCampusRoot(SceneManager.GetActiveScene());
            Assert.IsNotNull(m_Campus, CampusSceneBuilder.ScenePath + " has no object with a CampusAnchors component. "
                + "Rebuild it with PNW > Build Campus Scene.");

            // Modules/Physics/ScriptBindings/Physics.bindings.cs: queriesHitBackfaces, SyncTransforms.
            // Rays meet a mesh collider's triangles from their front (outward) side only, as by default.
            m_PreviousHitBackfaces = Physics.queriesHitBackfaces;
            m_ChangedPhysics = true;
            Physics.queriesHitBackfaces = false;
            Physics.SyncTransforms();
        }

        [OneTimeTearDown]
        public void PutTheOldScenesBack()
        {
            if (m_ChangedPhysics)
            {
                Physics.queriesHitBackfaces = m_PreviousHitBackfaces;
            }

            if (m_PreviousScenes == null)
            {
                return;
            }

            // Editor/Mono/EditorSceneManager.bindings.cs: RestoreSceneManagerSetup. Only scenes saved on
            // disk can come back; an untitled scene is replaced by an empty one.
            bool allSaved = m_PreviousScenes.Length > 0;
            for (int i = 0; i < m_PreviousScenes.Length; i++)
            {
                if (string.IsNullOrEmpty(m_PreviousScenes[i].path))
                {
                    allSaved = false;
                }
            }

            if (allSaved)
            {
                EditorSceneManager.RestoreSceneManagerSetup(m_PreviousScenes);
            }
            else
            {
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            }
        }

        // ---------------------------------------------------------------- anchors

        /// <summary>
        /// 1:1 scale: in the scene, anchor_origin to anchor_east_100 and to anchor_north_100 measure
        /// 100.000 m and anchor_origin to anchor_up_10 measures 10.000 m, each within 1 mm. Positions are
        /// read off the Transforms found by name, not off the CampusAnchors component's references.
        /// </summary>
        [Test]
        public void Scene_AnchorDistancesAre100And10Metres()
        {
            Transform origin, east, north, up;
            CampusTestKit.FindAnchors(m_Campus.transform, out origin, out east, out north, out up);

            float toEast = Vector3.Distance(origin.position, east.position);
            float toNorth = Vector3.Distance(origin.position, north.position);
            float toUp = Vector3.Distance(origin.position, up.position);
            Debug.Log("[CampusSim test] anchors: east " + CampusTestKit.F(toEast, 4) + " m, north " + CampusTestKit.F(toNorth, 4)
                + " m, up " + CampusTestKit.F(toUp, 4) + " m");

            Assert.That(toEast, Is.EqualTo(CampusAnchors.EastMetres).Within(CampusTestKit.AnchorTolerance), "origin to " + CampusAnchors.EastName);
            Assert.That(toNorth, Is.EqualTo(CampusAnchors.NorthMetres).Within(CampusTestKit.AnchorTolerance), "origin to " + CampusAnchors.NorthName);
            Assert.That(toUp, Is.EqualTo(CampusAnchors.UpMetres).Within(CampusTestKit.AnchorTolerance), "origin to " + CampusAnchors.UpName);
        }

        /// <summary>
        /// Handedness: the scene is the campus, not its mirror image.
        /// </summary>
        /// <remarks>
        /// The sign, worked out. Unity's Vector3.Cross is the plain component formula
        /// (UnityCsReference 6000.3 Runtime/Export/Math/Vector3.cs: x = ly*rz - lz*ry,
        /// y = lz*rx - lx*rz, z = lx*ry - ly*rx), so Cross(+X, +Y) = +Z in Unity's numbers. Unity's
        /// axes are left-handed: drawn on screen, X right, Y up and Z into the screen, which the
        /// right-hand rule would give as X x Y = out of the screen. The formula does not care: it
        /// gives +Z, so in a left-handed frame it acts as a left-hand rule.
        ///
        /// On the real ground, east x north = up (right-handed ENU), hence east x up = -north: the
        /// triple (east, up, north) is left-handed. The scene maps east to +X, up to +Y and north to +Z,
        /// a left-handed triple onto a left-handed triple, which is a rotation and not a mirror. So in
        /// Unity numbers Cross(east, up) = Cross(+X, +Y) = +Z = north, and
        /// Dot(Cross(east, up), north) = +1.
        ///
        /// A mirror image (east and west swapped, say: east on -X) gives Cross(-X, +Y) = -Z, a dot of
        /// -1. No rotation changes the sign, which is why the scene builder refuses a mirrored import
        /// instead of turning it. A value near 0 would mean the anchors are not at right angles.
        /// </remarks>
        [Test]
        public void Scene_IsNotMirrored()
        {
            Transform origin, east, north, up;
            CampusTestKit.FindAnchors(m_Campus.transform, out origin, out east, out north, out up);

            Vector3 e = (east.position - origin.position).normalized;
            Vector3 n = (north.position - origin.position).normalized;
            Vector3 u = (up.position - origin.position).normalized;
            float handedness = Vector3.Dot(Vector3.Cross(e, u), n);
            Debug.Log("[CampusSim test] handedness Dot(Cross(east, up), north) = " + CampusTestKit.F(handedness, 6));

            Assert.That(handedness, Is.GreaterThan(0.999999f),
                "Dot(Cross(east, up), north) is " + CampusTestKit.F(handedness, 6) + ": below 0 the scene is a mirror image, "
                + "near 0 the anchors are not at right angles.");
        }

        /// <summary>
        /// Orientation: each anchor is where X = east, Y = up, Z = north with the campus origin on the
        /// world origin puts it (the manifest's anchor list through CampusFrame.ToUnity), within 1 mm.
        /// </summary>
        [Test]
        public void Scene_AnchorsAreOnTheWorldAxes()
        {
            List<string> problems = new List<string>();
            for (int i = 0; i < m_Manifest.anchors.Length; i++)
            {
                CampusAnchorEntry entry = m_Manifest.anchors[i];
                Transform node = CampusAnchors.FindDeep(m_Campus.transform, entry.name);
                if (node == null)
                {
                    problems.Add(entry.name + ": not in the scene");
                    continue;
                }

                Vector3 expected = entry.ToUnity();
                float off = Vector3.Distance(node.position, expected);
                if (off > CampusTestKit.AnchorTolerance)
                {
                    problems.Add(entry.name + " at " + CampusTestKit.V(node.position) + ", expected " + CampusTestKit.V(expected)
                        + " (" + CampusTestKit.F(off * 1000f, 2) + " mm off)");
                }
            }

            if (problems.Count > 0)
            {
                Assert.Fail(string.Join("\n", problems.ToArray()));
            }
        }

        // ---------------------------------------------------------------- what the builder applied

        /// <summary>
        /// Every manifest node is in the scene, marked with a CampusSurface naming it, with a
        /// MeshCollider exactly when the manifest says collider "mesh", and drawn exactly when it
        /// says render true; except where a look layer in the scene hides its group (then not drawn)
        /// or replaces its group's colliders (then no collider).
        /// </summary>
        [Test]
        public void Scene_EveryManifestNodeIsMarkedAsTheManifestSays()
        {
            // A look layer in the scene hides the truth groups it names and removes their colliders
            // (docs/unity/layers.md); those are checked by CampusLayerSceneTests, and expected here.
            HashSet<string> hidden, replaced;
            LoadedLayerGroups(out hidden, out replaced);

            List<string> problems = new List<string>();
            for (int i = 0; i < m_Manifest.nodes.Length; i++)
            {
                CampusNodeEntry entry = m_Manifest.nodes[i];
                bool layerHides = entry.group != null && hidden.Contains(entry.group);
                bool layerReplaces = entry.group != null && replaced.Contains(entry.group);
                Transform node = CampusAnchors.FindDeep(m_Campus.transform, entry.name);
                if (node == null)
                {
                    problems.Add(entry.name + ": not in the scene");
                    continue;
                }

                CampusSurface mark = node.GetComponent<CampusSurface>();
                if (mark == null || mark.NodeName != entry.name)
                {
                    problems.Add(entry.name + ": no CampusSurface naming it");
                }
                else if (mark.Kind != CampusSurface.ParseKind(entry.surface))
                {
                    problems.Add(entry.name + ": marked " + mark.Kind + ", manifest surface \"" + entry.surface + "\"");
                }

                MeshCollider collider = node.GetComponent<MeshCollider>();
                // a building's own ground collider is hidden under a building the interiors furnish (CampusInteriorsBuilder)
                bool furnishedGround = entry.name.StartsWith(CampusInteriorsBuilder.TruthGroundPrefix, StringComparison.Ordinal)
                    && CampusLayerLoader.IsHiddenReplaced(node);
                bool wantsCollider = entry.collider == CampusNodeEntry.ColliderMesh && !layerReplaces && !furnishedGround;
                bool hasCollider = collider != null && collider.enabled && collider.sharedMesh != null;
                if (wantsCollider != hasCollider)
                {
                    problems.Add(entry.name + ": collider \"" + entry.collider + "\" in the manifest, "
                        + (hasCollider ? "a MeshCollider" : "no MeshCollider") + " in the scene");
                }

                if (collider != null && collider.convex)
                {
                    problems.Add(entry.name + ": its MeshCollider is convex; it must follow the mesh");
                }

                Renderer renderer = node.GetComponent<Renderer>();
                bool wantsDrawn = entry.render && !layerHides;
                if (renderer != null && renderer.enabled != wantsDrawn)
                {
                    problems.Add(entry.name + ": render " + entry.render + " in the manifest" + (layerHides ? " (hidden by a layer)" : "")
                        + ", renderer " + (renderer.enabled ? "on" : "off") + " in the scene");
                }
            }

            if (problems.Count > 0)
            {
                Assert.Fail(problems.Count + " node(s) wrong:\n" + string.Join("\n", problems.ToArray()));
            }
        }

        /// <summary>The truth groups hidden and replaced by the look layers whose root is in the open scene.</summary>
        static void LoadedLayerGroups(out HashSet<string> hidden, out HashSet<string> replaced)
        {
            hidden = new HashSet<string>(StringComparer.Ordinal);
            replaced = new HashSet<string>(StringComparer.Ordinal);
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            for (int l = 0; l < CampusLayerManifest.KnownLayers.Length; l++)
            {
                string layer = CampusLayerManifest.KnownLayers[l];
                string rootName = CampusLayerManifest.RootNodeName(layer);
                bool inScene = false;
                for (int i = 0; i < roots.Length && !inScene; i++)
                {
                    inScene = roots[i].name == rootName || CampusAnchors.FindDeep(roots[i].transform, rootName) != null;
                }

                bool present;
                string problem;
                CampusLayerManifest manifest = inScene ? CampusLayerLoader.TryLoadManifest(layer, out present, out problem) : null;
                if (manifest == null) continue;
                if (manifest.hides_render_groups != null) hidden.UnionWith(manifest.hides_render_groups);
                if (manifest.replaces_collider_groups != null) replaced.UnionWith(manifest.replaces_collider_groups);
            }
        }

        /// <summary>The cart's spawn point stands on the route's first waypoint, within 1 mm.</summary>
        [Test]
        public void Scene_CartSpawnIsOnTheFirstWaypoint()
        {
            Transform spawn = null;
            GameObject[] roots = SceneManager.GetActiveScene().GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == CampusSceneBuilder.CartSpawnName)
                {
                    spawn = roots[i].transform;
                }
            }

            Assert.IsNotNull(spawn, "no root object called " + CampusSceneBuilder.CartSpawnName);
            Vector3 expected = m_Manifest.route.waypoints[0].ToUnity();
            Assert.That(Vector3.Distance(spawn.position, expected), Is.LessThanOrEqualTo(CampusTestKit.AnchorTolerance),
                CampusSceneBuilder.CartSpawnName + " at " + CampusTestKit.V(spawn.position) + ", first waypoint at " + CampusTestKit.V(expected));
        }

        // ---------------------------------------------------------------- buildings

        /// <summary>
        /// Every building's shell (wall, roof and floor nodes) fills the box of its footprint on the
        /// ground plan, its top is at roof_u and it is height_m tall (the floor slab starts at u = 0),
        /// each within 2 cm. Measured on the mesh vertices in world space.
        /// </summary>
        [Test]
        public void Scene_EveryBuildingMatchesItsFootprintAndHeight()
        {
            List<string> problems = new List<string>();
            float worst = 0f;
            string worstName = "";
            for (int i = 0; i < m_Manifest.buildings.Length; i++)
            {
                CampusBuildingEntry b = m_Manifest.buildings[i];
                string label = b.id + " " + b.name;

                float minE, maxE, minN, maxN;
                if (!b.TryGetFootprintBounds(out minE, out maxE, out minN, out maxN))
                {
                    problems.Add(label + ": no footprint in the manifest");
                    continue;
                }

                Bounds box;
                string missing;
                if (!TryGetShellBox(b, out box, out missing))
                {
                    problems.Add(label + ": " + missing);
                    continue;
                }

                // Unity X is east, Z is north, Y is up.
                float[] off =
                {
                    box.min.x - minE, box.max.x - maxE, box.min.z - minN, box.max.z - maxN,
                    box.max.y - b.TopU, box.size.y - b.height_m,
                };
                string[] what = { "west edge", "east edge", "south edge", "north edge", "top against roof_u", "height against height_m" };
                for (int k = 0; k < off.Length; k++)
                {
                    float a = Mathf.Abs(off[k]);
                    if (a > worst)
                    {
                        worst = a;
                        worstName = label + ", " + what[k];
                    }

                    if (a > CampusTestKit.BuildingTolerance)
                    {
                        problems.Add(label + ": " + what[k] + " off by " + CampusTestKit.F(off[k], 3) + " m");
                    }
                }
            }

            Debug.Log("[CampusSim test] " + m_Manifest.buildings.Length + " buildings: worst deviation " + CampusTestKit.F(worst, 4)
                + " m (" + worstName + ")");
            if (problems.Count > 0)
            {
                Assert.Fail(problems.Count + " problem(s), tolerance " + CampusTestKit.F(CampusTestKit.BuildingTolerance, 2) + " m:\n"
                    + string.Join("\n", problems.ToArray()));
            }
        }

        /// <summary>
        /// Each hollow building (interior_empty) is really hollow: a ray cast straight down from just
        /// under the roof slab, at the point of the ground floor furthest from every wall, hits that
        /// building's floor slab first, at floor_u within 2 cm. A solid block, a wall, a stray mesh or
        /// a missing floor collider inside fails it. Points under an open ground floor (where a soffit
        /// slab closes the upper storeys) and in courtyards are never used. The optional interiors layer (private, D-027)
        /// fills the shells with slabs, ceilings and furniture: its colliders are stepped over, so this checks the shell
        /// alone, the same with and without it.
        /// </summary>
        [Test]
        public void Scene_RayDownInsideEachHollowBuildingHitsItsFloorFirst()
        {
            List<string> problems = new List<string>();
            int tested = 0;
            for (int i = 0; i < m_Manifest.buildings.Length; i++)
            {
                CampusBuildingEntry b = m_Manifest.buildings[i];
                if (!b.interior_empty)
                {
                    continue;
                }

                string label = b.id + " " + b.name;
                Vector2 plan;
                float clearance;
                if (!TryFindInteriorPoint(b, out plan, out clearance) || clearance < b.wall_thickness_m + InteriorMargin)
                {
                    problems.Add(label + ": no point of its ground floor is " + CampusTestKit.F(b.wall_thickness_m + InteriorMargin, 2)
                        + " m from every wall (best " + CampusTestKit.F(clearance, 2) + " m)");
                    continue;
                }

                tested++;
                // Under the lowest roof the building has in the scene: the truth layer's slab, or the buildings layer's
                // roof, which sits one parapet below the measured top (roof_membrane_u in its manifest).
                float startY = Mathf.Min(b.TopU - b.roof_thickness_m, LayerRoofUnderside(b.id)) - UnderRoofGap;
                Vector3 start = CampusFrame.ToUnity(plan.x, plan.y, startY);
                float reach = startY + 1f;

                // Modules/Physics/ScriptBindings/Physics.bindings.cs:
                // Raycast(Vector3, Vector3, out RaycastHit, float, int, QueryTriggerInteraction).
                RaycastHit hit;
                bool found = CampusInteriorsBuilder.RaycastSkippingInteriors(start, Vector3.down, reach, out hit);

                // The truth layer's floor slab, or the buildings layer's floor of the same building when that layer
                // replaces the truth layer's building colliders (category building_floor, tools/unity_look/buildings.py).
                // When the landmarks layer stands in for the building (it replaces the buildings layer's floor), its hollow
                // collision shell has no slab of its own: the ground under it, or the landmark's own collider, at the floor's
                // level within the tolerance, is the floor (docs/unity/layers.md, "Landmarks").
                CampusSurface mark;
                bool landmark = FloorReplacedByLandmark(b.id);
                // A landmark keeps a stepped building's massing (the Fitness Center's 8.4 m west roof under its 11.8 m
                // hall roof) where the truth layer has one block: go on down through the same building's own lower roofs.
                for (int step = 0; found && landmark && step < 4; step++)
                {
                    CampusSurface roof;
                    if (!CampusSurface.TryGet(hit.collider, out roof) || roof.Layer != CampusLayerManifest.Landmarks
                        || roof.BuildingId != b.id || hit.point.y - b.floor_u <= CampusTestKit.BuildingTolerance) break;
                    Vector3 below = hit.point + Vector3.down * 0.05f;
                    found = CampusInteriorsBuilder.RaycastSkippingInteriors(below, Vector3.down, below.y + 1f, out hit);
                }

                // Under a building the interiors furnish, its own ground collider is hidden (CampusInteriorsBuilder,
                // docs/unity/layers.md) and a landmark has no slab of its own: the interiors' floors are the floor, so a
                // ray that steps over the interiors may find nothing; the same ray must then meet the interiors (under a
                // landmark's lower roof, too: every hit on it counts).
                Transform ownGround = CampusAnchors.FindDeep(m_Campus.transform, CampusInteriorsBuilder.TruthGroundPrefix + b.id);
                if (!found && ownGround != null && CampusLayerLoader.IsHiddenReplaced(ownGround))
                {
                    bool meetsInteriors = false;
                    foreach (RaycastHit any in Physics.RaycastAll(start, Vector3.down, reach, Physics.AllLayers, QueryTriggerInteraction.Ignore))
                    {
                        if (CampusInteriorsBuilder.IsInteriors(any.collider)) meetsInteriors = true;
                    }

                    if (!meetsInteriors)
                    {
                        problems.Add(label + ": furnished (its ground collider hidden), but a ray down from " + CampusTestKit.V(start)
                            + " meets no floor of its interiors");
                    }

                    continue;
                }

                if (!found)
                {
                    problems.Add(label + ": a ray down from " + CampusTestKit.V(start) + " hits nothing within " + CampusTestKit.F(reach, 1)
                        + " m (no floor collider)");
                    continue;
                }

                bool isFloor = CampusSurface.TryGet(hit.collider, out mark)
                    && (mark.NodeName == b.floor_node
                        || (mark.Layer == CampusLayerManifest.Buildings && mark.BuildingId == b.id && mark.Category == "building_floor")
                        || (landmark && ((mark.Layer == CampusLayerManifest.Landmarks && mark.BuildingId == b.id)
                            || mark.Kind == CampusSurfaceKind.Walk || mark.Kind == CampusSurfaceKind.Lawn)));
                float level = hit.point.y;
                if (!isFloor || Mathf.Abs(level - b.floor_u) > CampusTestKit.BuildingTolerance)
                {
                    problems.Add(label + ": a ray down from " + CampusTestKit.V(start) + " (" + CampusTestKit.F(clearance, 2)
                        + " m from the nearest wall) first hits \"" + hit.collider.name + "\" at u = " + CampusTestKit.F(level, 3)
                        + "; expected " + b.floor_node + " at u = " + CampusTestKit.F(b.floor_u, 3) + ". Everything on that ray: "
                        + DescribeAllHits(start, reach));
                }
            }

            Debug.Log("[CampusSim test] hollow buildings: " + tested + " rays cast, " + problems.Count + " problem(s)");
            if (problems.Count > 0)
            {
                Assert.Fail(string.Join("\n", problems.ToArray()));
            }
        }

        // ---------------------------------------------------------------- helpers

        /// <summary>True when the landmarks layer is in the scene and stands in for this building's floor node of the
        /// buildings layer (category building_floor, found switched off).</summary>
        static bool FloorReplacedByLandmark(string buildingId)
        {
            bool present;
            string problem;
            CampusLayerManifest landmarks = CampusLayerLoader.TryLoadManifest(CampusLayerManifest.Landmarks, out present, out problem);
            if (landmarks == null || landmarks.ReplacedNodeCount == 0) return false;
            CampusSurface[] marks = UnityEngine.Object.FindObjectsByType<CampusSurface>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < marks.Length; i++)
            {
                if (marks[i].Layer == CampusLayerManifest.Buildings && marks[i].BuildingId == buildingId && marks[i].Category == "building_floor"
                    && landmarks.Replaces(marks[i].NodeName) && !marks[i].gameObject.activeInHierarchy) return true;
            }

            return false;
        }

        /// <summary>
        /// The lowest underside of the buildings layer's roof colliders for one building (category building_roof),
        /// or +infinity when that layer is not in the scene. Object.FindObjectsByType&lt;T&gt;(FindObjectsSortMode).
        /// </summary>
        static float LayerRoofUnderside(string buildingId)
        {
            float lowest = float.PositiveInfinity;
            CampusSurface[] marks = UnityEngine.Object.FindObjectsByType<CampusSurface>(FindObjectsSortMode.None);
            for (int i = 0; i < marks.Length; i++)
            {
                if (marks[i].Layer != CampusLayerManifest.Buildings || marks[i].BuildingId != buildingId
                    || marks[i].Category != "building_roof")
                {
                    continue;
                }

                Collider[] colliders = marks[i].GetComponentsInChildren<Collider>(true);
                for (int c = 0; c < colliders.Length; c++)
                {
                    lowest = Mathf.Min(lowest, colliders[c].bounds.min.y);
                }
            }

            return lowest;
        }

        /// <summary>The world box around a building's wall, roof and floor meshes.</summary>
        bool TryGetShellBox(CampusBuildingEntry b, out Bounds box, out string problem)
        {
            box = new Bounds();
            problem = null;
            bool any = false;
            string[] parts = { b.wall_node, b.roof_node, b.floor_node };
            for (int p = 0; p < parts.Length; p++)
            {
                Transform node = CampusAnchors.FindDeep(m_Campus.transform, parts[p]);
                if (node == null)
                {
                    problem = "node " + parts[p] + " is not in the scene";
                    return false;
                }

                if (!EncapsulateMeshes(node, ref box, ref any))
                {
                    problem = "node " + parts[p] + " has no mesh";
                    return false;
                }
            }

            return any;
        }

        /// <summary>
        /// Grows box by every vertex of every mesh at or under node, in world space. glTFast's meshes
        /// are readable (it never calls UploadMeshData(true)); for a mesh that is not, the eight
        /// corners of its local box are used instead, exact while nothing is rotated.
        /// </summary>
        static bool EncapsulateMeshes(Transform node, ref Bounds box, ref bool any)
        {
            bool found = false;
            MeshFilter[] filters = node.GetComponentsInChildren<MeshFilter>(true);
            for (int i = 0; i < filters.Length; i++)
            {
                Mesh mesh = filters[i].sharedMesh;
                if (mesh == null)
                {
                    continue;
                }

                found = true;
                Matrix4x4 toWorld = filters[i].transform.localToWorldMatrix;
                if (mesh.isReadable)
                {
                    Vector3[] vertices = mesh.vertices;
                    for (int v = 0; v < vertices.Length; v++)
                    {
                        Grow(ref box, ref any, toWorld.MultiplyPoint3x4(vertices[v]));
                    }
                }
                else
                {
                    Bounds local = mesh.bounds;
                    for (int c = 0; c < 8; c++)
                    {
                        Vector3 corner = new Vector3(
                            (c & 1) == 0 ? local.min.x : local.max.x,
                            (c & 2) == 0 ? local.min.y : local.max.y,
                            (c & 4) == 0 ? local.min.z : local.max.z);
                        Grow(ref box, ref any, toWorld.MultiplyPoint3x4(corner));
                    }
                }
            }

            return found;
        }

        static void Grow(ref Bounds box, ref bool any, Vector3 point)
        {
            if (any)
            {
                box.Encapsulate(point);
            }
            else
            {
                box = new Bounds(point, Vector3.zero);
                any = true;
            }
        }

        /// <summary>
        /// The point of a building's ground floor furthest from every edge of its footprint, its
        /// courtyards and its open-ground-floor outlines, on a grid of InteriorStep metres; and that
        /// distance. The point is inside the footprint and outside every courtyard and open ground floor.
        /// </summary>
        static bool TryFindInteriorPoint(CampusBuildingEntry b, out Vector2 best, out float bestClearance)
        {
            best = Vector2.zero;
            bestClearance = -1f;

            float minE, maxE, minN, maxN;
            if (!b.TryGetFootprintBounds(out minE, out maxE, out minN, out maxN))
            {
                return false;
            }

            Vector2[] outer = ToRing(b.footprint);
            List<Vector2[]> holes = new List<Vector2[]>();
            if (b.courtyards != null)
            {
                for (int i = 0; i < b.courtyards.Length; i++)
                {
                    if (b.courtyards[i] != null && b.courtyards[i].outline != null && b.courtyards[i].outline.Length >= 3)
                    {
                        holes.Add(ToRing(b.courtyards[i].outline));
                    }
                }
            }

            if (b.open_ground_floor != null)
            {
                for (int i = 0; i < b.open_ground_floor.Length; i++)
                {
                    if (b.open_ground_floor[i] != null && b.open_ground_floor[i].outline != null && b.open_ground_floor[i].outline.Length >= 3)
                    {
                        holes.Add(ToRing(b.open_ground_floor[i].outline));
                    }
                }
            }

            int columns = Mathf.Max(1, Mathf.CeilToInt((maxE - minE) / InteriorStep));
            int rows = Mathf.Max(1, Mathf.CeilToInt((maxN - minN) / InteriorStep));
            for (int c = 0; c < columns; c++)
            {
                for (int r = 0; r < rows; r++)
                {
                    Vector2 p = new Vector2(minE + (c + 0.5f) * InteriorStep, minN + (r + 0.5f) * InteriorStep);
                    if (!Inside(p, outer))
                    {
                        continue;
                    }

                    bool inHole = false;
                    for (int h = 0; h < holes.Count && !inHole; h++)
                    {
                        inHole = Inside(p, holes[h]);
                    }

                    if (inHole)
                    {
                        continue;
                    }

                    float clearance = DistanceToEdges(p, outer);
                    for (int h = 0; h < holes.Count; h++)
                    {
                        clearance = Mathf.Min(clearance, DistanceToEdges(p, holes[h]));
                    }

                    if (clearance > bestClearance)
                    {
                        bestClearance = clearance;
                        best = p;
                    }
                }
            }

            return bestClearance >= 0f;
        }

        static Vector2[] ToRing(CampusPoint2[] points)
        {
            Vector2[] ring = new Vector2[points.Length];
            for (int i = 0; i < points.Length; i++)
            {
                ring[i] = new Vector2(points[i].e, points[i].n);
            }

            return ring;
        }

        /// <summary>Even-odd point in polygon; the ring may or may not repeat its first corner.</summary>
        static bool Inside(Vector2 p, Vector2[] ring)
        {
            bool inside = false;
            for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
            {
                Vector2 a = ring[i];
                Vector2 b = ring[j];
                if ((a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x)
                {
                    inside = !inside;
                }
            }

            return inside;
        }

        static float DistanceToEdges(Vector2 p, Vector2[] ring)
        {
            float best = float.MaxValue;
            for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
            {
                best = Mathf.Min(best, DistanceToSegment(p, ring[j], ring[i]));
            }

            return best;
        }

        static float DistanceToSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float lengthSquared = ab.sqrMagnitude;
            float t = lengthSquared > 1e-12f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / lengthSquared) : 0f;
            return Vector2.Distance(p, a + t * ab);
        }

        /// <summary>Every collider on a downward ray, nearest first, for a failure message.</summary>
        static string DescribeAllHits(Vector3 start, float reach)
        {
            // Modules/Physics/ScriptBindings/Physics.bindings.cs: RaycastAll(origin, dir, dist, mask, trigger).
            RaycastHit[] hits = Physics.RaycastAll(start, Vector3.down, reach, Physics.AllLayers, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (x, y) => x.distance.CompareTo(y.distance));
            StringBuilder text = new StringBuilder();
            for (int i = 0; i < hits.Length; i++)
            {
                if (i > 0)
                {
                    text.Append("; ");
                }

                text.Append('"').Append(hits[i].collider.name).Append("\" at u = ").Append(CampusTestKit.F(hits[i].point.y, 3));
            }

            return hits.Length == 0 ? "nothing" : text.ToString();
        }
    }
}
