// SPDX-License-Identifier: Apache-2.0
//
// Cars on the streets round the campus: Woodmar Avenue, 173rd Street and 169th Street (campus_life.json,
// CampusLifeData). Each car keeps to its lane, 1.7 m right of the street's centre line, at up to the street's
// speed limit (chosen numbers, see tools/unity_life.py), and stops
//   * behind the car in front,
//   * at an all-way stop where two of the streets meet: a full stop, a wait, one car through at a time,
//   * for a walkway crossing while a person or the cart is at it or on it,
//   * for the cart anywhere on the roadway ahead, and for a person in its lane.
// A car never steers round anything and never reverses. At the end of its street (out of sight, the streets are
// carried on past the model) it starts again at the other end of its lane.
//
// THE CARS are made by PNW > Build Campus Scene (Editor/CampusLifeBuilder.cs) from the parked cars of the props
// layer: a pool of kinematic bodies with one box collider each, marked CampusSurface "vehicle" like the parked
// ones, so the cart's rays and camera meet them. In the Editor they stand where they will start.
//
// HOW MANY: the environment parameter vehicle_count when Python sent it; otherwise the inspector's count, and
// none when decoration is off (CampusLife.DecorOn: a trainer is connected, or there is no graphics device).
// dynamic_objects_enabled = 0 (IndustryNav) makes them stand. Every reset of the Academy puts them back.
//
// DETERMINISTIC: places and speeds come from the seed (CampusLife.Hash), motion from FixedUpdate steps. No
// allocation after Start.
//
// Simulation only: nothing about real traffic at PNW. Speed limits and the all-way stops are chosen.
//
// Unity API: Rigidbody.MovePosition / MoveRotation for kinematic bodies (Modules/Physics/ScriptBindings/Dynamics.bindings.cs),
// Academy as in Pedestrians.cs.

using System.Collections.Generic;
using Unity.MLAgents;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Traffic")]
    [DisallowMultipleComponent]
    public sealed class Traffic : MonoBehaviour
    {
        public const string ObjectName = "CampusTraffic";
        public const string VehicleCountParameter = "vehicle_count";

        public const float Acceleration = 1.6f;       // m/s2, pulling away
        public const float Braking = 2.4f;            // m/s2, planned
        public const float HardBraking = 6.5f;        // m/s2, the most a car does
        public const float StandingGap = 2.5f;        // m, bumper to whatever it stopped for
        public const float StopWaitSeconds = 1.5f;    // s at an all-way stop
        public const float CrossingHalfWidth = 2.5f;  // m, a walkway crossing either side of its line
        public const float CrossingWaitReach = 2.0f;  // m beyond the kerb: someone there is about to cross

        [Tooltip("How many cars drive when Python sends no vehicle_count.")]
        [Range(0, 64)]
        [SerializeField] int count = 10;
        [Tooltip("The same cars in the same places for the same seed.")]
        [SerializeField] int seed = 20261216;
        [Tooltip("Unity Y of the road surface, metres (campus road level).")]
        [SerializeField] float roadY;
        [SerializeField] CampusLifeData data;
        [Tooltip("The pool of cars, made by PNW > Build Campus Scene. Forward (+Z) is the nose.")]
        [SerializeField] Transform[] vehicles = new Transform[0];
        [Tooltip("Bumper to bumper, metres, one per car.")]
        [SerializeField] float[] lengths = new float[0];
        [Tooltip("The cart. Empty: the first CartAgent in the scene.")]
        [SerializeField] Transform cart;

        sealed class Lane
        {
            public int street;
            public CampusPolyline line;
            public float speed;
            public float halfWidth;
            public float offset;
            public float[] stopAt;       // along the lane, ascending
            public int[] stopIndex;      // crossing or junction index
            public bool[] stopIsJunction;
            public float[] crossingAt;   // per crossing of the file: along this lane, or NaN
            public float cartAt;         // along the lane, NaN when the cart is not on this roadway
            public float[] personAt = new float[MaxPeoplePerLane];
            public int people;
        }

        const int MaxPeoplePerLane = 16;

        Lane[] m_Lanes = new Lane[0];
        Rigidbody[] m_Bodies;
        int[] m_Lane;
        float[] m_S;
        float[] m_V;
        float[] m_Factor;
        int[] m_Hint;
        int[] m_NextStop;
        float[] m_Waited;
        bool[] m_Cleared;
        int[] m_JunctionHolder;
        bool[] m_CrossingBusy;
        Vector3[] m_CrossingPoint;
        float[] m_CrossingReach;
        int m_Active;
        bool m_Frozen;
        bool m_Built;
        bool m_Subscribed;
        float m_NextLook;
        Rigidbody m_CartBody;
        Pedestrians m_People;
        Cyclists m_Cyclists;

        public int PoolSize { get { return vehicles == null ? 0 : vehicles.Length; } }
        public int ActiveCount { get { return m_Active; } }
        public int InspectorCount { get { return count; } }
        public int LaneCount { get { return m_Lanes.Length; } }
        public int Seed { get { return seed; } }
        public Transform Vehicle(int index) { return vehicles[index]; }
        public float Speed(int index) { return m_V == null ? 0f : m_V[index]; }
        public float Along(int index) { return m_S == null ? 0f : m_S[index]; }
        public int LaneOf(int index) { return m_Lane == null ? -1 : m_Lane[index]; }
        public float LaneSpeedLimit(int lane) { return m_Lanes[lane].speed; }
        public float LaneLength(int lane) { return m_Lanes[lane].line.Length; }

        /// <summary>The Editor's wiring.</summary>
        public void Configure(CampusLifeData lifeData, Transform[] pool, float[] poolLengths, float roadLevel)
        {
            data = lifeData;
            vehicles = pool;
            lengths = poolLengths;
            roadY = roadLevel;
        }

        void Start()
        {
            if (cart == null)
            {
                CartAgent agent = Object.FindFirstObjectByType<CartAgent>();
                if (agent != null) cart = agent.transform;
            }

            if (cart != null) m_CartBody = cart.GetComponent<Rigidbody>();
            m_People = Object.FindFirstObjectByType<Pedestrians>();
            m_Cyclists = Object.FindFirstObjectByType<Cyclists>();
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

        /// <summary>How many cars drive: vehicle_count when sent, else the count while decoration is on, else none.</summary>
        public static int DecideCount(int inspectorCount, int poolSize, bool decorOn, float sentCount)
        {
            int wanted = !float.IsNaN(sentCount) ? Mathf.RoundToInt(sentCount) : (decorOn ? inspectorCount : 0);
            return Mathf.Clamp(wanted, 0, poolSize);
        }

        /// <summary>Puts every car back where the seed says, moving at its lane's speed.</summary>
        public void Respawn()
        {
            float sent = float.NaN;
            m_Frozen = false;
            if (Application.isPlaying && Academy.IsInitialized)
            {
                EnvironmentParameters parameters = Academy.Instance.EnvironmentParameters;
                sent = parameters.GetWithDefault(VehicleCountParameter, float.NaN);
                m_Frozen = parameters.GetWithDefault(Pedestrians.IndustryNavDynamicObjectsParameter, 1f) < 0.5f;
            }

            Arrange(DecideCount(count, PoolSize, !Application.isPlaying || CampusLife.DecorOn, sent));
            if (Application.isPlaying)
            {
                Debug.Log("[Traffic] " + m_Active + " of " + PoolSize + " cars on " + m_Lanes.Length + " lanes"
                    + (m_Frozen ? ", standing (dynamic_objects_enabled = 0)" : "") + ". Speed limits are chosen. Simulation only.");
            }
        }

        /// <summary>Builds the lanes (once) and stands the first `active` cars of the pool on them; the rest are
        /// switched off. Also what the Editor calls so the built scene shows the cars where they start.</summary>
        public void Arrange(int active)
        {
            BuildLanes();
            int pool = PoolSize;
            m_Active = m_Lanes.Length == 0 ? 0 : Mathf.Clamp(active, 0, pool);
            for (int j = 0; j < m_JunctionHolder.Length; j++) m_JunctionHolder[j] = -1;
            for (int i = 0; i < pool; i++)
            {
                if (vehicles[i] == null) continue;
                bool on = i < m_Active;
                if (vehicles[i].gameObject.activeSelf != on) vehicles[i].gameObject.SetActive(on);
                if (!on) continue;

                int lane = i % m_Lanes.Length;
                float length = m_Lanes[lane].line.Length;
                float s = 0f;
                for (uint attempt = 0; attempt < 12; attempt++)
                {
                    s = CampusLife.Hash01((uint)seed, (uint)i, attempt) * length;
                    if (FreeAt(lane, s, i)) break;
                }

                m_Lane[i] = lane;
                m_S[i] = s;
                m_Factor[i] = 0.86f + 0.14f * CampusLife.Hash01((uint)seed, (uint)i, 101u);
                m_V[i] = m_Frozen ? 0f : m_Lanes[lane].speed * m_Factor[i];
                m_Hint[i] = 0;
                m_Waited[i] = 0f;
                m_Cleared[i] = false;
                m_NextStop[i] = 0;
                while (m_NextStop[i] < m_Lanes[lane].stopAt.Length && m_Lanes[lane].stopAt[m_NextStop[i]] < s + 12f) m_NextStop[i]++;
                Pose(i, true);
            }
        }

        bool FreeAt(int lane, float s, int upTo)
        {
            for (int k = 0; k < upTo; k++)
            {
                if (m_Lane[k] == lane && Mathf.Abs(m_S[k] - s) < 16f) return false;
            }

            float[] stops = m_Lanes[lane].stopAt;
            for (int k = 0; k < stops.Length; k++)
            {
                if (Mathf.Abs(stops[k] - s) < 14f) return false;
            }

            return true;
        }

        void BuildLanes()
        {
            if (m_Built) return;
            m_Built = true;
            int pool = PoolSize;
            m_Lane = new int[pool];
            m_S = new float[pool];
            m_V = new float[pool];
            m_Factor = new float[pool];
            m_Hint = new int[pool];
            m_NextStop = new int[pool];
            m_Waited = new float[pool];
            m_Cleared = new bool[pool];
            m_Bodies = new Rigidbody[pool];
            for (int i = 0; i < pool; i++)
            {
                if (vehicles[i] != null) m_Bodies[i] = vehicles[i].GetComponent<Rigidbody>();
            }

            CampusLifeFile file = data != null ? data.File : null;
            int crossings = file == null ? 0 : file.CrossingCount;
            int junctions = file == null ? 0 : file.JunctionCount;
            m_JunctionHolder = new int[junctions];
            m_CrossingBusy = new bool[crossings];
            m_CrossingPoint = new Vector3[crossings];
            m_CrossingReach = new float[crossings];
            if (file == null || file.TrafficStreetCount == 0) return;

            for (int c = 0; c < crossings; c++)
            {
                m_CrossingPoint[c] = CampusFrame.ToUnity(file.crossings[c].e, file.crossings[c].n);
                m_CrossingReach[c] = file.streets[file.crossings[c].street].half_width_m + CrossingWaitReach;
            }

            List<Lane> lanes = new List<Lane>();
            List<Vector3> points = new List<Vector3>();
            List<float> stopAt = new List<float>();
            List<int> stopIndex = new List<int>();
            List<bool> stopIsJunction = new List<bool>();
            for (int si = 0; si < file.StreetCount; si++)
            {
                CampusLifeStreet street = file.streets[si];
                if (!street.traffic) continue;
                points.Clear();
                for (int k = 0; k < street.points.Length; k++) points.Add(street.points[k].ToUnity());
                for (int direction = 0; direction < 2; direction++)
                {
                    Lane lane = new Lane();
                    lane.street = si;
                    lane.speed = street.speed_mps;
                    lane.halfWidth = street.half_width_m;
                    lane.offset = street.lane_offset_m;
                    lane.line = CampusPolyline.Offset(points, street.lane_offset_m, direction == 1);
                    lane.cartAt = float.NaN;
                    lane.crossingAt = new float[crossings];
                    stopAt.Clear();
                    stopIndex.Clear();
                    stopIsJunction.Clear();
                    float unused;
                    for (int c = 0; c < crossings; c++)
                    {
                        lane.crossingAt[c] = float.NaN;
                        if (file.crossings[c].street != si) continue;
                        lane.crossingAt[c] = lane.line.Project(m_CrossingPoint[c], out unused);
                        Insert(stopAt, stopIndex, stopIsJunction, lane.crossingAt[c], c, false);
                    }

                    for (int j = 0; j < junctions; j++)
                    {
                        CampusLifeJunction junction = file.junctions[j];
                        if (junction.street_a != si && junction.street_b != si) continue;
                        Insert(stopAt, stopIndex, stopIsJunction, lane.line.Project(CampusFrame.ToUnity(junction.e, junction.n), out unused), j, true);
                    }

                    lane.stopAt = stopAt.ToArray();
                    lane.stopIndex = stopIndex.ToArray();
                    lane.stopIsJunction = stopIsJunction.ToArray();
                    lanes.Add(lane);
                }
            }

            m_Lanes = lanes.ToArray();
        }

        static void Insert(List<float> at, List<int> index, List<bool> junction, float s, int which, bool isJunction)
        {
            int k = 0;
            while (k < at.Count && at[k] < s) k++;
            at.Insert(k, s);
            index.Insert(k, which);
            junction.Insert(k, isJunction);
        }

        void Pose(int i, bool teleport)
        {
            Lane lane = m_Lanes[m_Lane[i]];
            Vector3 direction;
            Vector3 position = lane.line.Evaluate(m_S[i], ref m_Hint[i], out direction);
            position.y = roadY;
            Quaternion rotation = Quaternion.LookRotation(direction, Vector3.up);
            Rigidbody body = m_Bodies[i];
            if (body != null && !teleport && Application.isPlaying)
            {
                body.MovePosition(position);
                body.MoveRotation(rotation);
            }
            else
            {
                vehicles[i].SetPositionAndRotation(position, rotation);
            }
        }

        // ------------------------------------------------------------------ what a car stops for

        void Look()
        {
            for (int c = 0; c < m_CrossingBusy.Length; c++) m_CrossingBusy[c] = false;
            for (int l = 0; l < m_Lanes.Length; l++)
            {
                m_Lanes[l].cartAt = float.NaN;
                m_Lanes[l].people = 0;
            }

            if (cart != null)
            {
                Vector3 at = cart.position;
                MarkCrossings(at);
                for (int l = 0; l < m_Lanes.Length; l++)
                {
                    Lane lane = m_Lanes[l];
                    float right;
                    float s = lane.line.Project(at, out right);
                    // The whole roadway and half a metre of verge, seen from this lane's line.
                    if (right > -(lane.offset + lane.halfWidth + 0.5f) && right < lane.halfWidth - lane.offset + 0.5f && s > 0.5f && s < lane.line.Length - 0.5f)
                    {
                        lane.cartAt = s;
                    }
                }
            }

            IList<PedestrianFigure> people = m_People != null ? m_People.People : null;
            int n = people == null ? 0 : people.Count;
            for (int p = 0; p < n; p++)
            {
                PedestrianFigure person = people[p];
                if (person == null) continue;
                Vector3 at = person.transform.position;
                MarkCrossings(at);
                for (int l = 0; l < m_Lanes.Length; l++)
                {
                    Lane lane = m_Lanes[l];
                    if (lane.people >= MaxPeoplePerLane) continue;
                    float right;
                    float s = lane.line.Project(at, out right);
                    if (Mathf.Abs(right) < 1.7f && s > 0.5f && s < lane.line.Length - 0.5f) lane.personAt[lane.people++] = s;
                }
            }

            // Riders on the walks cross like people; riders at the kerb of a street keep out of the cars' lane.
            int riders = m_Cyclists != null ? m_Cyclists.RiderCount : 0;
            for (int c = 0; c < riders; c++)
            {
                if (m_Cyclists.RidesStreet(c)) continue;
                Vector3 at = m_Cyclists.RiderTransform(c).position;
                MarkCrossings(at);
                for (int l = 0; l < m_Lanes.Length; l++)
                {
                    Lane lane = m_Lanes[l];
                    if (lane.people >= MaxPeoplePerLane) continue;
                    float right;
                    float s = lane.line.Project(at, out right);
                    if (Mathf.Abs(right) < 1.7f && s > 0.5f && s < lane.line.Length - 0.5f) lane.personAt[lane.people++] = s;
                }
            }
        }

        void MarkCrossings(Vector3 at)
        {
            for (int c = 0; c < m_CrossingBusy.Length; c++)
            {
                if (m_CrossingBusy[c]) continue;
                float dx = at.x - m_CrossingPoint[c].x, dz = at.z - m_CrossingPoint[c].z;
                if (dx * dx + dz * dz < m_CrossingReach[c] * m_CrossingReach[c]) m_CrossingBusy[c] = true;
            }
        }

        /// <summary>True while a person or the cart is at or on this crossing: cars stop for it.</summary>
        public bool IsCrossingBusy(int crossing)
        {
            return m_CrossingBusy != null && crossing >= 0 && crossing < m_CrossingBusy.Length && m_CrossingBusy[crossing];
        }

        /// <summary>False while a car is on the crossing or too close and too fast to stop before it: a person
        /// waits at the kerb. A car that has stopped, or can still stop, does not count: it gives way.</summary>
        public bool IsSafeToCross(int crossing)
        {
            if (!m_Built || crossing < 0 || crossing >= m_CrossingBusy.Length) return true;
            for (int i = 0; i < m_Active; i++)
            {
                Lane lane = m_Lanes[m_Lane[i]];
                float at = lane.crossingAt[crossing];
                if (float.IsNaN(at)) continue;
                float nose = m_S[i] + 0.5f * lengths[i];
                float tail = m_S[i] - 0.5f * lengths[i];
                if (tail > at + CrossingHalfWidth) continue;                       // gone past
                if (nose > at - CrossingHalfWidth - 0.5f) return false;            // on it, moving or not
                if (m_V[i] < 0.3f) continue;                                       // standing short of it
                float room = at - CrossingHalfWidth - StandingGap - nose;
                if (room < StoppingDistance(m_V[i], Braking) + m_V[i] * 0.6f) return false;
            }

            return true;
        }

        public static float StoppingDistance(float speed, float braking)
        {
            return speed * speed / (2f * Mathf.Max(0.01f, braking));
        }

        /// <summary>The speed a car may have now, room metres short of where it must stand, braking as planned.</summary>
        public static float SpeedForRoom(float room, float braking)
        {
            return room <= 0f ? 0f : Mathf.Sqrt(2f * braking * room);
        }

        /// <summary>One step of a car's speed: up to the limit at Acceleration, down to what the room allows
        /// (harder than planned when it must, never beyond HardBraking), never backwards.</summary>
        public static float NextSpeed(float speed, float limit, float room, float dt)
        {
            float allowed = Mathf.Min(limit, SpeedForRoom(room, Braking));
            if (speed <= allowed) return Mathf.Min(allowed, speed + Acceleration * dt);
            return Mathf.Max(allowed, speed - HardBraking * dt, 0f);
        }

        void FixedUpdate()
        {
            if (m_Active == 0 || m_Lanes.Length == 0) return;
            float now = Time.time;
            if (now >= m_NextLook)
            {
                m_NextLook = now + 0.1f;
                Look();
            }

            if (m_Frozen) return;
            float dt = Time.fixedDeltaTime;
            for (int i = 0; i < m_Active; i++)
            {
                Lane lane = m_Lanes[m_Lane[i]];
                float half = 0.5f * lengths[i];
                float nose = m_S[i] + half;
                float room = float.PositiveInfinity;

                // The car in front (the lane is a ring: the first car follows the last).
                float laneLength = lane.line.Length;
                for (int k = 0; k < m_Active; k++)
                {
                    if (k == i || m_Lane[k] != m_Lane[i]) continue;
                    float ahead = m_S[k] - m_S[i];
                    if (ahead <= 0f) ahead += laneLength;
                    room = Mathf.Min(room, ahead - half - 0.5f * lengths[k] - StandingGap);
                }

                // The cart on the roadway, a person in the lane.
                if (!float.IsNaN(lane.cartAt) && lane.cartAt > m_S[i]) room = Mathf.Min(room, lane.cartAt - nose - StandingGap - 1.0f);
                for (int p = 0; p < lane.people; p++)
                {
                    if (lane.personAt[p] > m_S[i]) room = Mathf.Min(room, lane.personAt[p] - nose - StandingGap);
                }

                // The next crossing or all-way stop.
                while (m_NextStop[i] < lane.stopAt.Length)
                {
                    int stop = m_NextStop[i];
                    float at = lane.stopAt[stop];
                    if (lane.stopIsJunction[stop])
                    {
                        int junction = lane.stopIndex[stop];
                        float line = at - lane.halfWidth - StandingGap;
                        if (!m_Cleared[i])
                        {
                            room = Mathf.Min(room, line - nose);
                            if (m_V[i] < 0.05f && line - nose < 1.5f)
                            {
                                m_Waited[i] += dt;
                                if (m_Waited[i] >= StopWaitSeconds && (m_JunctionHolder[junction] < 0 || m_JunctionHolder[junction] == i))
                                {
                                    m_JunctionHolder[junction] = i;
                                    m_Cleared[i] = true;
                                }
                            }
                        }
                        else if (m_S[i] - half > at + lane.halfWidth)
                        {
                            if (m_JunctionHolder[junction] == i) m_JunctionHolder[junction] = -1;
                            m_Cleared[i] = false;
                            m_Waited[i] = 0f;
                            m_NextStop[i]++;
                            continue;
                        }
                    }
                    else
                    {
                        float line = at - CrossingHalfWidth - StandingGap;
                        if (m_S[i] - half > at + CrossingHalfWidth)
                        {
                            m_NextStop[i]++;
                            continue;
                        }

                        // Already on it: drive off it. Short of it: stand while someone is there.
                        if (m_CrossingBusy[lane.stopIndex[stop]] && nose < at - CrossingHalfWidth) room = Mathf.Min(room, line - nose);
                    }

                    break;
                }

                m_V[i] = NextSpeed(m_V[i], lane.speed * m_Factor[i], room, dt);
                m_S[i] += m_V[i] * dt;
                bool wrapped = false;
                if (m_S[i] >= laneLength)
                {
                    m_S[i] -= laneLength;
                    m_NextStop[i] = 0;
                    m_Hint[i] = 0;
                    m_Cleared[i] = false;
                    m_Waited[i] = 0f;
                    wrapped = true;
                }

                Pose(i, wrapped);
            }
        }
    }
}
