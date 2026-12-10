// SPDX-License-Identifier: Apache-2.0
//
// People who walk the campus paths. Puts N PedestrianFigures on the walk NavMesh (the one PNW > Build Campus Scene
// bakes for the Humanoid agent type on the walk surfaces), sends each to a random point on the walks 15 to 150 m
// away, lets it stand a moment there, then sends it to another. They avoid each other (NavMeshAgent avoidance),
// step aside for the cart, and open doors on the way (DoorController).
//
// HOW MANY AND HOW FAST, in this order:
//   1. ML-Agents environment parameters, when the Academy is already running (CartAgent starts it): people_count
//      (a whole number), people_speed (m/s, everyone walks at it). The professor's IndustryNav sends one absolute
//      speed for all its people as human_speed_mps (nav/harness/motion.py configure_unity_motion_speed), and
//      dynamic_objects_enabled = 0 to freeze moving things (nav/harness/env_setup.py): both are read too, so its
//      harness works unchanged. people_speed wins over human_speed_mps.
//   2. Otherwise the inspector: count, and each person's speed drawn between speedMin and speedMax.
// Python sets the parameters before env.reset(); every reset of the Academy (Academy.OnEnvironmentReset, also
// fired at its first step) puts everyone back on new random points with the values of that moment.
// This never starts the Academy itself (Academy.IsInitialized is read, Academy.Instance only when it is true).
//
// Random walk points are uniform over the walk NavMesh's area: its triangles (NavMesh.CalculateTriangulation)
// weighted by area, kept when NavMesh.SamplePosition for the people's agent type finds them. A trip is kept only
// when NavMesh.CalculatePath gives a complete path.
//
// Simulation only: people here walk at random between random points; nothing about real foot traffic at PNW.
//
// NEVER RUN IN UNITY. Checked in com.unity.ml-agents release/4.2.0 Runtime/Academy.cs (IsInitialized, Instance,
// EnvironmentParameters, event OnEnvironmentReset; EnvironmentReset() raises it, ForcedFullReset() calls that at
// the first step and on every reset from Python) and Runtime/EnvironmentParameters.cs (GetWithDefault). Unity API
// in UnityCsReference 6000.3.30f1 Modules/AI/NavMesh/NavMesh.bindings.cs (CalculateTriangulation, NavMeshTriangulation
// vertices / indices, SamplePosition with NavMeshQueryFilter, CalculatePath(Vector3, Vector3, NavMeshQueryFilter,
// NavMeshPath), AllAreas, GetSettingsByIndex, GetSettingsCount, GetSettingsNameFromID), NavMeshPath.bindings.cs
// (status, NavMeshPathStatus.PathComplete), Components/NavMeshObstacle.bindings.cs (velocity),
// Runtime/Export/Scripting/UnityEngineObject.bindings.cs FindFirstObjectByType<T>().

using System;
using System.Collections.Generic;
using Unity.MLAgents;
using UnityEngine;
using UnityEngine.AI;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Pedestrians")]
    [DisallowMultipleComponent]
    public sealed class Pedestrians : MonoBehaviour
    {
        public const string PeopleCountParameter = "people_count";
        public const string PeopleSpeedParameter = "people_speed";
        public const string IndustryNavHumanSpeedParameter = "human_speed_mps";
        public const string IndustryNavDynamicObjectsParameter = "dynamic_objects_enabled";

        /// <summary>The walk NavMesh's agent type, Humanoid: Unity's first agent type, id 0.</summary>
        public const int HumanoidAgentTypeId = 0;

        [Header("People (used when Python sends nothing)")]
        [Tooltip("How many people. The Gazebo campus had 12.")]
        [Range(0, 200)]
        [SerializeField] int count = 12;
        [Tooltip("Slowest walking speed, m/s.")]
        [SerializeField] float speedMin = 1.0f;
        [Tooltip("Fastest walking speed, m/s.")]
        [SerializeField] float speedMax = 1.5f;
        [Tooltip("0: different people every run. Any other number: the same people, places and colours every run.")]
        [SerializeField] int seed;

        [Header("Trips")]
        [SerializeField] float minTripMetres = 15f;
        [SerializeField] float maxTripMetres = 150f;
        [Tooltip("At most this long standing at each destination, seconds.")]
        [SerializeField] float dwellMaxSeconds = 4f;

        [Header("NavMesh")]
        [Tooltip("Agent type of the walk NavMesh (0 = Humanoid, which PNW > Build Campus Scene bakes).")]
        [SerializeField] int agentTypeID = HumanoidAgentTypeId;

        [Header("The cart")]
        [Tooltip("The cart. Empty: the first CartAgent in the scene.")]
        [SerializeField] Transform cart;
        [Tooltip("People this far ahead of a moving cart, or nearer, step aside, metres.")]
        [SerializeField] float stepAsideLookAhead = 5f;
        [Tooltip("...when they are within this distance of its line, metres.")]
        [SerializeField] float stepAsideLaneHalfWidth = 1.2f;
        [Tooltip("How far sideways they step, metres.")]
        [SerializeField] float stepAsideDistance = 1.6f;

        readonly List<PedestrianFigure> m_People = new List<PedestrianFigure>();
        readonly List<Vector3> m_TriA = new List<Vector3>();
        readonly List<Vector3> m_TriB = new List<Vector3>();
        readonly List<Vector3> m_TriC = new List<Vector3>();
        readonly List<double> m_CumulativeArea = new List<double>();
        double m_TotalArea;
        System.Random m_Random;
        Rigidbody m_CartBody;
        NavMeshObstacle m_CartObstacle;
        bool m_Subscribed;
        bool m_Frozen;
        int m_ActiveCount;
        float m_ActiveSpeed = float.NaN;
        NavMeshPath m_Path;

        public IList<PedestrianFigure> People { get { return m_People; } }
        public float DwellMaxSeconds { get { return dwellMaxSeconds; } }
        public float StepAsideLookAhead { get { return stepAsideLookAhead; } }
        public float StepAsideLaneHalfWidth { get { return stepAsideLaneHalfWidth; } }
        public float StepAsideDistance { get { return stepAsideDistance; } }

        /// <summary>Square metres of walk NavMesh the walk points are drawn from.</summary>
        public double WalkAreaSquareMetres { get { return m_TotalArea; } }

        /// <summary>The people's agent type and every area.</summary>
        public NavMeshQueryFilter Filter
        {
            get
            {
                NavMeshQueryFilter filter = new NavMeshQueryFilter();
                filter.agentTypeID = agentTypeID;
                filter.areaMask = NavMesh.AllAreas;
                return filter;
            }
        }

        void Start()
        {
            m_Random = seed != 0 ? new System.Random(seed) : new System.Random();
            m_Path = new NavMeshPath();
            FindCart();
            BuildWalkSampler();
            Respawn();

            if (Academy.IsInitialized)
            {
                Academy.Instance.OnEnvironmentReset += OnAcademyReset;
                m_Subscribed = true;
            }
        }

        void OnDestroy()
        {
            // Only touch the Academy when it exists: Academy.Instance would create one.
            if (m_Subscribed && Academy.IsInitialized)
            {
                Academy.Instance.OnEnvironmentReset -= OnAcademyReset;
            }

            m_Subscribed = false;
        }

        void OnAcademyReset()
        {
            Respawn();
        }

        /// <summary>Count, speed (NaN: each person draws one) and frozen, from Python when it sent them.</summary>
        void ReadParameters(out int people, out float speed, out bool frozen)
        {
            people = count;
            speed = float.NaN;
            frozen = false;
            if (!Academy.IsInitialized)
            {
                return;
            }

            // Runtime/EnvironmentParameters.cs: GetWithDefault returns the last value Python sent, or the default.
            EnvironmentParameters parameters = Academy.Instance.EnvironmentParameters;
            float sentCount = parameters.GetWithDefault(PeopleCountParameter, float.NaN);
            if (!float.IsNaN(sentCount))
            {
                people = Mathf.Clamp(Mathf.RoundToInt(sentCount), 0, 500);
            }

            float sentSpeed = parameters.GetWithDefault(PeopleSpeedParameter, float.NaN);
            if (float.IsNaN(sentSpeed))
            {
                sentSpeed = parameters.GetWithDefault(IndustryNavHumanSpeedParameter, float.NaN);
            }

            if (!float.IsNaN(sentSpeed) && sentSpeed > 0f)
            {
                speed = sentSpeed;
            }

            frozen = parameters.GetWithDefault(IndustryNavDynamicObjectsParameter, 1f) < 0.5f;
        }

        /// <summary>Removes everyone and puts the right number of people on new random walk points.</summary>
        public void Respawn()
        {
            int people;
            float speed;
            ReadParameters(out people, out speed, out m_Frozen);

            for (int i = 0; i < m_People.Count; i++)
            {
                if (m_People[i] != null) Destroy(m_People[i].gameObject);
            }

            m_People.Clear();
            m_ActiveCount = people;
            m_ActiveSpeed = speed;
            if (people == 0) return;
            if (m_TotalArea <= 0.0)
            {
                BuildWalkSampler();
                if (m_TotalArea <= 0.0)
                {
                    Debug.LogWarning("[Pedestrians] no walk NavMesh for agent type " + agentTypeID + " (" + NavMesh.GetSettingsNameFromID(agentTypeID)
                        + "): nobody walks. Run PNW > Build Campus Scene, which bakes it.");
                    return;
                }
            }

            for (int i = 0; i < people; i++)
            {
                Vector3 at;
                if (!TryRandomWalkPoint(m_Random, out at)) continue;
                float personSpeed = !float.IsNaN(speed) ? speed : Mathf.Lerp(speedMin, speedMax, (float)m_Random.NextDouble());
                PedestrianLook look = PedestrianLook.Random(m_Random);
                PedestrianFigure person = PedestrianFigure.Create(transform, "Person " + (i + 1), at, (float)m_Random.NextDouble() * 360f,
                    look, personSpeed, agentTypeID, m_Random.Next(), this);
                if (person == null) continue;
                m_People.Add(person);
                if (m_Frozen) person.SetFrozen(true);
            }

            Debug.Log("[Pedestrians] " + m_People.Count + " of " + people + " people on " + m_TotalArea.ToString("N0") + " m2 of walk NavMesh, "
                + (float.IsNaN(speed) ? "speeds " + speedMin + " to " + speedMax + " m/s" : "all at " + speed + " m/s")
                + (m_Frozen ? ", frozen (dynamic_objects_enabled = 0)" : "") + ". Simulation only.");
        }

        /// <summary>The count and speed now in use (NaN speed: drawn per person).</summary>
        public int ActiveCount { get { return m_ActiveCount; } }
        public float ActiveSpeed { get { return m_ActiveSpeed; } }

        // ------------------------------------------------------------------ the cart

        void FindCart()
        {
            if (cart == null)
            {
                CartAgent agent = Object.FindFirstObjectByType<CartAgent>();
                if (agent != null) cart = agent.transform;
            }

            if (cart != null)
            {
                m_CartBody = cart.GetComponent<Rigidbody>();
                m_CartObstacle = cart.GetComponent<NavMeshObstacle>();
            }
        }

        /// <summary>Where the cart is and how fast it moves; false when the scene has none.</summary>
        public bool TryGetCart(out Vector3 position, out Vector3 velocity)
        {
            position = Vector3.zero;
            velocity = Vector3.zero;
            if (cart == null) return false;
            position = cart.position;
            velocity = m_CartBody != null ? m_CartBody.linearVelocity : Vector3.zero;
            return true;
        }

        void FixedUpdate()
        {
            // The people's avoidance reads a non-carving obstacle's velocity; the cart's comes from its Rigidbody.
            if (m_CartObstacle != null && m_CartBody != null)
            {
                m_CartObstacle.velocity = m_CartBody.linearVelocity;
            }
        }

        // ------------------------------------------------------------------ walk points

        /// <summary>Collects the walk NavMesh's triangles for this agent type, with their areas.</summary>
        void BuildWalkSampler()
        {
            m_TriA.Clear();
            m_TriB.Clear();
            m_TriC.Clear();
            m_CumulativeArea.Clear();
            m_TotalArea = 0.0;

            NavMeshTriangulation mesh = NavMesh.CalculateTriangulation();
            if (mesh.vertices == null || mesh.indices == null) return;
            NavMeshQueryFilter filter = Filter;
            for (int i = 0; i + 2 < mesh.indices.Length; i += 3)
            {
                Vector3 a = mesh.vertices[mesh.indices[i]];
                Vector3 b = mesh.vertices[mesh.indices[i + 1]];
                Vector3 c = mesh.vertices[mesh.indices[i + 2]];
                double area = 0.5 * Vector3.Cross(b - a, c - a).magnitude;
                if (area < 1e-4) continue;

                // CalculateTriangulation returns every loaded NavMesh (the cart's too); keep the people's.
                Vector3 centre = (a + b + c) / 3f;
                NavMeshHit hit;
                if (!NavMesh.SamplePosition(centre, out hit, 0.2f, filter)) continue;
                if ((hit.position - centre).sqrMagnitude > 0.1f * 0.1f) continue;

                m_TriA.Add(a);
                m_TriB.Add(b);
                m_TriC.Add(c);
                m_TotalArea += area;
                m_CumulativeArea.Add(m_TotalArea);
            }
        }

        /// <summary>A point drawn uniformly over the walk NavMesh's area.</summary>
        public bool TryRandomWalkPoint(System.Random random, out Vector3 point)
        {
            point = Vector3.zero;
            if (m_TotalArea <= 0.0) return false;
            for (int attempt = 0; attempt < 8; attempt++)
            {
                double pick = random.NextDouble() * m_TotalArea;
                int index = m_CumulativeArea.BinarySearch(pick);
                if (index < 0) index = ~index;
                if (index >= m_TriA.Count) index = m_TriA.Count - 1;

                // Uniform in a triangle: fold the unit square onto it.
                float u = (float)random.NextDouble();
                float v = (float)random.NextDouble();
                if (u + v > 1f)
                {
                    u = 1f - u;
                    v = 1f - v;
                }

                Vector3 candidate = m_TriA[index] + u * (m_TriB[index] - m_TriA[index]) + v * (m_TriC[index] - m_TriA[index]);
                NavMeshHit hit;
                if (NavMesh.SamplePosition(candidate, out hit, 0.5f, Filter))
                {
                    point = hit.position;
                    return true;
                }
            }

            return false;
        }

        /// <summary>
        /// Somewhere to walk to from here: a random walk point minTripMetres to maxTripMetres away with a complete
        /// path, else the best try.
        /// </summary>
        public bool TryPickDestination(Vector3 from, System.Random random, out Vector3 destination)
        {
            destination = from;
            if (m_Path == null) m_Path = new NavMeshPath();
            bool any = false;
            for (int attempt = 0; attempt < 12; attempt++)
            {
                Vector3 candidate;
                if (!TryRandomWalkPoint(random, out candidate)) break;
                Vector3 flat = candidate - from;
                flat.y = 0f;
                float distance = flat.magnitude;
                bool goodLength = distance >= minTripMetres && distance <= maxTripMetres;
                if (!goodLength && any) continue;

                if (NavMesh.CalculatePath(from, candidate, Filter, m_Path) && m_Path.status == NavMeshPathStatus.PathComplete)
                {
                    destination = candidate;
                    any = true;
                    if (goodLength) return true;
                }
            }

            return any;
        }
    }
}
