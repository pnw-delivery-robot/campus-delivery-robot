// SPDX-License-Identifier: Apache-2.0
//
// Step 10 of the look layers, for the optional interiors layer only (docs/unity/layers.md, "interiors (optional,
// private)"). The interiors are built from Purdue's facilities floor plans (Purdue sign-in) in the team's private
// repository and are never in this one (D-026, D-027); this file holds no interior data, only what Unity does with
// the layer when its files are in Campus/:
//   * see-through glass: every material slot of the buildings and landmarks layers whose material is named in the
//     manifest's see_through_materials (glass_dark, glass, ...) gets a transparent glass instead (URP Lit,
//     transparent, alpha blended, a light tint of the original colour, smooth, no shadow), so the rooms behind the
//     windows can be seen from outside. Only the material changes: every collider, door leaf and DoorController
//     stays as it was, so a glass door still opens and still stops the cart. The props layer is left alone (a parked
//     car's dark glass would turn see-through onto nothing).
//   * ceiling lights: every node of category light_fixture glows with a warm white emission, all day (a building's
//     lights are on while it is open). No Light component: hundreds of lights would cost too much, and the glow is
//     a look, not light the cart's camera should rely on. Its renderers cast no shadow.
//   * the ground under a furnished building: the ground layer draws a concrete slab-on-grade inside every building
//     outline, one node a building (category building_slab, its building_id; tools/unity_look/ground.py). For each
//     building with interior nodes that slab is hidden as a replaced node is, so the interiors' own lowest slab is
//     the floor and nothing at walk level cuts through a storey below grade or shows under a stair. Buildings with no
//     interiors keep their slab; the ground layer has no collider, so nothing the cart or the people touch changes.
//   * the ground's collider under a furnished building: the truth layer (tools/unity_export.py) keeps no ground
//     collision inside a building's enclosed outline in its shared nodes; the raised ground there is the building's own
//     node, collision_ground_<building id>. For each building with interior nodes that node is hidden the same way (no
//     collider, inactive), so no invisible ground passes through a storey below grade at head height; the interiors'
//     own lowest slab is the floor. Buildings with no interiors keep it: without the layer nothing changes.
//   * life (BuildLife, called in step 11 by CampusLifeExtrasBuilder): the seats of the layer's furniture (seat-high
//     level tops with a chair back or a desk to face), grouped into rooms (seats near each other with no interior
//     wall between), each room given a use from what the manifest's rooms_by_kind says its building has (read here,
//     in code; nothing about rooms is written into this repository) and from its seats (rows facing one way:
//     teaching; near books: library; tables in a building with dining: dining; one to three: an office); the
//     ceiling lights of each storey split into groups (over stairs, a chosen share of the rest as corridor lights,
//     over each room, the rest), each its own renderer; and CampusInteriorLife, which seats people and switches the
//     groups with the clock. The meshes it splits are saved under Folder (git-ignored), never in Campus/.
// Without the interiors layer this is never called and nothing changes. Simulation only.
//
// Unity API checked in UnityCsReference 6000.3.30f1: Shader.Find, Material (SetFloat, SetColor, EnableKeyword,
// SetOverrideTag, SetShaderPassEnabled, renderQueue, globalIlluminationFlags), Renderer.sharedMaterials,
// shadowCastingMode; URP 17 Lit's properties (_Surface, _Blend, _SrcBlend, _DstBlend, _SrcBlendAlpha, _DstBlendAlpha,
// _ZWrite, _AlphaClip, _CastShadows, _Smoothness, _Metallic, _BaseColor, _EmissionColor) and keywords
// (_SURFACE_TYPE_TRANSPARENT, _EMISSION) as its ShaderGUI (BaseShaderGUI.SetupMaterialBlendMode) sets them.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Pnw.CampusSim.Editor
{
    public static class CampusInteriorsBuilder
    {
        /// <summary>Where the see-through glass and the light material are saved.</summary>
        public const string Folder = "Assets/Settings/CampusInteriors";

        /// <summary>A see-through copy is named after the material it stands in for, plus this.</summary>
        public const string SeeThroughSuffix = "_see_through";

        public const string LightMaterialName = "interior_light_on";

        /// <summary>The glass's opacity and smoothness, CHOSEN to look like clear window glass on screen.</summary>
        public const float GlassAlpha = 0.22f;
        public const float GlassSmoothness = 0.95f;

        /// <summary>How much of the original colour the glass keeps (the rest is white): a light tint.</summary>
        public const float GlassTint = 0.35f;

        /// <summary>The ceiling lights' colour and emission strength, CHOSEN (warm white LED panels on screen).</summary>
        public static readonly Color LightColour = new Color(1f, 0.95f, 0.86f);
        public const float LightStrength = 2.2f;

        /// <summary>The layers whose glass may turn see-through.</summary>
        public static readonly string[] SeeThroughLayers = { CampusLayerManifest.Buildings, CampusLayerManifest.Landmarks };

        public const string UrpLit = "Universal Render Pipeline/Lit";

        public sealed class Stats
        {
            /// <summary>Names in see_through_materials.</summary>
            public int namesListed;

            /// <summary>Different materials of the earlier layers that were swapped.</summary>
            public int materialsSwapped;

            /// <summary>Material slots swapped, on how many renderers.</summary>
            public int slotsSwapped;
            public int renderersSwapped;

            public int lightFixtures;
            public int lightSlots;

            /// <summary>Renderers of small things (furniture, doors) that cast no shadow; culling groups (building and storey).</summary>
            public int shadowsOff;
            public int cullGroups;

            /// <summary>The ground layer's slabs hidden under furnished buildings (ground_slab_bldg_NN).</summary>
            public List<string> groundSlabsHidden = new List<string>();
            /// <summary>The truth layer's ground colliders hidden under furnished buildings (collision_ground_bldg_NN).</summary>
            public List<string> groundCollidersHidden = new List<string>();
            public List<string> warnings = new List<string>();

            public string Describe()
            {
                return namesListed + " see-through material name(s), " + materialsSwapped + " material(s) on " + renderersSwapped
                    + " renderer(s) (" + slotsSwapped + " slots) of the buildings and landmarks layers made see-through; "
                    + lightFixtures + " light fixture(s) glowing (" + lightSlots + " slots); " + shadowsOff
                    + " small-item renderer(s) cast no shadow; drawn near the camera only: " + cullGroups + " building storey(s) (CampusInteriorCulling); "
                    + groundSlabsHidden.Count + " ground slab(s) and " + groundCollidersHidden.Count
                    + " ground collider(s) under furnished buildings hidden";
            }
        }

        /// <summary>A material's name as the glTF file gives it (Unity adds " (Instance)" to a copy).</summary>
        public static string BaseName(Material material)
        {
            if (material == null) return "";
            string name = material.name;
            const string instance = " (Instance)";
            while (name.EndsWith(instance, StringComparison.Ordinal)) name = name.Substring(0, name.Length - instance.Length);
            return name;
        }

        /// <summary>True for a glass this builder made.</summary>
        public static bool IsSeeThrough(Material material)
        {
            return material != null && material.name.EndsWith(SeeThroughSuffix, StringComparison.Ordinal);
        }

        /// <summary>True when a material draws in the transparent queue with alpha blending and an alpha below one.</summary>
        public static bool IsTransparent(Material material)
        {
            if (material == null || material.renderQueue < (int)RenderQueue.Transparent) return false;
            if (material.GetTag("RenderType", false, "") != "Transparent") return false;
            return BaseColour(material).a < 1f;
        }

        /// <summary>Step 10: see-through glass on the earlier layers and glowing light fixtures; under each furnished
        /// building the ground layer's slab and the truth layer's ground collider are hidden. No other collider changes.</summary>
        public static Stats Apply(CampusLayerResult interiors, List<CampusLayerResult> earlier, bool saveAssets, GameObject truthRoot = null)
        {
            Stats stats = new Stats();
            CampusLayerManifest manifest = interiors.manifest;
            HashSet<string> names = new HashSet<string>(StringComparer.Ordinal);
            string[] listed = manifest.see_through_materials ?? new string[0];
            for (int i = 0; i < listed.Length; i++)
            {
                if (!string.IsNullOrEmpty(listed[i])) names.Add(listed[i]);
            }

            stats.namesListed = names.Count;
            Dictionary<string, Material> made = new Dictionary<string, Material>(StringComparer.Ordinal);
            HashSet<string> found = new HashSet<string>(StringComparer.Ordinal);
            for (int l = 0; names.Count > 0 && earlier != null && l < earlier.Count; l++)
            {
                CampusLayerResult layer = earlier[l];
                if (layer == null || !layer.loaded || layer.instance == null || Array.IndexOf(SeeThroughLayers, layer.layer) < 0) continue;
                Renderer[] renderers = layer.instance.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    Material[] materials = renderers[r].sharedMaterials;
                    bool changed = false;
                    for (int m = 0; m < materials.Length; m++)
                    {
                        string name = BaseName(materials[m]);
                        if (!names.Contains(name)) continue;
                        Material glass;
                        if (!made.TryGetValue(name, out glass))
                        {
                            glass = MakeSeeThrough(materials[m], saveAssets);
                            made[name] = glass;
                        }

                        found.Add(name);
                        materials[m] = glass;
                        stats.slotsSwapped++;
                        changed = true;
                    }

                    if (!changed) continue;
                    renderers[r].sharedMaterials = materials;
                    stats.renderersSwapped++;
                }
            }

            stats.materialsSwapped = found.Count;
            foreach (string name in names)
            {
                if (!found.Contains(name)) stats.warnings.Add("see_through_materials names \"" + name + "\", which no renderer of the buildings or landmarks layer uses");
            }

            // Ceiling lights.
            Material light = null;
            CampusLayerNodeEntry[] nodes = manifest.nodes ?? new CampusLayerNodeEntry[0];
            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] == null || nodes[i].category != CampusLayerManifest.CategoryLightFixture) continue;
                Transform node = interiors.Find(nodes[i].name);
                if (node == null) continue;
                if (light == null) light = MakeLight(saveAssets);
                stats.lightFixtures++;
                Renderer[] renderers = node.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    Material[] materials = renderers[r].sharedMaterials;
                    for (int m = 0; m < materials.Length; m++) materials[m] = light;
                    renderers[r].sharedMaterials = materials;
                    renderers[r].shadowCastingMode = ShadowCastingMode.Off;
                    stats.lightSlots += materials.Length;
                }
            }

            // Small things cast no shadow: furniture and doors (the walls, slabs, ceilings, stairs and columns still do,
            // so the sun through a window falls as before). Chosen: their shadows are small, and there are many.
            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] == null || Array.IndexOf(SmallCategories, nodes[i].category) < 0) continue;
                Transform node = interiors.Find(nodes[i].name);
                if (node == null) continue;
                foreach (Renderer r in node.GetComponentsInChildren<Renderer>(true))
                {
                    if (r.shadowCastingMode == ShadowCastingMode.Off) continue;
                    r.shadowCastingMode = ShadowCastingMode.Off;
                    stats.shadowsOff++;
                }
            }

            stats.cullGroups = AddCulling(interiors, nodes);   // after the shadows: it records only what is drawn
            stats.groundSlabsHidden = HideGroundUnder(manifest, earlier, stats.warnings);
            stats.groundCollidersHidden = HideTruthGroundUnder(manifest, truthRoot, stats.warnings);
            return stats;
        }

        /// <summary>The ground layer's category for the slab-on-grade under a building (tools/unity_look/ground.py).</summary>
        public const string GroundSlabCategory = "building_slab";

        /// <summary>The building ids the interiors fill: those of their nodes (building_id) and the manifest's furnishes.</summary>
        public static HashSet<string> FurnishedBuildings(CampusLayerManifest interiors)
        {
            HashSet<string> ids = new HashSet<string>(StringComparer.Ordinal);
            CampusLayerNodeEntry[] nodes = interiors != null && interiors.nodes != null ? interiors.nodes : new CampusLayerNodeEntry[0];
            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] != null && !string.IsNullOrEmpty(nodes[i].building_id)) ids.Add(nodes[i].building_id);
            }

            string[] also = interiors != null && interiors.furnishes != null ? interiors.furnishes : new string[0];
            for (int i = 0; i < also.Length; i++)
            {
                if (!string.IsNullOrEmpty(also[i])) ids.Add(also[i]);
            }

            return ids;
        }

        /// <summary>
        /// Hides the ground layer's slab under every building the interiors furnish (a ground node of category
        /// building_slab whose building_id has interior nodes), as a node a later layer stands in for
        /// (CampusLayerLoader.HideReplaced): not drawn, inactive, kept in the scene with its CampusSurface. Returns the
        /// names hidden. A furnished building with no slab in the ground layer (an old ground layer) is a warning.
        /// </summary>
        public static List<string> HideGroundUnder(CampusLayerManifest interiors, List<CampusLayerResult> earlier, List<string> warnings)
        {
            List<string> hidden = new List<string>();
            CampusLayerResult ground = null;
            for (int l = 0; earlier != null && l < earlier.Count && ground == null; l++)
            {
                if (earlier[l] != null && earlier[l].loaded && earlier[l].layer == CampusLayerManifest.Ground) ground = earlier[l];
            }

            if (ground == null || ground.manifest == null) return hidden;
            HashSet<string> furnished = FurnishedBuildings(interiors);
            HashSet<string> withSlab = new HashSet<string>(StringComparer.Ordinal);
            CampusLayerNodeEntry[] nodes = ground.manifest.nodes ?? new CampusLayerNodeEntry[0];
            for (int i = 0; i < nodes.Length; i++)
            {
                CampusLayerNodeEntry entry = nodes[i];
                if (entry == null || entry.category != GroundSlabCategory || string.IsNullOrEmpty(entry.building_id)) continue;
                withSlab.Add(entry.building_id);
                if (!furnished.Contains(entry.building_id)) continue;
                Transform node = ground.Find(entry.name);
                if (node == null) continue;
                CampusLayerLoader.HideReplaced(node);
                ground.replaced.Add(entry.name);
                hidden.Add(entry.name);
            }

            foreach (string id in furnished)
            {
                if (!withSlab.Contains(id) && warnings != null)
                {
                    warnings.Add("interiors: building " + id + " has no ground slab in the ground layer (rebuild it with tools/unity_look/build_all.py)");
                }
            }

            return hidden;
        }

        /// <summary>The truth layer's node of the raised ground inside a building's outline is this plus its building id
        /// (tools/unity_export.py, the manifest's buildings[].ground_node).</summary>
        public const string TruthGroundPrefix = "collision_ground_";

        /// <summary>
        /// Hides the truth layer's ground collider under every building the interiors furnish (collision_ground_ plus the
        /// building id) as a replaced node: no collider, inactive. Returns the names hidden. No truth root, or a truth layer
        /// with no such node at all (exported before 22 Dec 2026, or a test's), nothing to do; a furnished building
        /// missing from a truth layer that has them is a warning.
        /// </summary>
        public static List<string> HideTruthGroundUnder(CampusLayerManifest interiors, GameObject truthRoot, List<string> warnings)
        {
            List<string> hidden = new List<string>();
            if (truthRoot == null) return hidden;
            bool any = false;
            foreach (Transform t in truthRoot.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.StartsWith(TruthGroundPrefix, StringComparison.Ordinal)) { any = true; break; }
            }

            if (!any) return hidden;
            List<string> ids = new List<string>(FurnishedBuildings(interiors));
            ids.Sort(StringComparer.Ordinal);
            for (int i = 0; i < ids.Count; i++)
            {
                Transform node = CampusAnchors.FindDeep(truthRoot.transform, TruthGroundPrefix + ids[i]);
                if (node == null)
                {
                    if (warnings != null) warnings.Add("interiors: building " + ids[i] + " has no ground collider of its own in campus.glb (" + TruthGroundPrefix + ids[i] + "; rebuild it with tools/unity_look/build_all.py)");
                    continue;
                }

                CampusLayerLoader.HideReplaced(node);
                hidden.Add(node.name);
            }

            return hidden;
        }

        /// <summary>Interior node categories that cast no shadow.</summary>
        public static readonly string[] SmallCategories = { "furniture", "interior_door", CampusLayerManifest.CategoryLightFixture };

        /// <summary>
        /// Interior node categories drawn only near the camera (CampusInteriorCulling): 90 % of the triangles. The slabs,
        /// ceilings and glowing ceiling lights are always drawn: from afar a window shows a floor and its lit ceiling, never
        /// the ground under the building (screenshots before and after differ by no more than the people walking).
        /// </summary>
        public static readonly string[] CulledCategories = { "furniture", "interior_door", "interior_glass", "interior_wall", "stair", "column" };

        /// <summary>
        /// CampusInteriorCulling on the layer's root: one group per building and storey of the manifest's nodes, with the
        /// world bounds of all their renderers and the nodes of CulledCategories to switch. Returns the number of groups.
        /// </summary>
        public static int AddCulling(CampusLayerResult interiors, CampusLayerNodeEntry[] nodes)
        {
            GameObject holder = interiors.root != null ? interiors.root.gameObject : interiors.instance;
            if (holder == null) return 0;
            Dictionary<string, int> index = new Dictionary<string, int>(StringComparer.Ordinal);
            List<CampusInteriorCulling.Group> groups = new List<CampusInteriorCulling.Group>();
            List<List<Transform>> members = new List<List<Transform>>();
            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] == null || string.IsNullOrEmpty(nodes[i].building_id)) continue;
                Transform node = interiors.Find(nodes[i].name);
                if (node == null) continue;
                Renderer[] rs = node.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                string key = nodes[i].building_id + "#" + nodes[i].storey;
                int g;
                if (!index.TryGetValue(key, out g))
                {
                    g = groups.Count;
                    index[key] = g;
                    groups.Add(new CampusInteriorCulling.Group { buildingId = nodes[i].building_id, storey = nodes[i].storey, bounds = rs[0].bounds });
                    members.Add(new List<Transform>());
                }

                CampusInteriorCulling.Group group = groups[g];
                for (int r = 0; r < rs.Length; r++) group.bounds.Encapsulate(rs[r].bounds);
                groups[g] = group;
                if (Array.IndexOf(CulledCategories, nodes[i].category) >= 0) members[g].Add(node);
            }

            CampusInteriorCulling.Group[] made = groups.ToArray();
            for (int g = 0; g < made.Length; g++) made[g].nodes = members[g].ToArray();
            CampusInteriorCulling culling = holder.GetComponent<CampusInteriorCulling>();
            if (culling == null) culling = holder.AddComponent<CampusInteriorCulling>();
            culling.Configure(made, CampusInteriorCulling.DefaultDrawWithinMetres, CampusInteriorCulling.DefaultStoreyNearMetres);
            return made.Length;
        }

        /// <summary>The source material's colour (glTFast's baseColorFactor, URP's _BaseColor or the Built-in _Color).</summary>
        public static Color BaseColour(Material material)
        {
            string[] properties = { "baseColorFactor", "_BaseColor", "_Color" };
            for (int i = 0; material != null && i < properties.Length; i++)
            {
                if (material.HasProperty(properties[i])) return material.GetColor(properties[i]);
            }

            return Color.white;
        }

        /// <summary>A transparent glass in place of source: URP Lit when a render pipeline is active, else Standard.</summary>
        public static Material MakeSeeThrough(Material source, bool saveAsset)
        {
            Color original = BaseColour(source);
            Color tint = Color.Lerp(Color.white, new Color(original.r, original.g, original.b, 1f), GlassTint);
            tint.a = GlassAlpha;

            Shader urp = Shader.Find(UrpLit);
            Material glass;
            if (urp != null && GraphicsSettings.currentRenderPipeline != null)
            {
                glass = new Material(urp);
                glass.SetFloat("_Surface", 1f);                     // transparent
                glass.SetFloat("_Blend", 0f);                       // alpha
                glass.SetFloat("_AlphaClip", 0f);
                glass.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                glass.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                glass.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
                glass.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
                glass.SetFloat("_ZWrite", 0f);
                glass.SetFloat("_CastShadows", 0f);
                glass.SetFloat("_Metallic", 0f);
                glass.SetFloat("_Smoothness", GlassSmoothness);
                glass.SetColor("_BaseColor", tint);
                glass.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                glass.DisableKeyword("_ALPHATEST_ON");
                glass.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            }
            else
            {
                Shader standard = Shader.Find("Standard");
                glass = new Material(standard != null ? standard : source.shader);
                glass.SetFloat("_Mode", 3f);                        // Standard's "Transparent"
                glass.SetFloat("_SrcBlend", (float)BlendMode.One);
                glass.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                glass.SetFloat("_ZWrite", 0f);
                glass.SetFloat("_Glossiness", GlassSmoothness);
                glass.SetColor("_Color", tint);
                glass.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            }

            glass.SetShaderPassEnabled("ShadowCaster", false);
            glass.SetShaderPassEnabled("DepthOnly", false);
            glass.SetOverrideTag("RenderType", "Transparent");
            glass.renderQueue = (int)RenderQueue.Transparent;
            glass.name = BaseName(source) + SeeThroughSuffix;
            return saveAsset ? Save(glass) : glass;
        }

        /// <summary>The glowing material of the ceiling lights.</summary>
        public static Material MakeLight(bool saveAsset)
        {
            Shader urp = Shader.Find(UrpLit);
            bool pipeline = urp != null && GraphicsSettings.currentRenderPipeline != null;
            Shader shader = pipeline ? urp : Shader.Find("Standard");
            Material light = new Material(shader);
            light.name = LightMaterialName;
            if (light.HasProperty("_BaseColor")) light.SetColor("_BaseColor", LightColour);
            if (light.HasProperty("_Color")) light.SetColor("_Color", LightColour);
            light.SetColor("_EmissionColor", LightColour * LightStrength);
            light.EnableKeyword("_EMISSION");
            light.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            return saveAsset ? Save(light) : light;
        }

        /// <summary>True when a material glows (emission on, a colour above black).</summary>
        public static bool Glows(Material material)
        {
            if (material == null || !material.IsKeywordEnabled("_EMISSION") || !material.HasProperty("_EmissionColor")) return false;
            Color c = material.GetColor("_EmissionColor");
            return c.r + c.g + c.b > 0.5f;
        }

        static Material Save(Material material)
        {
            CampusSceneBuilder.EnsureFolder(Folder);
            string path = Folder + "/" + material.name + ".mat";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(material, path);
            return AssetDatabase.LoadAssetAtPath<Material>(path) ?? material;
        }

        /// <summary>Removes the saved glass and light materials (a build without interiors leaves none behind).</summary>
        public static void DeleteSavedMaterials()
        {
            if (AssetDatabase.IsValidFolder(Folder)) AssetDatabase.DeleteAsset(Folder);
        }

        /// <summary>The first hit on a ray that is not part of the interiors layer (for checks of the hollow shells, which
        /// the interiors fill with slabs, ceilings and furniture).</summary>
        public static bool RaycastSkippingInteriors(Vector3 origin, Vector3 direction, float distance, out RaycastHit hit)
        {
            RaycastHit[] hits = Physics.RaycastAll(origin, direction, distance, Physics.AllLayers, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (x, y) => x.distance.CompareTo(y.distance));
            for (int i = 0; i < hits.Length; i++)
            {
                CampusSurface mark;
                if (CampusSurface.TryGet(hits[i].collider, out mark) && mark.Layer == CampusLayerManifest.Interiors) continue;
                hit = hits[i];
                return true;
            }

            hit = default(RaycastHit);
            return false;
        }

        /// <summary>How many NavMeshModifiers are at or under t (the interiors must carry none: they are in neither bake).</summary>
        public static int NavMeshModifiersUnder(Transform t)
        {
            return t == null ? 0 : t.GetComponentsInChildren<Unity.AI.Navigation.NavMeshModifier>(true).Length;
        }

        /// <summary>True when a collider belongs to the interiors layer.</summary>
        public static bool IsInteriors(Collider collider)
        {
            CampusSurface mark;
            return collider != null && CampusSurface.TryGet(collider, out mark) && mark.Layer == CampusLayerManifest.Interiors;
        }

        /// <summary>The root of the interiors layer in a scene, or null.</summary>
        public static Transform FindRoot(GameObject[] roots)
        {
            string name = CampusLayerManifest.RootNodeName(CampusLayerManifest.Interiors);
            for (int i = 0; roots != null && i < roots.Length; i++)
            {
                if (roots[i].name == name) return roots[i].transform;
                Transform deep = CampusAnchors.FindDeep(roots[i].transform, name);
                if (deep != null) return deep;
            }

            return null;
        }

        /// <summary>
        /// The ground slabs in a built scene against the interiors manifest (null when the layer is not there): under a
        /// furnished building the slab is hidden (CampusLayerLoader.IsHiddenReplaced), everywhere else it is drawn.
        /// Counts the slabs hidden; returns what is wrong. No ground layer in the scene: nothing to check.
        /// </summary>
        public static List<string> GroundSlabProblems(GameObject[] roots, CampusLayerManifest groundManifest, CampusLayerManifest interiors, out int hidden)
        {
            List<string> problems = new List<string>();
            hidden = 0;
            if (groundManifest == null || groundManifest.nodes == null) return problems;
            string rootName = CampusLayerManifest.RootNodeName(CampusLayerManifest.Ground);
            Transform ground = null;
            for (int i = 0; roots != null && i < roots.Length && ground == null; i++)
            {
                ground = roots[i].name == rootName ? roots[i].transform : CampusAnchors.FindDeep(roots[i].transform, rootName);
            }

            if (ground == null) return problems;
            HashSet<string> furnished = FurnishedBuildings(interiors);
            for (int i = 0; i < groundManifest.nodes.Length; i++)
            {
                CampusLayerNodeEntry entry = groundManifest.nodes[i];
                if (entry == null || entry.category != GroundSlabCategory) continue;
                Transform node = CampusAnchors.FindDeep(ground, entry.name);
                if (node == null)
                {
                    problems.Add(entry.name + ": not in the scene");
                    continue;
                }

                bool off = CampusLayerLoader.IsHiddenReplaced(node);
                if (off) hidden++;
                bool want = !string.IsNullOrEmpty(entry.building_id) && furnished.Contains(entry.building_id);
                if (want && !off) problems.Add(entry.name + ": drawn under a furnished building (its interiors' lowest slab is the floor)");
                if (!want && (off || !node.gameObject.activeInHierarchy)) problems.Add(entry.name + ": hidden, but " + (interiors == null ? "there are no interiors" : "its building has no interiors"));

                // the truth layer's ground collider under the same building: hidden exactly where the slab is
                if (string.IsNullOrEmpty(entry.building_id)) continue;
                Transform col = null;
                for (int r = 0; roots != null && r < roots.Length && col == null; r++)
                {
                    col = CampusAnchors.FindDeep(roots[r].transform, TruthGroundPrefix + entry.building_id);
                }

                if (col == null) continue;                 // a truth layer exported before 22 Dec 2026
                bool colOff = CampusLayerLoader.IsHiddenReplaced(col);
                if (want && !colOff) problems.Add(col.name + ": a ground collider under a furnished building (it would pass through a storey below grade)");
                if (!want && (colOff || !col.gameObject.activeInHierarchy || col.GetComponentInChildren<Collider>() == null))
                    problems.Add(col.name + ": no ground collider, but " + (interiors == null ? "there are no interiors" : "its building has no interiors"));
            }

            return problems;
        }

        // ------------------------------------------------------------------ life inside (step 11)

        public const string LightOffMaterialName = "interior_light_off";
        public const string LightMeshFolder = Folder + "/LightMeshes";
        public const string FloorCategory = "floor_slab";
        public const string FurnitureCategory = "furniture";
        public const string StairCategory = "stair";

        /// <summary>A seat's top over its floor, metres (chairs about 0.45 to 0.48, sofas and benches 0.40 to 0.45).</summary>
        public const float SeatLow = 0.36f, SeatHigh = 0.56f;
        /// <summary>A chair's back top above its seat, metres, and how far behind its middle.</summary>
        public const float BackLow = 0.25f, BackHigh = 0.65f, BackReach = 0.55f;
        /// <summary>A desk or table top above a seat, metres (desks 0.74 over the floor, seats 0.48).</summary>
        public const float DeskLow = 0.14f, DeskHigh = 0.42f;
        /// <summary>Seats nearer than this with no wall between share a room.</summary>
        public const float RoomLink = 1.6f;
        /// <summary>Share of the ceiling lights outside every seated room and stair that stay on as corridor lights (chosen).</summary>
        public const float CorridorShare = 0.25f;

        static readonly string[] TeachingWords = { "class", "lecture", "seminar", "lab", "instruction", "teach" };
        static readonly string[] LibraryWords = { "librar", "reading", "study" };
        static readonly string[] DiningWords = { "dining", "cafe", "food", "kitchen", "lunch", "eat" };
        static readonly string[] OfficeWords = { "office" };
        static readonly string[] LoungeWords = { "lounge", "commons", "lobby" };

        public sealed class LifeStats
        {
            public int seats, standing, rooms, buildingsWithUses;
            public int[] byUse = new int[5];
            public int fixtures, stairFixtures, corridorFixtures, roomFixtures, generalFixtures, lightGroups;
            public List<string> warnings = new List<string>();

            public string Describe()
            {
                return "inside: " + seats + " seats and " + standing + " places to stand in " + rooms + " rooms of " + buildingsWithUses
                    + " buildings (" + byUse[0] + " teaching, " + byUse[1] + " library, " + byUse[2] + " dining, " + byUse[3] + " office, "
                    + byUse[4] + " lounge); " + fixtures + " ceiling lights in " + lightGroups + " groups (" + stairFixtures + " over stairs and "
                    + corridorFixtures + " corridor lights always on, " + roomFixtures + " over rooms, " + generalFixtures + " the rest)";
            }
        }

        /// <summary>A seat found in the furniture: the middle of its top, its floor, which way a sitter faces.</summary>
        public struct FoundSeat
        {
            public Vector3 top;
            public float floorY;
            public float yaw;
            public string buildingId;
            public int storey;
        }

        /// <summary>Uses of a building from the words of its room kinds (rooms_by_kind): what may happen in it.</summary>
        public static HashSet<InteriorUse> UsesOf(IEnumerable<string> roomKinds)
        {
            HashSet<InteriorUse> uses = new HashSet<InteriorUse>();
            foreach (string kind in roomKinds)
            {
                string k = (kind ?? "").ToLowerInvariant();
                if (Any(k, TeachingWords)) uses.Add(InteriorUse.Teaching);
                if (Any(k, LibraryWords)) uses.Add(InteriorUse.Library);
                if (Any(k, DiningWords)) uses.Add(InteriorUse.Dining);
                if (Any(k, OfficeWords)) uses.Add(InteriorUse.Office);
                if (Any(k, LoungeWords)) uses.Add(InteriorUse.Lounge);
            }

            return uses;
        }

        static bool Any(string text, string[] words)
        {
            for (int i = 0; i < words.Length; i++) if (text.IndexOf(words[i], StringComparison.Ordinal) >= 0) return true;
            return false;
        }

        /// <summary>
        /// What a room of seats is used for, or -1 for nothing the building's uses allow: rows facing one way in a
        /// building with teaching rooms, teaching; near books, library; tables in a building with dining, dining; any
        /// eight or more in a teaching building, teaching; one to three, an office; else a lounge.
        /// </summary>
        public static int DecideUse(HashSet<InteriorUse> building, int seats, float facingAgreement, bool nearBooks)
        {
            if (building == null || building.Count == 0 || seats <= 0) return -1;
            if (building.Contains(InteriorUse.Teaching) && seats >= 8 && facingAgreement >= 0.6f) return (int)InteriorUse.Teaching;
            if (nearBooks && building.Contains(InteriorUse.Library)) return (int)InteriorUse.Library;
            if (building.Contains(InteriorUse.Dining) && seats >= 4 && facingAgreement < 0.6f) return (int)InteriorUse.Dining;
            if (building.Contains(InteriorUse.Teaching) && seats >= 8) return (int)InteriorUse.Teaching;
            if (seats <= 3 && building.Contains(InteriorUse.Office)) return (int)InteriorUse.Office;
            if (building.Contains(InteriorUse.Lounge)) return (int)InteriorUse.Lounge;
            if (building.Contains(InteriorUse.Office)) return (int)InteriorUse.Office;
            return (int)InteriorUse.Lounge;
        }

        /// <summary>Uses per building id from the manifest's rooms_by_kind (keyed by landmark part or building id).</summary>
        public static Dictionary<string, HashSet<InteriorUse>> BuildingUses(string manifestJson, Dictionary<string, string> partToBuilding)
        {
            Dictionary<string, HashSet<InteriorUse>> uses = new Dictionary<string, HashSet<InteriorUse>>(StringComparer.Ordinal);
            Dictionary<string, object> root = MiniJson.Parse(manifestJson) as Dictionary<string, object>;
            object byKind;
            if (root == null || !root.TryGetValue("rooms_by_kind", out byKind)) return uses;
            Dictionary<string, object> parts = byKind as Dictionary<string, object>;
            if (parts == null) return uses;
            foreach (KeyValuePair<string, object> part in parts)
            {
                Dictionary<string, object> kinds = part.Value as Dictionary<string, object>;
                if (kinds == null) continue;
                List<string> present = new List<string>();
                foreach (KeyValuePair<string, object> kind in kinds)
                {
                    if (kind.Value is double && (double)kind.Value > 0.0) present.Add(kind.Key);
                }

                string building;
                if (partToBuilding == null || !partToBuilding.TryGetValue(part.Key, out building)) building = part.Key;
                HashSet<InteriorUse> set;
                if (!uses.TryGetValue(building, out set)) uses[building] = set = new HashSet<InteriorUse>();
                set.UnionWith(UsesOf(present));
            }

            return uses;
        }

        /// <summary>Step 11, with the interiors layer loaded: seats, rooms, light groups and CampusInteriorLife. Null
        /// without the layer.</summary>
        public static LifeStats BuildLife(List<CampusLayerResult> layers, bool saveAssets)
        {
            CampusLayerResult interiors = null, landmarks = null;
            for (int i = 0; layers != null && i < layers.Count; i++)
            {
                if (layers[i] == null || !layers[i].loaded || layers[i].instance == null) continue;
                if (layers[i].layer == CampusLayerManifest.Interiors) interiors = layers[i];
                if (layers[i].layer == CampusLayerManifest.Landmarks) landmarks = layers[i];
            }

            if (interiors == null || interiors.manifest == null) return null;
            Dictionary<string, string> partToBuilding = new Dictionary<string, string>(StringComparer.Ordinal);
            CampusLayerNodeEntry[] landmarkNodes = landmarks != null && landmarks.manifest != null ? landmarks.manifest.nodes : null;
            for (int i = 0; landmarkNodes != null && i < landmarkNodes.Length; i++)
            {
                CampusLayerNodeEntry n = landmarkNodes[i];
                if (n != null && !string.IsNullOrEmpty(n.part) && !string.IsNullOrEmpty(n.building_id) && !partToBuilding.ContainsKey(n.part)) partToBuilding[n.part] = n.building_id;
            }

            TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(CampusLayerLoader.ManifestPath(CampusLayerManifest.Interiors));
            Dictionary<string, HashSet<InteriorUse>> uses = BuildingUses(text != null ? text.text : "{}", partToBuilding);
            GameObject holder = new GameObject(CampusInteriorLife.ObjectName);
            return BuildLife(interiors, uses, holder, saveAssets);
        }

        /// <summary>The work of BuildLife on a loaded interiors layer with the uses of its buildings (the tests call
        /// this on a room built in code).</summary>
        public static LifeStats BuildLife(CampusLayerResult interiors, Dictionary<string, HashSet<InteriorUse>> uses, GameObject holder, bool saveAssets)
        {
            LifeStats stats = new LifeStats();
            CampusLayerNodeEntry[] nodes = interiors.manifest.nodes ?? new CampusLayerNodeEntry[0];
            Physics.SyncTransforms();

            // Seats and books, storey by storey.
            List<FoundSeat> seats = new List<FoundSeat>();
            List<Vector3> books = new List<Vector3>();
            List<Bounds> stairs = new List<Bounds>();
            List<string> stairBuildings = new List<string>();
            for (int i = 0; i < nodes.Length; i++)
            {
                CampusLayerNodeEntry entry = nodes[i];
                if (entry == null) continue;
                Transform node = interiors.Find(entry.name);
                if (node == null) continue;
                if (entry.category == StairCategory)
                {
                    List<Bounds> flights = StairFlights(node, stats.warnings);
                    for (int r = 0; r < flights.Count; r++)
                    {
                        stairs.Add(flights[r]);
                        stairBuildings.Add(entry.building_id ?? "");
                    }
                }

                if (entry.category != FurnitureCategory) continue;
                FindSeats(node, entry.building_id ?? "", entry.storey, seats, books, stats.warnings);
            }

            stats.buildingsWithUses = 0;
            foreach (KeyValuePair<string, HashSet<InteriorUse>> pair in uses) if (pair.Value.Count > 0) stats.buildingsWithUses++;

            // Rooms: seats of one building near each other with no interior wall between.
            int count = seats.Count;
            int[] parent = new int[count];
            for (int i = 0; i < count; i++) parent[i] = i;
            Dictionary<long, List<int>> grid = new Dictionary<long, List<int>>();
            for (int i = 0; i < count; i++)
            {
                long key = Cell(seats[i].top, RoomLink);
                List<int> list;
                if (!grid.TryGetValue(key, out list)) grid[key] = list = new List<int>();
                list.Add(i);
            }

            RaycastHit[] hits = new RaycastHit[16];
            for (int i = 0; i < count; i++)
            {
                Vector3 a = seats[i].top;
                int cx = Mathf.FloorToInt(a.x / RoomLink), cz = Mathf.FloorToInt(a.z / RoomLink);
                for (int dx = -1; dx <= 1; dx++)
                {
                    for (int dz = -1; dz <= 1; dz++)
                    {
                        List<int> list;
                        if (!grid.TryGetValue(Key(cx + dx, cz + dz), out list)) continue;
                        for (int k = 0; k < list.Count; k++)
                        {
                            int j = list[k];
                            if (j <= i || seats[j].buildingId != seats[i].buildingId || Mathf.Abs(seats[j].floorY - seats[i].floorY) > 0.6f) continue;
                            Vector3 b = seats[j].top;
                            if (new Vector2(a.x - b.x, a.z - b.z).sqrMagnitude > RoomLink * RoomLink) continue;
                            if (WallBetween(a + Vector3.up * 0.55f, b + Vector3.up * 0.55f, hits)) continue;
                            Union(parent, i, j);
                        }
                    }
                }
            }

            Dictionary<int, List<int>> groups = new Dictionary<int, List<int>>();
            List<int> order = new List<int>();
            for (int i = 0; i < count; i++)
            {
                int root = Find(parent, i);
                List<int> list;
                if (!groups.TryGetValue(root, out list))
                {
                    groups[root] = list = new List<int>();
                    order.Add(root);
                }

                list.Add(i);
            }

            List<InteriorSpot> spots = new List<InteriorSpot>();
            List<InteriorRoom> rooms = new List<InteriorRoom>();
            List<Bounds> roomBounds = new List<Bounds>();
            for (int o = 0; o < order.Count; o++)
            {
                List<int> list = groups[order[o]];
                FoundSeat first = seats[list[0]];
                HashSet<InteriorUse> buildingUses;
                if (!uses.TryGetValue(first.buildingId, out buildingUses)) continue;
                Vector3 facing = Vector3.zero;
                Bounds box = new Bounds(first.top, Vector3.zero);
                for (int k = 0; k < list.Count; k++)
                {
                    FoundSeat seat = seats[list[k]];
                    facing += Quaternion.Euler(0f, seat.yaw, 0f) * Vector3.forward;
                    box.Encapsulate(seat.top);
                }

                float agreement = facing.magnitude / list.Count;
                bool nearBooks = false;
                Bounds bookBox = box;
                bookBox.Expand(new Vector3(6f, 1.2f, 6f));
                for (int b = 0; b < books.Count && !nearBooks; b++) nearBooks = bookBox.Contains(books[b]);
                int use = DecideUse(buildingUses, list.Count, agreement, nearBooks);
                if (use < 0) continue;

                InteriorRoom room = new InteriorRoom();
                room.use = (InteriorUse)use;
                room.firstSpot = spots.Count;
                room.storey = first.storey;
                room.buildingId = first.buildingId;
                int roomIndex = rooms.Count;

                // Seats in the order of a hash, so the first few taken are spread through the room.
                list.Sort((x, y) => CampusLife.Hash(CampusInteriorLife.Seed, (uint)x, 3u).CompareTo(CampusLife.Hash(CampusInteriorLife.Seed, (uint)y, 3u)));
                if (room.use == InteriorUse.Teaching && agreement >= 0.6f)
                {
                    InteriorSpot front;
                    if (TryFront(seats, list, facing.normalized, hits, roomIndex, out front))
                    {
                        spots.Add(front);
                        stats.standing++;
                    }
                }

                for (int k = 0; k < list.Count; k++)
                {
                    FoundSeat seat = seats[list[k]];
                    InteriorSpot spot = new InteriorSpot();
                    spot.at = new Vector3(seat.top.x, seat.floorY, seat.top.z);
                    spot.yaw = seat.yaw;
                    spot.seatY = seat.top.y;
                    spot.room = roomIndex;
                    spots.Add(spot);
                    stats.seats++;
                }

                room.spotCount = spots.Count - room.firstSpot;
                rooms.Add(room);
                box.Expand(new Vector3(3f, 0f, 3f));
                box.min = new Vector3(box.min.x, first.floorY - 0.2f, box.min.z);
                box.max = new Vector3(box.max.x, first.floorY + 4.5f, box.max.z);
                roomBounds.Add(box);
                stats.byUse[use]++;
            }

            stats.rooms = rooms.Count;

            // Ceiling lights: split each storey's fixtures into groups.
            if (saveAssets) ClearLightMeshes();
            Material on = null, off = null;
            List<InteriorLightGroup> lightGroups = new List<InteriorLightGroup>();
            for (int i = 0; i < nodes.Length; i++)
            {
                CampusLayerNodeEntry entry = nodes[i];
                if (entry == null || entry.category != CampusLayerManifest.CategoryLightFixture) continue;
                Transform node = interiors.Find(entry.name);
                if (node == null) continue;
                MeshFilter[] filters = node.GetComponentsInChildren<MeshFilter>(true);
                for (int f = 0; f < filters.Length; f++)
                {
                    MeshRenderer renderer = filters[f].GetComponent<MeshRenderer>();
                    if (renderer == null || filters[f].sharedMesh == null) continue;
                    if (on == null)
                    {
                        on = renderer.sharedMaterial != null && Glows(renderer.sharedMaterial) ? renderer.sharedMaterial : MakeLight(saveAssets);
                        off = MakeLightOff(saveAssets);
                    }

                    SplitLights(filters[f], renderer, entry, stairs, stairBuildings, rooms, roomBounds, on, lightGroups, stats, saveAssets);
                }
            }

            stats.lightGroups = lightGroups.Count;
            CampusInteriorLife life = holder.AddComponent<CampusInteriorLife>();
            life.Configure(spots.ToArray(), rooms.ToArray(), lightGroups.ToArray(), on, off);
            EditorUtility.SetDirty(life);
            return stats;
        }

        static long Key(int x, int z)
        {
            return ((long)x << 32) ^ (uint)z;
        }

        static long Cell(Vector3 p, float size)
        {
            return Key(Mathf.FloorToInt(p.x / size), Mathf.FloorToInt(p.z / size));
        }

        static int Find(int[] parent, int i)
        {
            while (parent[i] != i)
            {
                parent[i] = parent[parent[i]];
                i = parent[i];
            }

            return i;
        }

        static void Union(int[] parent, int a, int b)
        {
            int ra = Find(parent, a), rb = Find(parent, b);
            if (ra != rb) parent[Math.Max(ra, rb)] = Math.Min(ra, rb);
        }

        /// <summary>True when an interior wall, glass or door, or a building's own wall, stands between two points.</summary>
        static bool WallBetween(Vector3 a, Vector3 b, RaycastHit[] hits)
        {
            Vector3 d = b - a;
            float length = d.magnitude;
            if (length < 1e-4f) return false;
            int n = Physics.RaycastNonAlloc(a, d / length, hits, length, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                CampusSurface mark;
                if (!CampusSurface.TryGet(hits[i].collider, out mark)) continue;
                string c = mark.Category ?? "";
                if (c == "interior_wall" || c == "interior_glass" || c == CampusLayerManifest.CategoryInteriorDoor) return true;
                if (mark.Layer != CampusLayerManifest.Interiors && (mark.Kind == CampusSurfaceKind.Building || mark.Kind == CampusSurfaceKind.Door)) return true;
            }

            return false;
        }

        /// <summary>The floor under a point: the highest floor slab (or other floor of the campus that is not furniture)
        /// within 1.2 m below it; NaN when none.</summary>
        static float FloorUnder(Vector3 p, RaycastHit[] hits)
        {
            int n = Physics.RaycastNonAlloc(p, Vector3.down, hits, 1.2f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float best = float.NaN;
            for (int i = 0; i < n; i++)
            {
                if (hits[i].normal.y < 0.8f) continue;
                CampusSurface mark;
                if (!CampusSurface.TryGet(hits[i].collider, out mark)) continue;
                string c = mark.Category ?? "";
                bool floor = c == FloorCategory || (mark.Layer != CampusLayerManifest.Interiors
                    && (mark.Kind == CampusSurfaceKind.Building || mark.Kind == CampusSurfaceKind.Structure || mark.Kind == CampusSurfaceKind.Walk));
                if (floor && (float.IsNaN(best) || hits[i].point.y > best)) best = hits[i].point.y;
            }

            return best;
        }

        /// <summary>
        /// The seats of one furniture node: level tops seat-high over the floor, a chair's size (or a sofa or bench cut
        /// into 0.6 m places), facing away from a chair back behind them, else towards a desk or table top beside
        /// them; seats with neither are left out. Faces of a material named like books go to `books`.
        /// </summary>
        public static void FindSeats(Transform node, string buildingId, int storey, List<FoundSeat> into, List<Vector3> books, List<string> warnings)
        {
            // Upward faces; faces that share a corner are one top (a chair's seat, a sofa's, a desk's, a back's).
            List<Vector3> centres = new List<Vector3>();
            List<float> areas = new List<float>();
            List<Vector3> lows = new List<Vector3>(), highs = new List<Vector3>();
            Dictionary<long, int> faceAtCorner = new Dictionary<long, int>();
            List<int> parent = new List<int>();
            MeshFilter[] filters = node.GetComponentsInChildren<MeshFilter>(true);
            for (int f = 0; f < filters.Length; f++)
            {
                Mesh mesh = filters[f].sharedMesh;
                if (mesh == null) continue;
                if (!mesh.isReadable)
                {
                    warnings.Add("interior furniture " + filters[f].name + ": mesh not readable, no seats there");
                    continue;
                }

                Matrix4x4 m = filters[f].transform.localToWorldMatrix;
                Vector3[] vertices = mesh.vertices;
                Vector3[] normals = mesh.normals;
                bool haveNormals = normals != null && normals.Length == vertices.Length;
                Renderer renderer = filters[f].GetComponent<Renderer>();
                Material[] materials = renderer != null ? renderer.sharedMaterials : new Material[0];
                for (int sub = 0; sub < mesh.subMeshCount; sub++)
                {
                    bool book = sub < materials.Length && BaseName(materials[sub]).IndexOf("book", StringComparison.OrdinalIgnoreCase) >= 0;
                    int[] tris = mesh.GetTriangles(sub);
                    for (int t = 0; t + 2 < tris.Length; t += 3)
                    {
                        Vector3 a = m.MultiplyPoint3x4(vertices[tris[t]]);
                        Vector3 b = m.MultiplyPoint3x4(vertices[tris[t + 1]]);
                        Vector3 c = m.MultiplyPoint3x4(vertices[tris[t + 2]]);
                        Vector3 cross = Vector3.Cross(b - a, c - a);
                        float twice = cross.magnitude;
                        if (twice < 1e-6f) continue;
                        Vector3 centre = (a + b + c) / 3f;
                        if (book)
                        {
                            if ((t / 3) % 8 == 0) books.Add(centre);
                            continue;
                        }

                        // Upward faces only (a seat's top, not its underside): by the mesh's normals, else by Unity's
                        // clockwise winding.
                        Vector3 up = haveNormals
                            ? m.MultiplyVector(normals[tris[t]] + normals[tris[t + 1]] + normals[tris[t + 2]]).normalized
                            : cross / twice;
                        if (up.y < 0.95f) continue;
                        int face = centres.Count;
                        centres.Add(centre);
                        areas.Add(0.5f * twice);
                        lows.Add(Vector3.Min(a, Vector3.Min(b, c)));
                        highs.Add(Vector3.Max(a, Vector3.Max(b, c)));
                        parent.Add(face);
                        Vector3[] corners = { a, b, c };
                        for (int k = 0; k < 3; k++)
                        {
                            long key = Corner(corners[k]);
                            int other;
                            if (faceAtCorner.TryGetValue(key, out other)) UnionList(parent, face, other);
                            else faceAtCorner[key] = face;
                        }
                    }
                }
            }

            if (centres.Count == 0) return;
            Dictionary<int, int> topOf = new Dictionary<int, int>();
            List<Vector3> topSum = new List<Vector3>();
            List<float> topArea = new List<float>();
            List<Vector3> topLow = new List<Vector3>(), topHigh = new List<Vector3>();
            for (int i = 0; i < centres.Count; i++)
            {
                int root = FindList(parent, i), t;
                if (!topOf.TryGetValue(root, out t))
                {
                    t = topSum.Count;
                    topOf[root] = t;
                    topSum.Add(Vector3.zero);
                    topArea.Add(0f);
                    topLow.Add(lows[i]);
                    topHigh.Add(highs[i]);
                }

                topSum[t] += centres[i] * areas[i];
                topArea[t] += areas[i];
                topLow[t] = Vector3.Min(topLow[t], lows[i]);
                topHigh[t] = Vector3.Max(topHigh[t], highs[i]);
            }

            List<Vector3> tops = new List<Vector3>();
            for (int t = 0; t < topSum.Count; t++) tops.Add(topArea[t] > 0f ? topSum[t] / topArea[t] : Vector3.zero);
            Dictionary<long, List<int>> near = new Dictionary<long, List<int>>();
            for (int t = 0; t < tops.Count; t++)
            {
                long key = Cell(tops[t], 1f);
                List<int> list;
                if (!near.TryGetValue(key, out list)) near[key] = list = new List<int>();
                list.Add(t);
            }

            List<int> around = new List<int>();

            RaycastHit[] hits = new RaycastHit[16];
            for (int t = 0; t < tops.Count; t++)
            {
                float area = topArea[t];
                if (area < 0.06f || area > 2.4f) continue;
                Vector3 top = tops[t];
                float floor = FloorUnder(top + Vector3.down * 0.03f, hits);
                if (float.IsNaN(floor)) continue;
                float height = top.y - floor;
                if (height < SeatLow || height > SeatHigh) continue;

                // A chair (up to about 0.6 m square) is one seat; a longer, narrow top (a sofa, a bench) is cut into
                // places 0.6 m apart; anything wider is a low table or a platform.
                Vector3 size = topHigh[t] - topLow[t];
                float longSide = Mathf.Max(size.x, size.z), shortSide = Mathf.Min(size.x, size.z);
                if (shortSide > 0.95f || longSide > 3.4f) continue;
                int places = longSide <= 0.75f ? 1 : Mathf.Max(1, Mathf.RoundToInt(longSide / 0.6f));
                Vector3 along = size.x >= size.z ? Vector3.right : Vector3.forward;
                for (int k = 0; k < places; k++)
                {
                    Vector3 seatTop = places == 1 ? top : top + along * ((k + 0.5f) / places - 0.5f) * longSide;
                    float yaw;
                    around.Clear();
                    int cx = Mathf.FloorToInt(seatTop.x), cz = Mathf.FloorToInt(seatTop.z);
                    for (int dx = -2; dx <= 2; dx++)
                    {
                        for (int dz = -2; dz <= 2; dz++)
                        {
                            List<int> list;
                            if (near.TryGetValue(Key(cx + dx, cz + dz), out list)) around.AddRange(list);
                        }
                    }

                    if (!TryFacing(seatTop, around, tops, topArea, topLow, topHigh, out yaw)) continue;
                    FoundSeat seat = new FoundSeat();
                    seat.top = seatTop;
                    seat.floorY = floor;
                    seat.yaw = yaw;
                    seat.buildingId = buildingId;
                    seat.storey = storey;
                    into.Add(seat);
                }
            }
        }

        static long Corner(Vector3 p)
        {
            long x = Mathf.RoundToInt(p.x * 100f) & 0x1FFFFF, y = Mathf.RoundToInt(p.y * 100f) & 0x1FFFFF, z = Mathf.RoundToInt(p.z * 100f) & 0x1FFFFF;
            return (x << 42) | (y << 21) | z;
        }

        static int FindList(List<int> parent, int i)
        {
            while (parent[i] != i)
            {
                parent[i] = parent[parent[i]];
                i = parent[i];
            }

            return i;
        }

        static void UnionList(List<int> parent, int a, int b)
        {
            int ra = FindList(parent, a), rb = FindList(parent, b);
            if (ra != rb) parent[Math.Max(ra, rb)] = Math.Min(ra, rb);
        }

        /// <summary>Which way someone on a seat faces: away from the nearest chair back behind it, else towards the
        /// nearest desk or table top beside it (its box on the ground plan within 0.6 m).</summary>
        static bool TryFacing(Vector3 seat, List<int> around, List<Vector3> tops, List<float> topArea, List<Vector3> lows, List<Vector3> highs, out float yaw)
        {
            yaw = 0f;
            float best = float.MaxValue;
            Vector3 towards = Vector3.zero;
            for (int a = 0; a < around.Count; a++)
            {
                int i = around[a];
                Vector3 d = tops[i] - seat;
                if (d.y < BackLow || d.y > BackHigh || topArea[i] > 0.4f) continue;
                float flat = new Vector2(d.x, d.z).magnitude;
                if (flat < 0.1f || flat > BackReach || flat >= best) continue;
                best = flat;
                towards = new Vector3(-d.x, 0f, -d.z);
            }

            if (best == float.MaxValue)
            {
                for (int a = 0; a < around.Count; a++)
                {
                    int i = around[a];
                    float rise = tops[i].y - seat.y;
                    if (rise < DeskLow || rise > DeskHigh || topArea[i] < 0.2f) continue;
                    Vector3 nearest = new Vector3(Mathf.Clamp(seat.x, lows[i].x, highs[i].x), seat.y, Mathf.Clamp(seat.z, lows[i].z, highs[i].z));
                    Vector3 d = nearest - seat;
                    float flat = new Vector2(d.x, d.z).magnitude;
                    if (flat < 0.05f || flat > 0.6f || flat >= best) continue;
                    best = flat;
                    towards = new Vector3(d.x, 0f, d.z);
                }
            }

            if (best == float.MaxValue) return false;
            yaw = CampusActivities.YawOf(towards);
            return true;
        }

        /// <summary>Someone standing at the front of a room whose seats face `facing`: 1.5 to 2.2 m before the front
        /// row, on the same floor, with no wall between.</summary>
        static bool TryFront(List<FoundSeat> seats, List<int> room, Vector3 facing, RaycastHit[] hits, int roomIndex, out InteriorSpot spot)
        {
            spot = new InteriorSpot();
            int front = room[0];
            float most = float.MinValue;
            Vector3 middle = Vector3.zero;
            for (int k = 0; k < room.Count; k++)
            {
                FoundSeat s = seats[room[k]];
                middle += s.top;
                float along = Vector3.Dot(s.top, facing);
                if (along > most)
                {
                    most = along;
                    front = room[k];
                }
            }

            middle /= room.Count;
            FoundSeat first = seats[front];
            Vector3 frontRow = middle + facing * (most - Vector3.Dot(middle, facing));
            float[] outs = { 2.2f, 1.8f, 1.5f };
            for (int i = 0; i < outs.Length; i++)
            {
                Vector3 at = frontRow + facing * outs[i];
                at.y = first.top.y;
                float floor = FloorUnder(at + Vector3.up * 0.5f, hits);
                if (float.IsNaN(floor) || Mathf.Abs(floor - first.floorY) > 0.25f) continue;
                if (WallBetween(frontRow + Vector3.up * 0.8f, at + Vector3.up * 0.8f, hits)) continue;
                if (Physics.CheckCapsule(new Vector3(at.x, floor + 0.35f, at.z), new Vector3(at.x, floor + 1.6f, at.z), 0.22f,
                    Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) continue;
                spot.at = new Vector3(at.x, floor, at.z);
                spot.yaw = CampusActivities.YawOf(-facing);
                spot.seatY = float.NaN;
                spot.room = roomIndex;
                return true;
            }

            return false;
        }

        /// <summary>Splits one storey's ceiling lights into groups: the node's own renderer keeps those always on (over
        /// stairs, and a chosen share of the rest as corridor lights; at least one), new children carry those over each
        /// room and the rest.</summary>
        static void SplitLights(MeshFilter filter, MeshRenderer renderer, CampusLayerNodeEntry entry, List<Bounds> stairs, List<string> stairBuildings,
            List<InteriorRoom> rooms, List<Bounds> roomBounds, Material on, List<InteriorLightGroup> groups, LifeStats stats, bool saveAssets)
        {
            Mesh mesh = filter.sharedMesh;
            if (!mesh.isReadable)
            {
                stats.warnings.Add("interior lights " + filter.name + ": mesh not readable, they stay on all day");
                return;
            }

            Vector3[] vertices = mesh.vertices;
            Matrix4x4 m = filter.transform.localToWorldMatrix;
            List<int> all = new List<int>();
            for (int sub = 0; sub < mesh.subMeshCount; sub++) all.AddRange(mesh.GetTriangles(sub));
            int triangles = all.Count / 3;

            // Fixtures: triangles that share a corner.
            List<Vector3> middles = new List<Vector3>(triangles);
            int[] parent = new int[triangles];
            Dictionary<long, int> atCorner = new Dictionary<long, int>();
            for (int t = 0; t < triangles; t++)
            {
                parent[t] = t;
                Vector3 a = m.MultiplyPoint3x4(vertices[all[3 * t]]), b = m.MultiplyPoint3x4(vertices[all[3 * t + 1]]), c = m.MultiplyPoint3x4(vertices[all[3 * t + 2]]);
                middles.Add((a + b + c) / 3f);
                Vector3[] corners = { a, b, c };
                for (int k = 0; k < 3; k++)
                {
                    long key = Corner(corners[k]);
                    int other;
                    if (atCorner.TryGetValue(key, out other)) Union(parent, t, other);
                    else atCorner[key] = t;
                }
            }

            // Each fixture's group: -1 always on, -2 the rest, r >= 0 over room r.
            Dictionary<int, int> groupOfFixture = new Dictionary<int, int>();
            Dictionary<int, Vector3> fixtureSum = new Dictionary<int, Vector3>();
            Dictionary<int, int> fixtureCount = new Dictionary<int, int>();
            for (int t = 0; t < triangles; t++)
            {
                int root = Find(parent, t);
                Vector3 sum;
                fixtureSum.TryGetValue(root, out sum);
                fixtureSum[root] = sum + middles[t];
                int n;
                fixtureCount.TryGetValue(root, out n);
                fixtureCount[root] = n + 1;
            }

            string building = entry.building_id ?? "";
            int fixtureIndex = 0;
            bool anyAlways = false;
            foreach (KeyValuePair<int, Vector3> pair in fixtureSum)
            {
                Vector3 at = pair.Value / fixtureCount[pair.Key];
                int group = -2;
                for (int s = 0; s < stairs.Count && group == -2; s++)
                {
                    if (stairBuildings[s] != building) continue;
                    Bounds b = stairs[s];
                    b.Expand(new Vector3(2f, 6f, 2f));
                    if (b.Contains(at)) group = -1;
                }

                if (group == -1) stats.stairFixtures++;
                for (int r = 0; r < rooms.Count && group == -2; r++)
                {
                    if (rooms[r].buildingId == building && roomBounds[r].Contains(at)) group = r;
                }

                if (group >= 0)
                {
                    // Only a classroom's use is its own (a class or none); the other uses of a storey share their lights.
                    stats.roomFixtures++;
                    if (rooms[group].use != InteriorUse.Teaching)
                    {
                        int first = FirstRoomOfUse(rooms, building, rooms[group].storey, rooms[group].use);
                        if (first >= 0) group = first;
                    }
                }

                if (group == -2 && CampusLife.Hash01(CampusInteriorLife.Seed + 5u, (uint)fixtureIndex, (uint)building.GetHashCode()) < CorridorShare)
                {
                    group = -1;
                    stats.corridorFixtures++;
                }

                if (group == -2) stats.generalFixtures++;
                if (group == -1) anyAlways = true;
                groupOfFixture[pair.Key] = group;
                fixtureIndex++;
                stats.fixtures++;
            }

            if (!anyAlways && groupOfFixture.Count > 0)
            {
                // Every storey keeps at least one light on at night (its way out).
                int first = -1;
                foreach (int key in groupOfFixture.Keys)
                {
                    first = key;
                    break;
                }

                if (groupOfFixture[first] >= 0) stats.roomFixtures--;
                else stats.generalFixtures--;
                groupOfFixture[first] = -1;
                stats.corridorFixtures++;
            }

            // One mesh per group: the same vertices, that group's triangles.
            Dictionary<int, List<int>> trianglesOf = new Dictionary<int, List<int>>();
            for (int t = 0; t < triangles; t++)
            {
                int g = groupOfFixture[Find(parent, t)];
                List<int> list;
                if (!trianglesOf.TryGetValue(g, out list)) trianglesOf[g] = list = new List<int>();
                list.Add(all[3 * t]);
                list.Add(all[3 * t + 1]);
                list.Add(all[3 * t + 2]);
            }

            // Each part keeps only the vertices its triangles use (the same positions, normals and UVs).
            Vector3[] normals = mesh.normals;
            Vector2[] uv = mesh.uv;
            bool hasNormals = normals != null && normals.Length == vertices.Length, hasUv = uv != null && uv.Length == vertices.Length;
            int[] newIndex = new int[vertices.Length];
            List<Mesh> parts = new List<Mesh>();
            foreach (KeyValuePair<int, List<int>> pair in trianglesOf)
            {
                Mesh part = new Mesh();
                part.name = filter.name + (pair.Key == -1 ? "_always" : pair.Key == -2 ? "_rest" : "_room" + pair.Key.ToString(CultureInfo.InvariantCulture));
                for (int v = 0; v < newIndex.Length; v++) newIndex[v] = -1;
                List<int> used = new List<int>();
                List<int> indices = pair.Value;
                for (int k = 0; k < indices.Count; k++)
                {
                    int v = indices[k];
                    if (newIndex[v] < 0)
                    {
                        newIndex[v] = used.Count;
                        used.Add(v);
                    }

                    indices[k] = newIndex[v];
                }

                Vector3[] partVertices = new Vector3[used.Count];
                Vector3[] partNormals = hasNormals ? new Vector3[used.Count] : null;
                Vector2[] partUv = hasUv ? new Vector2[used.Count] : null;
                for (int k = 0; k < used.Count; k++)
                {
                    partVertices[k] = vertices[used[k]];
                    if (hasNormals) partNormals[k] = normals[used[k]];
                    if (hasUv) partUv[k] = uv[used[k]];
                }

                part.indexFormat = used.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                part.vertices = partVertices;
                if (hasNormals) part.normals = partNormals;
                if (hasUv) part.uv = partUv;
                part.SetTriangles(indices, 0);
                part.RecalculateBounds();
                parts.Add(part);
            }

            // Saved as one asset a fixture node (its parts inside): one file write, not one a group.
            if (saveAssets) SaveMeshes(filter.name, parts);

            int p = 0;
            foreach (KeyValuePair<int, List<int>> pair in trianglesOf)
            {
                Mesh part = parts[p++];
                MeshRenderer target;
                if (pair.Key == -1)
                {
                    filter.sharedMesh = part;
                    target = renderer;
                }
                else
                {
                    GameObject child = new GameObject(part.name);
                    child.transform.SetParent(filter.transform, false);
                    child.AddComponent<MeshFilter>().sharedMesh = part;
                    target = child.AddComponent<MeshRenderer>();
                    target.shadowCastingMode = ShadowCastingMode.Off;
                    target.receiveShadows = false;
                }

                Material[] materials = new Material[1];
                materials[0] = on;
                target.sharedMaterials = materials;
                InteriorLightGroup group = new InteriorLightGroup();
                group.renderer = target;
                group.mode = pair.Key == -1 ? InteriorLightMode.Always : pair.Key == -2 ? InteriorLightMode.General : InteriorLightMode.Room;
                group.room = pair.Key >= 0 ? pair.Key : -1;
                groups.Add(group);
            }
        }

        static int FirstRoomOfUse(List<InteriorRoom> rooms, string building, int storey, InteriorUse use)
        {
            for (int r = 0; r < rooms.Count; r++)
            {
                if (rooms[r].buildingId == building && rooms[r].storey == storey && rooms[r].use == use) return r;
            }

            return -1;
        }

        /// <summary>The boxes of a stair node's flights: its triangles joined where they are within 0.6 m.</summary>
        public static List<Bounds> StairFlights(Transform node, List<string> warnings)
        {
            List<Vector3> points = new List<Vector3>();
            MeshFilter[] filters = node.GetComponentsInChildren<MeshFilter>(true);
            for (int f = 0; f < filters.Length; f++)
            {
                Mesh mesh = filters[f].sharedMesh;
                if (mesh == null) continue;
                if (!mesh.isReadable)
                {
                    warnings.Add("interior stairs " + filters[f].name + ": mesh not readable");
                    continue;
                }

                Vector3[] vertices = mesh.vertices;
                Matrix4x4 m = filters[f].transform.localToWorldMatrix;
                for (int sub = 0; sub < mesh.subMeshCount; sub++)
                {
                    int[] tris = mesh.GetTriangles(sub);
                    for (int t = 0; t + 2 < tris.Length; t += 3)
                    {
                        points.Add(m.MultiplyPoint3x4((vertices[tris[t]] + vertices[tris[t + 1]] + vertices[tris[t + 2]]) / 3f));
                    }
                }
            }

            return CampusLifeExtrasBuilder.Cluster(points, 0.6f);
        }

        /// <summary>
        /// The parts of one fixture node in one asset (the first is the main object, the rest inside it). Saving them one
        /// file each took 25 s of BuildAll with the 976k-triangle interiors (18 Dec 2026); this is one write a node.
        /// </summary>
        static void SaveMeshes(string name, List<Mesh> parts)
        {
            if (parts.Count == 0) return;
            CampusSceneBuilder.EnsureFolder(Folder);
            CampusSceneBuilder.EnsureFolder(LightMeshFolder);
            StringBuilder safe = new StringBuilder();
            foreach (char c in name) safe.Append(char.IsLetterOrDigit(c) || c == '_' || c == '-' ? c : '_');
            string path = LightMeshFolder + "/" + safe + ".asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(parts[0], path);
            for (int i = 1; i < parts.Count; i++) AssetDatabase.AddObjectToAsset(parts[i], parts[0]);
            AssetDatabase.SaveAssetIfDirty(parts[0]);
        }

        /// <summary>Light meshes of an earlier build (they are made again; an older build kept one file a group).</summary>
        static void ClearLightMeshes()
        {
            if (AssetDatabase.IsValidFolder(LightMeshFolder)) AssetDatabase.DeleteAsset(LightMeshFolder);
        }

        /// <summary>A ceiling light switched off: a pale panel, no glow.</summary>
        public static Material MakeLightOff(bool saveAsset)
        {
            Shader urp = Shader.Find(UrpLit);
            bool pipeline = urp != null && GraphicsSettings.currentRenderPipeline != null;
            Material off = new Material(pipeline ? urp : Shader.Find("Standard"));
            off.name = LightOffMaterialName;
            Color panel = new Color(0.80f, 0.80f, 0.78f);
            if (off.HasProperty("_BaseColor")) off.SetColor("_BaseColor", panel);
            if (off.HasProperty("_Color")) off.SetColor("_Color", panel);
            if (off.HasProperty("_Smoothness")) off.SetFloat("_Smoothness", 0.4f);
            return saveAsset ? Save(off) : off;
        }

        /// <summary>Just enough JSON for the manifest's maps (objects, arrays, strings, numbers, true, false, null).</summary>
        public static class MiniJson
        {
            public static object Parse(string text)
            {
                if (string.IsNullOrEmpty(text)) return null;
                int i = 0;
                try
                {
                    return Value(text, ref i);
                }
                catch (FormatException)
                {
                    return null;
                }
                catch (IndexOutOfRangeException)
                {
                    return null;
                }
            }

            static void Skip(string s, ref int i)
            {
                while (i < s.Length && char.IsWhiteSpace(s[i])) i++;
            }

            static object Value(string s, ref int i)
            {
                Skip(s, ref i);
                char c = s[i];
                if (c == '{')
                {
                    Dictionary<string, object> map = new Dictionary<string, object>(StringComparer.Ordinal);
                    i++;
                    Skip(s, ref i);
                    if (s[i] == '}')
                    {
                        i++;
                        return map;
                    }

                    while (true)
                    {
                        Skip(s, ref i);
                        string key = Text(s, ref i);
                        Skip(s, ref i);
                        if (s[i++] != ':') throw new FormatException("':' expected");
                        map[key] = Value(s, ref i);
                        Skip(s, ref i);
                        char next = s[i++];
                        if (next == '}') return map;
                        if (next != ',') throw new FormatException("',' or '}' expected");
                    }
                }

                if (c == '[')
                {
                    List<object> list = new List<object>();
                    i++;
                    Skip(s, ref i);
                    if (s[i] == ']')
                    {
                        i++;
                        return list;
                    }

                    while (true)
                    {
                        list.Add(Value(s, ref i));
                        Skip(s, ref i);
                        char next = s[i++];
                        if (next == ']') return list;
                        if (next != ',') throw new FormatException("',' or ']' expected");
                    }
                }

                if (c == '"') return Text(s, ref i);
                if (string.CompareOrdinal(s, i, "true", 0, 4) == 0)
                {
                    i += 4;
                    return true;
                }

                if (string.CompareOrdinal(s, i, "false", 0, 5) == 0)
                {
                    i += 5;
                    return false;
                }

                if (string.CompareOrdinal(s, i, "null", 0, 4) == 0)
                {
                    i += 4;
                    return null;
                }

                int start = i;
                while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
                if (i == start) throw new FormatException("a value expected");
                return double.Parse(s.Substring(start, i - start), NumberStyles.Float, CultureInfo.InvariantCulture);
            }

            static string Text(string s, ref int i)
            {
                if (s[i] != '"') throw new FormatException("'\"' expected");
                i++;
                StringBuilder b = new StringBuilder();
                while (s[i] != '"')
                {
                    char c = s[i++];
                    if (c != '\\')
                    {
                        b.Append(c);
                        continue;
                    }

                    char e = s[i++];
                    switch (e)
                    {
                        case 'n': b.Append('\n'); break;
                        case 't': b.Append('\t'); break;
                        case 'r': b.Append('\r'); break;
                        case 'b': b.Append('\b'); break;
                        case 'f': b.Append('\f'); break;
                        case 'u':
                            b.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture));
                            i += 4;
                            break;
                        default: b.Append(e); break;
                    }
                }

                i++;
                return b.ToString();
            }
        }
    }
}
