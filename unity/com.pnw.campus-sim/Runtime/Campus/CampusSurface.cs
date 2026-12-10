// SPDX-License-Identifier: Apache-2.0
//
// Marks one campus mesh with what it is, so code that hits it with a ray can tell a walkway from a
// lawn from a road. A package cannot add layers or tags to a project (those live in
// ProjectSettings/TagManager.asset), so the mark is a component.

using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>The manifest's "surface" value. The order is not saved anywhere but in scenes.</summary>
    public enum CampusSurfaceKind
    {
        /// <summary>"none": not something a wheel or a ray should care about.</summary>
        None = 0,
        Walk = 1,
        Lawn = 2,
        Road = 3,
        Curb = 4,
        Building = 5,
        Structure = 6,
        Furniture = 7,
        Tree = 8,

        /// <summary>"door": a door leaf of the buildings layer (docs/unity/layers.md).</summary>
        Door = 9,

        /// <summary>"vehicle": a parked car of the props layer.</summary>
        Vehicle = 10,

        /// <summary>A value this code does not know: the manifest is newer than the package.</summary>
        Unknown = 99,
    }

    /// <summary>
    /// What one campus mesh is. Added by <c>PNW &gt; Build Campus Scene</c> to every GameObject that
    /// carries a mesh named in the manifest.
    /// </summary>
    /// <example>
    /// <code>
    /// if (Physics.Raycast(wheel.position, Vector3.down, out RaycastHit hit, 1f)
    ///     &amp;&amp; CampusSurface.KindOf(hit) == CampusSurfaceKind.Lawn) { /* add rolling resistance */ }
    /// </code>
    /// </example>
    [DisallowMultipleComponent]
    [AddComponentMenu("PNW/Campus Surface")]
    public sealed class CampusSurface : MonoBehaviour
    {
        [SerializeField]
        [Tooltip("What a wheel or a ray meets here (the manifest's \"surface\").")]
        CampusSurfaceKind kind = CampusSurfaceKind.None;

        [SerializeField]
        [Tooltip("The manifest's \"surface\" text, kept as written.")]
        string surface = "none";

        [SerializeField]
        [Tooltip("The manifest's \"category\": ground, route, curb, turf, trunk, crown, building_wall, ...")]
        string category = "";

        [SerializeField]
        [Tooltip("The glTF node this mesh came from.")]
        string nodeName = "";

        [SerializeField]
        [Tooltip("Which file it came from: truth (campus.glb), ground, buildings or props (docs/unity/layers.md).")]
        string layer = "truth";

        [SerializeField]
        [Tooltip("The building it belongs to (the manifests' building_id, e.g. bldg_05), or empty.")]
        string buildingId = "";

        public CampusSurfaceKind Kind
        {
            get { return kind; }
        }

        /// <summary>The manifest's "surface" text, for values newer than <see cref="CampusSurfaceKind"/>.</summary>
        public string SurfaceName
        {
            get { return surface; }
        }

        public string Category
        {
            get { return category; }
        }

        public string NodeName
        {
            get { return nodeName; }
        }

        /// <summary>"truth" for campus.glb, else the layer's name (ground, buildings, props).</summary>
        public string Layer
        {
            get { return layer; }
        }

        /// <summary>The building this mesh belongs to, or an empty string.</summary>
        public string BuildingId
        {
            get { return buildingId; }
        }

        /// <summary>Fills the component from one manifest node of campus.glb. Called by the scene builder.</summary>
        public void Set(string manifestNodeName, string manifestCategory, string manifestSurface)
        {
            Set(manifestNodeName, manifestCategory, manifestSurface, "truth", "");
        }

        /// <summary>Fills the component from one manifest node of any layer. Called by the scene builder.</summary>
        public void Set(string manifestNodeName, string manifestCategory, string manifestSurface, string layerName, string building)
        {
            nodeName = manifestNodeName ?? "";
            category = manifestCategory ?? "";
            surface = string.IsNullOrEmpty(manifestSurface) ? "none" : manifestSurface;
            kind = ParseKind(surface);
            layer = string.IsNullOrEmpty(layerName) ? "truth" : layerName;
            buildingId = building ?? "";
        }

        /// <summary>The manifest's "surface" text as an enum; unknown text gives Unknown.</summary>
        public static CampusSurfaceKind ParseKind(string surfaceName)
        {
            switch (surfaceName)
            {
                case null:
                case "":
                case "none":
                    return CampusSurfaceKind.None;
                case "walk":
                    return CampusSurfaceKind.Walk;
                case "lawn":
                    return CampusSurfaceKind.Lawn;
                case "road":
                    return CampusSurfaceKind.Road;
                case "curb":
                    return CampusSurfaceKind.Curb;
                case "building":
                    return CampusSurfaceKind.Building;
                case "structure":
                    return CampusSurfaceKind.Structure;
                case "furniture":
                    return CampusSurfaceKind.Furniture;
                case "tree":
                    return CampusSurfaceKind.Tree;
                case "door":
                    return CampusSurfaceKind.Door;
                case "vehicle":
                    return CampusSurfaceKind.Vehicle;
                default:
                    return CampusSurfaceKind.Unknown;
            }
        }

        /// <summary>The mark on this collider's GameObject, or on the nearest parent that has one.</summary>
        public static bool TryGet(Collider hitCollider, out CampusSurface found)
        {
            found = null;
            if (hitCollider == null)
            {
                return false;
            }

            found = hitCollider.GetComponentInParent<CampusSurface>();
            return found != null;
        }

        /// <summary>What a ray hit. None when the collider is not part of the campus.</summary>
        public static CampusSurfaceKind KindOf(RaycastHit hit)
        {
            CampusSurface found;
            return TryGet(hit.collider, out found) ? found.kind : CampusSurfaceKind.None;
        }
    }
}
