// SPDX-License-Identifier: Apache-2.0
//
// The torque one driven wheel's gearmotor can give, as plain arithmetic (no Unity objects), so EditMode tests can
// check it without physics.
//
// THE LAW: a brushed DC gearmotor on a fixed supply voltage, with a current limit. All numbers are at the wheel
// (the gearbox output), from params/cart.yaml drivetrain.motor through cart.json:
//   stall_torque      9.18 N.m   goBILDA 5204 Yellow Jacket 71.2:1 at 12 V (its datasheet, via the params)
//   no_load_rpm       84         the same datasheet
//   sim_torque_limit  4.59 N.m   the params' cap for the simulator: half of stall. It stands in for the motor
//                                controller's current limit (torque follows current); the Gazebo cart had it as a flat
//                                cap (tools/gen_model.py at gazebo-final, joint <effort>).
// The gear ratio and the supply voltage are inside the two datasheet numbers; the params give no separate
// current limit, so none is invented. With full voltage the torque a motor can give in the direction of turning
// falls in a straight line from stall at rest to zero at the no-load speed; against the turning (braking, or a
// wheel pushed backwards) the voltage and the back-EMF add, so only the current limit holds it:
//     torque available = min(limit, stall x (1 - w / w0))   when the torque turns the way the wheel turns,
//                      = min(limit, stall x (1 + w / w0))       when it turns against it,
//                      = min(limit, stall)                      when the wheel stands,
// never below zero. w is the wheel's speed (rad/s), w0 the no-load speed. The Gazebo cart had the flat cap and a
// joint speed limit at w0 instead of the line: the same at low speed (under 0.44 m/s the line is above the cap), less
// torque near top speed here. Not modelled: the rotor's inertia seen through the gearbox, motor heating, the
// battery's sag, the controller's own speed loop. Simulation only; nothing here is measured on the cart.

using System;

namespace Pnw.CampusSim
{
    public static class WheelMotor
    {
        /// <summary>The motor's no-load speed in rad/s at the wheel from no_load_rpm.</summary>
        public static float NoLoadRadPerSec(float noLoadRpm)
        {
            return noLoadRpm * 2f * (float)Math.PI / 60f;
        }

        /// <summary>
        /// Most torque (N.m, zero or more) the motor can give at wheel speed omega (rad/s, either sign) in the direction
        /// torqueSign (+1 or -1; 0 is read as against the turning). stallTorque and noLoad (rad/s) are the
        /// datasheet's line, limit the current limit (0 or less: none).
        /// </summary>
        public static float Available(float omega, float torqueSign, float stallTorque, float noLoad, float limit)
        {
            if (stallTorque <= 0f) return 0f;
            float cap = limit > 0f ? Math.Min(limit, stallTorque) : stallTorque;
            if (noLoad <= 0f || omega == 0f) return cap;
            float speedShare = Math.Abs(omega) / noLoad;
            if (torqueSign != 0f && (torqueSign > 0f) == (omega > 0f))
            {
                // The torque turns the way the wheel turns: the motor drives, on the line from stall to no load.
                return Math.Max(0f, Math.Min(cap, stallTorque * (1f - speedShare)));
            }

            // Against the turning (braking, or a wheel pushed backwards): voltage and back-EMF add up, so the line gives
            // more than stall and the current limit decides.
            float against = stallTorque * (1f + speedShare);
            return limit > 0f ? Math.Min(limit, against) : against;
        }
    }
}
