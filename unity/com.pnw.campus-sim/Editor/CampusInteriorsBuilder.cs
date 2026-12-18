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
// Without the interiors layer this is never called and nothing changes. Simulation only.
//
// Unity API checked in UnityCsReference 6000.3.30f1: Shader.Find, Material (SetFloat, SetColor, EnableKeyword,
// SetOverrideTag, SetShaderPassEnabled, renderQueue, globalIlluminationFlags), Renderer.sharedMaterials,
// shadowCastingMode; URP 17 Lit's properties (_Surface, _Blend, _SrcBlend, _DstBlend, _SrcBlendAlpha, _DstBlendAlpha,
// _ZWrite, _AlphaClip, _CastShadows, _Smoothness, _Metallic, _BaseColor, _EmissionColor) and keywords
// (_SURFACE_TYPE_TRANSPARENT, _EMISSION) as its ShaderGUI (BaseShaderGUI.SetupMaterialBlendMode) sets them.

using System;
using System.Collections.Generic;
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
            public List<string> warnings = new List<string>();

            public string Describe()
            {
                return namesListed + " see-through material name(s), " + materialsSwapped + " material(s) on " + renderersSwapped
                    + " renderer(s) (" + slotsSwapped + " slots) of the buildings and landmarks layers made see-through; "
                    + lightFixtures + " light fixture(s) glowing (" + lightSlots + " slots)";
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

        /// <summary>Step 10: see-through glass on the earlier layers and glowing light fixtures. Never touches a collider.</summary>
        public static Stats Apply(CampusLayerResult interiors, List<CampusLayerResult> earlier, bool saveAssets)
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

            return stats;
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
    }
}
