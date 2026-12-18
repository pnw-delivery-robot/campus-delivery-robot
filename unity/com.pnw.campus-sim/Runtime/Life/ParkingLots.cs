// SPDX-License-Identifier: Apache-2.0
//
// Cars that park and leave in the car park east of the main walk over the day. The props layer stands a car in
// every stall the 2023 aerial photo shows filled (they stay all day); the stalls it shows empty
// (campus_props_manifest.json "stalls", status "empty") fill and empty again with the clock: a car comes along the
// aisle from the row's end nearer a street, turns in and parks nose first; later it backs out, turns, and drives
// off the way it came. Out of sight past the row's end the car is put away.
//
// THE SCHEDULE is a function of the clock alone: for every stall and day a morning visit (arrives 07:12 to 11:30,
// stays 1.2 to 7.2 h) with 80 % chance and an evening one (17:18 to 18:30, 2 to 3.2 h) with 30 %, from
// CampusLife.Hash. The cars move along fixed paths at walking pace or a little more; one waits (holds its place on
// the path) while a person, a rider, another moving car or the cart is within a few metres ahead of it, so it
// never drives through anyone. A pool of cars made by PNW > Build Campus Scene from the props layer's parked cars
// (kinematic, one box collider, marked "vehicle" like them), so the cart's camera and rays see them.
//
// HOW MANY: parking_cars = 0 from Python keeps the empty stalls empty; otherwise they live while decoration is
// on, and stay empty when it is off (a training run sees the photo's cars only, as before). The times, chances,
// speeds and the 7.2 m aisle are CHOSEN; nothing here is PNW's real parking. Simulation only.

using System.Collections.Generic;
using Unity.MLAgents;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>One stall that fills and empties: its middle, its nose and the aisle it is reached from.</summary>
    [System.Serializable]
    public struct ParkingStall
    {
        public string id;
        /// <summary>Middle of the stall (Unity, Y the road level).</summary>
        public Vector3 centre;
        /// <summary>Which way a parked car's nose points (flat, unit).</summary>
        public Vector3 nose;
        /// <summary>Which way a car drives along the aisle when it comes in (flat, unit, across the nose).</summary>
        public Vector3 entry;
        /// <summary>From the stall's middle back to the aisle's middle, metres.</summary>
        public float aisleBack;
        /// <summary>From the aisle point in front of the stall back along the aisle to where a car appears, metres.</summary>
        public float run;
    }

    [AddComponentMenu("PNW Campus Sim/Parking Lots")]
    [DisallowMultipleComponent]
    public sealed class ParkingLots : MonoBehaviour
    {
        public const string ObjectName = "CampusParking";
        public const string Parameter = "parking_cars";
        public const float TurnRadius = 4.5f;
        public const float ForwardSpeed = 3.2f, ReverseSpeed = 1.3f, Acceleration = 1.1f;
        public const uint Seed = 20261220u;

        [SerializeField] ParkingStall[] stalls = new ParkingStall[0];
        [SerializeField] Transform[] cars = new Transform[0];
        [SerializeField] float[] lengths = new float[0];

        enum Phase { Empty, Arriving, Parked, Reversing, Leaving }

        Phase[] m_Phase;
        int[] m_Car;
        float[] m_S;
        float[] m_V;
        int[] m_Hint;
        CampusPolyline[] m_In, m_Back, m_Out;
        Rigidbody[] m_Bodies;
        bool[] m_CarBusy;
        float[] m_Held;
        bool m_On;
        bool m_Frozen;
        bool m_Subscribed;
        double m_NextCheck = double.NegativeInfinity;
        static readonly RaycastHit[] s_Hits = new RaycastHit[12];

        public int StallCount { get { return stalls == null ? 0 : stalls.Length; } }
        public int PoolSize { get { return cars == null ? 0 : cars.Length; } }
        public ParkingStall Stall(int index) { return stalls[index]; }
        public Transform Car(int index) { return cars[index]; }
        public bool Running { get { return m_On; } }

        /// <summary>Cars standing in a stall now, and cars on their way in or out.</summary>
        public void Count(out int parked, out int moving)
        {
            parked = moving = 0;
            for (int i = 0; m_Phase != null && i < m_Phase.Length; i++)
            {
                if (m_Phase[i] == Phase.Parked) parked++;
                else if (m_Phase[i] != Phase.Empty) moving++;
            }
        }

        public void Configure(ParkingStall[] all, Transform[] pool, float[] poolLengths)
        {
            stalls = all;
            cars = pool;
            lengths = poolLengths;
        }

        // ------------------------------------------------------------------ the schedule

        /// <summary>A stall's visits on a day, clock hours (arrive, leave); NaN when there is none.</summary>
        public static void Visits(int stall, long day, out float arrive1, out float leave1, out float arrive2, out float leave2)
        {
            uint s = (uint)stall, d = (uint)(day & 0xffffffff);
            arrive1 = leave1 = arrive2 = leave2 = float.NaN;
            if (CampusLife.Hash01(Seed, s, d * 8u) < 0.8f)
            {
                arrive1 = 7.2f + 4.3f * Mathf.Pow(CampusLife.Hash01(Seed, s, d * 8u + 1u), 1.3f);
                leave1 = Mathf.Min(arrive1 + 1.2f + 6f * CampusLife.Hash01(Seed, s, d * 8u + 2u), 21.5f);
            }

            if (CampusLife.Hash01(Seed, s, d * 8u + 3u) < 0.3f)
            {
                float a = 17.3f + 1.2f * CampusLife.Hash01(Seed, s, d * 8u + 4u);
                if (float.IsNaN(leave1) || leave1 < a - 0.3f)
                {
                    arrive2 = a;
                    leave2 = a + 2f + 1.2f * CampusLife.Hash01(Seed, s, d * 8u + 5u);
                }
            }
        }

        /// <summary>True while the schedule has a car in this stall (from its arrival to its leaving).</summary>
        public static bool Wanted(int stall, double totalClockSeconds)
        {
            long day = (long)System.Math.Floor(totalClockSeconds / 86400.0);
            float hour = (float)((totalClockSeconds - day * 86400.0) / 3600.0);
            float a1, l1, a2, l2;
            Visits(stall, day, out a1, out l1, out a2, out l2);
            return (hour >= a1 && hour < l1) || (hour >= a2 && hour < l2);
        }

        /// <summary>parking_cars when sent (0 keeps the stalls empty), else on while decoration is on.</summary>
        public static bool DecideOn(bool decorOn, float sent)
        {
            if (!float.IsNaN(sent)) return sent >= 0.5f;
            return decorOn;
        }

        // ------------------------------------------------------------------ the paths

        static void Arc(List<Vector3> into, Vector3 centre, Vector3 a, Vector3 b, float radius, int steps)
        {
            // point(t) = centre + radius (a cos t + b sin t), t from 0 to 90 degrees
            for (int k = 1; k <= steps; k++)
            {
                float t = 0.5f * Mathf.PI * k / steps;
                into.Add(centre + radius * (a * Mathf.Cos(t) + b * Mathf.Sin(t)));
            }
        }

        /// <summary>The way in: along the aisle, a quarter turn, into the stall (the car drives forwards).</summary>
        public static CampusPolyline PathIn(ParkingStall st)
        {
            Vector3 n = st.nose, d = st.entry, a = st.centre - n * st.aisleBack;
            float r = TurnRadius;
            List<Vector3> p = new List<Vector3>();
            p.Add(a - d * (r + st.run));
            p.Add(a - d * r);
            Arc(p, a - d * r + n * r, -n, d, r, 10);
            p.Add(st.centre);
            return new CampusPolyline(p);
        }

        /// <summary>Backing out: out of the stall and a quarter turn into the aisle (the car moves backwards).</summary>
        public static CampusPolyline PathBack(ParkingStall st)
        {
            Vector3 n = st.nose, d = st.entry, a = st.centre - n * st.aisleBack;
            float r = TurnRadius;
            List<Vector3> p = new List<Vector3>();
            p.Add(st.centre);
            p.Add(a + n * r);
            Arc(p, a + n * r + d * r, -d, -n, r, 10);
            return new CampusPolyline(p);
        }

        /// <summary>Driving off along the aisle the way it came (forwards).</summary>
        public static CampusPolyline PathOut(ParkingStall st)
        {
            Vector3 n = st.nose, d = st.entry, a = st.centre - n * st.aisleBack;
            List<Vector3> p = new List<Vector3>();
            p.Add(a + d * TurnRadius);
            p.Add(a - d * (TurnRadius + st.run));
            return new CampusPolyline(p);
        }

        // ------------------------------------------------------------------ running

        void Start()
        {
            Respawn();
            if (Academy.IsInitialized)
            {
                Academy.Instance.OnEnvironmentReset += Respawn;
                m_Subscribed = true;
            }
        }

        void OnDestroy()
        {
            if (m_Subscribed && Academy.IsInitialized) Academy.Instance.OnEnvironmentReset -= Respawn;
            m_Subscribed = false;
        }

        /// <summary>For pictures in the editor: parks a car in every stall the schedule fills at this clock hour
        /// (day 0), the others empty. Returns how many.</summary>
        public int PreviewAt(float clockHour)
        {
            m_Phase = null;
            Prepare();
            return Fill(clockHour * 3600.0, true);
        }

        void Prepare()
        {
            int n = StallCount;
            if (m_Phase != null && m_Phase.Length == n) return;
            m_Phase = new Phase[n];
            m_Car = new int[n];
            m_S = new float[n];
            m_V = new float[n];
            m_Hint = new int[n];
            m_Held = new float[n];
            m_In = new CampusPolyline[n];
            m_Back = new CampusPolyline[n];
            m_Out = new CampusPolyline[n];
            for (int i = 0; i < n; i++)
            {
                ParkingStall st = stalls[i];
                st.centre.y = Pedestrians.GroundHeight(st.centre, st.centre.y, s_Hits);
                stalls[i] = st;
                m_In[i] = PathIn(st);
                m_Back[i] = PathBack(st);
                m_Out[i] = PathOut(st);
            }

            m_Bodies = new Rigidbody[PoolSize];
            m_CarBusy = new bool[PoolSize];
            for (int c = 0; c < PoolSize; c++) if (cars[c] != null) m_Bodies[c] = cars[c].GetComponent<Rigidbody>();
        }

        int Fill(double total, bool on)
        {
            for (int c = 0; c < PoolSize; c++)
            {
                m_CarBusy[c] = false;
                if (cars[c] != null) cars[c].gameObject.SetActive(false);
            }

            int placed = 0;
            for (int i = 0; i < StallCount; i++)
            {
                m_Phase[i] = Phase.Empty;
                m_Car[i] = -1;
                if (!on || !Wanted(i, total)) continue;
                int car = FreeCar();
                if (car < 0) continue;
                Take(i, car, Phase.Parked);
                Pose(i, true);
                placed++;
            }

            return placed;
        }

        public void Respawn()
        {
            float sent = float.NaN;
            m_Frozen = false;
            if (Academy.IsInitialized)
            {
                EnvironmentParameters parameters = Academy.Instance.EnvironmentParameters;
                sent = parameters.GetWithDefault(Parameter, float.NaN);
                m_Frozen = parameters.GetWithDefault(Pedestrians.IndustryNavDynamicObjectsParameter, 1f) < 0.5f;
            }

            m_On = DecideOn(CampusLife.DecorOn, sent) && CampusClock.Active != null && StallCount > 0 && PoolSize > 0;
            int n = StallCount;
            Prepare();
            double total;
            CampusClock.TryGetTotalSeconds(out total);
            int placed = Fill(total, m_On);
            m_NextCheck = double.NegativeInfinity;
            if (m_On)
            {
                Debug.Log("[Parking] " + placed + " of " + n + " stalls the aerial photo shows empty have a car now (" + CampusClock.Format(CampusClock.Active.SecondsOfDay)
                    + "); a pool of " + PoolSize + " cars comes and goes with the clock. Times are chosen. Simulation only.");
            }
        }

        int FreeCar()
        {
            for (int c = 0; c < PoolSize; c++) if (!m_CarBusy[c] && cars[c] != null) return c;
            return -1;
        }

        void Take(int stall, int car, Phase phase)
        {
            m_CarBusy[car] = true;
            m_Car[stall] = car;
            m_Phase[stall] = phase;
            m_S[stall] = 0f;
            m_V[stall] = 0f;
            m_Hint[stall] = 0;
            m_Held[stall] = 0f;
            cars[car].gameObject.SetActive(true);
        }

        void Release(int stall)
        {
            int car = m_Car[stall];
            if (car >= 0)
            {
                m_CarBusy[car] = false;
                cars[car].gameObject.SetActive(false);
            }

            m_Car[stall] = -1;
            m_Phase[stall] = Phase.Empty;
        }

        CampusPolyline PathOf(int stall)
        {
            switch (m_Phase[stall])
            {
                case Phase.Arriving: return m_In[stall];
                case Phase.Reversing: return m_Back[stall];
                case Phase.Leaving: return m_Out[stall];
                default: return null;
            }
        }

        void FixedUpdate()
        {
            if (!m_On || m_Frozen) return;
            double total;
            if (!CampusClock.TryGetTotalSeconds(out total)) return;
            int n = StallCount;
            if (CampusLife.SimTime >= m_NextCheck)
            {
                m_NextCheck = CampusLife.SimTime + 1.0;
                for (int i = 0; i < n; i++)
                {
                    bool wanted = Wanted(i, total);
                    if (wanted && m_Phase[i] == Phase.Empty)
                    {
                        int car = FreeCar();
                        if (car >= 0)
                        {
                            Take(i, car, Phase.Arriving);
                            Pose(i, true);
                        }
                    }
                    else if (!wanted && m_Phase[i] == Phase.Parked)
                    {
                        m_Phase[i] = Phase.Reversing;
                        m_S[i] = 0f;
                        m_V[i] = 0f;
                        m_Hint[i] = 0;
                    }
                }
            }

            float dt = Time.fixedDeltaTime;
            for (int i = 0; i < n; i++)
            {
                CampusPolyline path = PathOf(i);
                if (path == null) continue;
                bool reverse = m_Phase[i] == Phase.Reversing;
                float top = reverse ? ReverseSpeed : ForwardSpeed;
                float left = path.Length - m_S[i];
                float wanted = Mathf.Min(top, Traffic.SpeedForRoom(left, Acceleration) + 0.15f);
                if (Blocked(i, path, reverse)) wanted = 0f;
                m_V[i] = Mathf.MoveTowards(m_V[i], wanted, (wanted < m_V[i] ? 3f : Acceleration) * dt);
                m_S[i] = Mathf.Min(path.Length, m_S[i] + m_V[i] * dt);
                if (m_S[i] >= path.Length - 0.01f)
                {
                    if (m_Phase[i] == Phase.Arriving) { m_Phase[i] = Phase.Parked; m_S[i] = 0f; Pose(i, false); continue; }
                    if (m_Phase[i] == Phase.Reversing) { m_Phase[i] = Phase.Leaving; m_S[i] = 0f; m_V[i] = 0f; m_Hint[i] = 0; continue; }
                    Release(i);
                    continue;
                }

                Pose(i, false);
            }
        }

        /// <summary>A person, a rider, a moving car or the cart within a few metres ahead of the way this car moves.</summary>
        bool Blocked(int stall, CampusPolyline path, bool reverse)
        {
            int car = m_Car[stall];
            if (car < 0 || cars[car] == null) return false;
            Transform t = cars[car];
            int hint = m_Hint[stall];
            Vector3 moving;
            path.Evaluate(m_S[stall], ref hint, out moving);
            float half = car < lengths.Length ? 0.5f * lengths[car] : 2.4f;
            Vector3 origin = t.position + Vector3.up * 0.8f;
            int n = Physics.SphereCastNonAlloc(origin, 0.9f, moving, s_Hits, half + 2.5f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            for (int k = 0; k < n; k++)
            {
                Collider c = s_Hits[k].collider;
                if (c == null || c.transform.IsChildOf(t)) continue;
                Rigidbody body = s_Hits[k].rigidbody;
                if (c.GetComponentInParent<PedestrianFigure>() != null) return true;
                if (body != null && !body.isKinematic) return true;                     // the cart
                if (c.GetComponentInParent<Cyclists>() != null) return true;
                if (body != null && c.GetComponentInParent<Traffic>() != null) return true;
                // Another car of the car park: the one in the stall listed first goes first (no two wait for each other).
                ParkingLots lot = c.GetComponentInParent<ParkingLots>();
                if (lot == this && body != null)
                {
                    int other = StallOfCar(body.transform);
                    if (other >= 0 && other < stall) return true;
                }
            }

            return false;
        }

        int StallOfCar(Transform car)
        {
            for (int i = 0; i < StallCount; i++)
            {
                if (m_Car[i] >= 0 && cars[m_Car[i]] == car) return m_Phase[i] == Phase.Parked ? -1 : i;
            }

            return -1;
        }

        void Pose(int stall, bool teleport)
        {
            int car = m_Car[stall];
            if (car < 0 || cars[car] == null) return;
            ParkingStall st = stalls[stall];
            Vector3 position, nose;
            CampusPolyline path = PathOf(stall);
            if (path == null)
            {
                position = st.centre;
                nose = st.nose;
            }
            else
            {
                Vector3 direction;
                position = path.Evaluate(m_S[stall], ref m_Hint[stall], out direction);
                nose = m_Phase[stall] == Phase.Reversing ? -direction : direction;
            }

            position.y = st.centre.y;
            Quaternion rotation = Quaternion.LookRotation(nose, Vector3.up);
            Rigidbody body = m_Bodies[car];
            if (body != null && !teleport && Application.isPlaying)
            {
                body.MovePosition(position);
                body.MoveRotation(rotation);
            }
            else
            {
                cars[car].SetPositionAndRotation(position, rotation);
            }
        }
    }
}
