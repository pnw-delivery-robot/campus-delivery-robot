// SPDX-License-Identifier: Apache-2.0
//
// The cart on the campus, in Play mode: the Gazebo tests tests/campus_curb_test.py (curbs stop it, curb ramps let
// it up), tests/campus_grass_test.py (the lawn holds it back, it gets back onto the walk) and
// tests/campus_route_drive.py (SULB to Calumet Hall with pure pursuit, how much of it on lawn), at the tag
// gazebo-final, rebuilt in Unity with their pass criteria. Campus coordinates are Unity's: x east, z north, y up
// (CampusFrame). The cart is the scene's own (CartTestKit); walking people, cars and riders are off, as Gazebo
// had none. Each test logs one "[CartTest]" line with what it measured. Simulation only.
//
// Unity's cart drives on its physical running gear (CartRunningGear: motored wheels, swivel casters, tyre friction);
// where the model decides a result, the test's comment says so.

using System.Collections;
using System.Collections.Generic;
using System.Text;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace Pnw.CampusSim.Tests
{
    public sealed class CartCampusTests
    {
        const float Probe = 2f;   // ground rays start this high (y); roofs and crowns above it are not met

        [TearDown]
        public void TearDown()
        {
            CartTestKit.Restore();
        }

        struct GroundAt
        {
            public bool found;
            public float h;
            public CampusSurfaceKind kind;
        }

        static readonly Dictionary<long, GroundAt> s_Ground = new Dictionary<long, GroundAt>();

        /// <summary>The campus ground at (x, z), cached on a 5 cm grid; never the cart.</summary>
        static GroundAt Ground(float x, float z, Rigidbody cart)
        {
            long key = ((long)Mathf.RoundToInt(x * 20f) << 32) ^ (uint)Mathf.RoundToInt(z * 20f);
            GroundAt g;
            if (s_Ground.TryGetValue(key, out g)) return g;
            g.found = CartTestKit.Ground(x, z, Probe, cart, out g.h, out g.kind);
            s_Ground[key] = g;
            return g;
        }

        static bool Car(float x, float z, Rigidbody cart)
        {
            GroundAt g = Ground(x, z, cart);
            return g.found && g.kind == CampusSurfaceKind.Road && Mathf.Abs(g.h) < 0.03f;
        }

        static bool Up(float x, float z, Rigidbody cart)
        {
            GroundAt g = Ground(x, z, cart);
            return g.found && (g.kind == CampusSurfaceKind.Walk || g.kind == CampusSurfaceKind.Lawn) && g.h >= 0.14f;
        }

        static float YawToward(Vector2 dir)
        {
            return Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg;   // Unity yaw: 0 north (+Z), 90 east (+X)
        }

        static Vector3 OnGround(Vector2 at, Rigidbody cart)
        {
            GroundAt g = Ground(at.x, at.y, cart);
            Assert.That(g.found, "no ground at " + at);
            return new Vector3(at.x, g.h, at.y);
        }

        /// <summary>Settle 2 s, drive straight at speed for seconds, stop 1 s (the Gazebo tests' rhythm).</summary>
        static IEnumerator Straight(CartRig rig, Vector2 start, Vector2 dir, float speed, float seconds)
        {
            rig.Place(OnGround(start, rig.Body), YawToward(dir));
            yield return CartTestKit.WaitSim(2f);
            rig.Driver.Forward = speed;
            yield return CartTestKit.WaitSim(seconds);
            rig.Driver.Forward = 0f;
            yield return CartTestKit.WaitSim(1f);
        }

        // ------------------------------------------------------------------ curbs

        static readonly Vector2[] Dirs = { new Vector2(0f, 1f), new Vector2(1f, 0f), new Vector2(0f, -1f), new Vector2(-1f, 0f) };
        static readonly string[] DirNames = { "north", "east", "south", "west" };

        /// <summary>
        /// campus_curb_test.py find_curbs: the road point nearest `near` with road 0.25 to 3 m behind and the raised level
        /// 0.25 to 3 m ahead, across 3 m (no ramp around). Searched on a 0.5 m grid within 100 m.
        /// </summary>
        static bool FindCurb(Vector2 near, Vector2 d, Rigidbody cart, out Vector2 found)
        {
            found = Vector2.zero;
            List<Vector2> grid = new List<Vector2>();
            for (float x = near.x - 100f; x <= near.x + 100f; x += 0.5f)
            for (float z = near.y - 100f; z <= near.y + 100f; z += 0.5f)
                grid.Add(new Vector2(x, z));
            grid.Sort((a, b) => (a - near).sqrMagnitude.CompareTo((b - near).sqrMagnitude));
            float[] lats = { 0f, -1.5f, -0.75f, 0.75f, 1.5f };
            float[] reach = { 0.25f, 1f, 2f, 3f };
            foreach (Vector2 p in grid)
            {
                bool ok = true;
                for (int l = 0; l < lats.Length && ok; l++)
                {
                    Vector2 q = p + new Vector2(-d.y, d.x) * lats[l];
                    for (int r = 0; r < reach.Length && ok; r++)
                    {
                        Vector2 back = q - d * reach[r], ahead = q + d * reach[r];
                        ok = Car(back.x, back.y, cart) && Up(ahead.x, ahead.y, cart);
                    }
                }

                if (ok)
                {
                    found = p;
                    return true;
                }
            }

            return false;
        }

        /// <summary>From start along dir, metres to the first point (across the track, +-0.3 m) at half the curb height.</summary>
        static float CurbDistance(Vector2 start, Vector2 d, float half, Rigidbody cart)
        {
            float first = float.MaxValue;
            foreach (float lat in new[] { -0.3f, 0f, 0.3f })
            {
                Vector2 q = start + new Vector2(-d.y, d.x) * lat;
                for (float s = 0f; s < 3.5f; s += 0.01f)
                {
                    Vector2 p = q + d * s;
                    GroundAt g = Ground(p.x, p.y, cart);
                    if (g.found && g.h >= half)
                    {
                        first = Mathf.Min(first, s);
                        break;
                    }
                }
            }

            return first;
        }

        /// <summary>
        /// campus_curb_test.py: the cart of cart.json at 0.6 m/s straight at a curb from each compass direction must stay
        /// on the road (its driven wheels short of the face, base under 0.08 m) and straight up two curb ramps must arrive
        /// on the raised level (1.8 m past the ramp's foot, base over 0.13 m). Six cases, all must pass. Gazebo's ramps
        /// were the two nearest (-105, -265) in truth.json; Unity has no ramp list, so these are the two where the
        /// SULB to Calumet route climbs from a drive, found by rays along the route.
        /// A 0.1 m wheel cannot climb a 0.15 m curb whatever its torque (the face is above the wheel's middle), so
        /// "stopped" is mostly geometry; with the motors at their limit the test shows the cart is not pushed up the face
        /// or onto its nose.
        /// </summary>
        [UnityTest]
        public IEnumerator Curb_StopsTheCartAndRampsLetItUp()
        {
            CartRig rig = new CartRig();
            yield return CartTestKit.Load(rig);
            CampusManifest manifest = CartTestKit.Manifest();
            float curb = manifest.ground != null && manifest.ground.curb_height_m > 0f ? manifest.ground.curb_height_m : 0.15f;
            float radius = rig.Config.wheel.radius;
            const float speed = 0.6f;

            List<string> notFound = new List<string>();
            var cases = new List<(string name, bool climb, Vector2 start, Vector2 dir, float curbAt)>();
            Vector2 near = new Vector2(-70f, -150f);
            for (int i = 0; i < Dirs.Length; i++)
            {
                Vector2 at;
                if (!FindCurb(near, Dirs[i], rig.Body, out at))
                {
                    notFound.Add(DirNames[i]);
                    continue;
                }

                Vector2 start = at - Dirs[i] * 1.5f;
                cases.Add(("curb facing " + DirNames[i], false, start, Dirs[i], CurbDistance(start, Dirs[i], curb / 2f, rig.Body)));
            }

            CampusPoint3[] w = manifest.route.waypoints;
            for (int i = 0; i + 1 < w.Length && cases.FindAll(c => c.climb).Count < 2; i++)
            {
                if (!(w[i].u < curb / 2f && w[i + 1].u >= curb / 2f)) continue;
                Vector2 a = new Vector2(w[i].e, w[i].n), b = new Vector2(w[i + 1].e, w[i + 1].n);
                Vector2 d = (b - a).normalized;
                float len = (b - a).magnitude;
                for (float s = 0f; s < len; s += 0.05f)
                {
                    Vector2 p = a + d * s;
                    GroundAt g = Ground(p.x, p.y, rig.Body);
                    if (g.found && g.h > 0.01f)
                    {
                        cases.Add(("ramp " + (cases.FindAll(c => c.climb).Count + 1) + " at (" + CartTestKit.F(p.x, 0) + ", " + CartTestKit.F(p.y, 0) + ")",
                            true, p - d * 1.5f, d, 1.5f));
                        break;
                    }
                }
            }

            List<string> lines = new List<string>();
            int passed = 0;
            foreach (var c in cases)
            {
                yield return Straight(rig, c.start, c.dir, speed, 10f);
                Vector3 p = rig.Position;
                float adv = Vector2.Dot(new Vector2(p.x, p.z) - c.start, c.dir);
                bool ok = c.climb ? adv > c.curbAt + 1.8f && p.y > 0.13f : adv < c.curbAt - radius + 0.03f && p.y < 0.08f;
                if (ok) passed++;
                float under, belly = -1f;
                CampusSurfaceKind underKind;
                if (CartTestKit.Ground(p.x, p.z, p.y + 0.5f, rig.Body, out under, out underKind)) belly = p.y - under;
                lines.Add(c.name + " from (" + CartTestKit.F(c.start.x, 1) + ", " + CartTestKit.F(c.start.y, 1) + "): curb at "
                    + CartTestKit.F(c.curbAt) + " m, advanced " + CartTestKit.F(adv) + " m, base at " + CartTestKit.F(p.y, 3) + " m ("
                    + CartTestKit.F(belly, 3) + " m over the " + underKind + " under it), pitch " + CartTestKit.F(rig.PitchNoseDown * Mathf.Rad2Deg, 1)
                    + " deg, " + (c.climb ? "climbed" : "stopped") + " " + ok);
            }

            string say = passed + " of " + cases.Count + " pass (" + speed + " m/s, curb " + curb + " m)"
                + (notFound.Count > 0 ? "; no straight curb within 100 m facing " + string.Join(", ", notFound) : "")
                + ": " + string.Join(" | ", lines) + "; " + rig.LifeOff;
            Debug.Log("[CartTest] curbs: " + say + ". Simulation only.");
            Assert.That(cases.Count, Is.EqualTo(6), say);
            Assert.That(passed, Is.EqualTo(cases.Count), say);
        }

        // ------------------------------------------------------------------ grass

        /// <summary>The west edge of the walk (the walk to the east of it) along the row z, searched from x = from westwards.</summary>
        static float WalkWestEdge(float z, float from, Rigidbody cart)
        {
            float edge = float.NaN;
            for (float x = from; x > from - 8f; x -= 0.05f)
            {
                GroundAt g = Ground(x, z, cart);
                if (!g.found || g.kind != CampusSurfaceKind.Walk) break;
                edge = x;
            }

            return edge;
        }

        /// <summary>
        /// campus_grass_test.py: the same command (0.6 m/s) six times beside the main walk south of the car park (walk x
        /// -70 to -66 in the 2023 aerial, lawn to the west). Pass: on the walk the cart covers at least 80 % of
        /// 0.6 m/s x 10 s; on the lawn between 5 % and 75 % of that, and it moves; from the lawn it gets back with its
        /// middle 0.3 m over the walk. Off the walk and one side on the lawn are reported. The motors' current limit is
        /// cart.json's continuous torque (2.29 N.m), as Gazebo's grass test ran 2.26 (campus_grass_test.py --torque 2.26),
        /// but for one drive: "back onto the walk" may use sim_torque_limit (4.59 N.m, half of stall), a short burst. Jih
        /// allowed it on 30 Dec 2026, for that drive only: at 2.29 N.m the 22.5 kg cart got 1.47 m in 20 s and stayed on
        /// the lawn (log/LOG.md, 30 Dec). That weak drive still runs, and is reported, beside the burst.
        /// The grass numbers are chosen, not measured.
        /// </summary>
        [UnityTest]
        public IEnumerator Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk()
        {
            CartRig rig = new CartRig();
            yield return CartTestKit.Load(rig);
            Assert.That(rig.Lawn, Is.Not.Null, "the cart has no LawnDrag");
            float sustained = rig.Config.drivetrain.motor.continuous_torque, burst = rig.Config.drivetrain.motor.sim_torque_limit;
            const float speed = 0.6f;
            var cases = new (string name, Vector2 start, Vector2 dir, float seconds, float torque)[]
            {
                ("on the walk", new Vector2(-68.0f, -196.0f), new Vector2(0f, -1f), 10f, sustained),
                ("on the lawn", new Vector2(-73.5f, -196.0f), new Vector2(0f, -1f), 10f, sustained),
                ("off the walk", new Vector2(-68.6f, -212.0f), new Vector2(-1f, 0f), 10f, sustained),
                ("back onto the walk, no burst", new Vector2(-73.5f, -226.0f), new Vector2(1f, 0f), 20f, sustained),
                ("back onto the walk", new Vector2(-73.5f, -226.0f), new Vector2(1f, 0f), 20f, burst),
                ("one side on the lawn", new Vector2(-69.9f, -202.0f), new Vector2(0f, -1f), 10f, sustained),
            };
            Dictionary<string, (float adv, float side, Vector3 end)> by = new Dictionary<string, (float, float, Vector3)>();
            List<string> lines = new List<string>();
            foreach (var c in cases)
            {
                GroundAt g0 = Ground(c.start.x, c.start.y, rig.Body);
                rig.Agent.WheelTorqueLimitNm = c.torque;
                yield return Straight(rig, c.start, c.dir, speed, c.seconds);
                Vector3 p = rig.Position;
                Vector2 moved = new Vector2(p.x, p.z) - c.start;
                float adv = Vector2.Dot(moved, c.dir);
                float side = -moved.x * c.dir.y + moved.y * c.dir.x;   // left positive
                by[c.name] = (adv, side, p);
                lines.Add(c.name + " (starts on " + g0.kind + ", motors to " + CartTestKit.F(c.torque) + " N.m): advanced " + CartTestKit.F(adv) + " m, sideways " + CartTestKit.F(side)
                    + " m, end (" + CartTestKit.F(p.x) + ", " + CartTestKit.F(p.z) + ")");
            }

            float walk = by["on the walk"].adv, lawn = by["on the lawn"].adv;
            float edgeBack = WalkWestEdge(-226f, -68f, rig.Body), edgeOff = WalkWestEdge(-212f, -68f, rig.Body), edge196 = WalkWestEdge(-196f, -68f, rig.Body);
            bool easy = walk >= 0.8f * speed * 10f;
            bool hard = walk > 0f && lawn >= 0.05f * walk && lawn <= 0.75f * walk;
            bool back = !float.IsNaN(edgeBack) && by["back onto the walk"].end.x >= edgeBack + 0.3f;
            bool left = !float.IsNaN(edgeOff) && by["off the walk"].end.x <= edgeOff - 0.6f;
            float pulled = -by["one side on the lawn"].side;   // driving south the lawn is to the west, on the right
            string say = string.Join(" | ", lines) + " | lawn/walk " + (walk > 0f ? CartTestKit.F(lawn / walk) : "n/a")
                + ", walk is easy " + easy + ", lawn is hard " + hard + ", gets back " + back + ", left the walk " + left
                + ", pulled towards the lawn " + CartTestKit.F(pulled) + " m; walk's west edge at x " + CartTestKit.F(edge196) + " (z -196), "
                + CartTestKit.F(edgeOff) + " (z -212), " + CartTestKit.F(edgeBack) + " (z -226); "
                + rig.LifeOff;
            Debug.Log("[CartTest] grass: " + say + ". Simulation only: the grass numbers are chosen, not measured.");
            Assert.That(easy && hard && back, say);
        }

        // ------------------------------------------------------------------ route

        /// <summary>campus_route_drive.py Pursuit: aim lookahead metres further along the route than the cart's own place on it.</summary>
        sealed class Pursuit
        {
            readonly Vector2[] m_W;
            readonly float[] m_Cum;
            readonly float m_Look;
            float m_S;

            public Pursuit(Vector2[] wps, float lookahead, float s0)
            {
                m_W = wps;
                m_Look = lookahead;
                m_S = s0;
                m_Cum = new float[wps.Length];
                for (int i = 1; i < wps.Length; i++) m_Cum[i] = m_Cum[i - 1] + (wps[i] - wps[i - 1]).magnitude;
            }

            public float Length { get { return m_Cum[m_Cum.Length - 1]; } }

            public Vector2 At(float s, out Vector2 dir)
            {
                for (int i = 0; i + 1 < m_W.Length; i++)
                {
                    if (m_Cum[i + 1] >= s && m_Cum[i + 1] > m_Cum[i])
                    {
                        float f = (s - m_Cum[i]) / (m_Cum[i + 1] - m_Cum[i]);
                        dir = (m_W[i + 1] - m_W[i]).normalized;
                        return m_W[i] + f * (m_W[i + 1] - m_W[i]);
                    }
                }

                dir = (m_W[m_W.Length - 1] - m_W[m_W.Length - 2]).normalized;
                return m_W[m_W.Length - 1];
            }

            public Vector2 Target(Vector2 p)
            {
                float bestD = float.MaxValue, bestS = -1f;
                for (int i = 0; i + 1 < m_W.Length; i++)
                {
                    float L = m_Cum[i + 1] - m_Cum[i];
                    if (L <= 0f || m_Cum[i + 1] < m_S - 0.5f || m_Cum[i] > m_S + 5f) continue;
                    Vector2 a = m_W[i], b = m_W[i + 1];
                    float t = Mathf.Clamp01(Vector2.Dot(p - a, b - a) / (L * L));
                    float sp = m_Cum[i] + t * L;
                    if (sp < m_S - 0.5f || sp > m_S + 5f) continue;
                    float d = (p - (a + t * (b - a))).magnitude;
                    if (d < bestD) { bestD = d; bestS = sp; }
                }

                if (bestS >= 0f) m_S = Mathf.Max(m_S, bestS);
                Vector2 dir;
                return At(Mathf.Min(Length, m_S + m_Look), out dir);
            }
        }

        static float CrossTrack(Vector2 p, Vector2[] w)
        {
            float best = float.MaxValue;
            for (int i = 0; i + 1 < w.Length; i++)
            {
                Vector2 a = w[i], b = w[i + 1];
                float L2 = Mathf.Max((b - a).sqrMagnitude, 1e-9f);
                float t = Mathf.Clamp01(Vector2.Dot(p - a, b - a) / L2);
                best = Mathf.Min(best, (p - (a + t * (b - a))).magnitude);
            }

            return best;
        }

        /// <summary>
        /// campus_route_drive.py: SULB to Calumet Hall along the route of campus_manifest.json, starting 3 m along it,
        /// pure pursuit on the true pose (lookahead 1.5 m; forward 0.9 m/s x cos(heading error), none past 1.2 rad; turn
        /// 2 x error, at most 1.5 rad/s). Measured: metres driven on each surface (what is under the base link every
        /// physics step), the share on lawn, the largest distance from the route line. Pass, as Gazebo: the goal reached
        /// (within 1 m) with no more than 2 m driven on lawn or a building. The route's corners are on curb ramps, so the
        /// cart meets ramps and the lawn's 1.5 cm lip; it never meets a full curb if it follows the line.
        /// </summary>
        [UnityTest]
        public IEnumerator Route_SulbToCalumet_StaysOnThePaths()
        {
            CartRig rig = new CartRig();
            yield return CartTestKit.Load(rig);
            CampusManifest manifest = CartTestKit.Manifest();
            Assert.That(manifest.route != null && manifest.route.WaypointCount >= 2, "the manifest has no route");
            CampusPoint3[] w3 = manifest.route.waypoints;
            Vector2[] w = new Vector2[w3.Length];
            for (int i = 0; i < w.Length; i++) w[i] = new Vector2(w3[i].e, w3[i].n);
            const float speed = 0.9f, lookahead = 1.5f, allowed = 2.0f, startAt = 3.0f;

            Pursuit pursuit = new Pursuit(w, lookahead, 0f);
            Vector2 dir0;
            Vector2 start = pursuit.At(startAt, out dir0);
            rig.Place(OnGround(start, rig.Body), YawToward(dir0));
            yield return CartTestKit.WaitSim(1f);

            Vector2 goal = w[w.Length - 1];
            Dictionary<CampusSurfaceKind, float> on = new Dictionary<CampusSurfaceKind, float>();
            float travelled = 0f, maxXte = 0f, sumXte = 0f, yMin = float.MaxValue, yMax = float.MinValue, pitchMax = 0f;
            int n = 0;
            bool reached = false;
            Vector2 last = start;
            float t0 = Time.fixedTime;
            float limit = 3f * pursuit.Length / rig.Config.drivetrain.max_speed;
            rig.Driver.Step = () =>
            {
                Vector3 p3 = rig.Position;
                Vector2 p = new Vector2(p3.x, p3.z);
                float step = (p - last).magnitude;
                if (step > 0f)
                {
                    float h;
                    CampusSurfaceKind kind;
                    if (!CartTestKit.Ground(p.x, p.y, p3.y + 0.5f, rig.Body, out h, out kind)) kind = CampusSurfaceKind.None;
                    float had;
                    on.TryGetValue(kind, out had);
                    on[kind] = had + step;
                    travelled += step;
                }

                last = p;
                yMin = Mathf.Min(yMin, p3.y);
                yMax = Mathf.Max(yMax, p3.y);
                pitchMax = Mathf.Max(pitchMax, Mathf.Abs(rig.PitchNoseDown) * Mathf.Rad2Deg);
                float xte = CrossTrack(p, w);
                maxXte = Mathf.Max(maxXte, xte);
                sumXte += xte;
                n++;
                if ((goal - p).magnitude < 1f)
                {
                    reached = true;
                    rig.Driver.Forward = 0f;
                    rig.Driver.TurnLeft = 0f;
                    return;
                }

                Vector2 target = pursuit.Target(p);
                float err = Mathf.Atan2(target.y - p.y, target.x - p.x) - rig.Heading;
                err = Mathf.Atan2(Mathf.Sin(err), Mathf.Cos(err));
                rig.Driver.Forward = Mathf.Abs(err) < 1.2f ? speed * Mathf.Max(0f, Mathf.Cos(err)) : 0f;
                rig.Driver.TurnLeft = Mathf.Clamp(2f * err, -1.5f, 1.5f);
            };
            while (!reached && Time.fixedTime - t0 < limit) yield return null;
            rig.Driver.Step = null;
            rig.Driver.Forward = 0f;
            rig.Driver.TurnLeft = 0f;
            float simTime = Time.fixedTime - t0;

            float lawn, building;
            on.TryGetValue(CampusSurfaceKind.Lawn, out lawn);
            on.TryGetValue(CampusSurfaceKind.Building, out building);
            float offPaths = lawn + building;
            StringBuilder surfaces = new StringBuilder();
            foreach (KeyValuePair<CampusSurfaceKind, float> kv in on) surfaces.Append(kv.Key).Append(' ').Append(CartTestKit.F(kv.Value, 1)).Append(" m, ");
            string say = manifest.route.name + " (" + CartTestKit.F(manifest.route.length_m, 1) + " m): reached " + reached + " in "
                + CartTestKit.F(simTime, 1) + " s, driven " + CartTestKit.F(travelled, 1) + " m at " + CartTestKit.F(travelled / Mathf.Max(simTime, 1e-3f), 3)
                + " m/s; on " + surfaces + "lawn + building " + CartTestKit.F(offPaths, 2) + " m (" + CartTestKit.F(100f * offPaths / Mathf.Max(travelled, 1e-3f), 1)
                + " % of the distance; allowed " + allowed + " m); largest distance from the route " + CartTestKit.F(maxXte, 2) + " m, mean "
                + CartTestKit.F(sumXte / Mathf.Max(n, 1), 3) + " m; base height " + CartTestKit.F(yMin, 3) + " to " + CartTestKit.F(yMax, 3)
                + " m; largest pitch " + CartTestKit.F(pitchMax, 1) + " deg; " + rig.LifeOff;
            Debug.Log("[CartTest] route: " + say + ". Simulation only.");
            Assert.That(reached, "did not reach the goal: " + say);
            Assert.That(offPaths, Is.LessThanOrEqualTo(allowed), say);
        }
    }
}
