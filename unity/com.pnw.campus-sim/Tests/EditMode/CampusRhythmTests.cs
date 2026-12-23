// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests for the campus's day (docs/unity/life.md, "The day's rhythm", "Through the doors", "Inside"):
// the class-change laws (CampusRhythm: starts on the hour and half hour, people out in the ten minutes after classes
// end, quiet in class, most at lunch, thin after 18:00, nearly none at night, no classes at a weekend), who leaves at
// a change, the walkway graph's shortest paths, the laws of life inside (rooms in use, lights), and life inside a
// SYNTHETIC room built in code (rows of chairs, a wall, ceiling panels): its seats are found, grouped into rooms and
// faced, someone stands at the front, and the lights are split into groups with the way out always lit. Nothing
// here is about PNW's real rooms (D-026, D-027); every number is chosen. On the saved scene: life inside is there
// exactly when the private interiors layer is. Simulation only.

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
    [TestFixture]
    public sealed class CampusRhythmLawTests
    {
        static double At(float hour, float minute = 0f, float second = 0f)
        {
            return hour * 3600.0 + minute * 60.0 + second;
        }

        [Test]
        public void Starts_OnTheHourAndHalfHour_WeekdaysOnly()
        {
            Assert.That(CampusRhythm.Starts(10f, false), Is.EqualTo(1f));
            Assert.That(CampusRhythm.Starts(10.5f, false), Is.EqualTo(CampusRhythm.HalfHourShare));
            Assert.That(CampusRhythm.Starts(8f, false), Is.GreaterThan(0f).And.LessThan(1f));
            Assert.That(CampusRhythm.Starts(7.5f, false), Is.EqualTo(0f), "no class before 08:00");
            Assert.That(CampusRhythm.Starts(21f, false), Is.EqualTo(0f), "no class after 20:30");
            Assert.That(CampusRhythm.Starts(19f, false), Is.LessThan(CampusRhythm.Starts(15f, false)), "fewer in the evening");
            Assert.That(CampusRhythm.Starts(10f, true), Is.EqualTo(0f), "no class at a weekend");
        }

        [Test]
        public void ClassChange_IsTheTenMinutesAfterClassesEnd()
        {
            double start, sinceEnd;
            Assert.IsTrue(CampusRhythm.InChange(At(10, 50), out start, out sinceEnd), "10:50");
            Assert.That(start, Is.EqualTo(At(11)));
            Assert.That(sinceEnd, Is.EqualTo(0.0).Within(1e-6));
            Assert.IsTrue(CampusRhythm.InChange(At(10, 59, 59), out start, out sinceEnd), "10:59:59");
            Assert.IsFalse(CampusRhythm.InChange(At(11), out start, out sinceEnd), "11:00: classes have started");
            Assert.IsFalse(CampusRhythm.InChange(At(10, 30), out start, out sinceEnd), "10:30: in class");
            Assert.IsTrue(CampusRhythm.InChange(At(11, 25), out start, out sinceEnd), "11:25 (before the 11:30 start)");
            Assert.That(CampusRhythm.Out(At(11), false), Is.EqualTo(CampusRhythm.Starts(10f, false)), "out at 10:50: the 10:00 classes");
            Assert.That(CampusRhythm.In(At(11), false), Is.EqualTo(CampusRhythm.Starts(11f, false)));
        }

        [Test]
        public void Due_MostEarly_AllBySixMinutes()
        {
            Assert.That(CampusRhythm.Due(30, -1.0), Is.EqualTo(0));
            Assert.That(CampusRhythm.Due(30, 0.0), Is.GreaterThanOrEqualTo(1));
            Assert.That(CampusRhythm.Due(30, CampusRhythm.OutSeconds / 2.0), Is.GreaterThan(15), "front-loaded");
            Assert.That(CampusRhythm.Due(30, CampusRhythm.OutSeconds), Is.EqualTo(30));
            int last = 0;
            for (double t = 0.0; t <= CampusRhythm.OutSeconds; t += 5.0)
            {
                int due = CampusRhythm.Due(30, t);
                Assert.That(due, Is.GreaterThanOrEqualTo(last), "never fewer later, at " + t);
                last = due;
            }
        }

        [Test]
        public void Ambient_QuietInClass_BusyAtLunch_ThinAtNight()
        {
            float inClass = CampusRhythm.Ambient(At(10, 35), false);   // 10:20 to 10:30 is the change before the 10:30 starts
            float change = CampusRhythm.Ambient(At(10, 52), false);
            float lunch = CampusRhythm.Ambient(At(12, 55), false);
            float evening = CampusRhythm.Ambient(At(19, 15), false);
            float night = CampusRhythm.Ambient(At(2), false);
            Assert.That(inClass, Is.LessThan(change), "quiet during class");
            Assert.That(lunch, Is.GreaterThan(inClass), "busier at lunch");
            Assert.That(evening, Is.LessThan(change), "thin after 18:00");
            Assert.That(night, Is.LessThan(0.1f), "nearly nobody at night");
            Assert.That(CampusRhythm.Ambient(At(10, 52), true), Is.LessThan(change), "a weekend is quieter");
            Assert.That(CampusRhythm.AmbientCount(20, At(2), false), Is.EqualTo(Mathf.Max(1, Mathf.RoundToInt(20 * night))));
            Assert.That(CampusRhythm.AmbientCount(0, At(12), false), Is.EqualTo(0));
        }

        [Test]
        public void Leavers_AreExactlyThatManySpreadThrough()
        {
            for (int outCount = 1; outCount < 40; outCount += 3)
            {
                for (int leave = 0; leave <= outCount; leave++)
                {
                    int n = 0;
                    for (int k = 0; k < outCount; k++) if (Pedestrians.IsLeaver(k, outCount, leave)) n++;
                    Assert.That(n, Is.EqualTo(leave), outCount + " out, " + leave + " to leave");
                }
            }
        }

        [Test]
        public void Rhythm_FollowsTheParameterElseTheDecoration()
        {
            Assert.IsTrue(Pedestrians.DecideRhythm(true, true, false, float.NaN));
            Assert.IsFalse(Pedestrians.DecideRhythm(true, false, false, float.NaN), "training: decoration off");
            Assert.IsFalse(Pedestrians.DecideRhythm(true, true, true, float.NaN), "Python asked for a number of people");
            Assert.IsTrue(Pedestrians.DecideRhythm(false, false, true, 1f), "campus_rhythm 1");
            Assert.IsFalse(Pedestrians.DecideRhythm(true, true, false, 0f), "campus_rhythm 0");
        }

        [Test]
        public void WalkGraph_FindsTheShortestPath()
        {
            CampusLifeFile file = new CampusLifeFile();
            file.walk_nodes = new[] { P(0, 0), P(10, 0), P(10, 10), P(0, 30) };
            file.walk_edges = new[] { E(0, 1, file), E(1, 2, file), E(0, 3, file), E(3, 2, file) };
            WalkGraph graph = new WalkGraph(file);
            List<WalkGraph.Step> steps = new List<WalkGraph.Step>();
            float metres;
            Assert.IsTrue(graph.FindPath(0, 2, steps, out metres));
            Assert.That(metres, Is.EqualTo(20f).Within(1e-3f));
            Assert.That(steps.Count, Is.EqualTo(2));
            Assert.That(steps[0].edge, Is.EqualTo(0));
            Assert.IsTrue(graph.FindPath(3, 1, steps, out metres));
            Assert.That(metres, Is.EqualTo(Mathf.Min(30f + 10f, Mathf.Sqrt(500f) + 10f)).Within(1e-3f));
            Assert.That(graph.Degree(0), Is.EqualTo(2));
            Assert.That(graph.DistanceToWalkLines(CampusFrame.ToUnity(5f, 3f)), Is.EqualTo(3f).Within(1e-3f));
        }

        static CampusLifePoint P(float e, float n)
        {
            return new CampusLifePoint { e = e, n = n };
        }

        static CampusLifeWalkEdge E(int a, int b, CampusLifeFile file)
        {
            CampusLifePoint pa = file.walk_nodes[a], pb = file.walk_nodes[b];
            return new CampusLifeWalkEdge
            {
                a = a, b = b, kind = "footway", length_m = Vector2.Distance(new Vector2(pa.e, pa.n), new Vector2(pb.e, pb.n)),
                points = new[] { pa, pb },
            };
        }
    }

    [TestFixture]
    public sealed class CampusInteriorLifeLawTests
    {
        [Test]
        public void Classrooms_InUseForClasses_NotAtNightOrAWeekend()
        {
            int morning = 0, night = 0, weekend = 0;
            for (int room = 0; room < 400; room++)
            {
                if (CampusInteriorLife.RoomInUse(InteriorUse.Teaching, room, 10.25 * 3600.0, false)) morning++;
                if (CampusInteriorLife.RoomInUse(InteriorUse.Teaching, room, 2.0 * 3600.0, false)) night++;
                if (CampusInteriorLife.RoomInUse(InteriorUse.Teaching, room, 10.25 * 3600.0, true)) weekend++;
            }

            Assert.That(morning, Is.InRange(120, 380), "classrooms in use at 10:15 of 400");
            Assert.That(night, Is.EqualTo(0));
            Assert.That(weekend, Is.EqualTo(0));
            Assert.IsTrue(CampusInteriorLife.RoomInUse(InteriorUse.Dining, 0, 12.25 * 3600.0, false), "dining at noon");
            Assert.IsFalse(CampusInteriorLife.RoomInUse(InteriorUse.Dining, 0, 22.0 * 3600.0, false));
            Assert.IsFalse(CampusInteriorLife.RoomInUse(InteriorUse.Library, 0, 3.0 * 3600.0, false));
            Assert.IsTrue(CampusInteriorLife.RoomInUse(InteriorUse.Office, 0, 10.0 * 3600.0, false));
            Assert.IsFalse(CampusInteriorLife.RoomInUse(InteriorUse.Office, 0, 10.0 * 3600.0, true));
            Assert.That(CampusInteriorLife.SeatShare(InteriorUse.Dining, 12.25 * 3600.0, false),
                Is.GreaterThan(CampusInteriorLife.SeatShare(InteriorUse.Dining, 15.0 * 3600.0, false)), "dining fullest at noon");
        }

        [Test]
        public void Lights_StairsAlways_RestByDay_RoomsWhileInUse()
        {
            Assert.IsTrue(CampusInteriorLife.LightWanted(InteriorLightMode.Always, false, false));
            Assert.IsTrue(CampusInteriorLife.LightWanted(InteriorLightMode.General, true, false));
            Assert.IsFalse(CampusInteriorLife.LightWanted(InteriorLightMode.General, false, true));
            Assert.IsTrue(CampusInteriorLife.LightWanted(InteriorLightMode.Room, false, true));
            Assert.IsFalse(CampusInteriorLife.LightWanted(InteriorLightMode.Room, false, false));
            Assert.IsTrue(CampusRhythm.DayLights(12f, false));
            Assert.IsFalse(CampusRhythm.DayLights(21.5f, false));
            Assert.IsFalse(CampusRhythm.DayLights(7.5f, true), "later at a weekend");
        }

        [Test]
        public void Uses_ComeFromTheWordsOfRoomKinds()
        {
            HashSet<InteriorUse> uses = CampusInteriorsBuilder.UsesOf(new[] { "Classroom", "faculty_office", "Reading Room", "cafeteria", "storage" });
            Assert.That(uses, Is.EquivalentTo(new[] { InteriorUse.Teaching, InteriorUse.Office, InteriorUse.Library, InteriorUse.Dining }));
            Assert.That(CampusInteriorsBuilder.UsesOf(new[] { "storage", "mechanical" }), Is.Empty);
            HashSet<InteriorUse> teaching = new HashSet<InteriorUse> { InteriorUse.Teaching, InteriorUse.Office };
            Assert.That(CampusInteriorsBuilder.DecideUse(teaching, 24, 0.9f, false), Is.EqualTo((int)InteriorUse.Teaching));
            Assert.That(CampusInteriorsBuilder.DecideUse(teaching, 2, 0.2f, false), Is.EqualTo((int)InteriorUse.Office));
            Assert.That(CampusInteriorsBuilder.DecideUse(new HashSet<InteriorUse>(), 24, 0.9f, false), Is.EqualTo(-1), "no uses: nobody");
            HashSet<InteriorUse> library = new HashSet<InteriorUse> { InteriorUse.Library };
            Assert.That(CampusInteriorsBuilder.DecideUse(library, 6, 0.3f, true), Is.EqualTo((int)InteriorUse.Library));
        }

        [Test]
        public void Manifest_RoomKindsAreReadPerBuilding()
        {
            const string json = "{\"schema\": 1, \"rooms_by_kind\": {\"fx_part\": {\"classroom\": 3, \"office\": 0}, \"fy\": {\"lounge\": 1}}, \"nodes\": []}";
            Dictionary<string, HashSet<InteriorUse>> uses = CampusInteriorsBuilder.BuildingUses(json, new Dictionary<string, string> { { "fx_part", "fx" } });
            Assert.That(uses.Keys, Is.EquivalentTo(new[] { "fx", "fy" }));
            Assert.That(uses["fx"], Is.EquivalentTo(new[] { InteriorUse.Teaching }), "a kind with no rooms gives no use");
            Assert.That(uses["fy"], Is.EquivalentTo(new[] { InteriorUse.Lounge }));
            Assert.That(CampusInteriorsBuilder.BuildingUses("not json", null), Is.Empty);
        }
    }

    /// <summary>Life inside a SYNTHETIC room built in code (not any real room).</summary>
    [TestFixture]
    public sealed class InteriorLifeSyntheticRoomTests
    {
        const string Manifest = "{\"schema\": 1, \"layer\": \"interiors\", \"units\": \"metres\", \"generator\": \"synthetic test room\","
            + "\"simulation_only\": true, \"hides_render_groups\": [], \"replaces_collider_groups\": [], \"replaces_nodes\": [],"
            + "\"see_through_materials\": [],"
            + "\"nodes\": ["
            + "{\"name\": \"int_fx_slab\", \"category\": \"floor_slab\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"walk\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"int_fx_wall\", \"category\": \"interior_wall\", \"render\": true, \"collider\": \"mesh\", \"surface\": \"building\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"int_fx_chairs\", \"category\": \"furniture\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0},"
            + "{\"name\": \"int_fx_lights\", \"category\": \"light_fixture\", \"render\": true, \"collider\": \"none\", \"surface\": \"none\", \"static\": true, \"building_id\": \"fx\", \"storey\": 0}],"
            + "\"doors\": [], \"animations\": [], \"motions\": []}";

        SceneSetup[] m_Previous;
        readonly List<Object> m_Made = new List<Object>();
        Mesh m_Cube;
        Material m_Plain;

        [OneTimeSetUp]
        public void RememberTheOpenScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                if (SceneManager.GetSceneAt(i).isDirty) Assert.Fail("The open scene \"" + SceneManager.GetSceneAt(i).name + "\" has unsaved changes.");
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
            m_Plain = Keep(new Material(Shader.Find(CampusInteriorsBuilder.UrpLit) ?? Shader.Find("Standard")) { name = "laminate" });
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

        /// <summary>One node whose mesh is these boxes (centre, size), as one merged mesh like the layer's.</summary>
        GameObject Node(string name, Transform parent, params Vector3[] centreSize)
        {
            CombineInstance[] parts = new CombineInstance[centreSize.Length / 2];
            for (int i = 0; i < parts.Length; i++)
            {
                parts[i].mesh = m_Cube;
                parts[i].transform = Matrix4x4.TRS(centreSize[2 * i], Quaternion.identity, centreSize[2 * i + 1]);
            }

            Mesh mesh = Keep(new Mesh { name = name });
            mesh.CombineMeshes(parts, true, true);
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = m_Plain;
            return go;
        }

        /// <summary>
        /// A made-up floor 16 m by 6 m: two rows of five chairs facing north (their backs to the south), and east of
        /// them two single chairs 1 m apart with a wall between; three ceiling panels over the rows.
        /// </summary>
        CampusLayerResult LoadRoom()
        {
            GameObject truth = new GameObject("PnwHammondCampus");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(truth.transform, false);
            Keep(truth);
            GameObject room = new GameObject("CampusInteriors");
            new GameObject(CampusAnchors.OriginName).transform.SetParent(room.transform, false);
            Node("int_fx_slab", room.transform, new Vector3(2f, 0.025f, 1f), new Vector3(16f, 0.05f, 6f));
            Node("int_fx_wall", room.transform, new Vector3(7.5f, 1.4f, 0f), new Vector3(0.12f, 2.7f, 2f));
            List<Vector3> chairs = new List<Vector3>();
            List<Vector3> at = new List<Vector3>();
            for (int row = 0; row < 2; row++) for (int k = 0; k < 5; k++) at.Add(new Vector3(-2f + 0.8f * k, 0f, 1.2f * row));
            at.Add(new Vector3(7f, 0f, 0f));
            at.Add(new Vector3(8f, 0f, 0f));
            for (int i = 0; i < at.Count; i++)
            {
                chairs.Add(at[i] + new Vector3(0f, 0.445f, 0f));        // seat: top 0.47, 0.42 over the slab
                chairs.Add(new Vector3(0.45f, 0.05f, 0.45f));
                chairs.Add(at[i] + new Vector3(0f, 0.7f, -0.2f));       // back: top 0.90, behind (south)
                chairs.Add(new Vector3(0.45f, 0.4f, 0.05f));
            }

            Node("int_fx_chairs", room.transform, chairs.ToArray());
            Node("int_fx_lights", room.transform,
                new Vector3(-1.5f, 2.78f, 0.6f), new Vector3(0.6f, 0.02f, 0.6f),
                new Vector3(0.5f, 2.78f, 0.6f), new Vector3(0.6f, 0.02f, 0.6f),
                new Vector3(12f, 2.78f, 3f), new Vector3(0.6f, 0.02f, 0.6f));

            string error;
            CampusLayerManifest manifest = CampusLayerManifest.FromJson(Manifest, CampusLayerManifest.Interiors, out error);
            Assert.IsNotNull(manifest, error);
            CampusLayerResult result = CampusLayerLoader.LoadInstance(CampusLayerManifest.Interiors, manifest, room, "synthetic interiors", truth, null,
                new Dictionary<CampusSurfaceKind, PhysicsMaterial>(), new List<CampusLayerResult>(), false);
            Object.DestroyImmediate(room);
            Assert.IsTrue(result.loaded, result.problem);
            Keep(result.instance);
            Physics.SyncTransforms();
            return result;
        }

        [Test]
        public void Room_SeatsAreFoundFacedAndGrouped_ALightStaysOn()
        {
            CampusLayerResult interiors = LoadRoom();
            Dictionary<string, HashSet<InteriorUse>> uses = new Dictionary<string, HashSet<InteriorUse>>
            {
                { "fx", new HashSet<InteriorUse> { InteriorUse.Teaching, InteriorUse.Office } },
            };
            GameObject holder = Keep(new GameObject(CampusInteriorLife.ObjectName));
            CampusInteriorsBuilder.LifeStats stats = CampusInteriorsBuilder.BuildLife(interiors, uses, holder, false);
            Assert.That(stats.warnings, Is.Empty, string.Join("; ", stats.warnings));
            Assert.That(stats.seats, Is.EqualTo(12), "every chair, and nothing else, is a seat");
            Assert.That(stats.rooms, Is.EqualTo(3), "the rows, and each chair either side of the wall");
            Assert.That(stats.standing, Is.EqualTo(1), "someone stands at the front of the rows");

            CampusInteriorLife life = holder.GetComponent<CampusInteriorLife>();
            Assert.IsNotNull(life);
            InteriorRoom rows = life.Room(0);
            Assert.That(rows.use, Is.EqualTo(InteriorUse.Teaching));
            Assert.That(rows.spotCount, Is.EqualTo(11));
            for (int s = 0; s < life.SpotCount; s++)
            {
                InteriorSpot spot = life.Spot(s);
                if (float.IsNaN(spot.seatY))
                {
                    Assert.That(spot.at.z, Is.GreaterThan(2.5f), "the one standing is in front of the rows (north)");
                    Assert.That(Mathf.DeltaAngle(spot.yaw, 180f), Is.EqualTo(0f).Within(1f), "and faces them");
                    continue;
                }

                Assert.That(Mathf.DeltaAngle(spot.yaw, 0f), Is.EqualTo(0f).Within(1f), "seat " + s + " faces away from its back (north)");
                Assert.That(spot.seatY - spot.at.y, Is.EqualTo(0.42f).Within(0.01f), "seat height over the floor");
                Assert.That(spot.at.y, Is.EqualTo(0.05f).Within(0.01f), "on the slab");
            }

            Assert.That(life.Room(1).use, Is.Not.EqualTo(InteriorUse.Teaching), "one chair is no classroom");
            Assert.That(stats.fixtures, Is.EqualTo(3));
            bool always = false, room = false;
            for (int g = 0; g < life.LightGroupCount; g++)
            {
                InteriorLightGroup group = life.LightGroup(g);
                Assert.IsNotNull(group.renderer);
                Assert.IsTrue(CampusInteriorsBuilder.Glows(group.renderer.sharedMaterial), "every group is saved lit");
                if (group.mode == InteriorLightMode.Always)
                {
                    always = true;
                    Assert.That(group.renderer.gameObject, Is.SameAs(interiors.Find("int_fx_lights").gameObject), "the node keeps the lights that stay on");
                }

                if (group.mode == InteriorLightMode.Room)
                {
                    room = true;
                    Assert.That(group.room, Is.EqualTo(0), "over the rows");
                }
            }

            Assert.IsTrue(always, "a storey keeps a light on at night");
            Assert.IsTrue(room || stats.corridorFixtures >= 2, "the panels over the rows follow the room");
            Assert.IsNotNull(life.LightOffMaterial);
            Assert.IsFalse(CampusInteriorsBuilder.Glows(life.LightOffMaterial), "an off light does not glow");
        }

        [Test]
        public void NoUses_NoRoomsAndNobody()
        {
            CampusLayerResult interiors = LoadRoom();
            GameObject holder = Keep(new GameObject(CampusInteriorLife.ObjectName));
            CampusInteriorsBuilder.LifeStats stats = CampusInteriorsBuilder.BuildLife(interiors, new Dictionary<string, HashSet<InteriorUse>>(), holder, false);
            Assert.That(stats.rooms, Is.EqualTo(0));
            Assert.That(holder.GetComponent<CampusInteriorLife>().SpotCount, Is.EqualTo(0));
            Assert.That(stats.fixtures, Is.EqualTo(3), "the lights are still grouped");
        }
    }

    public sealed partial class CampusLayerSceneTests
    {
        /// <summary>Life inside is in the saved scene exactly when the private interiors layer is, and then every light
        /// group has its renderer and is saved lit.</summary>
        [Test]
        public void InteriorLife_ThereExactlyWithTheInteriorsLayer()
        {
            Transform interiors = CampusInteriorsBuilder.FindRoot(SceneManager.GetActiveScene().GetRootGameObjects());
            CampusInteriorLife life = Object.FindFirstObjectByType<CampusInteriorLife>();
            if (interiors == null)
            {
                Assert.IsNull(life, "life inside without the interiors layer");
                return;
            }

            Assert.IsNotNull(life, "the interiors layer is loaded but nobody is inside: rebuild the scene");
            Assert.That(life.SpotCount, Is.GreaterThan(0));
            Assert.That(life.LightGroupCount, Is.GreaterThan(0));
            Assert.IsNotNull(life.LightOnMaterial);
            Assert.IsNotNull(life.LightOffMaterial);
            for (int g = 0; g < life.LightGroupCount; g++)
            {
                InteriorLightGroup group = life.LightGroup(g);
                Assert.IsNotNull(group.renderer, "light group " + g);
                Assert.That(group.renderer.sharedMaterial, Is.SameAs(life.LightOnMaterial), "light group " + g + " saved off");
                Assert.That(group.renderer.shadowCastingMode, Is.EqualTo(UnityEngine.Rendering.ShadowCastingMode.Off));
            }

            for (int s = 0; s < life.SpotCount; s++)
            {
                InteriorSpot spot = life.Spot(s);
                Assert.That(spot.room, Is.InRange(0, life.RoomCount - 1));
                if (!float.IsNaN(spot.seatY)) Assert.That(spot.seatY - spot.at.y, Is.InRange(CampusInteriorsBuilder.SeatLow, CampusInteriorsBuilder.SeatHigh));
            }
        }
    }
}
