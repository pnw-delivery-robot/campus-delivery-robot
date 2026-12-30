// SPDX-License-Identifier: Apache-2.0
//
// People who walk the campus paths.
//
// WITH campus_life.json in the scene (CampusLifeData, written by tools/unity_life.py): N people walk the walkway
// graph, the same lines the cart's routes are planned on, without its indoor links. Each walks the shortest way
// to a node or a building door 40 to 500 m away, keeping right of the line, stands a moment, then walks to
// another. They cross Woodmar, 169th and 173rd only where a walkway line crosses, and wait at the kerb while a
// car is too close to stop (Traffic). They step aside for the cart and open doors on the way (DoorController).
// THROUGH THE DOORS (18 Dec): people come out of a building's door and go in at one, never out of thin air on a
// walk: each appears a few metres inside (insideMetres, less when something stands nearer inside), walks out through
// the door, which it holds open (DoorController.OpenNow) as it comes, and on the way in walks a few metres inside and
// is taken away. Nobody walks deeper in, with or without the private interiors layer.
// THE DAY'S RHYTHM (CampusRhythm, when the scene has a clock): classes start on the hour and the half hour and last
// 50 minutes. In the ten minutes from a class's end to the next start people surge out of building doors and walk
// to another building, going in before the start; those whose class ended with none starting leave by a far end of
// the walkway graph (a car park, a street), and in the morning people arrive that way. How many at the busiest
// change: class_change_people, else the inspector while decoration is on (CampusLife.DecorOn), else none; each
// change is that times CampusRhythm's share for its hour. Between changes the number walking about follows the day
// (quiet during class, busiest over lunch, thin after 18:00, nearly nobody at night) while decoration is on and
// Python sends no people_count (campus_rhythm = 1 or 0 forces it on or off): walkers come out of doors and go in.
//
// PEOPLE WHO STOP (CampusActivities, also only on the walkway graph): people sit on the benches and tables of the
// props layer and groups of two or three stand talking outside building doors, coming out of the nearest door and
// going off to another building when the schedule says; some walkers go in pairs or threes. How many: the
// environment parameter campus_crowd, else 1 while decoration is on, else none (docs/unity/life.md).
//
// WITHOUT it: N PedestrianFigures on the walk NavMesh (the one PNW > Build Campus Scene bakes for the Humanoid
// agent type on the walk surfaces), each sent to a random point on the walks 15 to 150 m away. They avoid each
// other (NavMeshAgent avoidance), step aside for the cart, and open doors on the way. That NavMesh stops at
// every kerb, so nobody crosses a road.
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
// Compiles in Unity 6000.3.30f1 since 10 Dec 2026, run in Play mode since 17 Dec (log/LOG.md). Checked in com.unity.ml-agents release/4.2.0 Runtime/Academy.cs (IsInitialized, Instance,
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
        public const string ClassChangePeopleParameter = "class_change_people";
        public const string RhythmParameter = "campus_rhythm";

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

        [Header("The walkway graph (campus_life.json)")]
        [Tooltip("Walk the walkway graph when the scene has one. Off: the walk NavMesh at random, as before.")]
        [SerializeField] bool walkTheGraph = true;
        [SerializeField] CampusLifeData lifeData;
        [SerializeField] float minGraphTripMetres = 40f;
        [SerializeField] float maxGraphTripMetres = 500f;

        [Header("Class changes and the day (needs a CampusClock; CampusRhythm)")]
        [Tooltip("How many people come out of the doors at the busiest class change, when Python sends no class_change_people.")]
        [Range(0, 200)]
        [SerializeField] int classChangePeople = 60;
        [Tooltip("Walkers about follow the time of day (CampusRhythm.Ambient) when Python sends no people_count.")]
        [SerializeField] bool followTheDay = true;
        [Tooltip("How far inside a door people appear and are taken away, metres (less when something stands nearer).")]
        [SerializeField] float insideMetres = 3f;

        [Header("People who stop and walk together (CampusActivities; campus_crowd)")]
        [Tooltip("The seats. Empty: the CampusLifeSpots in the scene.")]
        [SerializeField] CampusLifeSpots spots;
        [Tooltip("Share of walkers who walk in a pair or a three while the crowd is on.")]
        [Range(0f, 1f)]
        [SerializeField] float groupShare = 0.3f;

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
        WalkGraph m_Graph;
        Traffic m_Traffic;
        readonly List<WalkGraph.Step> m_Steps = new List<WalkGraph.Step>();
        readonly List<PedestrianFigure> m_Idle = new List<PedestrianFigure>();
        static readonly RaycastHit[] s_Hits = new RaycastHit[12];
        int m_ClassChangePeople;
        double m_WaveStart = -1.0;
        /// <summary>The doors this change's classes let out of (and the next go in at), while sending its people.</summary>
        readonly List<int> m_WaveDoors = new List<int>();
        bool m_FromWaveDoors;
        int m_WaveOut, m_WaveBetween, m_WaveArrive;
        int m_WaveSent, m_WaveArrived;
        bool m_Rhythm;
        int m_Excess;
        float m_NextRhythmCheck;
        float m_NextAmbientOut;
        int m_Made;
        // Per portal of the walkway graph: the door at the wall, the point inside where people appear and vanish, how
        // far in that is, and the door's controller.
        Vector3[] m_PortalDoor = new Vector3[0];
        Vector3[] m_PortalInside = new Vector3[0];
        float[] m_PortalDepth = new float[0];
        DoorController[] m_PortalController = new DoorController[0];
        readonly List<int> m_FarNodes = new List<int>();
        /// <summary>A far end of the walkway graph is at least this far from every door, metres.</summary>
        public const float FarNodeMetres = 40f;
        float m_Crowd;
        long m_Slot = long.MinValue;

        /// <summary>A bench or a table (its seats), or the ground outside a door (where a group stands).</summary>
        sealed class Place
        {
            public bool door;
            public int portal = -1;      // the door people come out of and, for a group, stand by
            public int node = -1;        // the graph node they walk to and from
            public int[] seats;          // seats of CampusLifeSpots (furniture)
            public Vector3[] at;         // where each one sits or stands
            public float[] yaw;
            public float[] seatY;        // NaN: stands
            public Vector3[] approach;   // the last route point before sitting or standing
            public PedestrianFigure[] here;
        }

        readonly List<Place> m_Places = new List<Place>();
        /// <summary>No more people out than this from seats, door groups and groups walking together (a clock run
        /// many times faster than walking sends them out faster than they arrive).</summary>
        public const int MaxPeopleOut = 400;
        bool m_PlacesBuilt;

        /// <summary>True when people walk the walkway graph, false on the NavMesh.</summary>
        public bool OnGraph { get { return m_Graph != null; } }
        public WalkGraph Graph { get { return m_Graph; } }
        /// <summary>How many people the busiest class change brings now.</summary>
        public int ClassChangePeople { get { return m_ClassChangePeople; } }
        /// <summary>True while walkers about follow the time of day.</summary>
        public bool FollowsTheDay { get { return m_Rhythm; } }
        /// <summary>The class change now: people out of doors so far, of how many, and arrivals.</summary>
        public int WaveSent { get { return m_WaveSent; } }
        public int WaveOut { get { return m_WaveOut; } }
        public int WaveArrived { get { return m_WaveArrived; } }
        /// <summary>Far ends of the walkway graph where people arrive and leave.</summary>
        public int FarNodeCount { get { return m_FarNodes.Count; } }
        public int PortalCount { get { return m_PortalDoor.Length; } }
        /// <summary>Where people appear and vanish inside a portal's door, and the door itself (Unity, ground height 0).</summary>
        public Vector3 PortalInside(int portal) { return m_PortalInside[portal]; }
        public Vector3 PortalDoor(int portal) { return m_PortalDoor[portal]; }
        public DoorController PortalController(int portal) { return m_PortalController[portal]; }

        /// <summary>Walkers about now (not sitting, not on the way to a seat or in, not beside someone).</summary>
        public int WandererCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < m_People.Count; i++)
                {
                    PedestrianFigure p = m_People[i];
                    if (p != null && p.Leader == null && !p.IsStaying && !p.IsGoingToStay && !p.LeavesOnArrival) n++;
                }

                return n;
            }
        }
        /// <summary>campus_crowd now (0: nobody stops, nobody walks in a group).</summary>
        public float Crowd { get { return m_Crowd; } }
        /// <summary>Places people stop at (furniture and doors), once built.</summary>
        public int PlaceCount { get { return m_Places.Count; } }

        /// <summary>How many are sitting, and how many standing at a place, now.</summary>
        public void CountStaying(out int seated, out int standing)
        {
            seated = standing = 0;
            for (int i = 0; i < m_People.Count; i++)
            {
                PedestrianFigure p = m_People[i];
                if (p == null || !p.IsStaying) continue;
                if (p.IsSeated) seated++;
                else standing++;
            }
        }

        /// <summary>How many walk beside someone now.</summary>
        public int FollowerCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < m_People.Count; i++) if (m_People[i] != null && m_People[i].Leader != null) n++;
                return n;
            }
        }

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
            if (lifeData == null) lifeData = Object.FindFirstObjectByType<CampusLifeData>();
            m_Traffic = Object.FindFirstObjectByType<Traffic>();
            if (walkTheGraph && lifeData != null && lifeData.HasWalkGraph)
            {
                m_Graph = new WalkGraph(lifeData.File);
                if (m_Graph.MainNodes.Count < 2) m_Graph = null;
            }

            if (m_Graph == null) BuildWalkSampler();
            else BuildPortals();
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

        /// <summary>Whether walkers about follow the day: campus_rhythm when sent; else while decoration is on and
        /// Python sent no people_count (a training run keeps the count it asked for).</summary>
        public static bool DecideRhythm(bool inspector, bool decorOn, bool countSent, float sent)
        {
            if (!float.IsNaN(sent)) return sent >= 0.5f;
            return inspector && decorOn && !countSent;
        }

        /// <summary>How many people a class change adds: class_change_people when sent, else the inspector's
        /// number while decoration is on, else none.</summary>
        public static int DecideClassChangePeople(int inspector, bool decorOn, float sent)
        {
            if (!float.IsNaN(sent)) return Mathf.Clamp(Mathf.RoundToInt(sent), 0, 500);
            return decorOn ? Mathf.Max(0, inspector) : 0;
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

            for (int i = 0; i < m_Idle.Count; i++)
            {
                if (m_Idle[i] != null) Destroy(m_Idle[i].gameObject);
            }

            m_People.Clear();
            m_Idle.Clear();
            m_ActiveCount = people;
            m_ActiveSpeed = speed;
            m_WaveStart = -1.0;
            m_WaveSent = m_WaveArrived = m_WaveOut = m_WaveBetween = m_WaveArrive = 0;
            m_Excess = 0;
            bool countSent = Academy.IsInitialized && !float.IsNaN(Academy.Instance.EnvironmentParameters.GetWithDefault(PeopleCountParameter, float.NaN));
            float sentRhythm = Academy.IsInitialized ? Academy.Instance.EnvironmentParameters.GetWithDefault(RhythmParameter, float.NaN) : float.NaN;
            double dayNow;
            float scaleNow;
            m_Rhythm = m_Graph != null && CampusClock.TryGetSecondsOfDay(out dayNow, out scaleNow)
                && DecideRhythm(followTheDay, CampusLife.DecorOn, countSent, sentRhythm);
            float sentWave = Academy.IsInitialized ? Academy.Instance.EnvironmentParameters.GetWithDefault(ClassChangePeopleParameter, float.NaN) : float.NaN;
            m_ClassChangePeople = m_Graph != null ? DecideClassChangePeople(classChangePeople, CampusLife.DecorOn, sentWave) : 0;
            float sentCrowd = Academy.IsInitialized ? Academy.Instance.EnvironmentParameters.GetWithDefault(CampusActivities.CrowdParameter, float.NaN) : float.NaN;
            m_Crowd = m_Graph != null ? CampusActivities.DecideCrowd(CampusLife.DecorOn, sentCrowd) : 0f;
            m_Slot = long.MinValue;
            for (int i = 0; i < m_Places.Count; i++)
            {
                for (int k = 0; k < m_Places[i].here.Length; k++) m_Places[i].here[k] = null;
            }

            if (m_Graph != null)
            {
                double day;
                float scale;
                if (m_Rhythm && CampusClock.TryGetSecondsOfDay(out day, out scale)) people = CampusRhythm.AmbientCount(people, day, CampusClock.WeekendNow);
                RespawnOnGraph(people, speed);
                if (m_Crowd > 0f)
                {
                    BuildPlaces();
                    double total;
                    if (CampusClock.TryGetTotalSeconds(out total)) UpdatePlaces(CampusActivities.Slot(total), true);
                }

                return;
            }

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

        // ------------------------------------------------------------------ the walkway graph

        void RespawnOnGraph(int people, float speed)
        {
            IList<int> nodes = m_Graph.MainNodes;
            for (int i = 0; i < people; i++)
            {
                int node = nodes[m_Random.Next(nodes.Count)];
                PedestrianFigure person = MakeGraphWalker(m_Graph.Node(node), speed);
                person.ClearRoute();
                person.BeginRoute(node, false);
                PlanTrip(person);
                if (m_Frozen) person.SetFrozen(true);
                MaybeGroup(person, m_Graph.Node(node));
            }

            Debug.Log("[Pedestrians] " + m_People.Count + " people on the walkway graph (" + m_Graph.EdgeCount + " lines, " + nodes.Count
                + " joined nodes, " + m_Graph.MainPortals.Count + " doors), "
                + (float.IsNaN(speed) ? "speeds " + speedMin + " to " + speedMax + " m/s" : "all at " + speed + " m/s")
                + "; the busiest class change brings " + m_ClassChangePeople + (CampusClock.Active == null ? " (no clock in the scene: never)" : "")
                + (m_Rhythm ? "; walkers about follow the day (" + (CampusClock.WeekendNow ? "a weekend" : "a weekday") + ")" : "")
                + "; " + m_PortalDoor.Length + " doors people go through, " + m_FarNodes.Count + " far ends to arrive and leave by"
                + "; crowd " + m_Crowd.ToString("0.##") + " (" + FollowerCount + " walking beside someone)"
                + (m_Frozen ? "; frozen (dynamic_objects_enabled = 0)" : "") + ". Simulation only.");
        }

        PedestrianFigure MakeGraphWalker(Vector3 at, float speed)
        {
            at.y = GroundHeight(at, 0.3f, s_Hits);
            float personSpeed = !float.IsNaN(speed) ? speed : Mathf.Lerp(speedMin, speedMax, (float)m_Random.NextDouble());
            PedestrianLook look = PedestrianLook.Random(m_Random);
            PedestrianFigure person = PedestrianFigure.Create(transform, "Person " + (++m_Made), at, (float)m_Random.NextDouble() * 360f,
                look, personSpeed, -1, m_Random.Next(), this);
            m_People.Add(person);
            return person;
        }

        /// <summary>Somewhere new for a graph walker standing at its goal node: a node or a door of the joined
        /// graph minGraphTripMetres to maxGraphTripMetres away by the walks, else the best try.</summary>
        public bool PlanTrip(PedestrianFigure person)
        {
            if (m_Graph == null || person == null) return false;
            int from = person.GoalNode;
            if (from < 0) return false;

            // More walking about than the hour wants: this one goes into a building near by instead.
            if (m_Excess > 0 && person.Leader == null && !person.LeavesOnArrival && SendIn(person, from))
            {
                m_Excess--;
                return true;
            }

            int to;
            if (!PickTrip(from, person.Random ?? m_Random, out to)) return false;
            FillRoute(person, from, false, Vector3.zero, false, Vector3.zero);
            person.BeginRoute(to, false);
            return true;
        }

        /// <summary>A node or a door's node minGraphTripMetres to maxGraphTripMetres away by the walks (else the best
        /// try), with the path to it in m_Steps.</summary>
        bool PickTrip(int from, System.Random random, out int to)
        {
            IList<int> nodes = m_Graph.MainNodes;
            IList<int> portals = m_Graph.MainPortals;
            to = -1;
            for (int attempt = 0; attempt < 8; attempt++)
            {
                int candidate = portals.Count > 0 && random.NextDouble() < 0.5
                    ? m_Graph.File.portals[portals[random.Next(portals.Count)]].node
                    : nodes[random.Next(nodes.Count)];
                float metres;
                if (candidate == from || !m_Graph.FindPath(from, candidate, m_Steps, out metres)) continue;
                if ((metres < minGraphTripMetres || metres > maxGraphTripMetres) && attempt < 7) continue;
                to = candidate;
                return true;
            }

            return false;
        }

        /// <summary>Sends a walker standing at node `from` in at one of the three doors nearest to it.</summary>
        bool SendIn(PedestrianFigure person, int from)
        {
            IList<int> portals = m_Graph.MainPortals;
            CampusLifeFile file = m_Graph.File;
            Vector3 at = m_Graph.Node(from);
            int a = -1, b = -1, c = -1;
            float da = float.MaxValue, db = float.MaxValue, dc = float.MaxValue;
            for (int i = 0; i < portals.Count; i++)
            {
                Vector3 d = m_PortalDoor[portals[i]] - at;
                d.y = 0f;
                float m = d.sqrMagnitude;
                if (m < da) { c = b; dc = db; b = a; db = da; a = portals[i]; da = m; }
                else if (m < db) { c = b; dc = db; b = portals[i]; db = m; }
                else if (m < dc) { c = portals[i]; dc = m; }
            }

            System.Random random = person.Random ?? m_Random;
            int pick = random.Next(3);
            int portal = pick == 2 && c >= 0 ? c : pick >= 1 && b >= 0 ? b : a;
            float metres;
            if (portal < 0 || !m_Graph.FindPath(from, file.portals[portal].node, m_Steps, out metres)) return false;
            FillDoorRoute(person, -1, from, portal);
            person.BeginRoute(file.portals[portal].node, true);
            return true;
        }

        /// <summary>Writes m_Steps (from node `from`) into the person's route, with the crossings on the way.</summary>
        void FillRoute(PedestrianFigure person, int from, bool hasStartDoor, Vector3 startDoor, bool hasEndDoor, Vector3 endDoor,
            bool hasFirst = false, Vector3 first = default(Vector3))
        {
            person.ClearRoute();
            if (hasFirst) person.AddRoutePoint(first);
            if (hasStartDoor) person.AddRoutePoint(startDoor);
            person.AddRoutePoint(m_Graph.Node(from));
            CampusLifeFile file = m_Graph.File;
            for (int k = 0; k < m_Steps.Count; k++)
            {
                WalkGraph.Step step = m_Steps[k];
                CampusPolyline line = m_Graph.Line(step.edge);
                CampusLifeWalkEdge edge = m_Graph.Edge(step.edge);
                float before = person.RouteLength;
                for (int i = 0; i < line.Count; i++)
                {
                    person.AddRoutePoint(line[step.forward ? i : line.Count - 1 - i]);
                }

                if (edge.crossing >= 0 && edge.crossing < file.CrossingCount)
                {
                    float along = step.forward ? edge.crossing_s_m : line.Length - edge.crossing_s_m;
                    person.AddRouteCrossing(edge.crossing, before + along, file.streets[file.crossings[edge.crossing].street].half_width_m);
                }
            }

            if (hasEndDoor) person.AddRoutePoint(endDoor);
        }

        /// <summary>The route of m_Steps (from node `fromNode`), starting inside portal fromPortal's building and out
        /// through its door (-1: at the node), and ending through portal toPortal's door and inside (-1: at the end
        /// of the steps). The doors are held open and walked through their middle.</summary>
        void FillDoorRoute(PedestrianFigure person, int fromPortal, int fromNode, int toPortal)
        {
            bool start = fromPortal >= 0, end = toPortal >= 0;
            FillRoute(person, fromNode, start, start ? m_PortalDoor[fromPortal] : Vector3.zero, end, end ? m_PortalDoor[toPortal] : Vector3.zero,
                start, start ? m_PortalInside[fromPortal] : Vector3.zero);
            if (start)
            {
                person.AddRouteDoor(m_PortalController[fromPortal], m_PortalDepth[fromPortal]);
                person.SetDoorZones(m_PortalDepth[fromPortal] + DoorZoneOutside, 0f);
            }

            if (end) EndInside(person, toPortal);
        }

        /// <summary>The route so far ends at a portal's door: on through it to the point inside.</summary>
        void EndInside(PedestrianFigure person, int portal)
        {
            person.AddRoutePoint(m_PortalInside[portal]);
            float depth = m_PortalDepth[portal];
            person.AddRouteDoor(m_PortalController[portal], person.RouteLength - depth);
            person.SetDoorZones(person.StartFlat, depth + DoorZoneOutside);
        }

        /// <summary>Metres outside a door that are still walked down its middle.</summary>
        public const float DoorZoneOutside = 1.2f;

        /// <summary>The door, the point inside and the door's controller of every portal; the far ends of the graph.</summary>
        void BuildPortals()
        {
            CampusLifeFile file = m_Graph.File;
            int n = file.PortalCount;
            m_PortalDoor = new Vector3[n];
            m_PortalInside = new Vector3[n];
            m_PortalDepth = new float[n];
            m_PortalController = new DoorController[n];
            Dictionary<string, DoorController> byId = new Dictionary<string, DoorController>(StringComparer.Ordinal);
            DoorController[] controllers = Object.FindObjectsByType<DoorController>(FindObjectsSortMode.None);
            for (int i = 0; i < controllers.Length; i++)
            {
                if (!string.IsNullOrEmpty(controllers[i].DoorId) && !byId.ContainsKey(controllers[i].DoorId)) byId[controllers[i].DoorId] = controllers[i];
            }

            for (int i = 0; i < n; i++)
            {
                CampusLifePortal p = file.portals[i];
                Vector3 door = CampusFrame.ToUnity(p.e, p.n, 0.3f);
                Vector3 outward = new Vector3(p.normal_e, 0f, p.normal_n);
                if (outward.sqrMagnitude < 0.25f)
                {
                    outward = m_Graph.Node(p.node) - door;   // the portal's node stands just outside the door
                    outward.y = 0f;
                }

                outward = outward.sqrMagnitude > 1e-6f ? outward.normalized : Vector3.forward;
                float depth = InsideDepth(door, -outward, insideMetres);
                m_PortalDoor[i] = door;
                m_PortalDepth[i] = depth;
                m_PortalInside[i] = door - outward * depth;
                DoorController controller;
                if (p.door != null && byId.TryGetValue(p.door, out controller)) m_PortalController[i] = controller;
            }

            // Far ends: dead ends of the joined graph well away from every door (car parks, streets at the edge).
            m_FarNodes.Clear();
            IList<int> nodes = m_Graph.MainNodes;
            for (int i = 0; i < nodes.Count; i++)
            {
                int node = nodes[i];
                if (m_Graph.Degree(node) != 1) continue;
                Vector3 at = m_Graph.Node(node);
                bool far = true;
                for (int k = 0; k < n && far; k++)
                {
                    Vector3 d = m_PortalDoor[k] - at;
                    d.y = 0f;
                    far = file.portals[k].node != node && d.sqrMagnitude >= FarNodeMetres * FarNodeMetres;
                }

                if (far) m_FarNodes.Add(node);
            }
        }

        /// <summary>How far in from a door a person can walk: `most` metres, less when something solid (a wall, a
        /// stair, the interiors' furniture) stands nearer, never under one metre.</summary>
        public static float InsideDepth(Vector3 door, Vector3 inward, float most)
        {
            const float start = 0.35f, keep = 0.5f;
            Vector3 origin = new Vector3(door.x, 0f, door.z) + inward * start;
            origin.y = GroundHeight(origin, door.y, s_Hits) + 1.0f;
            int hits = Physics.RaycastNonAlloc(origin, inward, s_Hits, most + keep, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float nearest = most + keep;
            for (int i = 0; i < hits; i++)
            {
                CampusSurface surface;
                if (CampusSurface.TryGet(s_Hits[i].collider, out surface) && surface.Kind == CampusSurfaceKind.Door) continue;
                if (s_Hits[i].collider.GetComponentInParent<PedestrianFigure>() != null) continue;
                if (s_Hits[i].distance < nearest) nearest = s_Hits[i].distance;
            }

            return Mathf.Clamp(start + nearest - keep, 1f, most);
        }

        /// <summary>False while a car is too close to this crossing to stop for someone stepping out.</summary>
        public bool IsSafeToCross(int crossing)
        {
            return m_Traffic == null || m_Traffic.IsSafeToCross(crossing);
        }

        /// <summary>Takes away someone who has gone in at a door; kept to come out again at the next class change.</summary>
        public void Retire(PedestrianFigure person)
        {
            int index = m_People.IndexOf(person);
            if (index < 0) return;
            m_People[index] = m_People[m_People.Count - 1];
            m_People.RemoveAt(m_People.Count - 1);
            ForgetPlace(person);
            person.EndStay();
            person.Follow(null, 0f, 0f);
            person.gameObject.SetActive(false);
            m_Idle.Add(person);

            // Whoever walked beside them goes in with them.
            for (int i = m_People.Count - 1; i >= 0; i--)
            {
                if (i < m_People.Count && m_People[i] != null && m_People[i].Leader == person) Retire(m_People[i]);
            }
        }

        /// <summary>Someone to send out: one who went in earlier, else a new person, standing at `at`.</summary>
        PedestrianFigure TakePerson(Vector3 at)
        {
            PedestrianFigure person;
            if (m_Idle.Count > 0)
            {
                person = m_Idle[m_Idle.Count - 1];
                m_Idle.RemoveAt(m_Idle.Count - 1);
                at.y = GroundHeight(at, at.y, s_Hits);
                person.transform.position = at;
                person.gameObject.SetActive(true);
                person.EndStay();
                person.Follow(null, 0f, 0f);
                m_People.Add(person);
            }
            else
            {
                person = MakeGraphWalker(at, m_ActiveSpeed);
            }

            if (m_Frozen) person.SetFrozen(true);
            return person;
        }

        /// <summary>While the crowd is on, some walkers have one or two others beside them.</summary>
        void MaybeGroup(PedestrianFigure leader, Vector3 at)
        {
            if (m_Crowd <= 0f || m_People.Count >= MaxPeopleOut || m_Random.NextDouble() >= groupShare * Mathf.Min(1f, m_Crowd)) return;
            int others = m_Random.NextDouble() < 0.7 ? 1 : 2;
            for (int k = 1; k <= others; k++)
            {
                PedestrianFigure friend = TakePerson(at);
                friend.SetSpeed(leader.WalkSpeed);
                friend.Follow(leader, (k == 1 ? 0.62f : -0.62f), 0.12f * k);
            }
        }

        // ------------------------------------------------------------------ people who stop

        void ForgetPlace(PedestrianFigure person)
        {
            int place = person.StayPlace, spot = person.StaySpot;
            if (place >= 0 && place < m_Places.Count && spot >= 0 && spot < m_Places[place].here.Length && m_Places[place].here[spot] == person)
            {
                m_Places[place].here[spot] = null;
            }

            person.SetStayPlace(-1, -1);
        }

        int NearestMainNode(Vector3 at)
        {
            IList<int> nodes = m_Graph.MainNodes;
            int best = -1;
            float bestDistance = float.MaxValue;
            for (int i = 0; i < nodes.Count; i++)
            {
                Vector3 d = m_Graph.Node(nodes[i]) - at;
                d.y = 0f;
                if (d.sqrMagnitude < bestDistance)
                {
                    bestDistance = d.sqrMagnitude;
                    best = nodes[i];
                }
            }

            return best;
        }

        int NearestMainPortal(Vector3 at)
        {
            IList<int> portals = m_Graph.MainPortals;
            CampusLifeFile file = m_Graph.File;
            int best = -1;
            float bestDistance = float.MaxValue;
            for (int i = 0; i < portals.Count; i++)
            {
                CampusLifePortal p = file.portals[portals[i]];
                Vector3 d = CampusFrame.ToUnity(p.e, p.n) - at;
                d.y = 0f;
                if (d.sqrMagnitude < bestDistance)
                {
                    bestDistance = d.sqrMagnitude;
                    best = portals[i];
                }
            }

            return best;
        }

        /// <summary>Seat places from CampusLifeSpots (one per bench or table) and a group place outside every door.</summary>
        void BuildPlaces()
        {
            if (m_PlacesBuilt) return;
            m_PlacesBuilt = true;
            if (spots == null) spots = Object.FindFirstObjectByType<CampusLifeSpots>();
            CampusLifeFile file = m_Graph.File;
            if (m_Graph.MainPortals.Count == 0) return;

            Dictionary<int, List<int>> byPlace = new Dictionary<int, List<int>>();
            List<int> order = new List<int>();
            for (int i = 0; spots != null && i < spots.SeatCount; i++)
            {
                int key = spots.Seat(i).place;
                List<int> list;
                if (!byPlace.TryGetValue(key, out list))
                {
                    list = new List<int>();
                    byPlace[key] = list;
                    order.Add(key);
                }

                list.Add(i);
            }

            for (int o = 0; o < order.Count; o++)
            {
                List<int> list = byPlace[order[o]];
                Place place = new Place();
                place.seats = list.ToArray();
                place.at = new Vector3[list.Count];
                place.yaw = new float[list.Count];
                place.seatY = new float[list.Count];
                place.approach = new Vector3[list.Count];
                place.here = new PedestrianFigure[list.Count];
                Vector3 middle = Vector3.zero;
                for (int k = 0; k < list.Count; k++)
                {
                    CampusSeat seat = spots.Seat(list[k]);
                    place.at[k] = seat.at;
                    place.yaw[k] = seat.yaw;
                    place.seatY[k] = seat.seatY;
                    Vector3 facing = Quaternion.Euler(0f, seat.yaw, 0f) * Vector3.forward;
                    place.approach[k] = seat.at + facing * 0.75f;
                    middle += seat.at;
                }

                middle /= list.Count;
                place.node = NearestMainNode(middle);
                place.portal = NearestMainPortal(middle);
                if (place.node >= 0 && place.portal >= 0) m_Places.Add(place);
            }

            // A group stands about 2 to 3 m out from a door, beside its way out: 2 or 3 in a ring 0.6 m round, facing
            // in, never nearer than GroupClearOfRoute to a walkway line the cart's routes use (else no group there).
            IList<int> portals = m_Graph.MainPortals;
            for (int i = 0; i < portals.Count; i++)
            {
                CampusLifePortal portal = file.portals[portals[i]];
                Vector3 door = CampusFrame.ToUnity(portal.e, portal.n);
                Vector3 centre;
                if (!GroupSpot(door, m_Graph.Node(portal.node), out centre)) continue;
                Place place = new Place();
                place.door = true;
                place.portal = portals[i];
                place.node = portal.node;
                place.at = new Vector3[3];
                place.yaw = new float[3];
                place.seatY = new float[3];
                place.approach = new Vector3[3];
                place.here = new PedestrianFigure[3];
                float turn = 360f * CampusLife.Hash01(CampusActivities.Seed + 3u, (uint)portals[i], 0u);
                for (int k = 0; k < 3; k++)
                {
                    Vector3 out_ = Quaternion.Euler(0f, turn + 120f * k, 0f) * Vector3.forward;
                    place.at[k] = centre + out_ * 0.62f;
                    place.yaw[k] = CampusActivities.YawOf(-out_);
                    place.seatY[k] = float.NaN;
                    place.approach[k] = place.at[k];
                }

                m_Places.Add(place);
            }
        }

        /// <summary>A group's ring stays this far from the walkway lines (its middle, metres): a ring 0.9 m round plus
        /// half the cart and a margin.</summary>
        public const float GroupClearOfRoute = 1.9f;

        /// <summary>Where a group stands outside a door whose node is `node`: beside the way out, clear of the walks.</summary>
        bool GroupSpot(Vector3 door, Vector3 node, out Vector3 centre)
        {
            centre = door;
            Vector3 towards = node - door;
            towards.y = 0f;
            float link = towards.magnitude;
            if (link < 0.5f) return false;
            towards /= link;
            Vector3 side = new Vector3(towards.z, 0f, -towards.x);
            float[] outs = { 2.4f, 2.0f, 3.0f };
            float[] sides = { 1.5f, -1.5f, 0f, 2.2f, -2.2f };
            for (int o = 0; o < outs.Length; o++)
            {
                for (int k = 0; k < sides.Length; k++)
                {
                    Vector3 c = door + towards * Mathf.Min(outs[o], Mathf.Max(1.6f, link + 0.5f)) + side * sides[k];
                    if (m_Graph.DistanceToWalkLines(c) < GroupClearOfRoute) continue;
                    centre = c;
                    return true;
                }
            }

            return false;
        }

        /// <summary>Brings the places to what the schedule says for this slot: immediately (people put down sitting
        /// and standing, at the start) or by sending people out of doors and away to other buildings.</summary>
        void UpdatePlaces(long slot, bool immediately)
        {
            m_Slot = slot;
            for (int p = 0; p < m_Places.Count; p++)
            {
                Place place = m_Places[p];
                for (int k = 0; k < place.here.Length; k++)
                {
                    PedestrianFigure who = place.here[k];
                    if (who != null && (!who.gameObject.activeInHierarchy || who.StayPlace != p || who.StaySpot != k)) place.here[k] = null;
                }

                if (!place.door)
                {
                    for (int k = 0; k < place.here.Length; k++)
                    {
                        bool wanted = CampusActivities.SeatTaken(place.seats[k], slot, m_Crowd);
                        if (wanted && place.here[k] == null) Bring(p, k, immediately, null);
                        else if (!wanted && place.here[k] != null) SendAway(p, new[] { place.here[k] });
                    }

                    continue;
                }

                int size = CampusActivities.DoorGroup(place.portal, slot, m_Crowd);
                int present = 0;
                for (int k = 0; k < 3; k++) if (place.here[k] != null) present++;
                if (size == 0 && present > 0)
                {
                    List<PedestrianFigure> group = new List<PedestrianFigure>();
                    for (int k = 0; k < 3; k++) if (place.here[k] != null) group.Add(place.here[k]);
                    SendAway(p, group.ToArray());
                }
                else if (size > 0 && present == 0)
                {
                    PedestrianFigure first = null;
                    for (int k = 0; k < size; k++) first = Bring(p, k, immediately, first) ?? first;
                }
            }
        }

        /// <summary>One person to spot k of a place: put there now, or out of the place's door and walking to it.</summary>
        PedestrianFigure Bring(int p, int k, bool immediately, PedestrianFigure sameDoorAs)
        {
            Place place = m_Places[p];
            CampusLifePortal portal = m_Graph.File.portals[place.portal];
            if (immediately)
            {
                PedestrianFigure sitter = TakePerson(place.at[k]);
                sitter.ClearRoute();
                sitter.StayNow(place.at[k], place.yaw[k], place.seatY[k]);
                sitter.SetStayPlace(p, k);
                place.here[k] = sitter;
                return sitter;
            }

            if (m_People.Count >= MaxPeopleOut) return null;
            PedestrianFigure person = TakePerson(m_PortalInside[place.portal]);
            if (place.door)
            {
                // Out of the door and straight to the spot beside it.
                person.ClearRoute();
                person.AddRoutePoint(m_PortalInside[place.portal]);
                person.AddRoutePoint(m_PortalDoor[place.portal]);
                person.AddRoutePoint(place.approach[k]);
                person.AddRouteDoor(m_PortalController[place.portal], m_PortalDepth[place.portal]);
                person.SetDoorZones(m_PortalDepth[place.portal] + DoorZoneOutside, 0f);
            }
            else
            {
                float metres;
                if (!m_Graph.FindPath(portal.node, place.node, m_Steps, out metres))
                {
                    Retire(person);
                    return null;
                }

                FillDoorRoute(person, place.portal, portal.node, -1);
                person.AddRoutePoint(place.approach[k]);
            }

            person.StayAtEnd(place.at[k], place.yaw[k], place.seatY[k]);
            person.SetStayPlace(p, k);
            person.BeginRoute(place.node, false);
            place.here[k] = person;
            return person;
        }

        /// <summary>Gets everyone of a place in `group` up and off to a door of another building, together (the
        /// first leads, the others walk beside).</summary>
        void SendAway(int p, PedestrianFigure[] group)
        {
            Place place = m_Places[p];
            if (group.Length == 0) return;
            IList<int> portals = m_Graph.MainPortals;
            CampusLifeFile file = m_Graph.File;
            string from = file.portals[place.portal].building_id;
            PedestrianFigure leader = group[0];
            int targetPortal = -1;
            Vector3 start = leader.transform.position;
            int spot = leader.StaySpot;
            bool seated = !place.door && spot >= 0 && spot < place.approach.Length;
            for (int attempt = 0; attempt < 8; attempt++)
            {
                targetPortal = portals[m_Random.Next(portals.Count)];
                CampusLifePortal target = file.portals[targetPortal];
                float metres;
                if ((target.building_id == from && attempt < 7) || !m_Graph.FindPath(place.node, target.node, m_Steps, out metres)) continue;
                for (int i = 0; i < group.Length; i++)
                {
                    ForgetPlace(group[i]);
                    group[i].EndStay();
                }

                // From a seat: up, a step forward, then off (not back over the bench or under the table).
                FillRoute(leader, place.node, true, seated ? place.approach[spot] : start, true, m_PortalDoor[targetPortal], seated, start);
                EndInside(leader, targetPortal);
                leader.BeginRoute(target.node, true);
                for (int i = 1; i < group.Length; i++) group[i].Follow(leader, i == 1 ? 0.62f : -0.62f, 0.1f * i);
                return;
            }

            for (int i = 0; i < group.Length; i++) Retire(group[i]);
        }

        /// <summary>One more person out of a door, on the way to a door of another building. False when the
        /// graph has fewer than two buildings with doors.</summary>
        public bool SendOneBetweenBuildings()
        {
            if (m_Graph == null) return false;
            IList<int> portals = m_Graph.MainPortals;
            if (portals.Count < 2) return false;
            CampusLifeFile file = m_Graph.File;
            for (int attempt = 0; attempt < 8; attempt++)
            {
                int ai = PickDoor(portals), bi = portals[m_Random.Next(portals.Count)];
                CampusLifePortal a = file.portals[ai];
                CampusLifePortal b = file.portals[bi];
                float metres;
                if (a.building_id == b.building_id || !m_Graph.FindPath(a.node, b.node, m_Steps, out metres)) continue;

                PedestrianFigure person = TakePerson(m_PortalInside[ai]);
                FillDoorRoute(person, ai, a.node, bi);
                person.BeginRoute(b.node, true);
                MaybeGroup(person, m_PortalInside[ai]);
                return true;
            }

            return false;
        }

        /// <summary>One out of a door and off the campus by a far end of the graph (a class ended, none starts).</summary>
        public bool SendOneAway()
        {
            if (m_Graph == null || m_FarNodes.Count == 0 || m_Graph.MainPortals.Count == 0) return false;
            IList<int> portals = m_Graph.MainPortals;
            for (int attempt = 0; attempt < 4; attempt++)
            {
                int ai = PickDoor(portals);
                int far = m_FarNodes[m_Random.Next(m_FarNodes.Count)];
                float metres;
                if (!m_Graph.FindPath(m_Graph.File.portals[ai].node, far, m_Steps, out metres)) continue;
                PedestrianFigure person = TakePerson(m_PortalInside[ai]);
                FillDoorRoute(person, ai, m_Graph.File.portals[ai].node, -1);
                person.BeginRoute(far, true);
                MaybeGroup(person, m_PortalInside[ai]);
                return true;
            }

            return false;
        }

        /// <summary>One onto the campus by a far end of the graph and in at a door (a class starts).</summary>
        public bool SendOneIn()
        {
            if (m_Graph == null || m_FarNodes.Count == 0 || m_Graph.MainPortals.Count == 0) return false;
            IList<int> portals = m_Graph.MainPortals;
            for (int attempt = 0; attempt < 4; attempt++)
            {
                int bi = PickDoor(portals);
                int far = m_FarNodes[m_Random.Next(m_FarNodes.Count)];
                float metres;
                if (!m_Graph.FindPath(far, m_Graph.File.portals[bi].node, m_Steps, out metres)) continue;
                Vector3 at = m_Graph.Node(far);
                at.y = 0.3f;
                PedestrianFigure person = TakePerson(at);
                FillDoorRoute(person, -1, far, bi);
                person.BeginRoute(m_Graph.File.portals[bi].node, true);
                MaybeGroup(person, at);
                return true;
            }

            return false;
        }

        /// <summary>One more walker about, out of a door and off on a walk.</summary>
        public bool SpawnWanderer()
        {
            if (m_Graph == null || m_Graph.MainPortals.Count == 0) return false;
            IList<int> portals = m_Graph.MainPortals;
            int ai = portals[m_Random.Next(portals.Count)];
            int from = m_Graph.File.portals[ai].node, to;
            if (!PickTrip(from, m_Random, out to)) return false;
            PedestrianFigure person = TakePerson(m_PortalInside[ai]);
            FillDoorRoute(person, ai, from, -1);
            person.BeginRoute(to, false);
            MaybeGroup(person, m_PortalInside[ai]);
            return true;
        }

        /// <summary>Whether the k-th of `out` people out of doors at a change leaves the campus (`leave` of them do,
        /// spread evenly through the change).</summary>
        public static bool IsLeaver(int k, int outCount, int leave)
        {
            if (leave <= 0 || outCount <= 0) return false;
            if (leave >= outCount) return true;
            return (k + 1) * leave / outCount > k * leave / outCount;
        }

        void Update()
        {
            if (m_Graph == null || m_Frozen) return;
            if (m_Crowd > 0f && m_PlacesBuilt)
            {
                double total;
                if (CampusClock.TryGetTotalSeconds(out total))
                {
                    long slot = CampusActivities.Slot(total);
                    if (slot != m_Slot) UpdatePlaces(slot, false);
                }
            }

            double secondsOfDay;
            float scale;
            if (!CampusClock.TryGetSecondsOfDay(out secondsOfDay, out scale)) return;
            bool weekend = CampusClock.WeekendNow;
            float now = Time.time;
            if (m_Rhythm && now >= m_NextRhythmCheck)
            {
                // Walkers about follow the hour: one more out of a door now and then, or one more goes in at the end
                // of their walk (PlanTrip).
                m_NextRhythmCheck = now + 1f;
                int target = CampusRhythm.AmbientCount(m_ActiveCount, secondsOfDay, weekend);
                int about = WandererCount;
                m_Excess = Mathf.Max(0, about - target);
                if (about < target && now >= m_NextAmbientOut && m_People.Count < MaxPeopleOut && SpawnWanderer()) m_NextAmbientOut = now + 1.5f;
            }

            if (m_ClassChangePeople <= 0) return;
            double start, sinceEnd;
            if (!CampusRhythm.InChange(secondsOfDay, out start, out sinceEnd))
            {
                m_WaveOut = m_WaveBetween = m_WaveArrive = m_WaveSent = m_WaveArrived = 0;
                return;
            }

            if (start != m_WaveStart)
            {
                m_WaveStart = start;
                m_WaveSent = m_WaveArrived = 0;
                int outN = Mathf.RoundToInt(m_ClassChangePeople * CampusRhythm.Out(start, weekend));
                int inN = Mathf.RoundToInt(m_ClassChangePeople * CampusRhythm.In(start, weekend));
                bool far = m_FarNodes.Count > 0;
                m_WaveOut = far ? outN : Mathf.Max(outN, inN);
                m_WaveBetween = far ? Mathf.Min(outN, inN) : m_WaveOut;
                m_WaveArrive = far ? inN - m_WaveBetween : 0;
                PickWaveDoors(Mathf.Max(outN, inN));
            }

            if (m_People.Count >= MaxPeopleOut) return;
            // One a frame: making a figure and planning its walk is the dearest thing here.
            m_FromWaveDoors = true;
            if (m_WaveSent < CampusRhythm.Due(m_WaveOut, sinceEnd))
            {
                bool leaves = IsLeaver(m_WaveSent, m_WaveOut, m_WaveOut - m_WaveBetween);
                if (!leaves || !SendOneAway()) SendOneBetweenBuildings();
                m_WaveSent++;
            }
            else if (m_WaveArrived < CampusRhythm.Due(m_WaveArrive, sinceEnd))
            {
                if (!SendOneIn()) SendOneBetweenBuildings();
                m_WaveArrived++;
            }

            m_FromWaveDoors = false;
        }

        /// <summary>People out of doors at a change per door their classes let out of (chosen): classes end in a few
        /// buildings at a time, so a change is a few doors each letting out a handful, not one person at every door.</summary>
        public const int PeoplePerWaveDoor = 4;

        void PickWaveDoors(int people)
        {
            m_WaveDoors.Clear();
            IList<int> portals = m_Graph.MainPortals;
            int want = Mathf.Clamp(Mathf.CeilToInt(people / (float)PeoplePerWaveDoor), 1, portals.Count);
            for (int attempt = 0; attempt < 4 * want && m_WaveDoors.Count < want; attempt++)
            {
                int p = portals[m_Random.Next(portals.Count)];
                if (!m_WaveDoors.Contains(p)) m_WaveDoors.Add(p);
            }
        }

        /// <summary>A door to come out of or go in at: one of this change's doors while sending its people, else any.</summary>
        int PickDoor(IList<int> portals)
        {
            if (m_FromWaveDoors && m_WaveDoors.Count > 0) return m_WaveDoors[m_Random.Next(m_WaveDoors.Count)];
            return portals[m_Random.Next(portals.Count)];
        }

        /// <summary>The doors of the class change now (empty between changes).</summary>
        public int WaveDoorCount { get { return m_WaveOut > 0 || m_WaveArrive > 0 ? m_WaveDoors.Count : 0; } }
        public int WaveDoor(int i) { return m_WaveDoors[i]; }

        /// <summary>
        /// The height of the ground a person can stand on under a point: the highest walk, lawn, road, kerb or
        /// floor within reach below 1.1 m above `current`, else `current`. No allocation.
        /// </summary>
        public static float GroundHeight(Vector3 at, float current, RaycastHit[] hits)
        {
            Vector3 origin = new Vector3(at.x, current + 1.1f, at.z);
            int n = Physics.RaycastNonAlloc(origin, Vector3.down, hits, 3.5f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float best = float.NegativeInfinity;
            for (int i = 0; i < n; i++)
            {
                if (hits[i].normal.y < 0.6f) continue;
                CampusSurface surface;
                if (!CampusSurface.TryGet(hits[i].collider, out surface)) continue;
                switch (surface.Kind)
                {
                    case CampusSurfaceKind.Walk:
                    case CampusSurfaceKind.Lawn:
                    case CampusSurfaceKind.Road:
                    case CampusSurfaceKind.Curb:
                    case CampusSurfaceKind.Building:
                    case CampusSurfaceKind.Structure:
                        if (hits[i].point.y > best) best = hits[i].point.y;
                        break;
                }
            }

            return float.IsNegativeInfinity(best) ? current : best;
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
