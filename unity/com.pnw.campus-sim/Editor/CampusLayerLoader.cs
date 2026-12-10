// SPDX-License-Identifier: Apache-2.0
//
// Step 6 of PNW > Build Campus Scene: the look layers (docs/unity/layers.md). For each of ground, buildings and
// props, in that order, when both its GLB and its manifest are in Campus/:
//   1. instantiates the GLB beside the truth layer, at the truth root's pose (identity with glTFast);
//   2. checks its anchor_origin sits on the truth layer's within 1 mm (the same frame, the same origin);
//   3. turns off any Animator or Animation glTFast added (a layer with animations imports with them; the doors
//      are opened by DoorController instead);
//   4. for every manifest node: a CampusSurface (with the layer and the building id), the renderer on or off, the
//      collider the manifest asks for (mesh, convex, box fitted to the node's meshes, or none), the physic
//      material of its surface kind, and the static flags when "static" is true (never for door leaves);
//   5. turns off the truth layer's renderers in every group of hides_render_groups;
//   6. removes the truth layer's colliders in every group of replaces_collider_groups.
// A layer that is missing (no GLB and no manifest) changes nothing: the truth layer stands. A layer that is half
// there or broken is skipped with an error in the Console, and the truth layer stands for it too.
//
// What glTFast does with a layer GLB (com.unity.cloud.gltfast at fdb5805, after 6.19.0): Editor/Scripts/
// GltfImporter.cs imports with AnimationMethod.Mecanim at design time; ImportScene makes the scene's single root
// node the main object when the file has no animation, and the scene object (with that node as its child and an
// Animator from GameObjectInstantiator.AddAnimation) when it has. So the layer's root node is looked for by name.
// Run in Unity 6000.3.30f1 (10 Dec 2026): the main object of a GLB with no animation carries the file's name
// (campus_ground), not the node's (CampusGround), so the loader takes it as the root and renames it.
//
// NEVER RUN IN UNITY. Unity API checked in UnityCsReference 6000.3.30f1: Modules/AssetDatabase/Editor/ScriptBindings/
// AssetDatabase.bindings.cs LoadAssetAtPath<T>; Modules/Physics/ScriptBindings MeshCollider (sharedMesh, convex),
// BoxCollider (center, size), Collider (isTrigger, enabled, sharedMaterial); Runtime/Export/Graphics/Mesh.cs bounds;
// Editor/Mono/GameObjectUtility.bindings.cs SetStaticEditorFlags; Runtime/Export/Scripting/UnityEngineObject.bindings.cs
// Instantiate, DestroyImmediate.

using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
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
                CampusLayerResult result = LoadOne(CampusLayerManifest.KnownLayers[i], truthRoot, truthNames, materials);
                results.Add(result);
                if (!result.present)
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
            Dictionary<CampusSurfaceKind, PhysicsMaterial> materials)
        {
            CampusLayerResult result = new CampusLayerResult();
            result.layer = layer;

            string problem;
            result.manifest = TryLoadManifest(layer, out result.present, out problem);
            if (!result.present)
            {
                return result;
            }

            if (result.manifest == null)
            {
                result.problem = problem;
                return result;
            }

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(GlbPath(layer));
            if (prefab == null)
            {
                result.problem = GlbPath(layer) + " did not import as a model (select it and read glTFast's messages in its Inspector)";
                return result;
            }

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
                result.problem = GlbPath(layer) + " has no node named " + rootName + " (docs/unity/layers.md: one root node per layer)";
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
                    + layer + "_ / bldg_ / props_ / ground_)");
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

            result.loaded = true;
            return result;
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
