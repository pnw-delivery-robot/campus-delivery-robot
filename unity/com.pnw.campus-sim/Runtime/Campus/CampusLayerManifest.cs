// SPDX-License-Identifier: Apache-2.0
//
// The look layers' manifests (Campus/campus_<layer>_manifest.json, the contract in docs/unity/layers.md) as C#
// classes. One per layer: ground, buildings, props, landmarks. Each sits beside its GLB and says which of the truth
// layer's groups it hides and whose colliders it replaces, what collider and surface every node gets, and where the
// doors and their hinges are. The landmarks layer (tools/unity_look/landmarks.py, 16 Dec 2026) also names single
// nodes of the buildings and props layers it stands in for (replaces_nodes) and what moves (motions). The optional
// interiors layer (17 Dec 2026; written by a private generator, never in this repository: D-026, D-027) adds a
// storey per node and the earlier layers' materials that turn see-through (see_through_materials).
//
// Field names are the JSON keys letter for letter (JsonUtility has no rename attribute; Unity Manual 6000.3,
// "JSON serialization"). Keys a generator writes that are not here (props: e, n, u, yaw_deg, kind, colour,
// stalls, ...) are skipped by JsonUtility; fields here that a manifest lacks keep their default. "static" is a
// C# keyword, so its field is written @static: the field's name, and so the JSON key it reads, is "static".
//
// Checked against docs/unity/layers.md (10 Dec 2026) and the props generator's writer
// (tools/unity_look/props.py, "manifest"). Compiles in Unity since 10 Dec 2026 (log/LOG.md).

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

        /// <summary>Landmarks layer: the part (one file of tools/unity_look/landmark_parts/) that drew the node.</summary>
        public string part;

        /// <summary>Interiors layer: the storey the node belongs to (0 the ground floor, 1 the next, -1 a basement).</summary>
        public int storey;
    }

    /// <summary>Landmarks layer: one node of an earlier layer and the part that stands in for it.</summary>
    [Serializable]
    public sealed class CampusLayerReplacedByEntry
    {
        public string node;
        public string part;
    }

    /// <summary>
    /// Landmarks layer: something that moves (Runtime/Life/LandmarkMotion.cs). kind "swing" turns the node to and fro
    /// about an axis through its own origin, "spin" turns it round and round. The axis is in the campus frame
    /// (east, north, up); degrees is the swing's amplitude (or the spin's angle per period, 360 when 0); seconds is
    /// the period. when (optional): "always", "hour" (for ring_seconds from every full hour of the simulated clock,
    /// and on demand) or "demand". Left out, a node of category "bell" rings on the hour and anything else always moves.
    /// </summary>
    [Serializable]
    public sealed class CampusLayerMotionEntry
    {
        public const string KindSwing = "swing";
        public const string KindSpin = "spin";
        public const string WhenAlways = "always";
        public const string WhenHour = "hour";
        public const string WhenDemand = "demand";

        public string node;
        public string kind;
        public float axis_e;
        public float axis_n;
        public float axis_u;
        public float degrees;
        public float seconds;
        public string when;
        public float ring_seconds;
        public string note;

        public bool IsKnownKind
        {
            get { return kind == KindSwing || kind == KindSpin; }
        }

        /// <summary>The axis in Unity's frame (X east, Y up, Z north), unit length; zero when the manifest gives none.</summary>
        public Vector3 AxisUnity
        {
            get
            {
                Vector3 axis = CampusFrame.ToUnity(axis_e, axis_n, axis_u);
                return axis.sqrMagnitude > 1e-12f ? axis.normalized : Vector3.zero;
            }
        }
    }

    /// <summary>Landmarks layer: where a group of sizes came from and how sure it is (measured, stated, seen, guess).</summary>
    [Serializable]
    public sealed class CampusLayerNoteEntry
    {
        public string part;
        public string what;
        public string source;
        public string confidence;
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
        public const string Landmarks = "landmarks";

        /// <summary>The optional fifth layer: what is inside the buildings. Built privately from Purdue's facilities
        /// floor plans (D-026, D-027) and never in this repository; loaded when its files are in Campus/. Its absence
        /// is normal: no warning, no error, nothing else changes.</summary>
        public const string Interiors = "interiors";

        /// <summary>The layers in the order the scene builder loads them. Landmarks after the first three: it stands in
        /// for single nodes of the layers before it. Interiors last: it may stand in for nodes too, and makes the
        /// earlier layers' glass see-through (see_through_materials).</summary>
        public static readonly string[] KnownLayers = { Ground, Buildings, Props, Landmarks, Interiors };

        /// <summary>True for a layer whose absence is normal in a public build (no warning when it is missing).</summary>
        public static bool IsOptional(string layerName)
        {
            return layerName == Interiors;
        }

        /// <summary>The interiors layer's node categories (docs/unity/layers.md, "interiors").</summary>
        public static readonly string[] InteriorCategories =
        {
            "interior_wall", "interior_glass", "interior_door", "floor_slab", "ceiling", "stair", "column", "furniture", "light_fixture",
        };

        public const string CategoryInteriorDoor = "interior_door";
        public const string CategoryLightFixture = "light_fixture";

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

        /// <summary>Landmarks layer: nodes of the buildings and props layers this layer stands in for. The loader
        /// hides each and removes its colliders; a door whose leaf is among them gets no DoorController.</summary>
        public string[] replaces_nodes;

        /// <summary>Landmarks layer: the same nodes, each with the part that replaces it.</summary>
        public CampusLayerReplacedByEntry[] replaced_by;

        /// <summary>Landmarks layer: what moves.</summary>
        public CampusLayerMotionEntry[] motions;

        /// <summary>Landmarks layer: the parts built into the file.</summary>
        public string[] parts;

        /// <summary>Interiors layer: names of materials of the buildings and landmarks layers (glass_dark, glass, ...)
        /// that become see-through glass when the interiors are loaded, so the rooms can be seen from outside.</summary>
        public string[] see_through_materials;

        /// <summary>Interiors layer: every building outline the rooms fill. One building may cover two outlines (Gyte and
        /// its annex) while its nodes carry one building_id. Absent in older files: the nodes' building_ids alone.</summary>
        public string[] furnishes;

        // "notes" is not read here: the landmarks layer writes a list of objects under that key (part, what, source,
        // confidence) and the ground layer a list of plain strings, and JsonUtility has one type per field.
        // CampusLayerNotes.FromJson reads the landmarks layer's when someone wants them.

        public int MotionCount
        {
            get { return motions == null ? 0 : motions.Length; }
        }

        public int ReplacedNodeCount
        {
            get { return replaces_nodes == null ? 0 : replaces_nodes.Length; }
        }

        /// <summary>True when this layer stands in for the node of that name.</summary>
        public bool Replaces(string nodeName)
        {
            if (replaces_nodes == null || nodeName == null) return false;
            for (int i = 0; i < replaces_nodes.Length; i++)
            {
                if (replaces_nodes[i] == nodeName) return true;
            }

            return false;
        }

        /// <summary>True when this layer stands in for any leaf of the door (the door then gets no DoorController).</summary>
        public bool ReplacesDoor(CampusLayerDoorEntry door)
        {
            if (door == null || door.leaf_nodes == null) return false;
            for (int i = 0; i < door.leaf_nodes.Length; i++)
            {
                if (Replaces(door.leaf_nodes[i])) return true;
            }

            return false;
        }

        public int NodeCount
        {
            get { return nodes == null ? 0 : nodes.Length; }
        }

        public int DoorCount
        {
            get { return doors == null ? 0 : doors.Length; }
        }

        /// <summary>The GLB's file name for a layer: campus_ground.glb, campus_buildings.glb, campus_props.glb, campus_landmarks.glb.</summary>
        public static string GlbFileName(string layerName)
        {
            return "campus_" + layerName + ".glb";
        }

        /// <summary>The manifest's file name for a layer: campus_ground_manifest.json, ...</summary>
        public static string ManifestFileName(string layerName)
        {
            return "campus_" + layerName + "_manifest.json";
        }

        /// <summary>The layer's root node: Campus plus the name with a capital (CampusGround, CampusBuildings, CampusProps,
        /// CampusLandmarks, CampusInteriors).</summary>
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

            if (replaces_nodes != null)
            {
                for (int i = 0; i < replaces_nodes.Length; i++)
                {
                    if (string.IsNullOrEmpty(replaces_nodes[i]))
                    {
                        return "replaces_nodes[" + i + "] is empty";
                    }
                }
            }

            if (motions != null)
            {
                for (int i = 0; i < motions.Length; i++)
                {
                    CampusLayerMotionEntry m = motions[i];
                    if (m == null || string.IsNullOrEmpty(m.node))
                    {
                        return "motions[" + i + "] names no node";
                    }

                    if (!m.IsKnownKind)
                    {
                        return "motion of \"" + m.node + "\" has kind \"" + m.kind + "\"; the contract knows swing and spin";
                    }

                    if (!(m.seconds > 0f))
                    {
                        return "motion of \"" + m.node + "\" has a period of " + m.seconds + " s; it must be above zero";
                    }

                    if (m.AxisUnity == Vector3.zero)
                    {
                        return "motion of \"" + m.node + "\" has no axis (axis_e, axis_n, axis_u are all zero)";
                    }

                    if (FindNode(m.node) == null)
                    {
                        return "motion names \"" + m.node + "\", which is not among this layer's nodes";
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

    /// <summary>The landmarks layer's "notes": read apart from the manifest because the ground layer uses the same
    /// key for a list of plain strings.</summary>
    [Serializable]
    public sealed class CampusLayerNotes
    {
        public CampusLayerNoteEntry[] notes;

        /// <summary>The notes of a landmarks manifest; an empty list when it has none or they are plain strings.</summary>
        public static CampusLayerNoteEntry[] FromJson(string json)
        {
            if (string.IsNullOrEmpty(json)) return new CampusLayerNoteEntry[0];
            try
            {
                CampusLayerNotes read = JsonUtility.FromJson<CampusLayerNotes>(json);
                return read != null && read.notes != null ? read.notes : new CampusLayerNoteEntry[0];
            }
            catch (Exception)
            {
                return new CampusLayerNoteEntry[0];
            }
        }
    }
}
