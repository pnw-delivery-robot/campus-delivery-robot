// SPDX-License-Identifier: Apache-2.0
//
// Step 6 of PNW > Build Campus Scene: the look layers (docs/unity/layers.md). For each of ground, buildings, props,
// landmarks and the optional interiors, in that order, when both its GLB and its manifest are in Campus/:
//   1. instantiates the GLB beside the truth layer, at the truth root's pose (identity with glTFast);
//   2. checks its anchor_origin sits on the truth layer's within 1 mm (the same frame, the same origin);
//   3. turns off any Animator or Animation glTFast added (a layer with animations imports with them; the doors
//      are opened by DoorController instead);
//   4. for every manifest node: a CampusSurface (with the layer and the building id), the renderer on or off, the
//      collider the manifest asks for (mesh, convex, box fitted to the node's meshes, or none), the physic
//      material of its surface kind, and the static flags when "static" is true (never for door leaves);
//   5. turns off the truth layer's renderers in every group of hides_render_groups;
//   6. removes the truth layer's colliders in every group of replaces_collider_groups;
//   7. (landmarks) for every name in replaces_nodes: the node of an earlier layer (a building's walls, roof, floor,
//      trim, door frames and leaves; one structure; a prop) is hidden, loses its colliders and is switched off, so
//      the landmark's own looks and its own collision node (render false, collision only) stand in for it. A door
//      with a replaced leaf gets no DoorController (Editor/CampusDoorBuilder.cs);
//   8. (landmarks) for every entry of motions: a LandmarkMotion on the node, its campus-frame axis turned into the
//      node's own frame; the node and its meshes lose their static flags.
//  10. (interiors) the buildings and landmarks layers' materials named in see_through_materials become see-through
//      glass, and every light_fixture node glows (Editor/CampusInteriorsBuilder.cs); under each building it furnishes,
//      the ground layer's slab and the truth layer's own ground collider (collision_ground_<id>) are hidden. No other
//      collider is touched.
// A layer that is missing (no GLB and no manifest) changes nothing: the truth layer stands. A layer that is half
// there or broken is skipped with an error in the Console, and the truth layer stands for it too. The interiors
// layer is built privately from Purdue's floor plans and is never in this repository (D-026, D-027): when it is
// missing, one info line says so and the scene is exactly what it is without it.
//
// What glTFast does with a layer GLB (com.unity.cloud.gltfast at fdb5805, after 6.19.0): Editor/Scripts/
// GltfImporter.cs imports with AnimationMethod.Mecanim at design time; ImportScene makes the scene's single root
// node the main object when the file has no animation, and the scene object (with that node as its child and an
// Animator from GameObjectInstantiator.AddAnimation) when it has. So the layer's root node is looked for by name.
// Run in Unity 6000.3.30f1 (10 Dec 2026): the main object of a GLB with no animation carries the file's name
// (campus_ground), not the node's (CampusGround), so the loader takes it as the root and renames it.
//
// Runs in Unity 6000.3.30f1 since 10 Dec 2026 (log/LOG.md). Unity API checked in UnityCsReference 6000.3.30f1: Modules/AssetDatabase/Editor/ScriptBindings/
// AssetDatabase.bindings.cs LoadAssetAtPath<T>; Modules/Physics/ScriptBindings MeshCollider (sharedMesh, convex),
// BoxCollider (center, size), Collider (isTrigger, enabled, sharedMaterial); Runtime/Export/Graphics/Mesh.cs bounds;
// Editor/Mono/GameObjectUtility.bindings.cs SetStaticEditorFlags; Runtime/Export/Scripting/UnityEngineObject.bindings.cs
// Instantiate, DestroyImmediate.

using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    /// <summary>What happened to one layer.</summary>
    public sealed class CampusLayerResult
    {
        public string layer;

        /// <summary>The GLB or the manifest is in Campus/.</summary>
        public bool present;

        /// <summary>Loaded into the scene.</summary>
        public bool loaded;

        /// <summary>Why it was not loaded, or null.</summary>
        public string problem;

        /// <summary>Flag sheets given a FlagWave.</summary>
        public int flags;

        public CampusLayerManifest manifest;

        /// <summary>The instantiated object (the layer's root node, or the glTF scene object above it).</summary>
        public GameObject instance;

        /// <summary>The layer's root node (CampusGround, CampusBuildings, CampusProps).</summary>
        public Transform root;

        /// <summary>Every object under the instance by name (names are unique per the contract).</summary>
        public Dictionary<string, Transform> byName = new Dictionary<string, Transform>(StringComparer.Ordinal);

        public int nodes;
        public int meshObjects;
        public int colliders;
        public int hiddenTruthRenderers;
        public int removedTruthColliders;
        public int disabledAnimators;

        /// <summary>Nodes of THIS layer that a later layer (landmarks) stands in for: hidden, no colliders, inactive.</summary>
        public HashSet<string> replaced = new HashSet<string>(StringComparer.Ordinal);

        /// <summary>Landmarks: how many nodes of earlier layers it replaced, the colliders that went with them, and
        /// how many LandmarkMotion components it got.</summary>
        public int replacedNodes;
        public int replacedColliders;
        public int motions;

        /// <summary>Interiors: what step 10 did (null for the other layers).</summary>
        public CampusInteriorsBuilder.Stats interiors;
        public List<string> warnings = new List<string>();

        public Transform Find(string name)
        {
            Transform t;
            return name != null && byName.TryGetValue(name, out t) ? t : null;
        }
    }

    public static class CampusLayerLoader
    {
        const string LogPrefix = "[CampusSim] ";

        /// <summary>
        /// True when the instance itself is the layer's root node under the file's name: no object has the root's
        /// name, and every node the manifest lists is under the instance.
        /// </summary>
        static bool IsCollapsedRoot(CampusLayerResult result, CampusLayerManifest manifest)
        {
            if (manifest == null || manifest.nodes == null || manifest.nodes.Length == 0) return false;
            for (int i = 0; i < manifest.nodes.Length; i++)
            {
                if (manifest.nodes[i] == null || result.Find(manifest.nodes[i].name) == null) return false;
            }

            return true;
        }

        public static string GlbPath(string layer)
        {
            return CampusSceneBuilder.PackageRoot + "/Campus/" + CampusLayerManifest.GlbFileName(layer);
        }

        public static string ManifestPath(string layer)
        {
            return CampusSceneBuilder.PackageRoot + "/Campus/" + CampusLayerManifest.ManifestFileName(layer);
        }

        /// <summary>
        /// Reads one layer's manifest from the package. present is false when neither file is there; the manifest
        /// is null with a problem when it is there but cannot be used.
        /// </summary>
        public static CampusLayerManifest TryLoadManifest(string layer, out bool present, out string problem)
        {
            problem = null;
            TextAsset text = AssetDatabase.LoadAssetAtPath<TextAsset>(ManifestPath(layer));
            bool glb = AssetImporter.GetAtPath(GlbPath(layer)) != null;
            present = text != null || glb;
            if (!present)
            {
                return null;
            }

            if (text == null)
            {
                problem = GlbPath(layer) + " is there but " + ManifestPath(layer) + " is not";
                return null;
            }

            if (!glb)
            {
                problem = ManifestPath(layer) + " is there but " + GlbPath(layer) + " is not";
                return null;
            }

            string error;
            CampusLayerManifest manifest = CampusLayerManifest.FromJson(text.text, layer, out error);
            if (manifest == null)
            {
                problem = ManifestPath(layer) + ": " + error;
            }

            return manifest;
        }

        /// <summary>Loads every layer that is there. Never throws for a layer: a broken one is skipped and reported.</summary>
        public static List<CampusLayerResult> LoadAll(GameObject truthRoot, Dictionary<CampusSurfaceKind, PhysicsMaterial> materials)
        {
            List<CampusLayerResult> results = new List<CampusLayerResult>();
            HashSet<string> truthNames = new HashSet<string>(StringComparer.Ordinal);
            Transform[] truthAll = truthRoot.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < truthAll.Length; i++)
            {
                truthNames.Add(truthAll[i].name);
            }

            for (int i = 0; i < CampusLayerManifest.KnownLayers.Length; i++)
            {
                CampusLayerResult result = LoadOne(CampusLayerManifest.KnownLayers[i], truthRoot, truthNames, materials, results);
                results.Add(result);
                if (!result.present && CampusLayerManifest.IsOptional(result.layer))
                {
                    Debug.Log(LogPrefix + "layer " + result.layer + ": not present (optional and private, docs/unity/layers.md); nothing changes");
                }
                else if (!result.present)
                {
                    Debug.Log(LogPrefix + "layer " + result.layer + ": not in Campus/, the truth layer stands for it");
                }
                else if (!result.loaded)
                {
                    Debug.LogError(LogPrefix + "layer " + result.layer + " SKIPPED, the truth layer stands for it: " + result.problem);
                }

                for (int w = 0; w < result.warnings.Count; w++)
                {
                    Debug.LogWarning(LogPrefix + "layer " + result.layer + ": " + result.warnings[w]);
                }
            }

            return results;
        }

        static CampusLayerResult LoadOne(string layer, GameObject truthRoot, HashSet<string> truthNames,
            Dictionary<CampusSurfaceKind, PhysicsMaterial> materials, List<CampusLayerResult> earlier)
        {
            string problem;
            bool present;
            CampusLayerManifest manifest = TryLoadManifest(layer, out present, out problem);
            if (!present || manifest == null)
            {
                CampusLayerResult result = new CampusLayerResult();
                result.layer = layer;
                result.present = present;
                result.manifest = manifest;
                result.problem = problem;
                return result;
            }

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(GlbPath(layer));
            if (prefab == null)
            {
                CampusLayerResult result = new CampusLayerResult();
                result.layer = layer;
                result.present = true;
                result.manifest = manifest;
                result.problem = GlbPath(layer) + " did not import as a model (select it and read glTFast's messages in its Inspector)";
                return result;
            }

            return LoadInstance(layer, manifest, prefab, GlbPath(layer), truthRoot, truthNames, materials, earlier, true);
        }

        /// <summary>
        /// Steps 1 to 10 for one layer whose manifest is read and whose model is at hand (an imported GLB, or for the
        /// tests a hierarchy built in code). saveAssets: write the materials step 10 makes as assets (the scene builder
        /// does; a test need not).
        /// </summary>
        public static CampusLayerResult LoadInstance(string layer, CampusLayerManifest manifest, GameObject prefab, string glbLabel,
            GameObject truthRoot, HashSet<string> truthNames, Dictionary<CampusSurfaceKind, PhysicsMaterial> materials,
            List<CampusLayerResult> earlier, bool saveAssets)
        {
            CampusLayerResult result = new CampusLayerResult();
            result.layer = layer;
            result.present = true;
            result.manifest = manifest;
            if (truthNames == null)
            {
                truthNames = new HashSet<string>(StringComparer.Ordinal);
                Transform[] truthAll = truthRoot.GetComponentsInChildren<Transform>(true);
                for (int i = 0; i < truthAll.Length; i++) truthNames.Add(truthAll[i].name);
            }

            if (earlier == null) earlier = new List<CampusLayerResult>();

            // 1. Instantiate at the truth root's pose.
            GameObject instance = Object.Instantiate(prefab);
            instance.SetActive(true);
            string rootName = CampusLayerManifest.RootNodeName(layer);
            instance.name = prefab.name == rootName ? rootName : prefab.name + " (" + layer + " layer)";
            instance.transform.SetPositionAndRotation(truthRoot.transform.position, truthRoot.transform.rotation);
            result.instance = instance;

            Transform[] all = instance.GetComponentsInChildren<Transform>(true);
            HashSet<string> repeated = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < all.Length; i++)
            {
                all[i].gameObject.SetActive(true);
                if (all[i] == instance.transform)
                {
                    continue;
                }

                if (result.byName.ContainsKey(all[i].name)) repeated.Add(all[i].name);
                else result.byName.Add(all[i].name, all[i]);
            }

            result.root = instance.name == rootName ? instance.transform : result.Find(rootName);
            if (result.root == null && IsCollapsedRoot(result, result.manifest))
            {
                // A GLB with no animation: glTFast made its single root node the main object, and Unity named that
                // object after the file (campus_ground, not CampusGround), as it names the truth layer "campus".
                // Seen in Unity 6000.3.30f1 with glTFast 6.21.0 (resolved) on 10 Dec 2026. Same fix as CampusSceneBuilder: rename it.
                instance.name = rootName;
                result.root = instance.transform;
            }

            if (result.root == null)
            {
                result.problem = glbLabel + " has no node named " + rootName + " (docs/unity/layers.md: one root node per layer)";
                Object.DestroyImmediate(instance);
                return result;
            }

            // 2. Same frame and origin as the truth layer.
            Transform layerOrigin = CampusAnchors.FindDeep(result.root, CampusAnchors.OriginName);
            Transform truthOrigin = CampusAnchors.FindDeep(truthRoot.transform, CampusAnchors.OriginName);
            if (layerOrigin == null)
            {
                result.warnings.Add("no " + CampusAnchors.OriginName + " under " + rootName + " (the contract asks for one); its frame is taken on trust");
            }
            else if (truthOrigin != null && Vector3.Distance(layerOrigin.position, truthOrigin.position) > CampusSceneBuilder.AnchorToleranceMetres)
            {
                result.problem = CampusAnchors.OriginName + " of the " + layer + " layer is " + Vector3.Distance(layerOrigin.position, truthOrigin.position)
                    + " m from the truth layer's: not the same frame (docs/unity/layers.md, Frame and units)";
                Object.DestroyImmediate(instance);
                return result;
            }

            if (repeated.Count > 0)
            {
                result.warnings.Add(repeated.Count + " node name(s) appear more than once in the GLB, e.g. \"" + First(repeated) + "\"");
            }

            // 3. No glTF animation plays: doors are DoorController's.
            Animator[] animators = instance.GetComponentsInChildren<Animator>(true);
            for (int i = 0; i < animators.Length; i++)
            {
                animators[i].enabled = false;
                result.disabledAnimators++;
            }

            Animation[] animations = instance.GetComponentsInChildren<Animation>(true);
            for (int i = 0; i < animations.Length; i++)
            {
                animations[i].playAutomatically = false;
                animations[i].enabled = false;
                result.disabledAnimators++;
            }

            // 4. Nodes.
            HashSet<string> manifestNames = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < result.manifest.nodes.Length; i++)
            {
                manifestNames.Add(result.manifest.nodes[i].name);
            }

            List<MeshFilter> targets = new List<MeshFilter>();
            List<string> missing = new List<string>();
            int clashes = 0;
            for (int i = 0; i < result.manifest.nodes.Length; i++)
            {
                CampusLayerNodeEntry node = result.manifest.nodes[i];
                Transform found = result.Find(node.name);
                if (found == null)
                {
                    missing.Add(node.name);
                    continue;
                }

                if (truthNames.Contains(node.name)) clashes++;
                CampusSceneBuilder.CollectMeshObjects(found, manifestNames, targets);
                result.nodes++;
                ApplyNode(found, targets, node, layer, materials, result);
            }

            if (missing.Count > 0)
            {
                result.warnings.Add(missing.Count + " manifest node(s) not in the GLB, e.g. \"" + missing[0] + "\": left out");
            }

            if (clashes > 0)
            {
                result.warnings.Add(clashes + " node name(s) also name a node of campus.glb (the contract asks for the prefix "
                    + layer + "_ / bldg_ / props_ / ground_ / lmk_ / interiors_)");
            }

            // 5 and 6. The truth layer's groups this layer stands in for.
            string[] hides = result.manifest.hides_render_groups ?? new string[0];
            for (int i = 0; i < hides.Length; i++)
            {
                Transform group = TruthGroup(truthRoot.transform, hides[i]);
                if (group == null)
                {
                    result.warnings.Add("hides_render_groups names \"" + hides[i] + "\", which campus.glb does not have");
                    continue;
                }

                Renderer[] renderers = group.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    if (renderers[r].enabled) result.hiddenTruthRenderers++;
                    renderers[r].enabled = false;
                }
            }

            string[] replaces = result.manifest.replaces_collider_groups ?? new string[0];
            for (int i = 0; i < replaces.Length; i++)
            {
                Transform group = TruthGroup(truthRoot.transform, replaces[i]);
                if (group == null)
                {
                    result.warnings.Add("replaces_collider_groups names \"" + replaces[i] + "\", which campus.glb does not have");
                    continue;
                }

                Collider[] colliders = group.GetComponentsInChildren<Collider>(true);
                for (int c = 0; c < colliders.Length; c++)
                {
                    Object.DestroyImmediate(colliders[c]);
                    result.removedTruthColliders++;
                }
            }

            // 7. Single nodes of the layers before this one that it stands in for.
            string[] replacesNodes = result.manifest.replaces_nodes ?? new string[0];
            List<string> notFound = new List<string>();
            for (int i = 0; i < replacesNodes.Length; i++)
            {
                CampusLayerResult owner = null;
                Transform old = null;
                for (int e = 0; e < earlier.Count && old == null; e++)
                {
                    if (!earlier[e].loaded) continue;
                    old = earlier[e].Find(replacesNodes[i]);
                    if (old != null) owner = earlier[e];
                }

                if (old == null)
                {
                    notFound.Add(replacesNodes[i]);
                    continue;
                }

                result.replacedColliders += HideReplaced(old);
                owner.replaced.Add(replacesNodes[i]);
                result.replacedNodes++;
            }

            if (notFound.Count > 0)
            {
                result.warnings.Add(notFound.Count + " of replaces_nodes are in no layer loaded before this one, e.g. \"" + notFound[0]
                    + "\" (rebuild every layer in one run of tools/unity_look/build_all.py)");
            }

            // 8. What moves.
            CampusLayerMotionEntry[] motions = result.manifest.motions ?? new CampusLayerMotionEntry[0];
            for (int i = 0; i < motions.Length; i++)
            {
                Transform node = result.Find(motions[i].node);
                if (node == null)
                {
                    result.warnings.Add("motion names \"" + motions[i].node + "\", which is not in the GLB");
                    continue;
                }

                AddMotion(node, motions[i], result.manifest.FindNode(motions[i].node), result);
            }

            // 9. Flags that wave (Runtime/Life/FlagWave.cs): every node of category "flag" that is not static.
            CampusLayerNodeEntry[] entries = result.manifest.nodes ?? new CampusLayerNodeEntry[0];
            for (int i = 0; i < entries.Length; i++)
            {
                if (entries[i] == null || entries[i].category != FlagWave.Category || entries[i].@static) continue;
                Transform node = result.Find(entries[i].name);
                if (node == null) continue;
                MeshFilter[] sheets = node.GetComponentsInChildren<MeshFilter>(true);
                for (int k = 0; k < sheets.Length; k++)
                {
                    GameObjectUtility.SetStaticEditorFlags(sheets[k].gameObject, 0);
                    if (sheets[k].GetComponent<FlagWave>() == null) sheets[k].gameObject.AddComponent<FlagWave>();
                    result.flags++;
                }
            }

            // 10. Interiors: the earlier layers' glass turns see-through, the ceiling lights glow.
            if (layer == CampusLayerManifest.Interiors)
            {
                result.interiors = CampusInteriorsBuilder.Apply(result, earlier, saveAssets, truthRoot);
                result.warnings.AddRange(result.interiors.warnings);
            }

            result.loaded = true;
            return result;
        }

        /// <summary>
        /// A node another layer stands in for: its renderers off, its colliders (its mesh children's too) removed, no
        /// static flags, and the object switched off, so it is neither drawn nor hit nor baked into a NavMesh. The
        /// object stays in the scene with its CampusSurface, so a report can still say what it was. Returns the
        /// number of colliders removed.
        /// </summary>
        public static int HideReplaced(Transform node)
        {
            Renderer[] renderers = node.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                renderers[i].enabled = false;
            }

            Collider[] colliders = node.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                Object.DestroyImmediate(colliders[i]);
            }

            Transform[] all = node.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                GameObjectUtility.SetStaticEditorFlags(all[i].gameObject, 0);
            }

            node.gameObject.SetActive(false);
            return colliders.Length;
        }

        /// <summary>True when a node is as HideReplaced leaves it: switched off, nothing under it drawn, no collider.</summary>
        public static bool IsHiddenReplaced(Transform node)
        {
            if (node == null) return false;
            if (node.gameObject.activeSelf) return false;
            Renderer[] renderers = node.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i].enabled) return false;
            }

            return node.GetComponentsInChildren<Collider>(true).Length == 0;
        }

        /// <summary>A material glTFast made from an alpha MASK glTF material: render type TransparentCutout or the
        /// alpha-test queue (glTFast ShaderGraphMaterialGenerator.SetAlphaModeMask).</summary>
        public static bool IsAlphaMask(Material material)
        {
            if (material == null) return false;
            return material.GetTag("RenderType", false, "") == "TransparentCutout" || material.IsKeywordEnabled(AlphaTestKeyword);
        }

        public const string AlphaTestKeyword = "_ALPHATEST_ON";

        /// <summary>
        /// True when a material cuts its texels away below its cutoff in URP: the _ALPHATEST_ON keyword, URP's
        /// _AlphaClip switch on (when the shader has it), a cutoff above zero, and the alpha-test queue. glTFast's URP
        /// generator sets all of these for MASK (UniveralRPMaterialGenerator.SetAlphaModeMask).
        /// </summary>
        public static bool ClipsAlpha(Material material)
        {
            if (material == null || !material.IsKeywordEnabled(AlphaTestKeyword)) return false;
            if (material.HasProperty("_AlphaClip") && material.GetFloat("_AlphaClip") < 0.5f) return false;
            float cutoff = material.HasProperty("alphaCutoff") ? material.GetFloat("alphaCutoff")
                : material.HasProperty("_Cutoff") ? material.GetFloat("_Cutoff") : 0.5f;
            return cutoff > 0f && material.renderQueue >= (int)RenderQueue.AlphaTest && material.renderQueue < (int)RenderQueue.Transparent;
        }

        /// <summary>
        /// Makes a MASK material clip, as glTFast's URP generator would: for a material that was imported before URP was
        /// active, or by a glTFast that left a switch out. Returns true when it changed anything.
        /// </summary>
        public static bool MakeClip(Material material, float cutoff)
        {
            if (material == null || ClipsAlpha(material)) return false;
            material.EnableKeyword(AlphaTestKeyword);
            if (material.HasProperty("_AlphaClip")) material.SetFloat("_AlphaClip", 1f);
            if (material.HasProperty("alphaCutoff")) material.SetFloat("alphaCutoff", cutoff);
            if (material.HasProperty("_Cutoff")) material.SetFloat("_Cutoff", cutoff);
            material.SetOverrideTag("RenderType", "TransparentCutout");
            material.renderQueue = (int)RenderQueue.AlphaTest;
            return true;
        }

        /// <summary>The names of the glTF materials with alphaMode MASK in a GLB, and their cutoffs (0.5 when none is given).
        /// Reads only the GLB's JSON chunk (glTF 2.0 spec, "Binary glTF Layout").</summary>
        public static Dictionary<string, float> GlbMaskMaterials(string glbPath)
        {
            Dictionary<string, float> masks = new Dictionary<string, float>(StringComparer.Ordinal);
            byte[] bytes = System.IO.File.ReadAllBytes(glbPath);
            if (bytes.Length < 20 || BitConverter.ToUInt32(bytes, 0) != 0x46546C67u || BitConverter.ToUInt32(bytes, 16) != 0x4E4F534Au) return masks;
            int length = (int)BitConverter.ToUInt32(bytes, 12);
            GlbJson json = JsonUtility.FromJson<GlbJson>(System.Text.Encoding.UTF8.GetString(bytes, 20, length));
            for (int i = 0; json != null && json.materials != null && i < json.materials.Length; i++)
            {
                GlbMaterial m = json.materials[i];
                if (m != null && m.alphaMode == "MASK" && !string.IsNullOrEmpty(m.name)) masks[m.name] = m.alphaCutoff > 0f ? m.alphaCutoff : 0.5f;
            }

            return masks;
        }

        [Serializable]
        sealed class GlbJson
        {
            public GlbMaterial[] materials;
        }

        [Serializable]
        sealed class GlbMaterial
        {
            public string name;
            public string alphaMode;
            public float alphaCutoff;
        }

        /// <summary>When a motion runs: the manifest's "when", else on the hour for a node of category "bell", else always.</summary>
        public static LandmarkMotionWhen MotionWhen(CampusLayerMotionEntry motion, CampusLayerNodeEntry node)
        {
            switch (motion.when)
            {
                case CampusLayerMotionEntry.WhenAlways: return LandmarkMotionWhen.Always;
                case CampusLayerMotionEntry.WhenHour: return LandmarkMotionWhen.OnTheHour;
                case CampusLayerMotionEntry.WhenDemand: return LandmarkMotionWhen.OnDemand;
            }

            return node != null && node.category == "bell" ? LandmarkMotionWhen.OnTheHour : LandmarkMotionWhen.Always;
        }

        static void AddMotion(Transform node, CampusLayerMotionEntry motion, CampusLayerNodeEntry entry, CampusLayerResult result)
        {
            if (entry != null && entry.@static)
            {
                result.warnings.Add("\"" + motion.node + "\" moves but its node says static: true; the static flags were taken off");
            }

            Transform[] all = node.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                GameObjectUtility.SetStaticEditorFlags(all[i].gameObject, 0);
            }

            // The axis is given in the campus frame, which is the layer's (its root sits at the truth root's pose).
            Vector3 world = result.instance.transform.TransformDirection(motion.AxisUnity);
            Vector3 local = node.InverseTransformDirection(world);
            LandmarkMotion mover = node.GetComponent<LandmarkMotion>();
            if (mover == null) mover = node.gameObject.AddComponent<LandmarkMotion>();
            mover.Configure(motion.kind == CampusLayerMotionEntry.KindSpin ? LandmarkMotionKind.Spin : LandmarkMotionKind.Swing,
                MotionWhen(motion, entry), local, motion.degrees, motion.seconds, motion.ring_seconds);
            EditorUtility.SetDirty(mover);
            result.motions++;
        }

        /// <summary>A group node of campus.glb (Ground, Curbs, Trees, Buildings, Structures, Furniture, Collision).</summary>
        public static Transform TruthGroup(Transform truthRoot, string group)
        {
            if (string.IsNullOrEmpty(group))
            {
                return null;
            }

            for (int i = 0; i < truthRoot.childCount; i++)
            {
                if (truthRoot.GetChild(i).name == group)
                {
                    return truthRoot.GetChild(i);
                }
            }

            return CampusAnchors.FindDeep(truthRoot, group);
        }

        static void ApplyNode(Transform node, List<MeshFilter> targets, CampusLayerNodeEntry entry, string layer,
            Dictionary<CampusSurfaceKind, PhysicsMaterial> materials, CampusLayerResult result)
        {
            CampusSurfaceKind kind = CampusSurface.ParseKind(entry.surface);
            if (kind == CampusSurfaceKind.Unknown)
            {
                result.warnings.Add("\"" + entry.name + "\" has surface \"" + entry.surface + "\", which this package does not know");
            }

            // The mark goes on the node and on each mesh object of it, so a ray that hits any of them can ask.
            Mark(node.gameObject, entry, layer);
            for (int i = 0; i < targets.Count; i++)
            {
                Mark(targets[i].gameObject, entry, layer);
                result.meshObjects++;
                Renderer renderer = targets[i].GetComponent<Renderer>();
                if (renderer != null) renderer.enabled = entry.render;
            }

            // Old colliders off first, so building twice gives the same scene.
            RemoveColliders(node.gameObject);
            for (int i = 0; i < targets.Count; i++)
            {
                RemoveColliders(targets[i].gameObject);
            }

            switch (entry.collider)
            {
                case CampusLayerManifest.ColliderMesh:
                case CampusLayerManifest.ColliderConvex:
                    for (int i = 0; i < targets.Count; i++)
                    {
                        Mesh mesh = targets[i].sharedMesh;
                        if (mesh == null) continue;
                        MeshCollider meshCollider = targets[i].gameObject.AddComponent<MeshCollider>();
                        meshCollider.sharedMesh = mesh;
                        meshCollider.convex = entry.collider == CampusLayerManifest.ColliderConvex;
                        meshCollider.isTrigger = false;
                        CampusPhysicsMaterialAssets.Apply(meshCollider, kind, materials);
                        result.colliders++;
                    }

                    break;
                case CampusLayerManifest.ColliderBox:
                    Bounds box;
                    if (TryNodeBounds(node, targets, out box))
                    {
                        BoxCollider boxCollider = node.gameObject.AddComponent<BoxCollider>();
                        boxCollider.center = box.center;
                        boxCollider.size = box.size;
                        boxCollider.isTrigger = false;
                        CampusPhysicsMaterialAssets.Apply(boxCollider, kind, materials);
                        result.colliders++;
                    }
                    else
                    {
                        result.warnings.Add("\"" + entry.name + "\" asks for a box collider but has no mesh to fit it to");
                    }

                    break;
            }

            StaticEditorFlags flags = entry.@static ? CampusSceneBuilder.CampusStaticFlags : 0;
            GameObjectUtility.SetStaticEditorFlags(node.gameObject, flags);
            for (int i = 0; i < targets.Count; i++)
            {
                GameObjectUtility.SetStaticEditorFlags(targets[i].gameObject, flags);
            }
        }

        static void Mark(GameObject go, CampusLayerNodeEntry entry, string layer)
        {
            CampusSurface mark = go.GetComponent<CampusSurface>();
            if (mark == null) mark = go.AddComponent<CampusSurface>();
            mark.Set(entry.name, entry.category, entry.surface, layer, entry.building_id);
        }

        static void RemoveColliders(GameObject go)
        {
            Collider[] colliders = go.GetComponents<Collider>();
            for (int i = 0; i < colliders.Length; i++)
            {
                Object.DestroyImmediate(colliders[i]);
            }
        }

        /// <summary>The box around all of a node's meshes, in the node's own frame (for a BoxCollider on it).</summary>
        public static bool TryNodeBounds(Transform node, List<MeshFilter> targets, out Bounds box)
        {
            box = new Bounds();
            bool any = false;
            for (int i = 0; i < targets.Count; i++)
            {
                Mesh mesh = targets[i].sharedMesh;
                if (mesh == null) continue;
                Bounds local = mesh.bounds;
                Transform t = targets[i].transform;
                Vector3 min = local.min, max = local.max;
                for (int c = 0; c < 8; c++)
                {
                    Vector3 corner = new Vector3((c & 1) == 0 ? min.x : max.x, (c & 2) == 0 ? min.y : max.y, (c & 4) == 0 ? min.z : max.z);
                    Vector3 inNode = node.InverseTransformPoint(t.TransformPoint(corner));
                    if (any)
                    {
                        box.Encapsulate(inNode);
                    }
                    else
                    {
                        box = new Bounds(inNode, Vector3.zero);
                        any = true;
                    }
                }
            }

            return any;
        }

        static string First(HashSet<string> set)
        {
            foreach (string s in set) return s;
            return "";
        }
    }
}
