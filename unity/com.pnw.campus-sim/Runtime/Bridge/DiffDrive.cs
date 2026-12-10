// Differential-drive arithmetic for the cart: no Unity objects, only numbers, so it can be run outside
// Unity. unity_bridge/tests/csharp/run.sh compiles and runs it under Mono, with Mathf.Abs, Max, Sign and
// MoveTowards copied from UnityCsReference 6000.3 Runtime/Export/Math/Mathf.cs, and checks the cases in
// unity_bridge/tests/csharp/Harness.cs.
//
// Sign of turning: yawRateRight is positive when the cart turns to its right, which is clockwise seen
// from above. That is the sense of Unity's yaw (Transform.eulerAngles.y) and of IndustryNav's "look"
// signal. ROS and the Python wrapper use the opposite sign (left positive); the wrapper converts.

using UnityEngine;

namespace Pnw.CampusSim
{
    public static class DiffDrive
    {
        /// <summary>
        /// Forward speed (m/s) and yaw rate (rad/s, right positive) to left and right wheel speeds (m/s).
        /// When a wheel would pass maxWheelSpeed both are scaled by the same factor, so the cart keeps the
        /// commanded curve and only goes round it slower.
        /// </summary>
        public static void Mix(float forward, float yawRateRight, float trackWidth, float maxWheelSpeed,
            out float left, out float right)
        {
            float half = 0.5f * trackWidth * yawRateRight;
            left = forward + half;   // turning right: the left wheel is the outer one
            right = forward - half;
            float fastest = Mathf.Max(Mathf.Abs(left), Mathf.Abs(right));
            if (maxWheelSpeed > 0f && fastest > maxWheelSpeed)
            {
                float k = maxWheelSpeed / fastest;
                left *= k;
                right *= k;
            }
        }

        /// <summary>
        /// One wheel's speed after dt seconds on its way to target: limited by maxAccel while it speeds up
        /// and by maxDecel while it slows down. Reversing is a stop first, then speeding up the other way.
        /// </summary>
        public static float Ramp(float current, float target, float maxAccel, float maxDecel, float dt)
        {
            if (dt <= 0f) return current;
            bool sameSide = current == 0f || target == 0f || (current > 0f) == (target > 0f);
            if (sameSide)
            {
                bool speedingUp = Mathf.Abs(target) > Mathf.Abs(current);
                return Mathf.MoveTowards(current, target, (speedingUp ? maxAccel : maxDecel) * dt);
            }
            float timeToStop = maxDecel > 0f ? Mathf.Abs(current) / maxDecel : 0f;
            if (timeToStop >= dt) return Mathf.MoveTowards(current, 0f, maxDecel * dt);
            return Mathf.MoveTowards(0f, target, maxAccel * (dt - timeToStop));
        }

        /// <summary>Left and right wheel speeds back to the body's forward speed and yaw rate (right positive).</summary>
        public static void Body(float left, float right, float trackWidth, out float forward, out float yawRateRight)
        {
            forward = 0.5f * (left + right);
            yawRateRight = trackWidth > 0f ? (left - right) / trackWidth : 0f;
        }
    }
}
