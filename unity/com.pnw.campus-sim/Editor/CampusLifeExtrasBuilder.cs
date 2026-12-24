// SPDX-License-Identifier: Apache-2.0
//
// The part of step 11 of PNW > Build Campus Scene that makes the campus's day go round, without changing anything
// a wheel or a ray of the campus meets (docs/unity/life.md):
//
//   daylight  CampusDaylight on "CampusLife": the sun, sky, haze and ambient light follow the clock in Play mode
//   lamps     "CampusLamps" (CampusLamps, CampusDecor): a light under every lamp head of the look layers, found by
//             its glass (landmarks "lamp_glass", props "lens" of a lamp post or light pole), switched off; the glass
//             gets a copy of its material that can glow
//   seats     CampusLifeSpots on "CampusLife": the seats of the props layer's benches and tables (CampusActivities)
//   parking   "CampusParking" (ParkingLots): the stalls the props layer leaves empty and a pool of cars copied from
//             its parked cars (kinematic, a box collider, marked "vehicle")
//   cyclists  "CampusCyclists" (Cyclists): riders are made in Play mode
//   inside    "CampusInteriorLife" (CampusInteriorLife), only with the private interiors layer: seats found in its
//             furniture, rooms and their uses, its ceiling lights in groups (CampusInteriorsBuilder.BuildLife)
//
// Deterministic: no random numbers. Everything made here is an object in the scene or a file under
// Assets/Settings/CampusLife; nothing in Campus/ is touched. Simulation only.

using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    public static class CampusLifeExtrasBuilder
    {
        public const string PropsManifestPath = CampusSceneBuilder.PackageRoot + "/Campus/campus_props_manifest.json";
        public const string LampFolder = CampusLifeBuilder.Folder + "/Lamps";
        public const int ParkingPool = 20;
        public const float AisleHalfWidth = 3.6f;
        public static readonly string[] LampGlassMaterials = { "lamp_glass", "lens" };
        public static readonly Color LampColour = new Color(1f, 0.84f, 0.66f);

        public sealed class Stats
        {
            public int lampGroups, lampLights, lampPoles, lampColumns;
            public int seats, seatPlaces;
            public int stalls, parkingCars;
            public bool daylight, cyclists;
            public CampusInteriorsBuilder.LifeStats inside;
            public List<string> warnings = new List<string>();

            public string Describe()
            {
                return "daylight " + (daylight ? "follows the clock" : "fixed (no sun)") + "; " + lampLights + " lamp light(s) in " + lampGroups + " group(s) ("
                    + lampPoles + " car park poles, " + lampColumns + " column lights), lit at dusk; " + seats + " seats on " + seatPlaces
                    + " benches and tables; " + stalls + " empty stalls with " + parkingCars + " cars to come and go; cyclists "
                    + (cyclists ? "made in Play mode" : "none (no walkway graph)")
                    + "; " + (inside != null ? inside.Describe() : "inside: nothing (no interiors layer)");
            }
        }

        [Serializable]
        sealed class PropsFile
        {
            public PropNode[] nodes;
            public PropStall[] stalls;
        }

        [Serializable]
        sealed class PropNode
        {
            public string name, category, kind;
            public float e, n, u, yaw_deg;
        }

        [Serializable]
        sealed class PropStall
        {
            public string id, row, status;
            public float e_min, e_max, n_min, n_max, nose_e, nose_n;
        }

        public static Stats Build(GameObject life, CampusLifeData data, List<CampusLayerResult> layers)
        {
            Stats stats = new Stats();
            AddDaylight(life, stats);
            AddLamps(layers, stats);
            PropsFile props = ReadProps(stats);
            AddSeats(life, props, layers, stats);
            AddParking(data, props, layers, stats);
            if (data != null && data.HasWalkGraph)
            {
                GameObject riders = new GameObject(Cyclists.ObjectName);
                riders.AddComponent<Cyclists>().Configure(data);
                stats.cyclists = true;
            }

            stats.inside = CampusInteriorsBuilder.BuildLife(layers, true);
            if (stats.inside != null) stats.warnings.AddRange(stats.inside.warnings);

            return stats;
        }

        static PropsFile ReadProps(Stats stats)
        {
            TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(PropsManifestPath);
            if (text == null) return null;
            try
            {
                return JsonUtility.FromJson<PropsFile>(text.text);
            }
            catch (ArgumentException e)
            {
                stats.warnings.Add("props manifest unreadable for seats and stalls: " + e.Message);
                return null;
            }
        }

        // ------------------------------------------------------------------ daylight

        static void AddDaylight(GameObject life, Stats stats)
        {
            GameObject sunObject = GameObject.Find(CampusSceneBuilder.SunName);
            Light sun = sunObject != null ? sunObject.GetComponent<Light>() : null;
            CampusDaylight daylight = life.AddComponent<CampusDaylight>();
            daylight.Configure(sun, AssetDatabase.LoadAssetAtPath<Material>(CampusLifeBuilder.SkyMaterialPath));
            stats.daylight = sun != null;
            if (sun == null) stats.warnings.Add("no \"" + CampusSceneBuilder.SunName + "\" light: the light will not follow the clock");
        }

        // ------------------------------------------------------------------ lamps

        /// <summary>Groups of points closer than `reach` metres on the ground plan (single linkage), as boxes.</summary>
        public static List<Bounds> Cluster(List<Vector3> points, float reach)
        {
            int n = points.Count;
            int[] parent = new int[n];
            for (int i = 0; i < n; i++) parent[i] = i;
            Func<int, int> find = null;
            find = i => parent[i] == i ? i : (parent[i] = find(parent[i]));
            Dictionary<long, List<int>> cells = new Dictionary<long, List<int>>();
            for (int i = 0; i < n; i++)
            {
                long key = ((long)Mathf.FloorToInt(points[i].x / reach) << 32) ^ (uint)Mathf.FloorToInt(points[i].z / reach);
                List<int> list;
                if (!cells.TryGetValue(key, out list)) cells[key] = list = new List<int>();
                list.Add(i);
            }

            for (int i = 0; i < n; i++)
            {
                int cx = Mathf.FloorToInt(points[i].x / reach), cz = Mathf.FloorToInt(points[i].z / reach);
                for (int dx = -1; dx <= 1; dx++)
                {
                    for (int dz = -1; dz <= 1; dz++)
                    {
                        List<int> list;
                        if (!cells.TryGetValue(((long)(cx + dx) << 32) ^ (uint)(cz + dz), out list)) continue;
                        for (int k = 0; k < list.Count; k++)
                        {
                            int j = list[k];
                            if (j <= i) continue;
                            float ex = points[i].x - points[j].x, ez = points[i].z - points[j].z;
                            if (ex * ex + ez * ez <= reach * reach) parent[find(i)] = find(j);
                        }
                    }
                }
            }

            Dictionary<int, Bounds> boxes = new Dictionary<int, Bounds>();
            List<int> order = new List<int>();
            for (int i = 0; i < n; i++)
            {
                int root = find(i);
                Bounds b;
                if (boxes.TryGetValue(root, out b)) b.Encapsulate(points[i]);
                else
                {
                    b = new Bounds(points[i], Vector3.zero);
                    order.Add(root);
                }

                boxes[root] = b;
            }

            List<Bounds> result = new List<Bounds>();
            for (int i = 0; i < order.Count; i++) result.Add(boxes[order[i]]);
            return result;
        }

        static bool IsLampGlass(Material m)
        {
            if (m == null) return false;
            string name = m.name.Replace(" (Instance)", "");
            for (int i = 0; i < LampGlassMaterials.Length; i++) if (name == LampGlassMaterials[i]) return true;
            return false;
        }

        static Material GlowCopy(Material source, Dictionary<Material, Material> made)
        {
            Material copy;
            if (made.TryGetValue(source, out copy)) return copy;
            CampusSceneBuilder.EnsureFolder(LampFolder);
            copy = new Material(source);
            copy.name = source.name + "_glow";
            copy.EnableKeyword("_EMISSIVE");
            copy.EnableKeyword("_EMISSION");
            if (copy.HasProperty("emissiveFactor")) copy.SetColor("emissiveFactor", Color.black);
            if (copy.HasProperty("_EmissionColor")) copy.SetColor("_EmissionColor", Color.black);
            copy.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            string path = LampFolder + "/" + copy.name + ".mat";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(copy, path);
            made[source] = copy;
            return copy;
        }

        static void AddLamps(List<CampusLayerResult> layers, Stats stats)
        {
            GameObject root = new GameObject(CampusLamps.ObjectName);
            root.AddComponent<CampusDecor>().What = "Lamp lights, switched on at dusk by CampusLamps. No colliders.";
            CampusLamps lamps = root.AddComponent<CampusLamps>();
            List<Renderer> glass = new List<Renderer>();
            List<int> slots = new List<int>();
            List<Light> lights = new List<Light>();
            List<int> groups = new List<int>();
            Dictionary<Material, Material> made = new Dictionary<Material, Material>();
            RaycastHit[] hits = new RaycastHit[12];

            for (int l = 0; layers != null && l < layers.Count; l++)
            {
                CampusLayerResult layer = layers[l];
                if (layer == null || !layer.loaded || layer.instance == null) continue;
                if (layer.layer != CampusLayerManifest.Props && layer.layer != CampusLayerManifest.Landmarks) continue;
                MeshRenderer[] renderers = layer.instance.GetComponentsInChildren<MeshRenderer>(false);
                for (int r = 0; r < renderers.Length; r++)
                {
                    MeshRenderer renderer = renderers[r];
                    if (!renderer.enabled) continue;
                    // Only lamps: car lenses are lamp glass too, by name.
                    CampusSurface mark = renderer.GetComponentInParent<CampusSurface>();
                    string category = mark != null ? mark.Category ?? "" : "";
                    if (category.IndexOf("lamp", StringComparison.Ordinal) < 0 && category.IndexOf("light_pole", StringComparison.Ordinal) < 0) continue;
                    MeshFilter filter = renderer.GetComponent<MeshFilter>();
                    if (filter == null || filter.sharedMesh == null) continue;
                    Material[] materials = renderer.sharedMaterials;
                    for (int m = 0; m < materials.Length && m < filter.sharedMesh.subMeshCount; m++)
                    {
                        if (!IsLampGlass(materials[m])) continue;
                        Mesh mesh = filter.sharedMesh;
                        if (!mesh.isReadable)
                        {
                            stats.warnings.Add("lamp glass on " + renderer.name + ": mesh not readable, no lights there");
                            continue;
                        }

                        Vector3[] vertices = mesh.vertices;
                        int[] indices = mesh.GetIndices(m);
                        HashSet<int> used = new HashSet<int>(indices);
                        List<Vector3> points = new List<Vector3>();
                        foreach (int v in used) points.Add(renderer.transform.TransformPoint(vertices[v]));
                        List<Bounds> heads = Cluster(points, 0.9f);
                        if (heads.Count == 0) continue;

                        int group = glass.Count;
                        glass.Add(renderer);
                        slots.Add(m);
                        materials[m] = GlowCopy(materials[m], made);
                        renderer.sharedMaterials = materials;
                        for (int h = 0; h < heads.Count; h++)
                        {
                            Bounds head = heads[h];
                            float ground = Pedestrians.GroundHeight(head.center, head.min.y - 1.0f, hits);
                            int hitCount = Physics.RaycastNonAlloc(new Vector3(head.center.x, head.min.y - 0.3f, head.center.z), Vector3.down, hits, 30f,
                                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
                            float lowest = float.NegativeInfinity;
                            for (int k = 0; k < hitCount; k++) lowest = Mathf.Max(lowest, hits[k].point.y);
                            if (!float.IsNegativeInfinity(lowest)) ground = lowest;
                            bool column = head.size.y > 0.3f;
                            bool pole = !column && head.min.y - ground > 6.5f;
                            GameObject lampObject = new GameObject("Lamp " + (lights.Count + 1));
                            lampObject.transform.SetParent(root.transform, false);
                            Light light = lampObject.AddComponent<Light>();
                            light.color = LampColour;
                            light.shadows = LightShadows.None;
                            if (column)
                            {
                                light.type = LightType.Point;
                                light.range = 8f;
                                light.intensity = 2.2f;
                                lampObject.transform.position = head.center;
                                stats.lampColumns++;
                            }
                            else
                            {
                                light.type = LightType.Spot;
                                light.spotAngle = pole ? 125f : 135f;
                                light.innerSpotAngle = pole ? 60f : 70f;
                                light.range = pole ? 24f : 13f;
                                light.intensity = pole ? 40f : 12f;
                                lampObject.transform.SetPositionAndRotation(new Vector3(head.center.x, head.min.y - 0.06f, head.center.z), Quaternion.Euler(90f, 0f, 0f));
                                if (pole) stats.lampPoles++;
                            }

                            light.enabled = false;
                            lights.Add(light);
                            groups.Add(group);
                        }
                    }
                }
            }

            lamps.Configure(glass.ToArray(), slots.ToArray(), lights.ToArray(), groups.ToArray());
            EditorUtility.SetDirty(lamps);
            stats.lampGroups = glass.Count;
            stats.lampLights = lights.Count;
            if (lights.Count == 0) stats.warnings.Add("no lamp glass (" + string.Join(", ", LampGlassMaterials) + ") in the props or landmarks layer: no lamp lights");
        }

        // ------------------------------------------------------------------ seats

        static bool Shown(List<CampusLayerResult> layers, string node)
        {
            for (int l = 0; layers != null && l < layers.Count; l++)
            {
                if (layers[l] == null || !layers[l].loaded || layers[l].layer != CampusLayerManifest.Props) continue;
                Transform t = layers[l].Find(node);
                if (t == null) return false;
                Renderer r = t.GetComponentInChildren<Renderer>(false);
                return t.gameObject.activeInHierarchy && r != null && r.enabled;
            }

            return false;
        }

        static void AddSeats(GameObject life, PropsFile props, List<CampusLayerResult> layers, Stats stats)
        {
            CampusLifeSpots spots = life.AddComponent<CampusLifeSpots>();
            List<CampusSeat> seats = new List<CampusSeat>();
            int place = 0;
            for (int i = 0; props != null && props.nodes != null && i < props.nodes.Length; i++)
            {
                PropNode node = props.nodes[i];
                if (node == null || string.IsNullOrEmpty(node.kind) || !Shown(layers, node.name)) continue;
                int before = seats.Count;
                CampusActivities.SeatsOf(node.kind, node.e, node.n, node.u, node.yaw_deg, place, seats);
                if (seats.Count > before) place++;
            }

            spots.Set(seats.ToArray());
            EditorUtility.SetDirty(spots);
            stats.seats = seats.Count;
            stats.seatPlaces = place;
        }

        // ------------------------------------------------------------------ parking

        static void AddParking(CampusLifeData data, PropsFile props, List<CampusLayerResult> layers, Stats stats)
        {
            if (props == null || props.stalls == null) return;
            List<PropStall> empty = new List<PropStall>();
            for (int i = 0; i < props.stalls.Length; i++)
            {
                if (props.stalls[i] != null && props.stalls[i].status == "empty") empty.Add(props.stalls[i]);
            }

            if (empty.Count == 0) return;
            List<MeshFilter> models;
            List<CampusSurface> marks;
            CampusLifeBuilder.ParkedCarModels(layers, out models, out marks);
            if (models.Count == 0)
            {
                stats.warnings.Add("no parked car model in the props layer: the empty stalls stay empty");
                return;
            }

            // The streets, to tell which end of a row cars come from.
            List<CampusPolyline> streets = new List<CampusPolyline>();
            CampusLifeFile file = data != null ? data.File : null;
            List<Vector3> points = new List<Vector3>();
            for (int i = 0; file != null && i < file.StreetCount; i++)
            {
                if (!file.streets[i].traffic) continue;
                points.Clear();
                for (int k = 0; k < file.streets[i].points.Length; k++) points.Add(file.streets[i].points[k].ToUnity());
                streets.Add(new CampusPolyline(points));
            }

            // The aisles end where the lot's rows end. All aisles across the same way are entered from the same end:
            // the end of the whole lot nearer a street (every stall, filled or not, says where the lot ends).
            Vector2 spanAlongZ = new Vector2(float.MaxValue, float.MinValue), spanAlongX = spanAlongZ;
            for (int i = 0; i < props.stalls.Length; i++)
            {
                PropStall s = props.stalls[i];
                if (s == null) continue;
                bool noseAlongX = Mathf.Abs(s.nose_e) > Mathf.Abs(s.nose_n);
                Vector3 c = CampusFrame.ToUnity(0.5f * (s.e_min + s.e_max), 0.5f * (s.n_min + s.n_max));
                if (noseAlongX) spanAlongZ = new Vector2(Mathf.Min(spanAlongZ.x, c.z), Mathf.Max(spanAlongZ.y, c.z));
                else spanAlongX = new Vector2(Mathf.Min(spanAlongX.x, c.x), Mathf.Max(spanAlongX.y, c.x));
            }

            List<ParkingStall> stalls = new List<ParkingStall>();
            for (int i = 0; i < empty.Count; i++)
            {
                PropStall s = empty[i];
                ParkingStall st = new ParkingStall();
                st.id = s.id;
                st.nose = new Vector3(s.nose_e, 0f, s.nose_n).normalized;
                st.centre = CampusFrame.ToUnity(0.5f * (s.e_min + s.e_max), 0.5f * (s.n_min + s.n_max));
                bool noseAlongX = Mathf.Abs(st.nose.x) > Mathf.Abs(st.nose.z);
                float depth = noseAlongX ? s.e_max - s.e_min : s.n_max - s.n_min;
                st.aisleBack = 0.5f * depth + AisleHalfWidth;
                Vector3 axis = noseAlongX ? Vector3.forward : Vector3.right;
                Vector2 span = noseAlongX ? spanAlongZ : spanAlongX;
                Vector3 aisle = st.centre - st.nose * st.aisleBack;
                float here = Vector3.Dot(st.centre, axis);
                Vector3 endLow = aisle + axis * (span.x - here - 8f), endHigh = aisle + axis * (span.y - here + 8f);
                bool fromLow = DistanceToStreets(streets, endLow) <= DistanceToStreets(streets, endHigh);
                // Cars come from the end nearer a street, so they drive towards the other end.
                st.entry = fromLow ? axis : -axis;
                st.run = Mathf.Max(2f, (fromLow ? here - span.x : span.y - here) + 8f - ParkingLots.TurnRadius);
                stalls.Add(st);
            }

            GameObject root = new GameObject(ParkingLots.ObjectName);
            ParkingLots lots = root.AddComponent<ParkingLots>();
            Transform[] pool = new Transform[ParkingPool];
            float[] lengths = new float[ParkingPool];
            for (int i = 0; i < ParkingPool; i++)
            {
                int pick = (int)(CampusLife.Hash(20261221u, (uint)i, 0u) % (uint)models.Count);
                pool[i] = CampusLifeBuilder.MakeCarCopy(root.transform, "Parking car " + (i + 1), models[pick], marks[pick], "life_parking_" + (i + 1), out lengths[i]);
                pool[i].gameObject.SetActive(false);
            }

            lots.Configure(stalls.ToArray(), pool, lengths);
            EditorUtility.SetDirty(lots);
            stats.stalls = stalls.Count;
            stats.parkingCars = ParkingPool;
        }

        static float DistanceToStreets(List<CampusPolyline> streets, Vector3 p)
        {
            float best = float.MaxValue;
            for (int i = 0; i < streets.Count; i++)
            {
                float right;
                streets[i].Project(p, out right);
                best = Mathf.Min(best, Mathf.Abs(right));
            }

            return best;
        }
    }
}
