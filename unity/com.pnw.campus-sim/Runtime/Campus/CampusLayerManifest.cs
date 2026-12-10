// SPDX-License-Identifier: Apache-2.0
//
// The look layers' manifests (Campus/campus_<layer>_manifest.json, the contract in docs/unity/layers.md) as C#
// classes. One per layer: ground, buildings, props. Each sits beside its GLB and says which of the truth layer's
// groups it hides and whose colliders it replaces, what collider and surface every node gets, and where the
// doors and their hinges are.
//
// Field names are the JSON keys letter for letter (JsonUtility has no rename attribute; Unity Manual 6000.3,
// "JSON serialization"). Keys a generator writes that are not here (props: e, n, u, yaw_deg, kind, colour,
// stalls, ...) are skipped by JsonUtility; fields here that a manifest lacks keep their default. "static" is a
// C# keyword, so its field is written @static: the field's name, and so the JSON key it reads, is "static".
//
// Checked against docs/unity/layers.md (10 Dec 2026) and the props generator's writer
// (tools/unity_look/props.py, "manifest"). NEVER COMPILED IN UNITY: see docs/unity/life.md.

using System;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>One mesh node of a layer GLB and what the scene builder does with it.</summary>
    [Serializable]
    public sealed class CampusLayerNodeEntry
    {
        /// <summary>The glTF node name, unique across all layers (prefixed ground_, bldg_, props_).</summary>
        public string name;

        public string category;
        public bool render;

        /// <summary>none, mesh, convex or box (<see cref="CampusLayerManifest"/> constants).</summary>
        public string collider;

        /// <summary>walk, lawn, road, curb, building, structure, furniture, tree, door, vehicle or none.</summary>
        public string surface;

        /// <summary>The JSON key "static": true for everything that never moves. Door leaves are false.</summary>
        public bool @static;

        public string building_id;
        public bool approximate;
        public string source;
    }

    /// <summary>A door of the buildings layer: its leaves, their hinges and how far they open.</summary>
    [Serializable]
    public sealed class CampusLayerDoorEntry
    {
        public string id;
        public string building_id;

        /// <summary>One or two leaf nodes. Each leaf's local origin is its hinge; it opens by turning about its local up.</summary>
        public string[] leaf_nodes;

        /// <summary>Hinge of the left leaf in the campus frame (metres east, north, up).</summary>
        public CampusPoint3 hinge_l;

        /// <summary>Hinge of the right leaf; all zero when the door has one leaf.</summary>
        public CampusPoint3 hinge_r;

        public float open_deg;

        /// <summary>"out" (the leaves swing to the outside of the building), "in", or "up" (an overhead door that
        /// tilts up and out about its head; tools/unity_look/buildings.py). Anything but "in" opens outwards.</summary>
        public string swing;

        public float width_m;
        public float height_m;
        public bool approximate;
        public string source;

        /// <summary>The wall's outward normal on the ground plan. Not in the contract's example, but written by
        /// tools/unity_look/buildings.py; both zero when a manifest does not give it.</summary>
        public float normal_e;
        public float normal_n;

        /// <summary>True when the manifest gives the wall's outward normal.</summary>
        public bool HasNormal
        {
            get { return normal_e != 0f || normal_n != 0f; }
        }

        public int LeafCount
        {
            get { return leaf_nodes == null ? 0 : leaf_nodes.Length; }
        }

        /// <summary>True when the door swings to the inside of the building.</summary>
        public bool SwingsIn
        {
            get { return string.Equals(swing, "in", StringComparison.OrdinalIgnoreCase); }
        }

        /// <summary>
        /// The manifest's hinge for one leaf: "_r" at the end of the leaf's name takes hinge_r, "_l" hinge_l, any
        /// other name goes by its place in leaf_nodes (first left, second right). False when that hinge is not
        /// given (all three numbers zero: the campus origin lies inside the Student Union, so no door hangs there).
        /// </summary>
        public bool TryGetHinge(int leafIndex, out CampusPoint3 hinge)
        {
            hinge = default(CampusPoint3);
            if (leaf_nodes == null || leafIndex < 0 || leafIndex >= leaf_nodes.Length)
            {
                return false;
            }

            string leaf = leaf_nodes[leafIndex] ?? "";
            bool right;
            if (leaf.EndsWith("_r", StringComparison.Ordinal) || leaf.EndsWith("_right", StringComparison.Ordinal))
            {
                right = true;
            }
            else if (leaf.EndsWith("_l", StringComparison.Ordinal) || leaf.EndsWith("_left", StringComparison.Ordinal))
            {
                right = false;
            }
            else
            {
                right = leafIndex == 1;
            }

            hinge = right ? hinge_r : hinge_l;
            return hinge.e != 0f || hinge.n != 0f || hinge.u != 0f;
        }
    }

    [Serializable]
    public sealed class CampusLayerAnimationEntry
    {
        public string name;
        public float seconds;
        public string[] nodes;
    }

    [Serializable]
    public sealed class CampusLayerMaterialEntry
    {
        public string name;
        public string source;
    }

    /// <summary>campus_&lt;layer&gt;_manifest.json, schema 1 (docs/unity/layers.md).</summary>
    [Serializable]
    public sealed class CampusLayerManifest
    {
        public const int SupportedSchema = 1;

        public const string ColliderNone = "none";
        public const string ColliderMesh = "mesh";
        public const string ColliderConvex = "convex";
        public const string ColliderBox = "box";

        public const string Ground = "ground";
        public const string Buildings = "buildings";
        public const string Props = "props";

        /// <summary>The layers in the order the scene builder loads them.</summary>
        public static readonly string[] KnownLayers = { Ground, Buildings, Props };

        public int schema;
        public string layer;
        public string units;
        public string generator;
        public string generated;
        public string source_commit;
        public bool simulation_only;
        public string[] hides_render_groups;
        public string[] replaces_collider_groups;
        public CampusLayerNodeEntry[] nodes;
        public CampusLayerDoorEntry[] doors;
        public CampusLayerAnimationEntry[] animations;
        public CampusLayerMaterialEntry[] materials;

        public int NodeCount
        {
            get { return nodes == null ? 0 : nodes.Length; }
        }

        public int DoorCount
        {
            get { return doors == null ? 0 : doors.Length; }
        }

        /// <summary>The GLB's file name for a layer: campus_ground.glb, campus_buildings.glb, campus_props.glb.</summary>
        public static string GlbFileName(string layerName)
        {
            return "campus_" + layerName + ".glb";
        }

        /// <summary>The manifest's file name for a layer: campus_ground_manifest.json, ...</summary>
        public static string ManifestFileName(string layerName)
        {
            return "campus_" + layerName + "_manifest.json";
        }

        /// <summary>The layer's root node: Campus plus the name with a capital (CampusGround, CampusBuildings, CampusProps).</summary>
        public static string RootNodeName(string layerName)
        {
            if (string.IsNullOrEmpty(layerName))
            {
                return "Campus";
            }

            return "Campus" + char.ToUpperInvariant(layerName[0]) + layerName.Substring(1);
        }

        /// <summary>True for the four collider words of the contract.</summary>
        public static bool IsKnownCollider(string collider)
        {
            return collider == ColliderNone || collider == ColliderMesh || collider == ColliderConvex || collider == ColliderBox;
        }

        /// <summary>
        /// Parses one layer manifest. Returns null and a reason when it is not a schema 1 manifest in metres for
        /// the expected layer, or a node has no name or an unknown collider word.
        /// </summary>
        public static CampusLayerManifest FromJson(string json, string expectedLayer, out string error)
        {
            error = null;
            if (string.IsNullOrEmpty(json))
            {
                error = "the manifest text is empty";
                return null;
            }

            CampusLayerManifest manifest;
            try
            {
                // UnityCsReference 6000.3 Modules/JSONSerialize/Public/JsonUtility.bindings.cs: FromJson<T>(string).
                manifest = JsonUtility.FromJson<CampusLayerManifest>(json);
            }
            catch (Exception e)
            {
                error = "the manifest is not valid JSON: " + e.Message;
                return null;
            }

            if (manifest == null)
            {
                error = "the manifest parsed to nothing";
                return null;
            }

            error = manifest.FindProblem(expectedLayer);
            return error == null ? manifest : null;
        }

        /// <summary>The first reason this manifest cannot be used, or null.</summary>
        public string FindProblem(string expectedLayer)
        {
            if (schema != SupportedSchema)
            {
                return "schema is " + schema + ", this code reads schema " + SupportedSchema;
            }

            if (units != CampusManifest.MetresUnit)
            {
                return "units is \"" + units + "\", expected \"" + CampusManifest.MetresUnit + "\"";
            }

            if (!string.IsNullOrEmpty(expectedLayer) && layer != expectedLayer)
            {
                return "layer is \"" + layer + "\", expected \"" + expectedLayer + "\"";
            }

            if (nodes == null || nodes.Length == 0)
            {
                return "the manifest lists no nodes";
            }

            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] == null || string.IsNullOrEmpty(nodes[i].name))
                {
                    return "nodes[" + i + "] has no name";
                }

                if (!IsKnownCollider(nodes[i].collider))
                {
                    return "node \"" + nodes[i].name + "\" has collider \"" + nodes[i].collider + "\"; the contract knows none, mesh, convex and box";
                }
            }

            if (doors != null)
            {
                for (int i = 0; i < doors.Length; i++)
                {
                    if (doors[i] == null || string.IsNullOrEmpty(doors[i].id) || doors[i].LeafCount == 0)
                    {
                        return "doors[" + i + "] has no id or no leaf_nodes";
                    }
                }
            }

            return null;
        }

        /// <summary>The node entry with this name, or null.</summary>
        public CampusLayerNodeEntry FindNode(string nodeName)
        {
            if (nodes == null)
            {
                return null;
            }

            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] != null && nodes[i].name == nodeName)
                {
                    return nodes[i];
                }
            }

            return null;
        }

        /// <summary>
        /// How long the layer's own opening animation for a door takes (the animation whose name contains the
        /// door's id), or 0 when it has none.
        /// </summary>
        public float OpenSecondsFor(string doorId)
        {
            if (animations == null || string.IsNullOrEmpty(doorId))
            {
                return 0f;
            }

            for (int i = 0; i < animations.Length; i++)
            {
                CampusLayerAnimationEntry a = animations[i];
                if (a != null && !string.IsNullOrEmpty(a.name) && a.name.IndexOf(doorId, StringComparison.Ordinal) >= 0 && a.seconds > 0f)
                {
                    return a.seconds;
                }
            }

            return 0f;
        }
    }
}
