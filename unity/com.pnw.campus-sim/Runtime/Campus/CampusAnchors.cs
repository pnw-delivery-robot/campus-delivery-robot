// SPDX-License-Identifier: Apache-2.0
//
// The four empty anchor nodes of campus.glb, and what they say about the scene: how long a metre is
// and which way east, north and up point. Everything that claims "1:1 scale" goes through here.

using System.Globalization;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>Scale and axes of a campus, measured from its anchors in world space.</summary>
    public struct CampusAxesMeasurement
    {
        /// <summary>World position of anchor_origin.</summary>
        public Vector3 origin;

        /// <summary>Unit vector from anchor_origin towards anchor_east_100 (zero if they coincide).</summary>
        public Vector3 east;

        /// <summary>Unit vector from anchor_origin towards anchor_north_100.</summary>
        public Vector3 north;

        /// <summary>Unit vector from anchor_origin towards anchor_up_10.</summary>
        public Vector3 up;

        /// <summary>Measured distance origin to anchor_east_100; 100 at 1:1.</summary>
        public float eastMetres;

        /// <summary>Measured distance origin to anchor_north_100; 100 at 1:1.</summary>
        public float northMetres;

        /// <summary>Measured distance origin to anchor_up_10; 10 at 1:1.</summary>
        public float upMetres;

        /// <summary>
        /// Dot(Cross(east, up), north): +1 when the campus is the right way round, -1 when it is a
        /// mirror image, near 0 when the anchors are not at right angles.
        /// </summary>
        /// <remarks>
        /// Why +1. On the ground, by the right-hand rule, east x north = up, so east x up = -north.
        /// Unity's Vector3.Cross is the usual component formula (UnityCsReference 6000.3
        /// Runtime/Export/Math/Vector3.cs: x = ly*rz - lz*ry, y = lz*rx - lx*rz, z = lx*ry - ly*rx),
        /// and in Unity's own axes it gives Cross(+X, +Y) = +Z. The scene puts east on +X, up on +Y
        /// and north on +Z, so in Unity
        /// numbers Cross(east, up) = +north. The sign differs from the ground because Unity's axes
        /// are a left-handed set and (east, up, north) is a left-handed set too: one maps onto the
        /// other without a mirror. A mirrored import (east and west swapped, say) flips the sign.
        /// A rotation never does, which is why no rotation can repair a mirrored import.
        /// </remarks>
        public float handedness;

        public bool IsMirrored
        {
            get { return handedness < 0f; }
        }

        /// <summary>The largest of the three distance errors, in metres.</summary>
        public float MaxDistanceErrorMetres
        {
            get
            {
                float e = Mathf.Abs(eastMetres - CampusAnchors.EastMetres);
                float n = Mathf.Abs(northMetres - CampusAnchors.NorthMetres);
                float u = Mathf.Abs(upMetres - CampusAnchors.UpMetres);
                return Mathf.Max(e, Mathf.Max(n, u));
            }
        }

        /// <summary>
        /// How far the anchors are from where a scene with X = east, Y = up, Z = north and the
        /// campus origin at the world origin puts them: the largest of the four position errors.
        /// </summary>
        public float MaxPositionErrorMetres
        {
            get
            {
                Vector3 eastPoint = origin + east * eastMetres;
                Vector3 northPoint = origin + north * northMetres;
                Vector3 upPoint = origin + up * upMetres;
                float worst = origin.magnitude;
                worst = Mathf.Max(worst, Vector3.Distance(eastPoint, new Vector3(CampusAnchors.EastMetres, 0f, 0f)));
                worst = Mathf.Max(worst, Vector3.Distance(northPoint, new Vector3(0f, 0f, CampusAnchors.NorthMetres)));
                worst = Mathf.Max(worst, Vector3.Distance(upPoint, new Vector3(0f, CampusAnchors.UpMetres, 0f)));
                return worst;
            }
        }

        public override string ToString()
        {
            CultureInfo plain = CultureInfo.InvariantCulture;
            return "east " + eastMetres.ToString("F4", plain) + " m along " + east.ToString("F5", plain)
                + ", north " + northMetres.ToString("F4", plain) + " m along " + north.ToString("F5", plain)
                + ", up " + upMetres.ToString("F4", plain) + " m along " + up.ToString("F5", plain)
                + ", origin at " + origin.ToString("F4", plain)
                + ", handedness " + handedness.ToString("F4", plain) + (IsMirrored ? " (MIRRORED)" : "");
        }
    }

    /// <summary>
    /// Sits on the campus root and holds the four anchors. <see cref="Measure()"/> reports the scale
    /// and axes the scene actually has, whatever the importer did.
    /// </summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("PNW/Campus Anchors")]
    public sealed class CampusAnchors : MonoBehaviour
    {
        public const string OriginName = "anchor_origin";
        public const string EastName = "anchor_east_100";
        public const string NorthName = "anchor_north_100";
        public const string UpName = "anchor_up_10";

        /// <summary>Distance origin to anchor_east_100 in the exported file, metres.</summary>
        public const float EastMetres = 100f;

        /// <summary>Distance origin to anchor_north_100 in the exported file, metres.</summary>
        public const float NorthMetres = 100f;

        /// <summary>Distance origin to anchor_up_10 in the exported file, metres.</summary>
        public const float UpMetres = 10f;

        [SerializeField]
        Transform origin;

        [SerializeField]
        Transform east;

        [SerializeField]
        Transform north;

        [SerializeField]
        Transform up;

        public Transform Origin
        {
            get { return origin; }
        }

        public Transform East
        {
            get { return east; }
        }

        public Transform North
        {
            get { return north; }
        }

        public Transform Up
        {
            get { return up; }
        }

        public bool IsBound
        {
            get { return origin != null && east != null && north != null && up != null; }
        }

        /// <summary>
        /// Finds the four anchors by name anywhere below this object. Returns false, and names the
        /// first one missing, when the file was not exported with anchors.
        /// </summary>
        public bool Bind(out string missing)
        {
            origin = FindDeep(transform, OriginName);
            east = FindDeep(transform, EastName);
            north = FindDeep(transform, NorthName);
            up = FindDeep(transform, UpName);

            missing = origin == null ? OriginName
                : east == null ? EastName
                : north == null ? NorthName
                : up == null ? UpName
                : null;
            return missing == null;
        }

        /// <summary>Scale and axes as the scene has them now. Requires <see cref="IsBound"/>.</summary>
        public CampusAxesMeasurement Measure()
        {
            return Measure(origin.position, east.position, north.position, up.position);
        }

        /// <summary>The same measurement from four world positions.</summary>
        public static CampusAxesMeasurement Measure(Vector3 originPoint, Vector3 eastPoint, Vector3 northPoint, Vector3 upPoint)
        {
            Vector3 toEast = eastPoint - originPoint;
            Vector3 toNorth = northPoint - originPoint;
            Vector3 toUp = upPoint - originPoint;

            CampusAxesMeasurement m = new CampusAxesMeasurement();
            m.origin = originPoint;
            m.eastMetres = toEast.magnitude;
            m.northMetres = toNorth.magnitude;
            m.upMetres = toUp.magnitude;
            m.east = m.eastMetres > 0f ? toEast / m.eastMetres : Vector3.zero;
            m.north = m.northMetres > 0f ? toNorth / m.northMetres : Vector3.zero;
            m.up = m.upMetres > 0f ? toUp / m.upMetres : Vector3.zero;
            m.handedness = Vector3.Dot(Vector3.Cross(m.east, m.up), m.north);
            return m;
        }

        /// <summary>
        /// The rotation that turns the measured north onto +Z and the measured up onto +Y. East then
        /// lands on +X when the campus is the right way round and on -X when it is mirrored.
        /// </summary>
        public static Quaternion AlignmentRotation(CampusAxesMeasurement measured)
        {
            // LookRotation(north, up) turns +Z onto north and +Y onto up; its inverse undoes that.
            return Quaternion.Inverse(Quaternion.LookRotation(measured.north, measured.up));
        }

        /// <summary>
        /// Campus metres to a world position using the anchors themselves, so it stays right if
        /// someone moves or turns the campus root. In a freshly built scene it equals
        /// <see cref="CampusFrame.ToUnity(float, float, float)"/>.
        /// </summary>
        public Vector3 CampusToWorld(float eastMetres, float northMetres, float upMetres)
        {
            CampusAxesMeasurement m = Measure();
            return m.origin + m.east * eastMetres + m.north * northMetres + m.up * upMetres;
        }

        /// <summary>The first transform with this name at or below root, inactive ones included.</summary>
        public static Transform FindDeep(Transform root, string wantedName)
        {
            if (root == null)
            {
                return null;
            }

            if (root.name == wantedName)
            {
                return root;
            }

            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindDeep(root.GetChild(i), wantedName);
                if (found != null)
                {
                    return found;
                }
            }

            return null;
        }
    }
}
