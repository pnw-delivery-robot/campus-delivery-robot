// SPDX-License-Identifier: Apache-2.0
//
// The campus manifest (Campus/campus_manifest.json, written by tools/unity_export.py) as C# classes,
// and the one place where campus east/north/up becomes a Unity position.
//
// Field names are the JSON keys, letter for letter. JsonUtility matches by name and has no rename
// attribute, so the snake_case here is on purpose: do not "fix" it. Keys the manifest has and these
// classes do not are skipped by JsonUtility; fields these classes have and the manifest lacks keep
// their default (0, false, null). Both rules: Unity Manual 6000.3, "JSON serialization".
//
// Checked against the manifest the exporter wrote on 10 Dec 2026 (schema 1, 112 nodes, 17 buildings,
// source commit 279700c). NEVER COMPILED IN UNITY: see docs/unity/campus-import.md.

using System;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>
    /// Conversion between the campus frame (east, north, up in metres; the frame of
    /// tools/gen_campus.py with a height added) and Unity world space.
    /// </summary>
    /// <remarks>
    /// Unity is left-handed with Y up. The built scene has X = east, Y = up, Z = north and the campus
    /// origin at the world origin, so the conversion is a reordering with no sign change and no scale.
    /// The sign change happens once, on import: the exporter writes glTF X = minus east, and glTFast
    /// negates glTF X (com.unity.cloud.gltfast Runtime/Scripts/NodeExtension.cs for node translations,
    /// Runtime/Scripts/Jobs.cs ConvertVector3FloatToFloatInterleavedJob for vertices).
    /// <c>PNW &gt; Build Campus Scene</c> asserts that the scene really is laid out this way (see
    /// <see cref="CampusAnchors"/>); these functions assume it.
    /// </remarks>
    public static class CampusFrame
    {
        /// <summary>Campus (east, north, up) in metres to a Unity world position.</summary>
        public static Vector3 ToUnity(float east, float north, float up)
        {
            return new Vector3(east, up, north);
        }

        /// <summary>Campus (east, north) at height zero to a Unity world position.</summary>
        public static Vector3 ToUnity(float east, float north)
        {
            return new Vector3(east, 0f, north);
        }

        /// <summary>Unity world position to campus (east, north, up) in metres.</summary>
        public static void FromUnity(Vector3 unity, out float east, out float north, out float up)
        {
            east = unity.x;
            north = unity.z;
            up = unity.y;
        }

        /// <summary>
        /// A campus heading to the Unity yaw (degrees about +Y) that faces the same way.
        /// </summary>
        /// <param name="campusYawRadians">
        /// Heading as ROS and the route tools give it: radians, 0 = east, counter-clockwise seen
        /// from above (so pi/2 = north).
        /// </param>
        /// <returns>
        /// Unity yaw in degrees: 0 = north (+Z), clockwise seen from above (so 90 = east, +X). Use it
        /// as <c>Quaternion.Euler(0, yaw, 0)</c>.
        /// </returns>
        public static float YawToUnityDegrees(float campusYawRadians)
        {
            return Mathf.Repeat(90f - campusYawRadians * Mathf.Rad2Deg, 360f);
        }

        /// <summary>Inverse of <see cref="YawToUnityDegrees"/>; the result is in (-pi, pi].</summary>
        public static float YawFromUnityDegrees(float unityYawDegrees)
        {
            float degrees = Mathf.DeltaAngle(0f, 90f - unityYawDegrees);
            return degrees * Mathf.Deg2Rad;
        }
    }

    /// <summary>A point on the ground plan: metres east and north of the campus origin.</summary>
    [Serializable]
    public struct CampusPoint2
    {
        public float e;
        public float n;

        public Vector3 ToUnity(float up)
        {
            return CampusFrame.ToUnity(e, n, up);
        }
    }

    /// <summary>A point in the campus frame: metres east, north and up.</summary>
    [Serializable]
    public struct CampusPoint3
    {
        public float e;
        public float n;
        public float u;

        public Vector3 ToUnity()
        {
            return CampusFrame.ToUnity(e, n, u);
        }
    }

    [Serializable]
    public sealed class CampusOrigin
    {
        public double lat;
        public double lon;
        public string note;
    }

    /// <summary>The manifest's "frame": the three frames in words, as the exporter states them.</summary>
    [Serializable]
    public sealed class CampusFrameInfo
    {
        /// <summary>"e east, n north, u up, metres".</summary>
        public string campus;

        /// <summary>"X = -e, Y = u, Z = n (right-handed)".</summary>
        public string gltf;

        /// <summary>"X = e, Y = u, Z = n (left-handed: the importer negates X)".</summary>
        public string unity_after_gltf_import;
    }

    /// <summary>The manifest's "ground": the two flat levels of tools/campus_ground.py.</summary>
    [Serializable]
    public sealed class CampusGroundInfo
    {
        public float curb_height_m;

        /// <summary>Height of car surfaces (roads, car parks), metres.</summary>
        public float road_u;

        /// <summary>Height of lawns and walkways, one curb above the road, metres.</summary>
        public float raised_u;

        public string note;
    }

    /// <summary>One of the empty marker nodes that prove scale and orientation.</summary>
    [Serializable]
    public sealed class CampusAnchorEntry
    {
        public string name;
        public float e;
        public float n;
        public float u;

        public Vector3 ToUnity()
        {
            return CampusFrame.ToUnity(e, n, u);
        }
    }

    /// <summary>What the scene builder must do with one mesh node of campus.glb.</summary>
    [Serializable]
    public sealed class CampusNodeEntry
    {
        public const string ColliderMesh = "mesh";
        public const string ColliderNone = "none";

        /// <summary>The glTF node name; unique in the file.</summary>
        public string name;

        /// <summary>The group node it hangs under: Ground, Curbs, Trees, Buildings, Structures,
        /// Furniture or Collision (the exporter's GROUPS; Anchors holds no mesh).</summary>
        public string group;

        /// <summary>ground, route, curb, turf, trunk, crown, building_wall, building_roof,
        /// building_floor, building_detail, structure, furniture or collision.</summary>
        public string category;

        public bool render;

        /// <summary>"mesh" or "none".</summary>
        public string collider;

        /// <summary>walk, lawn, road, curb, building, structure, furniture, tree or none.</summary>
        public string surface;

        /// <summary>Triangles in the node's mesh as exported.</summary>
        public int triangles;
    }

    /// <summary>A door opening cut into a building's wall.</summary>
    [Serializable]
    public sealed class CampusDoorEntry
    {
        public string name;
        public float e;
        public float n;
        public float width_m;
        public float height_m;

        /// <summary>Height of the bottom of the opening, metres (the building's floor_u).</summary>
        public float sill_u;

        /// <summary>The wall's outward normal on the ground plan.</summary>
        public float normal_e;
        public float normal_n;

        public string kind;
        public string source;
    }

    /// <summary>A closed outline on the ground plan.</summary>
    [Serializable]
    public sealed class CampusOutlineEntry
    {
        public CampusPoint2[] outline;
    }

    /// <summary>
    /// Part of a building whose ground floor is open (a covered walkway): the upper storeys stand over
    /// it and a soffit slab closes them underneath, with its underside at ceiling_u.
    /// </summary>
    [Serializable]
    public sealed class CampusOpenGroundFloorEntry
    {
        public float clear_height_m;
        public float ceiling_u;
        public CampusPoint2[] outline;
    }

    /// <summary>
    /// A building as a hollow shell (tools/unity_export.py, "HOLLOW BUILDINGS"): walls wall_thickness_m
    /// thick on the inside of the outline, a roof slab roof_thickness_m thick with its top at roof_u, a
    /// floor slab from u = 0 up to floor_u, and nothing inside.
    /// </summary>
    [Serializable]
    public sealed class CampusBuildingEntry
    {
        public string id;
        public string sdf_model;
        public string name;

        /// <summary>Height of the building, metres. Buildings stand on u = 0, so this is also the
        /// height of the top of the roof.</summary>
        public float height_m;

        /// <summary>Height of the top of the roof slab, metres.</summary>
        public float roof_u;

        public float roof_thickness_m;

        /// <summary>The local ground under the building (median of the generator's level grid).</summary>
        public float ground_u;

        /// <summary>Height of the top of the floor slab, metres.</summary>
        public float floor_u;

        public float wall_thickness_m;
        public bool interior_empty;

        /// <summary>False where a clean inward offset of the outline failed and the walls are a union
        /// of overlapping prisms (still wall_thickness_m thick wherever there is room).</summary>
        public bool offset_clean;

        public float footprint_area_m2;

        /// <summary>Outer outline of the top storey.</summary>
        public CampusPoint2[] footprint;

        /// <summary>Holes through every storey.</summary>
        public CampusOutlineEntry[] courtyards;

        public CampusOpenGroundFloorEntry[] open_ground_floor;
        public CampusDoorEntry[] doors;
        public string wall_node;
        public string roof_node;
        public string floor_node;

        /// <summary>Solid things that stand outside the shell (columns, canopies); empty when none.</summary>
        public string detail_node;

        /// <summary>True where the outline itself is rough (Calumet Hall: about +/- 5 m).</summary>
        public bool approximate;

        /// <summary>Height of the top of the roof: roof_u, or height_m from a manifest without it.</summary>
        public float TopU
        {
            get { return roof_u > 0f ? roof_u : height_m; }
        }

        /// <summary>
        /// The axis-aligned box around the footprint. False when the footprint is missing or has
        /// fewer than three corners.
        /// </summary>
        public bool TryGetFootprintBounds(out float minE, out float maxE, out float minN, out float maxN)
        {
            minE = maxE = minN = maxN = 0f;
            if (footprint == null || footprint.Length < 3)
            {
                return false;
            }

            minE = maxE = footprint[0].e;
            minN = maxN = footprint[0].n;
            for (int i = 1; i < footprint.Length; i++)
            {
                minE = Mathf.Min(minE, footprint[i].e);
                maxE = Mathf.Max(maxE, footprint[i].e);
                minN = Mathf.Min(minN, footprint[i].n);
                maxN = Mathf.Max(maxN, footprint[i].n);
            }

            return true;
        }
    }

    [Serializable]
    public sealed class CampusRouteEntry
    {
        public string name;

        /// <summary>The route's length as the route tools report it, metres.</summary>
        public float length_m;

        /// <summary>The exporter's own sum of the waypoint segments on the ground plan, metres.</summary>
        public float length_from_waypoints_m;

        public CampusPoint3[] waypoints;

        public int WaypointCount
        {
            get { return waypoints == null ? 0 : waypoints.Length; }
        }

        /// <summary>Sum of the straight distances between consecutive waypoints, height included.</summary>
        public double ComputeLengthMetres()
        {
            return SumSegments(true);
        }

        /// <summary>The same sum on the ground plan (east and north only).</summary>
        public double ComputePlanLengthMetres()
        {
            return SumSegments(false);
        }

        double SumSegments(bool withHeight)
        {
            if (waypoints == null)
            {
                return 0.0;
            }

            double total = 0.0;
            for (int i = 1; i < waypoints.Length; i++)
            {
                double de = (double)waypoints[i].e - waypoints[i - 1].e;
                double dn = (double)waypoints[i].n - waypoints[i - 1].n;
                double du = withHeight ? (double)waypoints[i].u - waypoints[i - 1].u : 0.0;
                total += Math.Sqrt(de * de + dn * dn + du * du);
            }

            return total;
        }
    }

    /// <summary>campus_manifest.json, schema 1.</summary>
    [Serializable]
    public sealed class CampusManifest
    {
        public const int SupportedSchema = 1;
        public const string MetresUnit = "metres";

        public int schema;
        public string units;
        public string generated;
        public string generator;
        public string source_commit;

        /// <summary>Always true: nothing in the export is measured on site.</summary>
        public bool simulation_only;

        public CampusFrameInfo frame;
        public CampusOrigin origin;
        public CampusAnchorEntry[] anchors;
        public CampusNodeEntry[] nodes;
        public CampusBuildingEntry[] buildings;

        // The door bookkeeping keys (doors_policy, doors_not_cut, doors_without_position, entrances_noted_*,
        // front_panels, floor_pads_cut) change with the exporter and are skipped here; read them in the JSON.

        public CampusGroundInfo ground;
        public CampusRouteEntry route;
        public string[] attribution;

        public int NodeCount
        {
            get { return nodes == null ? 0 : nodes.Length; }
        }

        public int BuildingCount
        {
            get { return buildings == null ? 0 : buildings.Length; }
        }

        /// <summary>
        /// Parses the manifest text. Returns null and a reason when the text is not a schema 1
        /// manifest in metres; a manifest in any other unit must never be built into a scene.
        /// </summary>
        public static CampusManifest FromJson(string json, out string error)
        {
            error = null;
            if (string.IsNullOrEmpty(json))
            {
                error = "the manifest text is empty";
                return null;
            }

            CampusManifest manifest;
            try
            {
                // UnityCsReference 6000.3 Modules/JSONSerialize/Public/JsonUtility.bindings.cs:
                // FromJson<T>(string json) => (T)FromJson(json, typeof(T)); the parse itself is native,
                // so any exception is caught here, not only the ArgumentException the managed part throws.
                manifest = JsonUtility.FromJson<CampusManifest>(json);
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

            error = manifest.FindProblem();
            return error == null ? manifest : null;
        }

        /// <summary>The first reason this manifest cannot be used, or null when it is usable.</summary>
        public string FindProblem()
        {
            if (schema != SupportedSchema)
            {
                return "schema is " + schema + ", this code reads schema " + SupportedSchema;
            }

            if (units != MetresUnit)
            {
                return "units is \"" + units + "\", expected \"" + MetresUnit + "\"";
            }

            if (anchors == null || anchors.Length == 0)
            {
                return "the manifest lists no anchors";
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
            }

            if (buildings != null)
            {
                for (int i = 0; i < buildings.Length; i++)
                {
                    CampusBuildingEntry b = buildings[i];
                    if (b == null || string.IsNullOrEmpty(b.wall_node) || string.IsNullOrEmpty(b.roof_node)
                        || string.IsNullOrEmpty(b.floor_node))
                    {
                        return "buildings[" + i + "] does not name its wall, roof and floor nodes";
                    }
                }
            }

            return null;
        }

        /// <summary>The anchor entry with this name, or null.</summary>
        public CampusAnchorEntry FindAnchor(string anchorName)
        {
            if (anchors == null)
            {
                return null;
            }

            for (int i = 0; i < anchors.Length; i++)
            {
                if (anchors[i] != null && anchors[i].name == anchorName)
                {
                    return anchors[i];
                }
            }

            return null;
        }

        /// <summary>The node entry with this name, or null.</summary>
        public CampusNodeEntry FindNode(string nodeName)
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
    }
}
