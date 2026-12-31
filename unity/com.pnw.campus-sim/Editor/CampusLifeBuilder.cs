// SPDX-License-Identifier: Apache-2.0
//
// The part of PNW > Build Campus Scene that makes the campus look and feel like a place on a clear day, without
// changing anything a wheel or a ray meets:
//
//   life      the "CampusLife" object: the clock (CampusClock) and, when Campus/campus_life.json is there
//             (tools/unity_life.py), its streets, crossings and walkway graph (CampusLifeData)
//   sky       a procedural sky for a clear day, light haze (fog) that hides the far edge, brighter ambient light
//   trees     every tree crown of the look layers gets a copy of its mesh with rounded normals (lit like one
//             round crown, not like a heap of facets) whose faces all look outwards, and one of three lighter
//             leaf materials that do not take shadows from their own leaves. Colliders keep the original mesh.
//   backdrop  "CampusBackdrop" (CampusDecor: switched off when decoration is off): grass out to the haze, the
//             streets carried on beyond the model's edge, and stand-in houses and trees round the campus. No
//             colliders. NOT SURVEYED: nothing beyond the model's edge is a real house or a real tree.
//   traffic   "CampusTraffic" (Traffic): a pool of cars copied from the parked cars of the props layer, standing
//             where they will start
//
// Everything made here is a file under Assets/Settings/CampusLife or an object in the scene; nothing in Campus/
// is touched. Deterministic: places come from CampusLife.Hash with fixed seeds.
//
// Unity API: RenderSettings.skybox / fog / fogMode / fogDensity / fogColor (Runtime/Export/Graphics/
// GraphicsManagers.bindings.cs), shader "Skybox/Procedural" (properties _SunDisk, _SunSize, _SunSizeConvergence,
// _AtmosphereThickness, _SkyTint, _GroundColor, _Exposure), Mesh.indexFormat, AssetDatabase.CreateAsset.

using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    public static class CampusLifeBuilder
    {
        public const string LifeJsonPath = CampusSceneBuilder.PackageRoot + "/Campus/" + CampusLifeFile.FileName;
        public const string Folder = "Assets/Settings/CampusLife";
        public const string SkyMaterialPath = Folder + "/PnwCampus_Sky.mat";
        public const string BackdropName = "CampusBackdrop";
        public const string CrownCategory = "crown";
        public const string CarCategory = "vehicle_car";
        public const int VehiclePool = 16;
        public const int CrownVariants = 3;
        public const float FogDensity = 0.00045f;
        public const string LeafMaterial = "ground_leaves";
        /// <summary>How dark the under side of a crown's leaves is against its top.</summary>
        public static readonly Color UnderLeafTint = new Color(0.80f, 0.88f, 0.74f);
        public static readonly Color HazeColour = new Color(0.72f, 0.81f, 0.90f);

        const uint Seed = 20261216u;

        public sealed class Stats
        {
            public bool lifeFile;
            public string lifeProblem;
            public CampusLifeFile file;
            public int crownMeshes, crownObjects;
            public int backdropTrees, backdropHouses, backdropStreetMetres;
            public int vehicles, carModels;
            public float clockStartHour;
            public int crownUndersides;
            public CampusLifeExtrasBuilder.Stats extras;
            public List<string> warnings = new List<string>();

            public string Describe()
            {
                CultureInfo inv = CultureInfo.InvariantCulture;
                string life = lifeFile
                    ? file.TrafficStreetCount + " traffic street(s), " + file.CrossingCount + " crossing(s), " + file.JunctionCount + " all-way stop(s), "
                      + file.WalkEdgeCount + " walkway lines, " + file.PortalCount + " doors (" + CampusLifeFile.FileName + ", " + file.generated + ")"
                    : "no usable " + CampusLifeFile.FileName + (lifeProblem != null ? " (" + lifeProblem + ")" : "") + ": no traffic, people walk the NavMesh at random";
                return "clock at " + CampusClock.Format(CampusClock.SecondsOfDayAt(clockStartHour, 1f, 0.0)) + "; " + life + "; " + vehicles + " car(s) in the pool from "
                    + carModels + " parked model(s); sky " + SkyMaterialPath + ", haze density " + FogDensity.ToString("0.#####", inv) + "; "
                    + crownObjects + " tree crowns on " + crownMeshes + " rounded mesh(es) (" + crownUndersides + " leaf faces under them shaded darker); backdrop \"" + BackdropName + "\": " + backdropTrees + " trees, "
                    + backdropHouses + " houses, " + backdropStreetMetres + " m of street beyond the model (stand-ins, not surveyed; off when decoration is off)"
                    + (extras != null ? "; " + extras.Describe() : "");
            }
        }

        public static Stats Build(GameObject campus, CampusManifest manifest, List<CampusLayerResult> layers)
        {
            Stats stats = new Stats();
            CampusSceneBuilder.EnsureFolder(Folder);

            GameObject life = new GameObject(CampusLifeData.ObjectName);
            stats.clockStartHour = life.AddComponent<CampusClock>().StartHour;
            CampusLifeData data = life.AddComponent<CampusLifeData>();
            TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(LifeJsonPath);
            if (text != null)
            {
                try
                {
                    CampusLifeFile file = CampusLifeFile.FromJson(text.text);
                    stats.lifeProblem = file.FindProblem();
                    if (stats.lifeProblem == null)
                    {
                        data.Set(file);
                        stats.file = file;
                        stats.lifeFile = true;
                    }
                }
                catch (ArgumentException e)
                {
                    stats.lifeProblem = e.Message;
                }
            }

            AddSky();
            RoundTreeCrowns(layers, stats);
            AddBackdrop(campus, manifest, layers, stats);
            AddTraffic(data, layers, stats);
            stats.extras = CampusLifeExtrasBuilder.Build(life, data, layers);
            stats.warnings.AddRange(stats.extras.warnings);
            return stats;
        }

        // ------------------------------------------------------------------ sky

        public static Material EnsureSkyMaterial()
        {
            Shader shader = Shader.Find("Skybox/Procedural");
            if (shader == null) return null;
            Material sky = AssetDatabase.LoadAssetAtPath<Material>(SkyMaterialPath);
            if (sky == null)
            {
                sky = new Material(shader);
                AssetDatabase.CreateAsset(sky, SkyMaterialPath);
            }

            sky.shader = shader;
            sky.SetFloat("_SunDisk", 2f);
            sky.EnableKeyword("_SUNDISK_HIGH_QUALITY");
            sky.DisableKeyword("_SUNDISK_SIMPLE");
            sky.DisableKeyword("_SUNDISK_NONE");
            sky.SetFloat("_SunSize", 0.035f);
            sky.SetFloat("_SunSizeConvergence", 7f);
            sky.SetFloat("_AtmosphereThickness", 0.82f);
            sky.SetColor("_SkyTint", new Color(0.46f, 0.50f, 0.56f));
            // Below the horizon the sky is the haze's colour, so where the ground ends there is no dark band.
            sky.SetColor("_GroundColor", new Color(0.66f, 0.74f, 0.80f));
            sky.SetFloat("_Exposure", 1.22f);
            EditorUtility.SetDirty(sky);
            return sky;
        }

        static void AddSky()
        {
            Material sky = EnsureSkyMaterial();
            if (sky != null) RenderSettings.skybox = sky;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = FogDensity;
            RenderSettings.fogColor = HazeColour;

            // A clear day: more light from the sky than the plain default, a little warm bounce from the ground.
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.62f, 0.71f, 0.84f);
            RenderSettings.ambientEquatorColor = new Color(0.52f, 0.56f, 0.58f);
            RenderSettings.ambientGroundColor = new Color(0.33f, 0.33f, 0.28f);
        }

        // ------------------------------------------------------------------ tree crowns

        /// <summary>
        /// A copy of a crown mesh lit as one round crown: every face turned to look away from the crown's middle
        /// and every normal pulled most of the way towards "straight out from the middle". Positions, UVs and the
        /// triangle count are unchanged.
        /// </summary>
        public static Mesh RoundedCrown(Mesh source, float roundness)
        {
            int under;
            return RoundedCrown(source, roundness, -1, out under);
        }

        /// <summary>
        /// As RoundedCrown, and the faces of submesh `splitUnder` that face down (seen from under the tree) moved to a
        /// new last submesh with their own vertices and a flat top-down UV (three leaf tiles across the crown), so
        /// they can have a darker leaf material: from below a crown is its shaded under side, not its sunlit top
        /// with the texture smeared round it. `under` is how many faces moved.
        /// </summary>
        public static Mesh RoundedCrown(Mesh source, float roundness, int splitUnder, out int under)
        {
            under = 0;
            Mesh mesh = Object.Instantiate(source);
            mesh.name = source.name + "_rounded";
            Vector3[] vertices = mesh.vertices;
            Vector3[] normals = mesh.normals;
            if (normals == null || normals.Length != vertices.Length)
            {
                mesh.RecalculateNormals();
                normals = mesh.normals;
            }

            Bounds bounds = mesh.bounds;
            Vector3 middle = new Vector3(bounds.center.x, bounds.min.y + 0.35f * bounds.size.y, bounds.center.z);
            Vector3 size = Vector3.Max(bounds.extents, new Vector3(1e-3f, 1e-3f, 1e-3f));

            for (int sub = 0; sub < mesh.subMeshCount; sub++)
            {
                if (mesh.GetTopology(sub) != MeshTopology.Triangles) continue;
                int[] triangles = mesh.GetTriangles(sub);
                for (int i = 0; i + 2 < triangles.Length; i += 3)
                {
                    Vector3 a = vertices[triangles[i]], b = vertices[triangles[i + 1]], c = vertices[triangles[i + 2]];
                    Vector3 face = Vector3.Cross(b - a, c - a);
                    Vector3 outward = (a + b + c) / 3f - middle;
                    if (Vector3.Dot(face, outward) < 0f)
                    {
                        int swap = triangles[i + 1];
                        triangles[i + 1] = triangles[i + 2];
                        triangles[i + 2] = swap;
                    }
                }

                mesh.SetTriangles(triangles, sub);
            }

            for (int i = 0; i < vertices.Length; i++)
            {
                Vector3 outward = vertices[i] - middle;
                outward = new Vector3(outward.x / size.x, outward.y / size.y, outward.z / size.z);
                outward = outward.sqrMagnitude > 1e-8f ? outward.normalized : Vector3.up;
                Vector3 own = normals[i];
                if (Vector3.Dot(own, outward) < 0f) own = -own;
                normals[i] = Vector3.Slerp(own, outward, roundness).normalized;
            }

            mesh.normals = normals;
            if (splitUnder >= 0 && splitUnder < mesh.subMeshCount && mesh.GetTopology(splitUnder) == MeshTopology.Triangles) under = SplitUnderside(mesh, splitUnder);
            return mesh;
        }

        static int SplitUnderside(Mesh mesh, int sub)
        {
            List<Vector3> v = new List<Vector3>(); mesh.GetVertices(v);
            List<Vector3> n = new List<Vector3>(); mesh.GetNormals(n);
            List<Vector2> uv = new List<Vector2>(); mesh.GetUVs(0, uv);
            List<Vector4> tangents = new List<Vector4>(); mesh.GetTangents(tangents);
            List<Color> colours = new List<Color>(); mesh.GetColors(colours);
            int count = v.Count;
            Bounds b = mesh.bounds;
            float across = Mathf.Max(1e-3f, Mathf.Max(b.size.x, b.size.z));
            int[] triangles = mesh.GetTriangles(sub);
            List<int> keep = new List<int>(), moved = new List<int>();
            Dictionary<int, int> copies = new Dictionary<int, int>();
            for (int i = 0; i + 2 < triangles.Length; i += 3)
            {
                Vector3 a = v[triangles[i]], c1 = v[triangles[i + 1]], c2 = v[triangles[i + 2]];
                Vector3 face = Vector3.Cross(c1 - a, c2 - a);
                bool down = face.sqrMagnitude > 0f && face.normalized.y < -0.25f;
                for (int k = 0; k < 3; k++)
                {
                    int index = triangles[i + k];
                    if (!down)
                    {
                        keep.Add(index);
                        continue;
                    }

                    int copy;
                    if (!copies.TryGetValue(index, out copy))
                    {
                        copy = v.Count;
                        copies[index] = copy;
                        v.Add(v[index]);
                        // Tilted up: the under side takes some sky and side light, so it reads shaded green, not black.
                        if (n.Count == copy) n.Add((n[index] + 0.6f * Vector3.up).normalized);
                        if (uv.Count == copy) uv.Add(new Vector2((v[index].x - b.min.x) / across * 3f, (v[index].z - b.min.z) / across * 3f));
                        if (tangents.Count == copy) tangents.Add(new Vector4(1f, 0f, 0f, 1f));
                        if (colours.Count == copy) colours.Add(colours[index]);
                    }

                    moved.Add(copy);
                }
            }

            if (moved.Count == 0) return 0;
            int subs = mesh.subMeshCount;
            if (v.Count > 65535) mesh.indexFormat = IndexFormat.UInt32;
            mesh.SetVertices(v);
            if (n.Count == v.Count) mesh.SetNormals(n);
            if (uv.Count == v.Count) mesh.SetUVs(0, uv);
            if (tangents.Count == v.Count) mesh.SetTangents(tangents);
            if (colours.Count == v.Count) mesh.SetColors(colours);
            mesh.subMeshCount = subs + 1;
            mesh.SetTriangles(keep, sub);
            mesh.SetTriangles(moved, subs);
            mesh.RecalculateBounds();
            return moved.Count / 3;
        }

        static readonly Dictionary<Material, Material> s_Under = new Dictionary<Material, Material>();

        static void RoundTreeCrowns(List<CampusLayerResult> layers, Stats stats)
        {
            s_Under.Clear();
            string meshFolder = Folder + "/Crowns";
            CampusSceneBuilder.EnsureFolder(meshFolder);
            Dictionary<Mesh, Mesh> rounded = new Dictionary<Mesh, Mesh>();
            Dictionary<Material, Material[]> variants = new Dictionary<Material, Material[]>();
            // Lighter, and a little different from tree to tree: a multiplier on the leaf texture's colour.
            // (Kept below the 1.3 to 1.4 of before, which read lime green from the walks and washed out from the air.)
            Color[] tints = { new Color(1.10f, 1.16f, 1.00f), new Color(1.00f, 1.10f, 0.94f), new Color(1.18f, 1.18f, 0.94f) };
            Dictionary<Mesh, int> underOf = new Dictionary<Mesh, int>();

            for (int l = 0; layers != null && l < layers.Count; l++)
            {
                CampusLayerResult layer = layers[l];
                if (layer == null || !layer.loaded || layer.instance == null) continue;
                CampusSurface[] marks = layer.instance.GetComponentsInChildren<CampusSurface>(true);
                for (int i = 0; i < marks.Length; i++)
                {
                    if (marks[i].Category != CrownCategory) continue;
                    MeshFilter filter = marks[i].GetComponent<MeshFilter>();
                    MeshRenderer renderer = marks[i].GetComponent<MeshRenderer>();
                    if (filter == null || renderer == null || filter.sharedMesh == null || !filter.sharedMesh.isReadable) continue;

                    Mesh source = filter.sharedMesh, made;
                    Material[] sourceMaterials = renderer.sharedMaterials;
                    int leaves = -1;
                    for (int m = 0; m < sourceMaterials.Length; m++)
                    {
                        if (sourceMaterials[m] != null && sourceMaterials[m].name.Replace(" (Instance)", "") == LeafMaterial) leaves = m;
                    }

                    if (!rounded.TryGetValue(source, out made))
                    {
                        int under;
                        made = RoundedCrown(source, 0.8f, leaves, out under);
                        underOf[made] = under > 0 ? leaves : -1;
                        stats.crownUndersides += under;
                        string path = meshFolder + "/" + Safe(source.name) + ".asset";
                        AssetDatabase.DeleteAsset(path);
                        AssetDatabase.CreateAsset(made, path);
                        rounded[source] = made;
                    }

                    filter.sharedMesh = made;
                    Vector3 at = marks[i].transform.position;
                    uint pick = CampusLife.Hash(Seed, (uint)Mathf.RoundToInt(at.x * 10f + 100000f), (uint)Mathf.RoundToInt(at.z * 10f + 100000f)) % CrownVariants;
                    Material[] materials = renderer.sharedMaterials;
                    for (int m = 0; m < materials.Length; m++)
                    {
                        if (materials[m] == null) continue;
                        Material[] made3;
                        if (!variants.TryGetValue(materials[m], out made3))
                        {
                            made3 = new Material[CrownVariants];
                            for (int v = 0; v < CrownVariants; v++)
                            {
                                Material copy = new Material(materials[m]);
                                copy.name = materials[m].name + "_crown" + v;
                                Tint(copy, tints[v]);
                                // Leaves shadowing leaves is what made the crowns near black; they still cast shadows.
                                if (copy.HasProperty("_ReceiveShadows")) copy.SetFloat("_ReceiveShadows", 0f);
                                copy.EnableKeyword("_RECEIVE_SHADOWS_OFF");
                                string path = Folder + "/" + Safe(copy.name) + ".mat";
                                AssetDatabase.DeleteAsset(path);
                                AssetDatabase.CreateAsset(copy, path);
                                made3[v] = copy;
                            }

                            variants[materials[m]] = made3;
                        }

                        materials[m] = made3[pick];
                    }

                    int underSlot = underOf[made];
                    if (underSlot >= 0 && materials.Length == made.subMeshCount - 1)
                    {
                        Material top = materials[underSlot];
                        Material underside;
                        if (!s_Under.TryGetValue(top, out underside))
                        {
                            underside = new Material(top);
                            underside.name = top.name + "_under";
                            Tint(underside, UnderLeafTint);
                            string path = Folder + "/" + Safe(underside.name) + ".mat";
                            AssetDatabase.DeleteAsset(path);
                            AssetDatabase.CreateAsset(underside, path);
                            s_Under[top] = underside;
                        }

                        Material[] more = new Material[materials.Length + 1];
                        materials.CopyTo(more, 0);
                        more[materials.Length] = underside;
                        materials = more;
                    }

                    renderer.sharedMaterials = materials;
                    stats.crownObjects++;
                }
            }

            stats.crownMeshes = rounded.Count;
        }

        static void Tint(Material material, Color tint)
        {
            string[] names = { "baseColorFactor", "_BaseColor", "_Color" };
            for (int i = 0; i < names.Length; i++)
            {
                if (!material.HasProperty(names[i])) continue;
                Color c = material.GetColor(names[i]);
                material.SetColor(names[i], new Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a));
                return;
            }
        }

        static string Safe(string name)
        {
            char[] chars = name.ToCharArray();
            for (int i = 0; i < chars.Length; i++)
            {
                if (!char.IsLetterOrDigit(chars[i]) && chars[i] != '_' && chars[i] != '-') chars[i] = '_';
            }

            return new string(chars);
        }

        // ------------------------------------------------------------------ backdrop

        sealed class Shape
        {
            public readonly List<Vector3> vertices = new List<Vector3>();
            public readonly List<int> triangles = new List<int>();
            public readonly List<Vector2> uvs = new List<Vector2>();
            readonly List<int> litFromAbove = new List<int>();

            /// <summary>An upright face with the light of a level one, so that a low step does not show as a dark line.</summary>
            public void QuadLitFromAbove(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                for (int k = 0; k < 4; k++) litFromAbove.Add(vertices.Count + k);
                Quad(a, b, c, d);
            }

            /// <summary>A four-cornered face with its own corners (flat shaded), seen from the side a, b, c, d go clockwise.</summary>
            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int i = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                uvs.Add(new Vector2(a.x, a.z) * 0.1f); uvs.Add(new Vector2(b.x, b.z) * 0.1f); uvs.Add(new Vector2(c.x, c.z) * 0.1f); uvs.Add(new Vector2(d.x, d.z) * 0.1f);
                triangles.Add(i); triangles.Add(i + 1); triangles.Add(i + 2);
                triangles.Add(i); triangles.Add(i + 2); triangles.Add(i + 3);
            }

            public void Triangle(Vector3 a, Vector3 b, Vector3 c)
            {
                int i = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                uvs.Add(Vector2.zero); uvs.Add(Vector2.zero); uvs.Add(Vector2.zero);
                triangles.Add(i); triangles.Add(i + 1); triangles.Add(i + 2);
            }

            /// <summary>A round blob with shared corners (smooth shaded): rings of `sides` points from bottom to top.</summary>
            public void Blob(Vector3 centre, float rx, float ry, float rz, int sides, int rings, float turn)
            {
                int first = vertices.Count;
                for (int j = 0; j < rings; j++)
                {
                    float a = Mathf.PI * (j + 0.5f) / rings - 0.5f * Mathf.PI;
                    float y = Mathf.Sin(a), r = Mathf.Cos(a);
                    for (int k = 0; k < sides; k++)
                    {
                        float b = turn + 2f * Mathf.PI * k / sides;
                        vertices.Add(centre + new Vector3(rx * r * Mathf.Cos(b), ry * y, rz * r * Mathf.Sin(b)));
                        uvs.Add(Vector2.zero);
                    }
                }

                int bottom = vertices.Count, top = bottom + 1;
                vertices.Add(centre - new Vector3(0f, ry, 0f));
                vertices.Add(centre + new Vector3(0f, ry, 0f));
                uvs.Add(Vector2.zero); uvs.Add(Vector2.zero);
                for (int j = 0; j + 1 < rings; j++)
                {
                    for (int k = 0; k < sides; k++)
                    {
                        int a = first + j * sides + k, b = first + j * sides + (k + 1) % sides, c = a + sides, d = b + sides;
                        triangles.Add(a); triangles.Add(c); triangles.Add(b);
                        triangles.Add(b); triangles.Add(c); triangles.Add(d);
                    }
                }

                for (int k = 0; k < sides; k++)
                {
                    int a = first + k, b = first + (k + 1) % sides;
                    triangles.Add(bottom); triangles.Add(a); triangles.Add(b);
                    int c = first + (rings - 1) * sides + k, d = first + (rings - 1) * sides + (k + 1) % sides;
                    triangles.Add(top); triangles.Add(d); triangles.Add(c);
                }
            }

            public Mesh ToMesh(string name)
            {
                Mesh mesh = new Mesh();
                mesh.name = name;
                mesh.indexFormat = vertices.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                mesh.SetVertices(vertices);
                mesh.SetUVs(0, uvs);
                mesh.SetTriangles(triangles, 0);
                mesh.RecalculateNormals();
                if (litFromAbove.Count > 0)
                {
                    Vector3[] normals = mesh.normals;
                    foreach (int i in litFromAbove) normals[i] = Vector3.up;
                    mesh.normals = normals;
                }

                mesh.RecalculateBounds();
                return mesh;
            }
        }

        static Material Flat(string name, Color colour, float smoothness)
        {
            string path = Folder + "/" + name + ".mat";
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
            Material basis = pipeline != null ? pipeline.defaultMaterial : null;
            Shader shader = basis != null ? basis.shader : Shader.Find("Standard");
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }

            material.shader = shader;
            material.color = colour;
            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", colour);
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", smoothness);
            if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", smoothness);
            EditorUtility.SetDirty(material);
            return material;
        }

        static void AddPiece(Transform parent, string name, Shape shape, Material material, bool castShadows)
        {
            if (shape.vertices.Count == 0) return;
            string folder = Folder + "/Backdrop";
            CampusSceneBuilder.EnsureFolder(folder);
            string path = folder + "/" + name + ".asset";
            Mesh mesh = shape.ToMesh(name);
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(mesh, path);
            GameObject piece = new GameObject(name);
            piece.transform.SetParent(parent, false);
            piece.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = piece.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            GameObjectUtility.SetStaticEditorFlags(piece, CampusSceneBuilder.CampusStaticFlags);   // no static batching: the GPU Resident Drawer
        }

        /// <summary>The model's rectangle (campus e, n): the life file's when there is one, else the box round the buildings and the route plus 60 m.</summary>
        public static Rect ModelRect(CampusManifest manifest, CampusLifeFile file)
        {
            if (file != null && file.extent != null) return Rect.MinMaxRect(file.extent.e0, file.extent.n0, file.extent.e1, file.extent.n1);
            float e0 = float.MaxValue, e1 = float.MinValue, n0 = float.MaxValue, n1 = float.MinValue;
            for (int i = 0; i < manifest.BuildingCount; i++)
            {
                CampusPoint2[] ring = manifest.buildings[i].footprint;
                for (int k = 0; ring != null && k < ring.Length; k++)
                {
                    e0 = Mathf.Min(e0, ring[k].e); e1 = Mathf.Max(e1, ring[k].e);
                    n0 = Mathf.Min(n0, ring[k].n); n1 = Mathf.Max(n1, ring[k].n);
                }
            }

            if (e0 > e1) return Rect.MinMaxRect(-300f, -500f, 300f, 500f);
            return Rect.MinMaxRect(e0 - 60f, n0 - 60f, e1 + 60f, n1 + 60f);
        }

        /// <summary>A point within a metre of the model's edge, moved along the street onto the edge; any other as it is.</summary>
        static Vector3 ToEdge(Rect model, Vector3 p, Vector3 along)
        {
            float best = float.MaxValue;
            if (Mathf.Abs(along.x) > 0.5f)
            {
                foreach (float x in new[] { model.xMin, model.xMax })
                {
                    float t = (x - p.x) / along.x;
                    if (Mathf.Abs(t) < Mathf.Abs(best)) best = t;
                }
            }
            else if (Mathf.Abs(along.z) > 0.5f)
            {
                foreach (float z in new[] { model.yMin, model.yMax })
                {
                    float t = (z - p.z) / along.z;
                    if (Mathf.Abs(t) < Mathf.Abs(best)) best = t;
                }
            }

            return Mathf.Abs(best) < 1f ? p + along * best : p;
        }

        /// <summary>One piece of a street beyond the model, as wide as the street is where it leaves the model. Its end that lies in the
        /// model is put on the edge, each side for itself: a street that crosses the edge askew left a wedge of far grass there.</summary>
        static void StreetPiece(Shape asphalt, Rect model, CampusLifeStreet street, bool first, Vector3 a, Vector3 da, Vector3 b, Vector3 db, Vector3 up)
        {
            float half = street.half_width_m > 0f ? street.half_width_m : 4f;
            float left = first ? street.start_left_m : street.end_left_m, right = first ? street.start_right_m : street.end_right_m;
            if (!(left > 0f)) left = half;
            if (!(right > 0f)) right = half;
            Vector3 ra = new Vector3(da.z, 0f, -da.x), rb = new Vector3(db.z, 0f, -db.x);
            Vector3 al = a - ra * left, ar = a + ra * right, bl = b - rb * left, br = b + rb * right;
            if (model.Contains(new Vector2(a.x, a.z)))
            {
                al = ToEdge(model, al, da);
                ar = ToEdge(model, ar, da);
                Close(asphalt, al, ar, up);
            }

            if (model.Contains(new Vector2(b.x, b.z)))
            {
                bl = ToEdge(model, bl, db);
                br = ToEdge(model, br, db);
                Close(asphalt, bl, br, up);
            }

            asphalt.Quad(al + up, bl + up, br + up, ar + up);
        }

        /// <summary>Closes the front of a street that lies a little above the far grass: from eye height one looked in under it, and the
        /// grass there showed as a thin green line across the road at the model's edge. Seen from both sides, and
        /// lit as the street's top is: with its own shade the 3 cm were a thin dark line instead.</summary>
        static void Close(Shape asphalt, Vector3 left, Vector3 right, Vector3 up)
        {
            asphalt.QuadLitFromAbove(left, left + up, right + up, right);
            asphalt.QuadLitFromAbove(right, right + up, left + up, left);
        }

        static float DistanceToStreets(CampusPolyline[] streets, Vector3 p)
        {
            float best = float.MaxValue;
            for (int i = 0; i < streets.Length; i++)
            {
                float right;
                float s = streets[i].Project(p, out right);
                if (s <= 0f || s >= streets[i].Length) continue;      // beyond its end: Project gives the distance to the line, not to the end
                best = Mathf.Min(best, Mathf.Abs(right));
            }

            return best;
        }

        static void AddBackdrop(GameObject campus, CampusManifest manifest, List<CampusLayerResult> layers, Stats stats)
        {
            GameObject root = new GameObject(BackdropName);
            root.AddComponent<CampusDecor>().What = "Stand-ins beyond the model's edge: grass, streets carried on, houses and trees. Not surveyed. No colliders.";
            Rect model = ModelRect(manifest, stats.file);

            // The far ground of the ground layer, when there is one: the backdrop's grass starts at its edge and takes its material.
            Bounds sheet = new Bounds(new Vector3(model.center.x, 0f, model.center.y), new Vector3(model.width, 0f, model.height));
            Material grass = null;
            for (int l = 0; layers != null && l < layers.Count; l++)
            {
                if (layers[l] == null || !layers[l].loaded) continue;
                Transform far = layers[l].Find("ground_far");
                MeshRenderer renderer = far != null ? far.GetComponentInChildren<MeshRenderer>() : null;
                if (renderer == null) continue;
                sheet = renderer.bounds;
                grass = renderer.sharedMaterial;
            }

            if (grass == null) grass = Flat("backdrop_grass", new Color(0.33f, 0.45f, 0.22f), 0.05f);
            float y = sheet.center.y;
            const float reach = 3200f;
            Shape ground = new Shape();
            float x0 = sheet.min.x, x1 = sheet.max.x, z0 = sheet.min.z, z1 = sheet.max.z;
            ground.Quad(new Vector3(-reach, y, z1), new Vector3(-reach, y, reach), new Vector3(reach, y, reach), new Vector3(reach, y, z1));
            ground.Quad(new Vector3(-reach, y, -reach), new Vector3(-reach, y, z0), new Vector3(reach, y, z0), new Vector3(reach, y, -reach));
            ground.Quad(new Vector3(-reach, y, z0), new Vector3(-reach, y, z1), new Vector3(x0, y, z1), new Vector3(x0, y, z0));
            ground.Quad(new Vector3(x1, y, z0), new Vector3(x1, y, z1), new Vector3(reach, y, z1), new Vector3(reach, y, z0));
            AddPiece(root.transform, "backdrop_ground", ground, grass, false);

            // Streets beyond the model's rectangle.
            CampusLifeFile file = stats.file;
            List<CampusPolyline> lines = new List<CampusPolyline>();
            List<float> halfWidths = new List<float>();
            Shape asphalt = new Shape(), paint = new Shape();
            float metres = 0f;
            List<Vector3> points = new List<Vector3>();
            for (int i = 0; file != null && i < file.StreetCount; i++)
            {
                CampusLifeStreet street = file.streets[i];
                points.Clear();
                for (int k = 0; k < street.points.Length; k++) points.Add(street.points[k].ToUnity());
                CampusPolyline line = new CampusPolyline(points);
                lines.Add(line);
                if (street.in_ground_layer) continue;
                float half = street.half_width_m > 0f ? street.half_width_m : 4f;
                halfWidths.Add(half);
                int hint = 0;
                float step = 4f;
                for (float s = 0f; s < line.Length; s += step)
                {
                    // Short steps where the street crosses the model's edge, so that it goes on from there and not up to 4 m later.
                    int look = hint;
                    Vector3 unused, start = line.Evaluate(s, ref look, out unused), end = line.Evaluate(Mathf.Min(line.Length, s + 4f), ref look, out unused);
                    step = model.Contains(new Vector2(start.x, start.z)) != model.Contains(new Vector2(end.x, end.z)) ? 0.1f : 4f;
                    float sEnd = Mathf.Min(line.Length, s + step);
                    Vector3 da, db;
                    Vector3 a = line.Evaluate(s, ref hint, out da), b = line.Evaluate(sEnd, ref hint, out db);
                    // A piece that straddles the edge is drawn whole: left out, up to 5 cm of far grass showed across the street as a green line.
                    if (model.Contains(new Vector2(a.x, a.z)) && model.Contains(new Vector2(b.x, b.z))) continue;
                    Vector3 ra = new Vector3(da.z, 0f, -da.x), rb = new Vector3(db.z, 0f, -db.x);
                    StreetPiece(asphalt, model, street, s < 0.5f * line.Length, a, da, b, db, Vector3.up * (y + 0.03f));
                    if (street.traffic)
                    {
                        Vector3 higher = Vector3.up * (y + 0.045f);
                        paint.Quad(a - ra * 0.08f + higher, b - rb * 0.08f + higher, b + rb * 0.08f + higher, a + ra * 0.08f + higher);
                    }

                    metres += sEnd - s;
                }
            }

            AddPiece(root.transform, "backdrop_streets", asphalt, Flat("backdrop_asphalt", new Color(0.215f, 0.215f, 0.225f), 0.12f), false);
            AddPiece(root.transform, "backdrop_street_lines", paint, Flat("backdrop_street_paint", new Color(0.80f, 0.66f, 0.16f), 0.1f), false);
            stats.backdropStreetMetres = Mathf.RoundToInt(metres);
            CampusPolyline[] streets = lines.ToArray();

            // Houses on a jittered grid in a band round the model, trees everywhere out to the haze.
            Color[] wallColours = { new Color(0.78f, 0.74f, 0.66f), new Color(0.62f, 0.44f, 0.36f), new Color(0.70f, 0.72f, 0.74f), new Color(0.56f, 0.58f, 0.50f) };
            Color[] roofColours = { new Color(0.24f, 0.23f, 0.23f), new Color(0.36f, 0.27f, 0.22f) };
            Shape[] walls = { new Shape(), new Shape(), new Shape(), new Shape() };
            Shape[] roofs = { new Shape(), new Shape() };
            const float lotE = 21f, lotN = 36f, houseBand = 330f, margin = 22f;
            int cols = Mathf.CeilToInt((model.width + 2f * houseBand) / lotE), rows = Mathf.CeilToInt((model.height + 2f * houseBand) / lotN);
            Rect keepOut = Rect.MinMaxRect(model.xMin - margin, model.yMin - margin, model.xMax + margin, model.yMax + margin);
            for (int r = 0; r < rows; r++)
            {
                for (int c = 0; c < cols; c++)
                {
                    uint a = (uint)c, b = (uint)r;
                    if (CampusLife.Hash01(Seed + 1u, a, b) > 0.72f) continue;
                    float e = model.xMin - houseBand + (c + 0.5f) * lotE + (CampusLife.Hash01(Seed + 2u, a, b) - 0.5f) * 5f;
                    float n = model.yMin - houseBand + (r + 0.5f) * lotN + (CampusLife.Hash01(Seed + 3u, a, b) - 0.5f) * 9f;
                    if (keepOut.Contains(new Vector2(e, n))) continue;
                    Vector3 at = new Vector3(e, y, n);
                    if (streets.Length > 0 && DistanceToStreets(streets, at) < 15f) continue;
                    float w = 8f + 4f * CampusLife.Hash01(Seed + 4u, a, b), d = 9f + 5f * CampusLife.Hash01(Seed + 5u, a, b);
                    float h = CampusLife.Hash01(Seed + 6u, a, b) < 0.35f ? 5.6f : 3.0f;
                    House(walls[CampusLife.Hash(Seed + 7u, a, b) % 4], roofs[CampusLife.Hash(Seed + 8u, a, b) % 2], at, w, d, h, 1.6f + 1.2f * CampusLife.Hash01(Seed + 9u, a, b),
                        CampusLife.Hash01(Seed + 10u, a, b) < 0.5f);
                    stats.backdropHouses++;
                }
            }

            for (int i = 0; i < walls.Length; i++) AddPiece(root.transform, "backdrop_house_walls_" + i, walls[i], Flat("backdrop_wall_" + i, wallColours[i], 0.05f), true);
            for (int i = 0; i < roofs.Length; i++) AddPiece(root.transform, "backdrop_house_roofs_" + i, roofs[i], Flat("backdrop_roof_" + i, roofColours[i], 0.08f), true);

            Color[] leafColours = { new Color(0.22f, 0.36f, 0.15f), new Color(0.27f, 0.42f, 0.17f), new Color(0.19f, 0.31f, 0.16f) };
            Shape[] crowns = { new Shape(), new Shape(), new Shape() };
            Shape trunks = new Shape();
            const float treeBand = 900f, cell = 17f;
            int tc = Mathf.CeilToInt((model.width + 2f * treeBand) / cell), trw = Mathf.CeilToInt((model.height + 2f * treeBand) / cell);
            Rect treeKeepOut = Rect.MinMaxRect(model.xMin - 6f, model.yMin - 6f, model.xMax + 6f, model.yMax + 6f);
            for (int r = 0; r < trw; r++)
            {
                for (int c = 0; c < tc; c++)
                {
                    uint a = (uint)c, b = (uint)r;
                    float e = model.xMin - treeBand + (c + CampusLife.Hash01(Seed + 21u, a, b)) * cell;
                    float n = model.yMin - treeBand + (r + CampusLife.Hash01(Seed + 22u, a, b)) * cell;
                    if (treeKeepOut.Contains(new Vector2(e, n))) continue;
                    // Fewer further out, where the haze takes them anyway; clumps, not a lawn of lollipops.
                    float outside = Mathf.Max(Mathf.Max(model.xMin - e, e - model.xMax), Mathf.Max(model.yMin - n, n - model.yMax));
                    float clump = Mathf.PerlinNoise(e * 0.011f + 31.7f, n * 0.011f + 12.3f);
                    float chance = Mathf.Lerp(0.62f, 0.30f, Mathf.Clamp01(outside / treeBand)) * Mathf.Lerp(0.35f, 1.5f, clump);
                    if (CampusLife.Hash01(Seed + 23u, a, b) > chance) continue;
                    Vector3 at = new Vector3(e, y, n);
                    if (streets.Length > 0 && DistanceToStreets(streets, at) < 8f) continue;
                    float height = 8f + 9f * CampusLife.Hash01(Seed + 24u, a, b);
                    float radius = height * (0.28f + 0.14f * CampusLife.Hash01(Seed + 25u, a, b));
                    float trunk = height * 0.32f;
                    crowns[CampusLife.Hash(Seed + 26u, a, b) % 3].Blob(at + Vector3.up * (trunk + 0.52f * (height - trunk)), radius, 0.56f * (height - trunk), radius * (0.85f + 0.3f * CampusLife.Hash01(Seed + 27u, a, b)),
                        7, 4, CampusLife.Hash01(Seed + 28u, a, b) * 6.28f);
                    float tr = 0.16f + 0.012f * height;
                    Vector3 t0 = at, t1 = at + Vector3.up * (trunk + 0.6f);
                    trunks.Quad(t0 + new Vector3(-tr, 0, 0), t1 + new Vector3(-tr, 0, 0), t1 + new Vector3(tr, 0, 0), t0 + new Vector3(tr, 0, 0));
                    trunks.Quad(t0 + new Vector3(tr, 0, 0), t1 + new Vector3(tr, 0, 0), t1 + new Vector3(-tr, 0, 0), t0 + new Vector3(-tr, 0, 0));
                    trunks.Quad(t0 + new Vector3(0, 0, -tr), t1 + new Vector3(0, 0, -tr), t1 + new Vector3(0, 0, tr), t0 + new Vector3(0, 0, tr));
                    trunks.Quad(t0 + new Vector3(0, 0, tr), t1 + new Vector3(0, 0, tr), t1 + new Vector3(0, 0, -tr), t0 + new Vector3(0, 0, -tr));
                    stats.backdropTrees++;
                }
            }

            for (int i = 0; i < crowns.Length; i++) AddPiece(root.transform, "backdrop_tree_crowns_" + i, crowns[i], Flat("backdrop_leaf_" + i, leafColours[i], 0.02f), true);
            AddPiece(root.transform, "backdrop_tree_trunks", trunks, Flat("backdrop_trunk", new Color(0.27f, 0.22f, 0.17f), 0.02f), false);
        }

        /// <summary>A plain house: four walls and a gable roof, ridge along its longer side or across it.</summary>
        static void House(Shape walls, Shape roof, Vector3 at, float w, float d, float wallHeight, float rise, bool ridgeAlongNorth)
        {
            float hx = 0.5f * (ridgeAlongNorth ? w : d), hz = 0.5f * (ridgeAlongNorth ? d : w);
            Vector3 a = at + new Vector3(-hx, 0, -hz), b = at + new Vector3(-hx, 0, hz), c = at + new Vector3(hx, 0, hz), e = at + new Vector3(hx, 0, -hz);
            Vector3 up = Vector3.up * wallHeight;
            // Corners clockwise as seen from outside (Unity's front faces): the other way round only the gables showed.
            walls.Quad(b, b + up, a + up, a);
            walls.Quad(c, c + up, b + up, b);
            walls.Quad(e, e + up, c + up, c);
            walls.Quad(a, a + up, e + up, e);
            // Ridge along north (z): it stands over x = 0.
            Vector3 r0 = at + new Vector3(0, wallHeight + rise, -hz - 0.4f), r1 = at + new Vector3(0, wallHeight + rise, hz + 0.4f);
            Vector3 over = new Vector3(0.45f, -0.45f * rise / hx, 0f), ends = new Vector3(0, 0, 0.4f);
            roof.Quad(b + up - over + ends, r1, r0, a + up - over - ends);
            roof.Quad(e + up + new Vector3(over.x, over.y, 0) - ends, r0, r1, c + up + new Vector3(over.x, over.y, 0) + ends);
            walls.Triangle(a + up, new Vector3(at.x, at.y + wallHeight + rise, a.z), e + up);
            walls.Triangle(c + up, new Vector3(at.x, at.y + wallHeight + rise, b.z), b + up);
        }

        // ------------------------------------------------------------------ traffic

        static void AddTraffic(CampusLifeData data, List<CampusLayerResult> layers, Stats stats)
        {
            if (!stats.lifeFile || stats.file.TrafficStreetCount == 0) return;

            List<MeshFilter> models;
            List<CampusSurface> modelMarks;
            ParkedCarModels(layers, out models, out modelMarks);
            stats.carModels = models.Count;
            if (models.Count == 0)
            {
                stats.warnings.Add("no parked car (category " + CarCategory + ") in any look layer to copy: the streets stay empty");
                return;
            }

            GameObject root = new GameObject(Traffic.ObjectName);
            Traffic traffic = root.AddComponent<Traffic>();
            Transform[] pool = new Transform[VehiclePool];
            float[] lengths = new float[VehiclePool];
            for (int i = 0; i < VehiclePool; i++)
            {
                int pick = (int)(CampusLife.Hash(Seed + 40u, (uint)i, 0u) % (uint)models.Count);
                pool[i] = MakeCarCopy(root.transform, "Car " + (i + 1), models[pick], modelMarks[pick], "life_car_" + (i + 1), out lengths[i]);
            }

            traffic.Configure(data, pool, lengths, 0f);
            traffic.Arrange(traffic.InspectorCount);
            EditorUtility.SetDirty(traffic);
            stats.vehicles = VehiclePool;
        }
    
        /// <summary>The parked cars of the look layers, one per different mesh: the models for traffic and parking.</summary>
        public static void ParkedCarModels(List<CampusLayerResult> layers, out List<MeshFilter> models, out List<CampusSurface> modelMarks)
        {
            models = new List<MeshFilter>();
            modelMarks = new List<CampusSurface>();
            HashSet<Mesh> seen = new HashSet<Mesh>();
            for (int l = 0; layers != null && l < layers.Count; l++)
            {
                if (layers[l] == null || !layers[l].loaded || layers[l].instance == null) continue;
                CampusSurface[] marks = layers[l].instance.GetComponentsInChildren<CampusSurface>(true);
                for (int i = 0; i < marks.Length; i++)
                {
                    if (marks[i].Category != CarCategory) continue;
                    MeshFilter filter = marks[i].GetComponent<MeshFilter>();
                    if (filter == null || filter.sharedMesh == null || filter.GetComponent<MeshRenderer>() == null || !seen.Add(filter.sharedMesh)) continue;
                    models.Add(filter);
                    modelMarks.Add(marks[i]);
                }
            }
        }

        /// <summary>A car to move about: the model's mesh, one box collider round it, a kinematic body, marked "vehicle"
        /// with the model's surface. Its nose is +Z, its wheels on y = 0. `length` is the box's length.</summary>
        public static Transform MakeCarCopy(Transform parent, string name, MeshFilter model, CampusSurface modelMark, string markName, out float length)
        {
            Bounds bounds = model.sharedMesh.bounds;      // the nose is the model's +X, its wheels stand on y = 0
            GameObject car = new GameObject(name);
            car.transform.SetParent(parent, false);
            GameObject body = new GameObject("Body");
            body.transform.SetParent(car.transform, false);
            body.transform.localRotation = Quaternion.Euler(0f, -90f, 0f);   // the model's +X to the car's +Z
            body.transform.localScale = model.transform.lossyScale;
            body.AddComponent<MeshFilter>().sharedMesh = model.sharedMesh;
            body.AddComponent<MeshRenderer>().sharedMaterials = model.GetComponent<MeshRenderer>().sharedMaterials;

            Vector3 scale = model.transform.lossyScale;
            BoxCollider box = car.AddComponent<BoxCollider>();
            box.center = new Vector3(-bounds.center.z * scale.z, bounds.center.y * scale.y, bounds.center.x * scale.x);
            box.size = new Vector3(bounds.size.z * scale.z, bounds.size.y * scale.y, bounds.size.x * scale.x);
            Rigidbody rigid = car.AddComponent<Rigidbody>();
            rigid.isKinematic = true;
            rigid.useGravity = false;
            rigid.interpolation = RigidbodyInterpolation.Interpolate;
            CampusSurface mark = car.AddComponent<CampusSurface>();
            mark.Set(markName, CarCategory, modelMark.SurfaceName, "life", "");
            length = box.size.z;
            return car.transform;
        }
    }
}
