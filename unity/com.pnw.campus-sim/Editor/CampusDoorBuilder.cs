// SPDX-License-Identifier: Apache-2.0
//
// Step 7 of PNW > Build Campus Scene: one DoorController per door of the buildings layer's manifest.
//
// For each door: finds its leaf nodes; takes each leaf's hinge from hinge_l / hinge_r (the leaf's own origin
// when the manifest gives none) and warns when a leaf's origin is more than 1 cm from its hinge (the contract
// makes the origin the hinge); works out the wall's direction from the two hinges (or, for one leaf, from the
// hinge to the leaf's middle) and which side of the wall is outside: the door's own normal_e / normal_n when the
// manifest gives them (tools/unity_look/buildings.py does), else from the building's footprint in
// campus_manifest.json (a point 1 m to one side inside the footprint and not in a courtyard is indoors), falling
// back to the normal of the nearest door the truth layer cut, within 5 m; then which way each leaf turns to swing
// "out" (or "up") or "in"; and puts a trigger box across the opening reaching TriggerDepth metres out of the wall and in.
// Each leaf gets a kinematic Rigidbody so its collider moves with it, and loses its static flags.
// The optional interiors layer's doors (17 Dec 2026) are built the same way, under that layer: an interior door
// has no outside, so its swing side is the manifest's normal_e / normal_n when given, else the side the leaf's
// hinge order gives, without a warning. The walk-around camera opens them as it opens the entrances.
//
// Runs in Unity 6000.3.30f1 since 10 Dec 2026 (log/LOG.md). Unity API checked in UnityCsReference 6000.3.30f1: Modules/Physics/ScriptBindings/
// BoxCollider.bindings.cs (center, size), Collider.bindings.cs (isTrigger), Rigidbody.bindings.cs (isKinematic,
// useGravity); Editor/Mono/GameObjectUtility.bindings.cs (SetStaticEditorFlags).

using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Pnw.CampusSim.Editor
{
    public static class CampusDoorBuilder
    {
        public const string DoorsGroupName = "Doors";

        /// <summary>The trigger reaches this far out of the wall and this far in, metres.</summary>
        public const float TriggerDepth = 1.5f;

        /// <summary>The trigger is this much wider than the opening on each side, metres.</summary>
        public const float TriggerSideMargin = 0.3f;

        /// <summary>A leaf's origin may be this far from the manifest's hinge, metres (the layers' 0.01 m rule).</summary>
        public const float HingeTolerance = 0.01f;

        public sealed class DoorStats
        {
            public int doors;
            public int leaves;
            public int hingeMismatches;
            public int sideFromManifest;
            public int sideFromFootprint;
            public int sideFromTruthDoor;
            public int sideGuessed;

            /// <summary>Doors left out because the landmarks layer stands in for their leaves (replaces_nodes).</summary>
            public int replacedByLandmark;

            /// <summary>Interior doors with no normal in the manifest: they swing to the side their hinges give.</summary>
            public int interiorAsDrawn;
            public List<string> warnings = new List<string>();
        }

        public static DoorStats Build(CampusLayerResult buildings, CampusManifest truth)
        {
            return Build(buildings, truth, false);
        }

        /// <summary>The doors of one layer's manifest: the buildings layer's entrances, or (interior true) the
        /// interiors layer's doors.</summary>
        public static DoorStats Build(CampusLayerResult buildings, CampusManifest truth, bool interior)
        {
            DoorStats stats = new DoorStats();
            if (buildings == null || !buildings.loaded || buildings.manifest == null || buildings.manifest.DoorCount == 0)
            {
                return stats;
            }

            Transform group = new GameObject(DoorsGroupName).transform;
            group.SetParent(buildings.instance.transform, false);

            CampusLayerDoorEntry[] doors = buildings.manifest.doors;
            for (int d = 0; d < doors.Length; d++)
            {
                CampusLayerDoorEntry door = doors[d];
                bool replaced = false;
                for (int i = 0; i < door.LeafCount && !replaced; i++)
                {
                    replaced = buildings.replaced.Contains(door.leaf_nodes[i]);
                }

                if (replaced)
                {
                    // A landmark stands in for this building: its doors are the landmark's shut panes.
                    stats.replacedByLandmark++;
                    continue;
                }

                List<Transform> leaves = new List<Transform>();
                List<Vector3> hinges = new List<Vector3>();
                for (int i = 0; i < door.LeafCount; i++)
                {
                    Transform leaf = buildings.Find(door.leaf_nodes[i]);
                    if (leaf == null)
                    {
                        stats.warnings.Add(door.id + ": leaf \"" + door.leaf_nodes[i] + "\" is not in the GLB");
                        continue;
                    }

                    CampusPoint3 h;
                    Vector3 hinge = door.TryGetHinge(i, out h)
                        ? buildings.instance.transform.TransformPoint(h.ToUnity())
                        : leaf.position;
                    float off = Vector3.Distance(leaf.position, hinge);
                    if (off > HingeTolerance)
                    {
                        stats.hingeMismatches++;
                        stats.warnings.Add(door.id + ": leaf \"" + leaf.name + "\" has its origin " + off.ToString("F3")
                            + " m from the manifest's hinge; it turns about its origin");
                    }

                    leaves.Add(leaf);
                    hinges.Add(hinge);
                }

                if (leaves.Count == 0)
                {
                    continue;
                }

                // The wall's direction and the opening's middle.
                Vector3 along;
                Vector3 middle;
                float width = door.width_m;
                if (hinges.Count >= 2)
                {
                    along = Flat(hinges[1] - hinges[0]);
                    middle = 0.5f * (hinges[0] + hinges[1]);
                    if (width <= 0f) width = Flat(hinges[1] - hinges[0]).magnitude;
                }
                else
                {
                    Vector3 centre = LeafCentre(leaves[0]);
                    along = Flat(centre - hinges[0]);
                    if (width <= 0f) width = 2f * along.magnitude;
                    middle = hinges[0] + (along.sqrMagnitude > 1e-6f ? along.normalized : Vector3.right) * (0.5f * width);
                }

                if (along.sqrMagnitude < 1e-6f)
                {
                    stats.warnings.Add(door.id + ": its hinges and leaves give no wall direction; east-west assumed");
                    along = Vector3.right;
                }

                along.Normalize();
                Vector3 normal = Vector3.Cross(Vector3.up, along);   // one of the two sides; which is outside comes next

                int how;
                Vector3 outward;
                if (interior && !door.HasNormal)
                {
                    how = 4;
                    outward = normal;
                }
                else
                {
                    outward = Outward(door, middle, normal, truth, buildings.instance.transform, out how);
                }

                if (how == 4) stats.interiorAsDrawn++;
                else if (how == 3) stats.sideFromManifest++;
                else if (how == 0) stats.sideFromFootprint++;
                else if (how == 1) stats.sideFromTruthDoor++;
                else
                {
                    stats.sideGuessed++;
                    stats.warnings.Add(door.id + ": could not tell inside from outside (building \"" + door.building_id
                        + "\" footprint and the truth layer's doors gave no answer); it may swing the wrong way");
                }

                Vector3 swingTowards = door.SwingsIn ? -outward : outward;
                float[] signs = new float[leaves.Count];
                for (int i = 0; i < leaves.Count; i++)
                {
                    signs[i] = DoorController.OpenSignFor(hinges[i], LeafCentre(leaves[i]), leaves[i].up, swingTowards);
                    PrepareLeaf(leaves[i]);
                }

                // The opening's bottom: the lowest point of the leaves (an overhead door hangs from a hinge at its head).
                Bounds leafBox;
                bool hasBox = LeafBounds(leaves, out leafBox);
                float baseY = hasBox ? leafBox.min.y : hinges[0].y;
                float height = door.height_m > 0f ? door.height_m : (hasBox ? leafBox.size.y : 2.1f);

                GameObject holder = new GameObject("Door " + door.id);
                holder.transform.SetParent(group, true);
                holder.transform.SetPositionAndRotation(new Vector3(middle.x, baseY + 0.5f * height, middle.z),
                    Quaternion.LookRotation(outward, Vector3.up));
                BoxCollider zone = holder.AddComponent<BoxCollider>();
                zone.isTrigger = true;
                zone.center = Vector3.zero;
                zone.size = new Vector3(width + 2f * TriggerSideMargin, height + 1f, 2f * TriggerDepth);

                DoorController controller = holder.AddComponent<DoorController>();
                controller.Configure(door.id, door.building_id, door.source, door.approximate, leaves.ToArray(), signs, hinges.ToArray(),
                    door.open_deg, buildings.manifest.OpenSecondsFor(door.id));

                stats.doors++;
                stats.leaves += leaves.Count;
            }

            return stats;
        }

        static Vector3 Flat(Vector3 v)
        {
            v.y = 0f;
            return v;
        }

        /// <summary>The world box around every leaf's renderers. False when none has one.</summary>
        static bool LeafBounds(List<Transform> leaves, out Bounds box)
        {
            box = new Bounds();
            bool any = false;
            for (int l = 0; l < leaves.Count; l++)
            {
                Renderer[] renderers = leaves[l].GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    if (any) box.Encapsulate(renderers[i].bounds);
                    else
                    {
                        box = renderers[i].bounds;
                        any = true;
                    }
                }
            }

            return any;
        }

        /// <summary>The middle of a leaf's meshes in world space (its origin when it has none).</summary>
        public static Vector3 LeafCentre(Transform leaf)
        {
            Renderer[] renderers = leaf.GetComponentsInChildren<Renderer>(true);
            bool any = false;
            Bounds box = new Bounds(leaf.position, Vector3.zero);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (any) box.Encapsulate(renderers[i].bounds);
                else
                {
                    box = renderers[i].bounds;
                    any = true;
                }
            }

            return any ? box.center : leaf.position;
        }

        /// <summary>A moving leaf: kinematic body, no static flags anywhere under it.</summary>
        static void PrepareLeaf(Transform leaf)
        {
            Rigidbody body = leaf.GetComponent<Rigidbody>();
            if (body == null) body = leaf.gameObject.AddComponent<Rigidbody>();
            body.isKinematic = true;
            body.useGravity = false;

            Transform[] all = leaf.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                GameObjectUtility.SetStaticEditorFlags(all[i].gameObject, 0);
            }
        }

        /// <summary>
        /// Which way is out of the building: how = 3 from the door's own normal_e / normal_n, 0 from the footprint,
        /// 1 from the nearest truth door, 2 guessed (normal as given).
        /// </summary>
        static Vector3 Outward(CampusLayerDoorEntry door, Vector3 middle, Vector3 normal, CampusManifest truth, Transform layerRoot, out int how)
        {
            if (door.HasNormal)
            {
                how = 3;
                Vector3 given = layerRoot.TransformDirection(CampusFrame.ToUnity(door.normal_e, door.normal_n));
                return Vector3.Dot(given, normal) >= 0f ? normal : -normal;
            }

            how = 2;
            Vector3 local = layerRoot.InverseTransformPoint(middle);
            Vector3 localNormal = layerRoot.InverseTransformDirection(normal);
            CampusBuildingEntry building = FindBuilding(truth, door.building_id);
            if (building != null && building.footprint != null && building.footprint.Length >= 3)
            {
                bool plusInside = Indoors(building, local.x + localNormal.x, local.z + localNormal.z);
                bool minusInside = Indoors(building, local.x - localNormal.x, local.z - localNormal.z);
                if (plusInside != minusInside)
                {
                    how = 0;
                    return plusInside ? -normal : normal;
                }
            }

            CampusDoorEntry nearest = null;
            float best = 5f;
            if (truth != null && truth.buildings != null)
            {
                for (int b = 0; b < truth.buildings.Length; b++)
                {
                    CampusDoorEntry[] cut = truth.buildings[b].doors;
                    if (cut == null) continue;
                    for (int i = 0; i < cut.Length; i++)
                    {
                        float distance = new Vector2(cut[i].e - local.x, cut[i].n - local.z).magnitude;
                        if (distance < best)
                        {
                            best = distance;
                            nearest = cut[i];
                        }
                    }
                }
            }

            if (nearest != null && (nearest.normal_e != 0f || nearest.normal_n != 0f))
            {
                how = 1;
                Vector3 truthOut = layerRoot.TransformDirection(CampusFrame.ToUnity(nearest.normal_e, nearest.normal_n));
                return Vector3.Dot(truthOut, normal) >= 0f ? normal : -normal;
            }

            return normal;
        }

        static CampusBuildingEntry FindBuilding(CampusManifest truth, string id)
        {
            if (truth == null || truth.buildings == null || string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < truth.buildings.Length; i++)
            {
                if (truth.buildings[i] != null && truth.buildings[i].id == id) return truth.buildings[i];
            }

            return null;
        }

        /// <summary>Inside the footprint and not in a courtyard.</summary>
        public static bool Indoors(CampusBuildingEntry building, float e, float n)
        {
            if (!Inside(building.footprint, e, n)) return false;
            if (building.courtyards != null)
            {
                for (int i = 0; i < building.courtyards.Length; i++)
                {
                    if (building.courtyards[i] != null && Inside(building.courtyards[i].outline, e, n)) return false;
                }
            }

            return true;
        }

        /// <summary>Even-odd point in polygon on the ground plan.</summary>
        public static bool Inside(CampusPoint2[] ring, float e, float n)
        {
            if (ring == null || ring.Length < 3) return false;
            bool inside = false;
            for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
            {
                bool crosses = (ring[i].n > n) != (ring[j].n > n);
                if (crosses && e < (ring[j].e - ring[i].e) * (n - ring[i].n) / (ring[j].n - ring[i].n) + ring[i].e)
                {
                    inside = !inside;
                }
            }

            return inside;
        }
    }
}
