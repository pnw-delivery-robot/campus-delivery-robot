// SPDX-License-Identifier: Apache-2.0
//
// The cart on test tracks, in Play mode: the Gazebo tests tests/drive_test.py (lips, bumps and a ramp) and
// tests/brake_tip_test.py (a hard stop tipping the cart forward), at the tag gazebo-final, rebuilt in Unity.
// The tracks are plain box colliders built by the test 100 m under the campus (nothing of the campus is near), with
// the same layout as tools/gen_world.py and brake_tip_test.py world() at gazebo-final. The cart is the campus
// scene's own (CartTestKit). Each test logs one "[CartTest]" line with what it measured. Simulation only.
//
// Two tests check that Unity's cart can do what the first model (body speed SET every step, frictionless wheels)
// could not: Lip_SlowCasterStall_ReproducesGazebo (the push over a lip is limited by grip and torque, so one caster
// meeting a lip alone can stop the cart) and BrakeTip_TipsBeyondHandLimit (braking acts at the tyres, so it tips the
// cart forward). While either fails, a pass of the other tests says nothing about lips or tipping. The cart has the
// params' motor torque law at its default current limit (CartAgent.WheelTorqueLimitNm: 4.59 N.m) unless a case
// says otherwise, as the Gazebo tests had it at the params' sim_torque_limit.

using System.Collections;
using System.Collections.Generic;
using System.Text;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace Pnw.CampusSim.Tests
{
    public sealed class CartDriveTests
    {
        static readonly Vector3 TrackOrigin = new Vector3(0f, -100f, 0f);
        const float OnTrack = 0.70f;          // drive_test.py ON_TRACK: the step and the ramp are 2 m wide
        const float FlippedUpright = 0.5f;    // body tilted more than 60 degrees

        // drive_test.py and docs/reports/2026-12-04-lip-margin (sweep.json, variant "base": today's two casters).
        static readonly float[] Lips = { 0.013f, 0.020f, 0.025f, 0.030f };
        static readonly float[] Speeds = { 0.3f, 0.5f, 0.6f, 0.85f };

        // Gazebo, crossed the bump, the step and the ramp: 1 yes, 0 no, -1 not run. 13 mm: the report's text
        // (crossed at 0.3 m/s); 20 to 30 mm: sweep.json, two runs per cell, both the same.
        static readonly int[,] GazeboCrossed =
        {
            { 1, -1, -1, -1 },
            { 0, 1, 1, 1 },
            { 0, 0, 1, 1 },
            { 0, 0, 0, 1 },
        };

        sealed class LipRun
        {
            public float lip, speed;
            public bool bump, step, ramp, flipped;
            public float xEnd, offOnStep, climbed, pitchBump, rollBump, pitchMax, drift, seconds;
        }

        static List<LipRun> s_Lips;
        static string s_LipLife;

        [TearDown]
        public void TearDown()
        {
            CartTestKit.Restore();
        }

        // ------------------------------------------------------------------ lips

        static IEnumerator LipMatrix()
        {
            if (s_Lips != null) yield break;
            CartRig rig = new CartRig();
            yield return CartTestKit.Load(rig);
            s_LipLife = rig.LifeOff;
            List<LipRun> runs = new List<LipRun>();
            for (int l = 0; l < Lips.Length; l++)
            {
                GameObject track = LipTrack(Lips[l]);
                for (int s = 0; s < Speeds.Length; s++)
                {
                    LipRun run = new LipRun { lip = Lips[l], speed = Speeds[s] };
                    yield return DriveLipTrack(rig, run);
                    runs.Add(run);
                }

                Object.Destroy(track);
                yield return null;
            }

            s_Lips = runs;
        }

        /// <summary>tools/gen_world.py at gazebo-final, in the cart's start frame: x forward (Unity +Z), y left (Unity -X).</summary>
        static GameObject LipTrack(float lip)
        {
            GameObject root = new GameObject("CartTest lip track " + lip);
            Transform t = root.transform;
            CartTestKit.Box(t, "ground", G(10f, 0f, -0.5f), new Vector3(40f, 1f, 60f), Quaternion.identity);
            CartTestKit.Box(t, "bump_left", G(2.0f, 0.35f, lip / 2f), new Vector3(0.60f, lip, 0.30f), Quaternion.identity);
            CartTestKit.Box(t, "step_platform", G(5.0f, 0f, lip / 2f), new Vector3(2f, lip, 2f), Quaternion.identity);
            float rise = 0.25f, run = 3.0f, thick = 0.05f;
            float a = Mathf.Atan2(rise, run);
            float length = Mathf.Sqrt(rise * rise + run * run);
            float cx = 8.0f + run / 2f + (thick / 2f) * Mathf.Sin(a);
            float cz = rise / 2f - (thick / 2f) * Mathf.Cos(a);
            CartTestKit.Box(t, "ramp", G(cx, 0f, cz), new Vector3(2f, thick, length), Quaternion.Euler(-a * Mathf.Rad2Deg, 0f, 0f));
            CartTestKit.Box(t, "landing", G(8.0f + run + 2.0f, 0f, rise / 2f), new Vector3(2f, rise, 4f), Quaternion.identity);
            Physics.SyncTransforms();
            return root;
        }

        static Vector3 G(float x, float y, float z)
        {
            return TrackOrigin + new Vector3(-y, z, x);
        }

        static void Track(CartRig rig, out float x, out float y, out float z)
        {
            Vector3 p = rig.Position - TrackOrigin;
            x = p.z;
            y = -p.x;
            z = p.y;
        }

        static IEnumerator DriveLipTrack(CartRig rig, LipRun run)
        {
            rig.Place(TrackOrigin, 0f);
            yield return CartTestKit.WaitSim(1.5f);
            float x, y, z;
            float restZ = 0f;
            int restN = 0;
            rig.Driver.Step = () =>
            {
                Track(rig, out x, out y, out z);
                restZ += z;
                restN++;
            };
            yield return CartTestKit.WaitSim(0.5f);
            restZ = restN > 0 ? restZ / restN : 0f;

            float limit = 12.5f / run.speed + 15f;
            float t0 = Time.fixedTime;
            float last = 0f;
            rig.Driver.Step = () =>
            {
                Track(rig, out x, out y, out z);
                run.xEnd = x;
                if (x > 12.5f) { rig.Driver.Forward = 0f; return; }
                rig.Driver.Forward = run.speed;
                float pitch = Mathf.Abs(rig.PitchNoseDown) * Mathf.Rad2Deg, roll = Mathf.Abs(rig.Roll) * Mathf.Rad2Deg;
                if (x > 1.7f && x < 2.7f)
                {
                    run.pitchBump = Mathf.Max(run.pitchBump, pitch);
                    run.rollBump = Mathf.Max(run.rollBump, roll);
                }

                if (x > 4f && x < 6f) run.offOnStep = Mathf.Max(run.offOnStep, Mathf.Abs(y));
                run.pitchMax = Mathf.Max(run.pitchMax, pitch);
                run.drift = Mathf.Max(run.drift, Mathf.Abs(y));
                if (rig.Upright < FlippedUpright) run.flipped = true;
                run.climbed = z - restZ;
                last = Time.fixedTime;
            };
            while (Time.fixedTime - t0 < limit && run.xEnd <= 12.5f && !run.flipped) yield return null;
            rig.Driver.Step = null;
            rig.Driver.Forward = 0f;
            run.seconds = last - t0;
            run.bump = run.xEnd > 3.0f;
            run.step = run.xEnd > 6.6f && run.offOnStep <= OnTrack;
            run.ramp = run.xEnd > 11.5f && run.offOnStep <= OnTrack && run.climbed > 0.15f;
            yield return CartTestKit.WaitSim(0.5f);
        }

        static bool Crossed(LipRun r)
        {
            return r.bump && r.step && r.ramp && !r.flipped;
        }

        static string LipTable()
        {
            StringBuilder sb = new StringBuilder();
            sb.Append("crossed bump+step+ramp, Unity/Gazebo (y yes, n no, ? not run), lip mm x speed m/s:");
            for (int l = 0; l < Lips.Length; l++)
            {
                sb.Append(" | ").Append(Mathf.RoundToInt(Lips[l] * 1000f)).Append(" mm:");
                for (int s = 0; s < Speeds.Length; s++)
                {
                    LipRun r = s_Lips[l * Speeds.Length + s];
                    int g = GazeboCrossed[l, s];
                    sb.Append(' ').Append(CartTestKit.F(r.speed, 2)).Append(' ').Append(Crossed(r) ? 'y' : 'n').Append('/')
                        .Append(g < 0 ? '?' : g == 1 ? 'y' : 'n');
                }
            }

            float pitch = 0f, roll = 0f, drift = 0f;
            bool flipped = false;
            foreach (LipRun r in s_Lips)
            {
                pitch = Mathf.Max(pitch, r.pitchBump);
                roll = Mathf.Max(roll, r.rollBump);
                drift = Mathf.Max(drift, r.offOnStep);
                flipped |= r.flipped;
            }

            sb.Append(" | worst over all runs: pitch on the bump ").Append(CartTestKit.F(pitch, 1)).Append(" deg, roll on the bump ")
                .Append(CartTestKit.F(roll, 1)).Append(" deg, off line on the step ").Append(CartTestKit.F(drift, 3)).Append(" m, flipped ")
                .Append(flipped);
            return sb.ToString();
        }

        /// <summary>
        /// drive_test.py's CI requirement (--lip 0.02, 0.6 m/s, --must-pass): over the one-sided bump, the full-width
        /// step and the 1:12 ramp, still on the 2 m track, and (Unity) never tipped over, at any lip and speed run.
        /// </summary>
        [UnityTest]
        public IEnumerator Lip_20mmAt06_CrossesBumpStepAndRamp()
        {
            yield return LipMatrix();
            LipRun ci = s_Lips.Find(r => Mathf.Approximately(r.lip, 0.020f) && Mathf.Approximately(r.speed, 0.6f));
            string say = "20 mm at 0.6 m/s: x_end " + CartTestKit.F(ci.xEnd) + " m, off line on step " + CartTestKit.F(ci.offOnStep, 3)
                + " m, climbed " + CartTestKit.F(ci.climbed, 3) + " m, pitch on bump " + CartTestKit.F(ci.pitchBump, 1) + " deg, roll on bump "
                + CartTestKit.F(ci.rollBump, 1) + " deg, " + CartTestKit.F(ci.seconds, 1) + " s; " + LipTable() + "; " + s_LipLife
                + ". Simulation only.";
            Debug.Log("[CartTest] lips: " + say);
            Assert.That(ci.bump && ci.step && ci.ramp, "20 mm at 0.6 m/s not crossed: " + say);
            foreach (LipRun r in s_Lips)
            {
                Assert.That(r.flipped, Is.False, "the cart tipped over at " + r.lip + " m, " + r.speed + " m/s");
            }
        }

        /// <summary>
        /// Where Gazebo (and the hand numbers of the lip-margin report) found that one caster meeting a lip alone stops
        /// the cart, Unity's cart must stop too, or Unity cannot say anything about lips. Fails while Unity's cart has
        /// no limit on its push (CartAgent sets the speed; frictionless wheels).
        /// </summary>
        [UnityTest]
        public IEnumerator Lip_SlowCasterStall_ReproducesGazebo()
        {
            yield return LipMatrix();
            List<string> wrong = new List<string>();
            int compared = 0;
            for (int l = 0; l < Lips.Length; l++)
            {
                for (int s = 0; s < Speeds.Length; s++)
                {
                    int g = GazeboCrossed[l, s];
                    if (g < 0) continue;
                    compared++;
                    LipRun r = s_Lips[l * Speeds.Length + s];
                    if (Crossed(r) != (g == 1))
                    {
                        wrong.Add(Mathf.RoundToInt(r.lip * 1000f) + " mm at " + CartTestKit.F(r.speed) + " m/s: Unity "
                            + (Crossed(r) ? "crossed" : "stopped at x " + CartTestKit.F(r.xEnd)) + ", Gazebo " + (g == 1 ? "crossed" : "stopped"));
                    }
                }
            }

            string say = (compared - wrong.Count) + " of " + compared + " cells agree with Gazebo" + (wrong.Count > 0 ? "; differ: " + string.Join("; ", wrong) : "");
            Debug.Log("[CartTest] lips against Gazebo: " + say + ". Simulation only.");
            Assert.That(wrong, Is.Empty, say);
        }

        // ------------------------------------------------------------------ brake tip

        sealed class BrakeCase
        {
            public string name;
            public bool ramp;
            public float payload, payloadZ, decel;   // payloadZ 0: the middle of the bucket; decel 0: cart.json
            public bool beyondHand;                  // decel is set to twice the hand tip limit

            // measured
            public bool reachedBrake;
            public float v0, stopDistance = -1f, stopTime = -1f, noseDownExtra, endExtra, reached, hand, decelUsed;
            public bool Lifted { get { return noseDownExtra > 5f; } }
        }

        static List<BrakeCase> s_Brake;

        static List<BrakeCase> BrakeCases()
        {
            return new List<BrakeCase>
            {
                new BrakeCase { name = "flat, empty" },
                new BrakeCase { name = "flat, 5 kg", payload = 5f },
                new BrakeCase { name = "flat, 5 kg at the bucket rim", payload = 5f, payloadZ = 0.60f },
                new BrakeCase { name = "down 1:12, empty", ramp = true },
                new BrakeCase { name = "down 1:12, 5 kg", ramp = true, payload = 5f },
                new BrakeCase { name = "down 1:12, 5 kg at the bucket rim", ramp = true, payload = 5f, payloadZ = 0.60f },
                new BrakeCase { name = "what-if: down 1:12, 5 kg at the rim, braking 4.0", ramp = true, payload = 5f, payloadZ = 0.60f, decel = 4f },
                new BrakeCase { name = "what-if: down 1:12, 5 kg at the rim, braking 6.0", ramp = true, payload = 5f, payloadZ = 0.60f, decel = 6f },
                new BrakeCase { name = "what-if: flat, 5 kg at the rim, braking twice the hand tip limit", payload = 5f, payloadZ = 0.60f, beyondHand = true },
            };
        }

        static IEnumerator BrakeMatrix()
        {
            if (s_Brake != null) yield break;
            CartRig rig = new CartRig();
            yield return CartTestKit.Load(rig);
            List<BrakeCase> cases = BrakeCases();
            GameObject track = null;
            bool trackIsRamp = false;
            foreach (BrakeCase c in cases)
            {
                if (track == null || trackIsRamp != c.ramp)
                {
                    if (track != null) Object.Destroy(track);
                    yield return null;
                    track = BrakeTrack(c.ramp);
                    trackIsRamp = c.ramp;
                }

                yield return Brake(rig, c);
            }

            Object.Destroy(track);
            s_Brake = cases;
        }

        /// <summary>brake_tip_test.py world() at gazebo-final: flat ground, or a 4 x 3 m top 0.5 m high and a 1:12 ramp down from x = 2.</summary>
        static GameObject BrakeTrack(bool ramp)
        {
            GameObject root = new GameObject("CartTest brake track");
            Transform t = root.transform;
            CartTestKit.Box(t, "ground", G(10f, 0f, -0.5f), new Vector3(20f, 1f, 60f), Quaternion.identity);
            if (ramp)
            {
                const float top = 0.5f, run = 6f, thick = 0.05f;
                float a = Mathf.Atan2(top, run);
                float length = Mathf.Sqrt(top * top + run * run);
                float cx = 2f + run / 2f - (thick / 2f) * Mathf.Sin(a);
                float cz = top / 2f - (thick / 2f) * Mathf.Cos(a);
                CartTestKit.Box(t, "top", G(0f, 0f, top / 2f), new Vector3(3f, top, 4f), Quaternion.identity);
                CartTestKit.Box(t, "ramp", G(cx, 0f, cz), new Vector3(3f, thick, length), Quaternion.Euler(a * Mathf.Rad2Deg, 0f, 0f));
            }

            Physics.SyncTransforms();
            return root;
        }

        static IEnumerator Brake(CartRig rig, BrakeCase c)
        {
            CartConfig cfg = rig.Config;
            float decel0 = cfg.drivetrain.max_decel;

            // payload: tools/gen_model.py mass_and_com at gazebo-final: the middle of the bucket, z_min + 0.12 unless given
            float total;
            Vector3 comCart;
            string problem;
            Assert.That(cfg.TryTotalMassAndCom(out total, out comCart, out problem), problem);
            Vector3 payloadAt = new Vector3(-0.25f, 0f, c.payloadZ > 0f ? c.payloadZ : 0.385f + 0.12f);   // params/cart.yaml body.bucket
            float m = total + c.payload;
            Vector3 com = c.payload > 0f ? (total * comCart + c.payload * payloadAt) / m : comCart;   // for the hand limit
            float slope = c.ramp ? 1f / 12f : 0f;
            float an = Mathf.Atan(slope);
            c.hand = Physics.gravity.magnitude * (-com.x * Mathf.Cos(an) - com.z * Mathf.Sin(an)) / com.z;
            c.decelUsed = c.beyondHand ? 2f * c.hand : c.decel > 0f ? c.decel : decel0;

            rig.Place(G(-1.5f, 0f, c.ramp ? 0.5f : 0f), 0f);
            // The payload is lumped into the body, as tools/gen_model.py did (CartAgent.SetPayload; LawnDrag follows).
            rig.Agent.SetPayload(c.payload, payloadAt);
            cfg.drivetrain.max_decel = c.decelUsed;
            // The motors' current limit is the params' sim_torque_limit (half of stall, about 4.3 to 5.6 m/s2 of braking
            // for this cart): a what-if braking rate raises it to stall, as brake_tip_test.py raised Gazebo's cap.
            float torque0 = rig.Agent.WheelTorqueLimitNm;
            if (c.decel > 0f || c.beyondHand) rig.Agent.WheelTorqueLimitNm = cfg.drivetrain.motor.stall_torque;
            yield return CartTestKit.WaitSim(2f);

            float speed = cfg.drivetrain.max_speed;
            float brakeX = c.ramp ? 5.0f : 2.5f;
            float tBrake = -1f;
            List<float> t = new List<float>(), xs = new List<float>(), pitch = new List<float>(), v = new List<float>();
            float x, y, z;
            float tStart = Time.fixedTime;
            rig.Driver.Step = () =>
            {
                Track(rig, out x, out y, out z);
                t.Add(Time.fixedTime);
                xs.Add(x);
                pitch.Add(rig.PitchNoseDown * Mathf.Rad2Deg);
                v.Add(rig.ForwardSpeed);
                if (tBrake < 0f)
                {
                    rig.Driver.Forward = speed;
                    if (x >= brakeX)
                    {
                        tBrake = Time.fixedTime;
                        rig.Driver.Forward = 0f;
                    }
                }
                else
                {
                    rig.Driver.Forward = 0f;
                }
            };
            while ((tBrake < 0f && Time.fixedTime - tStart < 30f) || (tBrake >= 0f && Time.fixedTime - tBrake < 4f)) yield return null;
            rig.Driver.Step = null;
            rig.Driver.Forward = 0f;
            cfg.drivetrain.max_decel = decel0;
            rig.Agent.SetPayload(0f, Vector3.zero);
            rig.Agent.WheelTorqueLimitNm = torque0;

            c.reachedBrake = tBrake >= 0f;
            if (!c.reachedBrake) yield break;
            float baseP = 0f, v0 = 0f;
            int nb = 0, first = -1;
            for (int i = 0; i < t.Count; i++)
            {
                if (t[i] > tBrake - 1f && t[i] < tBrake) { baseP += pitch[i]; v0 += v[i]; nb++; }
                if (first < 0 && t[i] >= tBrake) first = i;
            }

            baseP /= Mathf.Max(1, nb);
            c.v0 = v0 / Mathf.Max(1, nb);
            c.noseDownExtra = float.MinValue;
            for (int i = first; i < t.Count; i++)
            {
                c.noseDownExtra = Mathf.Max(c.noseDownExtra, pitch[i] - baseP);
                if (c.stopDistance < 0f && Mathf.Abs(v[i]) < 0.02f)
                {
                    c.stopDistance = xs[i] - xs[first];
                    c.stopTime = t[i] - tBrake;
                }
            }

            c.endExtra = pitch[t.Count - 1] - baseP;
            // the braking reached: the steepest fall of speed over 0.1 s, from positions (as brake_tip_test.py)
            List<float> fd = new List<float>(), ft = new List<float>();
            for (int i = first; i + 1 < t.Count; i++)
            {
                if (t[i + 1] > t[i]) { fd.Add((xs[i + 1] - xs[i]) / (t[i + 1] - t[i])); ft.Add(t[i + 1]); }
            }

            for (int i = 0; i + 5 < fd.Count; i++) c.reached = Mathf.Max(c.reached, (fd[i] - fd[i + 5]) / (ft[i + 5] - ft[i]));
            yield return CartTestKit.WaitSim(0.5f);
        }

        static string BrakeSay(BrakeCase c)
        {
            if (!c.reachedBrake) return c.name + ": never reached the braking point";
            return c.name + ": braking " + CartTestKit.F(c.decelUsed, 1) + " asked, " + CartTestKit.F(c.reached, 1) + " reached m/s2 from "
                + CartTestKit.F(c.v0) + " m/s, stop " + (c.stopDistance >= 0f ? CartTestKit.F(c.stopDistance, 3) + " m in " + CartTestKit.F(c.stopTime) + " s" : "none")
                + ", nose down " + CartTestKit.F(c.noseDownExtra, 2) + " deg extra (end " + CartTestKit.F(c.endExtra, 2) + "), hand tip limit "
                + CartTestKit.F(c.hand) + " m/s2, casters lifted " + c.Lifted;
        }

        /// <summary>
        /// brake_tip_test.py's pass: from top speed, braking at cart.json's max_decel on the flat and down 1:12, empty and
        /// with 5 kg (middle or rim of the bucket), the cart stops and the nose goes no more than 5 degrees further down
        /// (more: the casters left the ground). The what-if cases are only reported.
        /// </summary>
        [UnityTest]
        public IEnumerator BrakeTip_FromTopSpeed_StopsWithoutLiftingCasters()
        {
            yield return BrakeMatrix();
            List<string> lines = new List<string>();
            foreach (BrakeCase c in s_Brake) lines.Add(BrakeSay(c));
            string say = string.Join(" | ", lines);
            Debug.Log("[CartTest] brake: " + say + ". Simulation only.");
            foreach (BrakeCase c in s_Brake)
            {
                if (c.decel > 0f || c.beyondHand) continue;
                Assert.That(c.reachedBrake, c.name + ": never reached the braking point");
                Assert.That(c.stopDistance, Is.GreaterThanOrEqualTo(0f), c.name + ": did not stop. " + say);
                Assert.That(c.Lifted, Is.False, c.name + ": casters lifted. " + say);
            }
        }

        /// <summary>
        /// Braking at twice the hand tip limit (flat, 5 kg at the rim) must lift the casters; if it does not, Unity's cart
        /// cannot tip at all and the test above says nothing about tipping. Fails while braking acts at the centre of
        /// mass (CartAgent sets the body's speed; frictionless wheels).
        /// </summary>
        [UnityTest]
        public IEnumerator BrakeTip_TipsBeyondHandLimit()
        {
            yield return BrakeMatrix();
            BrakeCase c = s_Brake.Find(b => b.beyondHand);
            string say = BrakeSay(c);
            Debug.Log("[CartTest] brake beyond the hand limit: " + say + ". Simulation only.");
            Assert.That(c.reachedBrake, say);
            Assert.That(c.Lifted, say + ": Unity's cart does not tip even at twice the braking that tips it by hand");
        }
    }
}
