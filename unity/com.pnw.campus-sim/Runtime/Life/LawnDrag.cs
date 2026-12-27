// SPDX-License-Identifier: Apache-2.0
//
// Grass holds the cart back. Jih (9 Dec 2026): "the main idea is that the cart stay on path, if it deviates then
// yes, it should struggle."
//
// THE LAW (the Gazebo simulator's, cart_gazebo/plugins/terrain_drag.py at the tag gazebo-final, and its report
// docs/reports/2026-12-09-grass/): every wheel whose contact is on lawn is pushed back with
//
//     F = (crr + crr_per_mps x speed) x (the weight that wheel carries)        crr = 0.2, crr_per_mps = 0.2 per m/s
//
// against its motion; below 0.05 m/s the force fades to zero with the speed, so a standing wheel is not pushed.
// The weight per wheel is its standing share: the smallest set of loads that adds up to the weight and balances
// about the centre of mass (51 N on each driven wheel and 31 N on each caster for the cart of cart.json, 166 N).
// BOTH NUMBERS ARE CHOSEN, NOT MEASURED (worlds_src/pnw_hammond_extra.yaml ground.turf); nothing here says how
// the real cart drives on real grass.
//
// WHICH WHEELS: every wheel, casters included, as in Gazebo. With the driven wheels alone the motors would never
// notice the lawn: each side would carry 51 N of drag, and the 22.9 N a motor sustains (2.29 N.m on a 0.1 m wheel)
// holds that up to 1.23 m/s, above the cart's top speed. Set includeCasters false to see that.
//
// HOW IT SLOWS THE CART, since 18 Dec 2026: the cart drives on its physical running gear (Runtime/Bridge/
// CartRunningGear.cs: motored wheels, swivel casters, tyre friction), so the law is applied as forces, at each wheel
// on lawn against that wheel's own motion, exactly as the Gazebo plugin did, and the motors (WheelMotor: the torque
// line and the current limit, CartAgent.WheelTorqueLimitNm) answer it. With both wheels of a side on lawn the cart
// settles where the motor's torque meets the drag: at the default 4.59 N.m limit the torque line is the bound, about
// 0.62 m/s; at the motor's continuous 2.29 N.m, about 0.38 m/s (the Gazebo grass test ran 2.26). The standing loads use
// the whole cart (CartAgent.TryWholeMassAndCom: body, payload, wheels and casters).
//
// THE FIRST MODEL (a cart without running gear: CartAgent sets the body's forward speed and turn rate every physics
// step from two wheel speeds, so a force added to the Rigidbody would be undone one step later). There each side of the
// cart (driven wheel plus caster) gets a motor with a torque cap: the side's speed changes by
//     (motor force + lawn force) / (the side's share of the mass) x dt,
// with the motor force no more than torque / wheel radius. On a walk nothing changes (the drive's own limits ask
// at most 2.5 m/s2 x 8.4 kg = 21 N of a side, under the 22.9 N cap). On lawn a side settles where drag = cap:
// 0.38 m/s with both wheels of a side on grass at 2.29 N.m; one side on grass pulls the cart towards the lawn.
// The cap is cart.json drivetrain.motor.continuous_torque (2.29 N.m) unless set here; at the 4.59 N.m flat cap the
// Gazebo simulator used by default the lawn does not slow the cart, as its report says.
// Without a CartAgent (another script driving the Rigidbody by forces) the law is applied as forces at each wheel,
// exactly as the Gazebo plugin did.
//
// The lawn is whatever a short ray down from a wheel's centre meets first marked CampusSurface "lawn": the truth
// layer's collision_turf, 1.5 cm above the walks wherever the ground is lawn (tools/campus_ground.py).
//
// Compiles in Unity 6000.3.30f1 since 10 Dec 2026, run in Play mode since 18 Dec (log/LOG.md). The arithmetic (LawnDragLaw) is checked by EditMode tests that need no physics
// (Tests/EditMode/CampusLifeTests.cs). Unity API, each checked in UnityCsReference 6000.3.30f1:
// Modules/Physics/ScriptBindings/Physics.bindings.cs RaycastNonAlloc(Vector3, Vector3, RaycastHit[], float, int,
// QueryTriggerInteraction), DefaultRaycastLayers, gravity; Rigidbody.bindings.cs mass, centerOfMass, isKinematic,
// GetPointVelocity, AddForceAtPosition; RaycastHit.bindings.cs collider, rigidbody.

using System;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>The lawn's rolling resistance as plain arithmetic, so tests can check it without physics.</summary>
    public static class LawnDragLaw
    {
        /// <summary>Rolling resistance coefficient on lawn at zero speed. Chosen, not measured.</summary>
        public const float DefaultCrr = 0.2f;

        /// <summary>Growth of the coefficient per m/s. Chosen, not measured.</summary>
        public const float DefaultCrrPerMps = 0.2f;

        /// <summary>Below this speed the force fades to zero with the speed (terrain_drag.py FADE_BELOW_MPS).</summary>
        public const float DefaultFadeBelowMps = 0.05f;

        /// <summary>
        /// The lawn's push on one wheel in newtons, always zero or positive; it acts against the wheel's motion.
        /// (crr + crrPerMps x speed) x load, scaled by speed / fadeBelowMps under fadeBelowMps.
        /// </summary>
        public static float Force(float loadNewtons, float speedMps, float crr, float crrPerMps, float fadeBelowMps)
        {
            if (loadNewtons <= 0f)
            {
                return 0f;
            }

            float speed = Math.Abs(speedMps);
            float force = (crr + crrPerMps * speed) * loadNewtons;
            if (fadeBelowMps > 0f && speed < fadeBelowMps)
            {
                force *= speed / fadeBelowMps;
            }

            return Math.Max(0f, force);
        }

        /// <summary>The law with the default numbers.</summary>
        public static float Force(float loadNewtons, float speedMps)
        {
            return Force(loadNewtons, speedMps, DefaultCrr, DefaultCrrPerMps, DefaultFadeBelowMps);
        }

        /// <summary>
        /// The speed at which the lawn's drag on loadOnLawnNewtons equals motorForceNewtons, above the fade: where a
        /// side held back by a capped motor settles. Infinity when there is no load on lawn; 0 when the motor
        /// cannot even overcome crr.
        /// </summary>
        public static float SustainedSpeed(float motorForceNewtons, float loadOnLawnNewtons, float crr, float crrPerMps)
        {
            if (loadOnLawnNewtons <= 0f)
            {
                return float.PositiveInfinity;
            }

            float ratio = motorForceNewtons / loadOnLawnNewtons;
            if (crrPerMps <= 0f)
            {
                return ratio >= crr ? float.PositiveInfinity : 0f;
            }

            return Math.Max(0f, (ratio - crr) / crrPerMps);
        }

        /// <summary>
        /// The weight each wheel carries standing still on level ground: the smallest set of loads (least squares,
        /// minimum norm) that adds up to weightNewtons and has no moment about the centre of mass, negatives set to
        /// zero and the rest scaled back up to the weight. The same as terrain_drag.py standing_loads.
        /// Wheel and centre positions are on the ground plan in any one frame (metres).
        /// </summary>
        public static float[] StandingLoads(float weightNewtons, float comA, float comB, float[] wheelA, float[] wheelB)
        {
            int n = wheelA == null ? 0 : wheelA.Length;
            float[] loads = new float[n];
            if (n == 0 || wheelB == null || wheelB.Length != n)
            {
                return loads;
            }

            // A is 3 x n: rows [1 ... 1], [a_i - comA], [b_i - comB]; b = (W, 0, 0). x = A^T (A A^T)^-1 b.
            double[] ra = new double[n];
            double[] rb = new double[n];
            for (int i = 0; i < n; i++)
            {
                ra[i] = wheelA[i] - comA;
                rb[i] = wheelB[i] - comB;
            }

            double s1 = n, sa = 0, sb = 0, saa = 0, sab = 0, sbb = 0;
            for (int i = 0; i < n; i++)
            {
                sa += ra[i];
                sb += rb[i];
                saa += ra[i] * ra[i];
                sab += ra[i] * rb[i];
                sbb += rb[i] * rb[i];
            }

            // M = A A^T (symmetric 3 x 3); solve M y = (W, 0, 0), then x = A^T y.
            double[,] m = { { s1, sa, sb }, { sa, saa, sab }, { sb, sab, sbb } };
            double[] y;
            if (!Solve3(m, new double[] { weightNewtons, 0.0, 0.0 }, out y))
            {
                for (int i = 0; i < n; i++)
                {
                    loads[i] = weightNewtons / n;
                }

                return loads;
            }

            double sum = 0.0;
            double[] x = new double[n];
            for (int i = 0; i < n; i++)
            {
                x[i] = Math.Max(0.0, y[0] + y[1] * ra[i] + y[2] * rb[i]);
                sum += x[i];
            }

            for (int i = 0; i < n; i++)
            {
                loads[i] = sum > 0.0 ? (float)(x[i] * weightNewtons / sum) : weightNewtons / n;
            }

            return loads;
        }

        /// <summary>Gaussian elimination with partial pivoting for 3 x 3. False when singular.</summary>
        static bool Solve3(double[,] a, double[] b, out double[] x)
        {
            double[,] m = (double[,])a.Clone();
            double[] r = (double[])b.Clone();
            x = new double[3];
            for (int col = 0; col < 3; col++)
            {
                int pivot = col;
                for (int row = col + 1; row < 3; row++)
                {
                    if (Math.Abs(m[row, col]) > Math.Abs(m[pivot, col]))
                    {
                        pivot = row;
                    }
                }

                if (Math.Abs(m[pivot, col]) < 1e-12)
                {
                    return false;
                }

                if (pivot != col)
                {
                    for (int k = 0; k < 3; k++)
                    {
                        double t = m[col, k];
                        m[col, k] = m[pivot, k];
                        m[pivot, k] = t;
                    }

                    double tr = r[col];
                    r[col] = r[pivot];
                    r[pivot] = tr;
                }

                for (int row = col + 1; row < 3; row++)
                {
                    double f = m[row, col] / m[col, col];
                    for (int k = col; k < 3; k++)
                    {
                        m[row, k] -= f * m[col, k];
                    }

                    r[row] -= f * r[col];
                }
            }

            for (int row = 2; row >= 0; row--)
            {
                double s = r[row];
                for (int k = row + 1; k < 3; k++)
                {
                    s -= m[row, k] * x[k];
                }

                x[row] = s / m[row, row];
            }

            return true;
        }

        /// <summary>
        /// One side of the cart over one physics step. The drive wants the side to go from currentMps to desiredMps;
        /// a motor that pushes at most motorForceMaxNewtons and the lawn's drag (dragNewtons, against the motion)
        /// decide what it gets. The drag can stop a side, never turn it round. With no cap (0 or less) the motor
        /// covers any drag and the side gets what the drive asked for.
        /// </summary>
        public static float StepSideSpeed(float currentMps, float desiredMps, float dragNewtons, float motorForceMaxNewtons,
            float sideMassKg, float dt)
        {
            if (motorForceMaxNewtons <= 0f || sideMassKg <= 0f || dt <= 0f)
            {
                return desiredMps;
            }

            float direction = currentMps > 0f ? 1f : (currentMps < 0f ? -1f : 0f);
            float lawn = -direction * Math.Max(0f, dragNewtons);
            float wanted = sideMassKg * (desiredMps - currentMps) / dt - lawn;
            float motor = Math.Max(-motorForceMaxNewtons, Math.Min(motorForceMaxNewtons, wanted));
            float next = currentMps + (motor + lawn) / sideMassKg * dt;
            if (direction != 0f && next * direction < 0f && desiredMps * direction >= 0f)
            {
                next = 0f;
            }

            return next;
        }
    }

    /// <summary>
    /// On the cart: finds which wheels stand on lawn each physics step and holds the cart back there. Added by
    /// PNW &gt; Add Cart To Scene. See the file header for the law, its source and its limits.
    /// </summary>
    [AddComponentMenu("PNW Campus Sim/Lawn Drag")]
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody))]
    public sealed class LawnDrag : MonoBehaviour
    {
        /// <summary>Side of a wheel: +1 left, -1 right (the cart's own left, seen from behind).</summary>
        public const int Left = 1;
        public const int Right = -1;

        [Header("Wheels (filled in by PNW > Add Cart To Scene)")]
        [Tooltip("The wheel centres: the two driven wheels and the two casters.")]
        [SerializeField] Transform[] wheels = new Transform[0];
        [Tooltip("Radius of each wheel, metres.")]
        [SerializeField] float[] wheelRadii = new float[0];
        [Tooltip("+1 for a wheel on the cart's left, -1 on its right.")]
        [SerializeField] int[] wheelSides = new int[0];
        [Tooltip("True for a driven wheel, false for a caster.")]
        [SerializeField] bool[] wheelDriven = new bool[0];

        [Header("The law (chosen, not measured)")]
        [Tooltip("Rolling resistance on lawn at zero speed (ground.turf crr).")]
        [SerializeField] float crr = LawnDragLaw.DefaultCrr;
        [Tooltip("Its growth per m/s (ground.turf crr_per_mps).")]
        [SerializeField] float crrPerMps = LawnDragLaw.DefaultCrrPerMps;
        [Tooltip("Below this speed the force fades to zero.")]
        [SerializeField] float fadeBelowMps = LawnDragLaw.DefaultFadeBelowMps;
        [Tooltip("Casters on lawn add drag too, as in the Gazebo simulator. Off: driven wheels only.")]
        [SerializeField] bool includeCasters = true;

        [Header("Motor")]
        [Tooltip("Torque cap of one driven wheel's motor, N.m. 0: cart.json drivetrain.motor.continuous_torque.")]
        [SerializeField] float motorTorqueNm;
        [Tooltip("Driven wheel radius, metres. 0: the radius listed for the first driven wheel.")]
        [SerializeField] float driveWheelRadius;

        [Header("Probe")]
        [Tooltip("The ray down from a wheel's centre reaches this far below the wheel's bottom, metres.")]
        [SerializeField] float probeBelowWheel = 0.15f;

        static readonly RaycastHit[] s_Hits = new RaycastHit[16];

        Rigidbody m_Body;
        CartAgent m_Agent;
        float[] m_Loads = new float[0];
        bool[] m_OnLawn = new bool[0];
        float[] m_Force = new float[0];
        float m_SideMassLeft;
        float m_SideMassRight;
        float m_ProbedAt = -1f;
        bool m_Ready;

        /// <summary>Standing load on each wheel, newtons (same order as the wheels).</summary>
        public float[] Loads { get { return m_Loads; } }

        /// <summary>Which wheels stood on lawn at the last probe.</summary>
        public bool[] OnLawn { get { return m_OnLawn; } }

        /// <summary>The lawn's push on each wheel at the last step, newtons.</summary>
        public float[] Forces { get { return m_Force; } }

        public int WheelCount { get { return wheels == null ? 0 : wheels.Length; } }

        public float Crr { get { return crr; } set { crr = value; } }
        public float CrrPerMps { get { return crrPerMps; } set { crrPerMps = value; } }
        public bool IncludeCasters { get { return includeCasters; } set { includeCasters = value; } }

        /// <summary>The cap in N.m used: the inspector's, else cart.json's continuous torque, else 0 (no cap).</summary>
        public float MotorTorqueNm
        {
            get
            {
                if (motorTorqueNm > 0f) return motorTorqueNm;
                CartConfig config = m_Agent != null ? m_Agent.Config : null;
                if (config != null && config.drivetrain != null && config.drivetrain.motor != null)
                {
                    return Math.Max(0f, config.drivetrain.motor.continuous_torque);
                }

                return 0f;
            }
            set { motorTorqueNm = value; }
        }

        /// <summary>Most force one driven wheel can push with, newtons: torque cap over wheel radius.</summary>
        public float MotorForceMaxNewtons
        {
            get
            {
                float radius = DriveRadius();
                return radius > 0f ? MotorTorqueNm / radius : 0f;
            }
        }

        /// <summary>Called by PNW &gt; Add Cart To Scene.</summary>
        public void Configure(Transform[] wheelCentres, float[] radii, int[] sides, bool[] driven, float torqueNm, float wheelRadius)
        {
            wheels = wheelCentres ?? new Transform[0];
            wheelRadii = radii ?? new float[0];
            wheelSides = sides ?? new int[0];
            wheelDriven = driven ?? new bool[0];
            motorTorqueNm = torqueNm;
            driveWheelRadius = wheelRadius;
            m_Ready = false;
        }

        void Awake()
        {
            m_Body = GetComponent<Rigidbody>();
            m_Agent = GetComponent<CartAgent>();
        }

        void Start()
        {
            Prepare();
        }

        /// <summary>
        /// Works out the standing loads from the Rigidbody's mass and centre of mass (CartAgent sets both from
        /// cart.json in its Initialize, which runs from its OnEnable, before any Start).
        /// </summary>
        public void Prepare()
        {
            if (m_Body == null) m_Body = GetComponent<Rigidbody>();
            if (m_Agent == null) m_Agent = GetComponent<CartAgent>();
            int n = WheelCount;
            m_Loads = new float[n];
            m_OnLawn = new bool[n];
            m_Force = new float[n];
            if (n == 0 || m_Body == null)
            {
                m_Ready = true;
                return;
            }

            float[] a = new float[n];
            float[] b = new float[n];
            for (int i = 0; i < n; i++)
            {
                Vector3 local = wheels[i] != null ? transform.InverseTransformPoint(wheels[i].position) : Vector3.zero;
                a[i] = local.x;
                b[i] = local.z;
            }

            // Rigidbody.centerOfMass is in the Rigidbody's local frame, the frame of the wheels above. With the running
            // gear the body carries only part of the weight; the cart's agent knows the whole.
            Vector3 com = m_Body.centerOfMass;
            float mass = m_Body.mass;
            if (m_Agent != null && m_Agent.UsesRunningGear)
            {
                m_Agent.TryWholeMassAndCom(out mass, out com);
            }

            float weight = mass * Physics.gravity.magnitude;
            m_Loads = LawnDragLaw.StandingLoads(weight, com.x, com.z, a, b);

            float left = 0f, right = 0f;
            for (int i = 0; i < n; i++)
            {
                if (Side(i) == Left) left += m_Loads[i]; else right += m_Loads[i];
            }

            float total = left + right;
            m_SideMassLeft = total > 0f ? mass * left / total : 0.5f * mass;
            m_SideMassRight = total > 0f ? mass * right / total : 0.5f * mass;
            m_Ready = true;
        }

        void FixedUpdate()
        {
            EnsureProbed();
            if (!DriveTakesCare())
            {
                ApplyAsForces();
            }
        }

        /// <summary>True when CartAgent's first, speed-set model applies the drag through LimitWheelSpeeds; with the running gear, false.</summary>
        bool DriveTakesCare()
        {
            return m_Agent != null && m_Agent.isActiveAndEnabled && m_Agent.Config != null && m_Agent.Config.HasDriveLimits
                && !m_Agent.UsesRunningGear;
        }

        /// <summary>Probes every wheel once per physics step, whoever asks first.</summary>
        public void EnsureProbed()
        {
            if (!m_Ready) Prepare();
            if (m_ProbedAt == Time.fixedTime) return;
            m_ProbedAt = Time.fixedTime;
            for (int i = 0; i < WheelCount; i++)
            {
                m_OnLawn[i] = Counts(i) && IsOnLawn(i);
            }
        }

        bool Counts(int i)
        {
            return wheels[i] != null && (includeCasters || IsDriven(i));
        }

        bool IsDriven(int i)
        {
            return wheelDriven != null && i < wheelDriven.Length && wheelDriven[i];
        }

        int Side(int i)
        {
            return wheelSides != null && i < wheelSides.Length && wheelSides[i] < 0 ? Right : Left;
        }

        float Radius(int i)
        {
            return wheelRadii != null && i < wheelRadii.Length ? wheelRadii[i] : 0.1f;
        }

        float DriveRadius()
        {
            if (driveWheelRadius > 0f) return driveWheelRadius;
            for (int i = 0; i < WheelCount; i++)
            {
                if (IsDriven(i)) return Radius(i);
            }

            return 0f;
        }

        /// <summary>What the first collider under the wheel that is not the cart says it is.</summary>
        bool IsOnLawn(int i)
        {
            Vector3 centre = wheels[i].position;
            float reach = Radius(i) + Math.Max(0.01f, probeBelowWheel);

            // Physics.bindings.cs: RaycastNonAlloc(Vector3 origin, Vector3 direction, RaycastHit[] results,
            // float maxDistance, int layerMask, QueryTriggerInteraction). Hits come back in no particular order.
            int count = Physics.RaycastNonAlloc(centre, Vector3.down, s_Hits, reach, Physics.DefaultRaycastLayers,
                QueryTriggerInteraction.Ignore);
            float nearest = float.MaxValue;
            CampusSurfaceKind kind = CampusSurfaceKind.None;
            for (int h = 0; h < count; h++)
            {
                Collider hit = s_Hits[h].collider;
                if (hit == null || (m_Body != null && hit.attachedRigidbody == m_Body)) continue;
                if (s_Hits[h].distance < nearest)
                {
                    nearest = s_Hits[h].distance;
                    kind = CampusSurface.KindOf(s_Hits[h]);
                }
            }

            return kind == CampusSurfaceKind.Lawn;
        }

        /// <summary>The lawn's drag on one side's wheels at this side speed, newtons.</summary>
        public float SideDrag(int side, float sideSpeedMps)
        {
            EnsureProbed();
            float drag = 0f;
            for (int i = 0; i < WheelCount; i++)
            {
                if (Side(i) != side) continue;
                float f = m_OnLawn[i] ? LawnDragLaw.Force(m_Loads[i], sideSpeedMps, crr, crrPerMps, fadeBelowMps) : 0f;
                m_Force[i] = f;
                drag += f;
            }

            return drag;
        }

        /// <summary>
        /// Called by CartAgent's drive every physics step, after its acceleration limits: the two side speeds the
        /// drive wants (left, right, m/s) become what a capped motor gets against the lawn's drag.
        /// </summary>
        public void LimitWheelSpeeds(float leftBefore, float rightBefore, ref float left, ref float right, float dt)
        {
            if (!isActiveAndEnabled) return;
            float cap = MotorForceMaxNewtons;
            float dragLeft = SideDrag(Left, leftBefore);
            float dragRight = SideDrag(Right, rightBefore);
            left = LawnDragLaw.StepSideSpeed(leftBefore, left, dragLeft, cap, m_SideMassLeft, dt);
            right = LawnDragLaw.StepSideSpeed(rightBefore, right, dragRight, cap, m_SideMassRight, dt);
        }

        /// <summary>The running gear (or no drive model): the Gazebo plugin's way, a force at each wheel against its own motion.</summary>
        void ApplyAsForces()
        {
            if (m_Body == null || m_Body.isKinematic) return;
            for (int i = 0; i < WheelCount; i++)
            {
                m_Force[i] = 0f;
                if (!m_OnLawn[i]) continue;
                Vector3 at = wheels[i].position;
                Vector3 v = m_Body.GetPointVelocity(at);
                v.y = 0f;
                float speed = v.magnitude;
                if (speed < 1e-4f) continue;
                float f = LawnDragLaw.Force(m_Loads[i], speed, crr, crrPerMps, fadeBelowMps);
                m_Force[i] = f;
                m_Body.AddForceAtPosition(-v / speed * f, at);
            }
        }

        void OnDrawGizmosSelected()
        {
            if (wheels == null) return;
            for (int i = 0; i < wheels.Length; i++)
            {
                if (wheels[i] == null) continue;
                bool lawn = m_OnLawn != null && i < m_OnLawn.Length && m_OnLawn[i];
                Gizmos.color = lawn ? new Color(0.9f, 0.3f, 0.1f) : new Color(0.2f, 0.8f, 0.3f);
                Gizmos.DrawWireSphere(wheels[i].position, Radius(i));
            }
        }
    }
}
