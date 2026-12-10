// The one place where the cart's own frame becomes Unity's. CartCameraRig and the Editor's CartBuilder both
// go through here; nothing else converts cart poses.
//
// CART FRAME (params/cart.yaml, base_link): x forward, y left, z up. Right-handed, as in ROS, URDF and SDF.
//   Origin on the ground under the middle of the drive axle.
// UNITY LOCAL FRAME of the cart's GameObject: x right, y up, z forward. Left-handed.
//
//   unity = (-y, z, x)        cart = (unity.z, -unity.x, unity.y)
//
// The map has determinant -1: it is a mirror, which is what turning a right-handed set into a left-handed
// one takes. A rotation is an axial vector, so a rotation by angle a about cart axis n becomes a rotation
// by -a about the mapped axis (-n.y, n.z, n.x) in Unity's numbers. Worked out per axis:
//   roll  about cart +x (forward) -> AngleAxis(-roll,  Unity +z)
//   pitch about cart +y (left)    -> AngleAxis(-pitch, Unity -x) = AngleAxis(+pitch, Unity +x)
//   yaw   about cart +z (up)      -> AngleAxis(-yaw,   Unity +y)
// Positive pitch is nose-down in both frames; positive yaw is to the left in the cart's frame and to the
// right in Unity's (Unity's yaw grows clockwise seen from above).
//
// Not run in Unity. The algebra above is checked by hand only; the Mono harness in
// unity_bridge/tests/csharp/ cannot run it because Quaternion.AngleAxis is native engine code.

using UnityEngine;

namespace Pnw.CampusSim
{
    public static class CartFrame
    {
        /// <summary>A point in the cart's frame (x forward, y left, z up) as a Unity local position.</summary>
        public static Vector3 ToUnityPosition(float x, float y, float z)
        {
            return new Vector3(-y, z, x);
        }

        /// <summary>
        /// A box's extents along the cart's x (length), y (width) and z (height) as a Unity size (x, y, z).
        /// Extents have no sign, so the mirror in ToUnityPosition does not apply: only the axes swap.
        /// </summary>
        public static Vector3 ToUnitySize(float alongX, float alongY, float alongZ)
        {
            return new Vector3(Mathf.Abs(alongY), Mathf.Abs(alongZ), Mathf.Abs(alongX));
        }

        /// <summary>The direction of the cart's +y axis (left, the wheel axle) in Unity's local frame: -X.</summary>
        public static Vector3 AxleDirection
        {
            get { return ToUnityPosition(0f, 1f, 0f); }
        }

        /// <summary>A Unity local position as a point in the cart's frame: (forward, left, up).</summary>
        public static Vector3 FromUnityPosition(Vector3 unity)
        {
            return new Vector3(unity.z, -unity.x, unity.y);
        }

        /// <summary>
        /// Roll, pitch, yaw in radians about the cart's x, y, z axes, fixed axes in that order (URDF and SDF
        /// "rpy": R = Rz(yaw) Ry(pitch) Rx(roll)), as a Unity local rotation.
        /// </summary>
        public static Quaternion ToUnityRotation(float roll, float pitch, float yaw)
        {
            // UnityCsReference 6000.3 Runtime/Export/Math/Math.bindings.cs: Quaternion.AngleAxis(float angle, Vector3 axis),
            // angle in degrees (the native Internal_AngleAxis does the work). Mapping each factor keeps the order: M Rz Ry Rx M^-1 = (M Rz M^-1)(M Ry M^-1)(M Rx M^-1).
            Quaternion aboutUp = Quaternion.AngleAxis(-yaw * Mathf.Rad2Deg, Vector3.up);
            Quaternion aboutRight = Quaternion.AngleAxis(pitch * Mathf.Rad2Deg, Vector3.right);
            Quaternion aboutForward = Quaternion.AngleAxis(-roll * Mathf.Rad2Deg, Vector3.forward);
            return aboutUp * aboutRight * aboutForward;
        }

        /// <summary>A pose [x, y, z, roll, pitch, yaw] from cart.json applied to a child transform.</summary>
        public static void ApplyPose(Transform child, float[] pose)
        {
            child.localPosition = ToUnityPosition(pose[0], pose[1], pose[2]);
            child.localRotation = ToUnityRotation(pose[3], pose[4], pose[5]);
        }
    }
}
