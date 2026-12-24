// SPDX-License-Identifier: Apache-2.0
//
// One walking person: a stylised figure at real proportions (PedestrianBody: smooth lofted parts, a face that
// shows which way it looks, hair in a few cuts, often a backpack), a stride with hip, knee and ankle
// (PedestrianGait), and a capsule collider so the cart's camera, LiDARs and rays see it. Made by Pedestrians
// (the spawner), which also plans where each one goes. No third-party character assets; nobody is recognisable.
//
// PROPORTIONS: the Drillis and Contini segment ratios of body height H as tabulated in D. A. Winter, "Biomechanics
// and Motor Control of Human Movement" (figure 4.1): shoulder 0.818 H, chin 0.870 H, hip (greater trochanter)
// 0.530 H, knee 0.285 H, ankle 0.039 H, shoulder width 0.259 H, hip width 0.191 H, upper arm 0.186 H, forearm
// 0.146 H, hand 0.108 H, foot 0.152 H. Quoted from memory, not checked against the book in this session. H is
// drawn between 1.58 and 1.85 m (about 1.7 m on average); every person is the 1.70 m figure scaled by H / 1.70.
//
// TWO WAYS OF WALKING, chosen by the spawner:
//   * the walkway graph (campus_life.json, when the scene has it): the person follows the lines of the route
//     graph from node to node, keeping to the right of the line, at their own speed; waits at the kerb of a
//     street crossing while a car is too close to stop (Traffic.IsSafeToCross); goes round to the other side of
//     the line when something stands in the way. No NavMeshAgent: a person costs one ray down and one short
//     sphere cast five to ten times a second.
//   * the walk NavMesh (no campus_life.json): a NavMeshAgent between random points, as before.
//
// STRIDE: the phase advances with the distance walked (one stride per 0.76 H at full swing), so the feet do not
// slide; the swing eases in and out so a stop does not freeze a leg in the air. The limbs are only moved while
// decoration is on (CampusLife.DecorOn): in headless training a person is its capsule and its path.
//
// STEPPING ASIDE: every 0.2 s a person looks at the cart (Pedestrians.TryGetCart). When the cart moves towards
// them and they are within its lane (1.2 m either side of its line) less than 5 m ahead, they walk 1.6 m sideways,
// to the side of the lane they are already on, and wait until it has passed, then go on to where they were going.
//
// Unity API checked in UnityCsReference 6000.3.30f1: Modules/AI/Components/NavMeshAgent.bindings.cs, Modules/AI/
// NavMesh/NavMesh.bindings.cs, Modules/Physics/ScriptBindings (CapsuleCollider, Rigidbody.isKinematic,
// Physics.RaycastNonAlloc, Physics.SphereCast), Runtime/Export/Shaders/Material.bindings.cs.

using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim
{
    /// <summary>What one person looks like: height and plain clothing colours.</summary>
    [Serializable]
    public struct PedestrianLook
    {
        public float height;
        public Color skin;
        public Color hair;
        public Color shirt;
        public Color trousers;
        public Color shoes;
        public bool longSleeves;
        /// <summary>0 short, 1 long, 2 a bun, 3 cropped, 4 a knitted hat (PedestrianBody.Hair).</summary>
        public int hairStyle;
        public bool shorts;
        public bool backpack;
        public Color bag;
        /// <summary>Width of the body against the reference figure, 0.9 to 1.12.</summary>
        public float build;

        static readonly Color[] Skins =
        {
            new Color(0.96f, 0.82f, 0.69f), new Color(0.92f, 0.75f, 0.60f), new Color(0.84f, 0.63f, 0.47f),
            new Color(0.70f, 0.50f, 0.35f), new Color(0.54f, 0.37f, 0.25f), new Color(0.38f, 0.25f, 0.17f),
            new Color(0.27f, 0.17f, 0.11f),
        };

        static readonly Color[] Hairs =
        {
            new Color(0.06f, 0.05f, 0.05f), new Color(0.17f, 0.11f, 0.07f), new Color(0.32f, 0.21f, 0.12f),
            new Color(0.70f, 0.58f, 0.37f), new Color(0.58f, 0.58f, 0.58f), new Color(0.43f, 0.19f, 0.10f),
        };

        static readonly Color[] Shirts =
        {
            new Color(0.13f, 0.18f, 0.33f), new Color(0.55f, 0.56f, 0.58f), new Color(0.88f, 0.88f, 0.86f),
            new Color(0.08f, 0.08f, 0.09f), new Color(0.42f, 0.11f, 0.15f), new Color(0.16f, 0.30f, 0.20f),
            new Color(0.72f, 0.58f, 0.20f), new Color(0.55f, 0.68f, 0.82f), new Color(0.62f, 0.14f, 0.14f),
            new Color(0.40f, 0.40f, 0.22f), new Color(0.76f, 0.69f, 0.56f), new Color(0.30f, 0.30f, 0.32f),
        };

        static readonly Color[] Trousers =
        {
            new Color(0.20f, 0.27f, 0.40f), new Color(0.12f, 0.16f, 0.25f), new Color(0.07f, 0.07f, 0.08f),
            new Color(0.62f, 0.55f, 0.40f), new Color(0.35f, 0.36f, 0.38f), new Color(0.30f, 0.31f, 0.20f),
        };

        static readonly Color[] Shoes =
        {
            new Color(0.06f, 0.06f, 0.06f), new Color(0.86f, 0.86f, 0.84f), new Color(0.30f, 0.20f, 0.12f),
            new Color(0.40f, 0.41f, 0.43f),
        };

        static readonly Color[] Bags =
        {
            new Color(0.09f, 0.09f, 0.10f), new Color(0.16f, 0.20f, 0.34f), new Color(0.45f, 0.12f, 0.12f),
            new Color(0.25f, 0.33f, 0.24f), new Color(0.50f, 0.50f, 0.52f), new Color(0.70f, 0.52f, 0.16f),
        };

        /// <summary>A random adult: height 1.58 to 1.85 m, colours from the plain palettes above.</summary>
        public static PedestrianLook Random(System.Random random)
        {
            PedestrianLook look = new PedestrianLook();
            look.height = 1.58f + (float)random.NextDouble() * 0.27f;
            look.skin = Skins[random.Next(Skins.Length)];
            look.hair = Hairs[random.Next(Hairs.Length)];
            look.shirt = Shirts[random.Next(Shirts.Length)];
            look.trousers = Trousers[random.Next(Trousers.Length)];
            look.shoes = Shoes[random.Next(Shoes.Length)];
            look.longSleeves = random.NextDouble() < 0.4;
            look.hairStyle = random.Next(PedestrianBody.HairStyles);
            look.shorts = !look.longSleeves && random.NextDouble() < 0.3;
            look.backpack = random.NextDouble() < 0.6;
            look.bag = Bags[random.Next(Bags.Length)];
            look.build = 0.90f + 0.22f * (float)random.NextDouble();
            return look;
        }
    }

    [AddComponentMenu("PNW Campus Sim/Pedestrian Figure")]
    [DisallowMultipleComponent]
    public sealed class PedestrianFigure : MonoBehaviour
    {
        public const float ReferenceHeight = 1.70f;
        const float ShoulderWidthH = 0.259f, HipWidthH = 0.191f;
        public const float FullSwingSpeed = 1.4f;
        public const float StrideOfHeight = 0.76f;
        const float LookEverySeconds = 0.2f;
        const float GroundEverySeconds = 0.1f;
        const float KerbStandBack = 0.6f;

        enum State { Walking, Dwelling, SteppingAside, Frozen, Staying }

        [SerializeField] PedestrianLook look;
        [SerializeField] float walkSpeed = 1.3f;
        [SerializeField] Transform pelvis, chest, hipLeft, hipRight, kneeLeft, kneeRight, ankleLeft, ankleRight, shoulderLeft, shoulderRight, elbowLeft, elbowRight;

        Pedestrians m_Spawner;
        NavMeshAgent m_Agent;
        State m_State = State.Walking;
        Vector3 m_Destination;
        bool m_HasDestination;
        float m_DwellUntil;
        float m_AsideSince;
        float m_NextLook;
        float m_StuckSince = -1f;
        float m_Phase;
        float m_Swing;
        bool m_Limbs = true;
        System.Random m_Random;

        // Walking the graph.
        bool m_OnGraph;
        Vector3[] m_Route = new Vector3[16];
        float[] m_RouteAlong = new float[16];
        int m_RouteCount;
        int m_RouteHint;
        float m_RouteLength;
        int[] m_CrossIndex = new int[4];
        float[] m_CrossAt = new float[4];
        float[] m_CrossHalf = new float[4];
        int m_CrossCount;
        int m_NextCross;
        float m_S;
        float m_Speed;
        float m_Side;
        float m_SideWanted;
        float m_SideBase = 0.4f;
        float m_SideFlippedUntil;
        float m_BlockedSince = -1f;
        bool m_Blocked;
        bool m_WaitingToCross;
        bool m_LeavesOnArrival;
        int m_GoalNode = -1;
        float m_Y;
        float m_YWanted;
        float m_NextGround;
        Vector3 m_Velocity;
        int m_RouteVersion;
        // Through a door: the first and last metres of the route walk straight through its middle, and the door is
        // held open while the person is within DoorHoldMetres of it.
        float m_StartFlat, m_EndFlat;
        DoorController m_DoorA, m_DoorB;
        float m_DoorAAlong, m_DoorBAlong;
        public const float DoorHoldMetres = 4.5f;

        // Staying somewhere (a seat, a group at a door) and walking with a leader.
        bool m_StayWhenThere;
        Vector3 m_StayAt;
        float m_StayYaw;
        float m_StaySeatY = float.NaN;
        float m_StayPhase;
        float m_StaySeatLegDrop;
        int m_StayPlace = -1;
        int m_StaySpot = -1;
        PedestrianFigure m_Leader;
        float m_FollowSide;
        float m_FollowLag;
        int m_LeaderRouteVersion = -1;
        Transform m_Body;
        CapsuleCollider m_Capsule;

        static readonly Dictionary<Color, Material> s_Materials = new Dictionary<Color, Material>();
        static Material s_Base;
        static readonly RaycastHit[] s_Hits = new RaycastHit[12];
        static readonly Color EyeColour = new Color(0.07f, 0.06f, 0.06f);

        public PedestrianLook Look { get { return look; } }
        public float WalkSpeed { get { return walkSpeed; } }
        public NavMeshAgent Agent { get { return m_Agent; } }
        public bool IsSteppingAside { get { return m_State == State.SteppingAside; } }
        public bool IsOnGraph { get { return m_OnGraph; } }
        public bool IsWaitingToCross { get { return m_WaitingToCross; } }
        public bool LeavesOnArrival { get { return m_LeavesOnArrival; } }
        public int GoalNode { get { return m_GoalNode; } }
        public float RouteLength { get { return m_RouteLength; } }
        public float RouteWalked { get { return m_S; } }
        /// <summary>Metres per second over the ground now.</summary>
        public Vector3 Velocity { get { return m_OnGraph ? m_Velocity : (m_Agent != null ? m_Agent.velocity : Vector3.zero); } }
        public Transform HipLeft { get { return hipLeft; } }
        public Transform KneeLeft { get { return kneeLeft; } }
        /// <summary>True while sitting or standing somewhere for a while (CampusLife activities).</summary>
        public bool IsStaying { get { return m_State == State.Staying; } }
        public bool IsSeated { get { return m_State == State.Staying && !float.IsNaN(m_StaySeatY); } }
        /// <summary>The place and spot of Pedestrians' activities this person holds (-1: none).</summary>
        public int StayPlace { get { return m_StayPlace; } }
        public int StaySpot { get { return m_StaySpot; } }
        /// <summary>Who this person walks beside, or null.</summary>
        public PedestrianFigure Leader { get { return m_Leader; } }
        /// <summary>Changes every time the person sets off on a new route.</summary>
        public int RouteVersion { get { return m_RouteVersion; } }
        public bool IsWalking { get { return m_State == State.Walking; } }
        public Transform BodyRoot { get { return m_Body; } }
        /// <summary>True while walking to a seat or a group, to stay there.</summary>
        public bool IsGoingToStay { get { return m_StayWhenThere; } }
        /// <summary>Metres at the start and at the end of the route walked through a door's middle (0: none).</summary>
        public float StartFlat { get { return m_StartFlat; } }
        public float EndFlat { get { return m_EndFlat; } }

        /// <summary>
        /// Builds a person standing at position under parent. agentTypeID >= 0: with a NavMeshAgent of that type
        /// (null when the point is not on its NavMesh). agentTypeID &lt; 0: a walker of the walkway graph, which
        /// stands until SetRoute gives it somewhere to go.
        /// </summary>
        public static PedestrianFigure Create(Transform parent, string name, Vector3 position, float yawDegrees, PedestrianLook look,
            float speed, int agentTypeID, int seed, Pedestrians spawner)
        {
            GameObject root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yawDegrees, 0f));

            PedestrianFigure figure = root.AddComponent<PedestrianFigure>();
            figure.look = look;
            figure.walkSpeed = speed;
            figure.m_Spawner = spawner;
            figure.m_Random = new System.Random(seed);
            figure.m_SideBase = 0.28f + 0.30f * (float)figure.m_Random.NextDouble();
            figure.m_Side = figure.m_SideWanted = figure.m_SideBase;
            figure.m_Y = figure.m_YWanted = position.y;
            figure.BuildBody();

            float h = Mathf.Max(1.2f, look.height);

            // One capsule for the whole body: what the cart's sensors and the door triggers meet.
            CapsuleCollider capsule = root.AddComponent<CapsuleCollider>();
            capsule.direction = 1;
            capsule.height = h;
            capsule.radius = 0.22f * h / ReferenceHeight;
            capsule.center = new Vector3(0f, 0.5f * h, 0f);
            figure.m_Capsule = capsule;

            // Kinematic: moved by its path, never by forces; a body so trigger zones notice it.
            Rigidbody body = root.AddComponent<Rigidbody>();
            body.isKinematic = true;
            body.useGravity = false;

            if (agentTypeID < 0)
            {
                figure.m_OnGraph = true;
                figure.m_State = State.Dwelling;
                return figure;
            }

            NavMeshAgent agent = root.AddComponent<NavMeshAgent>();
            agent.agentTypeID = agentTypeID;
            agent.speed = speed;
            agent.angularSpeed = 300f;
            agent.acceleration = 3f;
            agent.stoppingDistance = 0.3f;
            agent.autoBraking = true;
            agent.radius = 0.3f * h / ReferenceHeight;
            agent.height = h;
            agent.obstacleAvoidanceType = ObstacleAvoidanceType.HighQualityObstacleAvoidance;
            agent.avoidancePriority = 30 + figure.m_Random.Next(41);
            figure.m_Agent = agent;
            if (!agent.isOnNavMesh && !agent.Warp(position))
            {
                Object.Destroy(root);
                return null;
            }

            return figure;
        }

        /// <summary>The body alone, posed phase (0..1) into a stride: for pictures and tests in the Editor.</summary>
        public static PedestrianFigure CreatePreview(Transform parent, string name, Vector3 position, float yawDegrees, PedestrianLook look, float phase)
        {
            GameObject root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yawDegrees, 0f));
            PedestrianFigure figure = root.AddComponent<PedestrianFigure>();
            figure.look = look;
            figure.enabled = false;
            figure.BuildBody();
            figure.ApplyPose(PedestrianGait.Pose(phase, 1f));
            return figure;
        }

        // ------------------------------------------------------------------ body

        void BuildBody()
        {
            float s = Mathf.Max(1.2f, look.height) / ReferenceHeight;
            float wide = look.build > 0.5f ? look.build : 1f;
            float H = ReferenceHeight;
            Transform body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            body.localScale = new Vector3(s, s, s);
            m_Body = body;

            // Everything hangs from the pelvis so the stride can lower and sway it; the chest turns on top.
            pelvis = Pivot(body, "Pelvis", Vector3.zero);
            chest = Pivot(pelvis, "Chest", Vector3.zero);
            Vector3 girth = new Vector3(wide, 1f, 0.5f * (1f + wide));
            Color legs = look.trousers;
            Color lowerLeg = look.shorts ? look.skin : look.trousers;
            Color sleeve = look.longSleeves ? look.shirt : look.skin;

            Part(pelvis, "Hips", PedestrianBody.Pelvis, Vector3.zero, girth, legs);
            Part(chest, "Torso", PedestrianBody.Torso, Vector3.zero, girth, look.shirt);
            Part(chest, "Neck", PedestrianBody.Neck, Vector3.zero, Vector3.one, look.skin);
            Part(chest, "Head", PedestrianBody.Head, Vector3.zero, Vector3.one, look.skin);
            float eyeY = PedestrianBody.ChinY + 0.118f;
            Part(chest, "EyeLeft", PedestrianBody.Eye, new Vector3(-0.030f, eyeY, 0.086f), Vector3.one, EyeColour);
            Part(chest, "EyeRight", PedestrianBody.Eye, new Vector3(0.030f, eyeY, 0.086f), Vector3.one, EyeColour);
            Part(chest, "Nose", PedestrianBody.Nose, new Vector3(0f, PedestrianBody.ChinY + 0.086f, 0.094f), Vector3.one, look.skin);
            Part(chest, "Hair", PedestrianBody.Hair(look.hairStyle), Vector3.zero, Vector3.one, look.hairStyle == 4 ? look.bag : look.hair);
            if (look.backpack)
            {
                Part(chest, "Backpack", PedestrianBody.Pack, new Vector3(0f, 0f, -0.012f * (wide - 1f) * 10f), Vector3.one, look.bag);
            }

            float legX = 0.27f * HipWidthH * H * wide;
            float shoulderX = (0.5f * ShoulderWidthH * H - 0.022f) * wide;
            hipLeft = Pivot(pelvis, "HipLeft", new Vector3(-legX, PedestrianBody.HipY, 0f));
            hipRight = Pivot(pelvis, "HipRight", new Vector3(legX, PedestrianBody.HipY, 0f));
            kneeLeft = Leg(hipLeft, legs, lowerLeg, out ankleLeft);
            kneeRight = Leg(hipRight, legs, lowerLeg, out ankleRight);

            shoulderLeft = Pivot(chest, "ShoulderLeft", new Vector3(-shoulderX, PedestrianBody.ShoulderY - 0.022f, 0f));
            shoulderRight = Pivot(chest, "ShoulderRight", new Vector3(shoulderX, PedestrianBody.ShoulderY - 0.022f, 0f));
            elbowLeft = Arm(shoulderLeft, sleeve);
            elbowRight = Arm(shoulderRight, sleeve);
            ApplyPose(PedestrianGait.Pose(0f, 0f));
            AddLevelsOfDetail();
        }

        /// <summary>Screen heights (share of the view's height) below which a person drops the small parts, then the
        /// arms, then is not drawn: about 15 m, 40 m and 180 m away in a 60 deg view (chosen; a part dropped is under
        /// two pixels there at 720 lines). Every person is some 20 parts; 130 of them out at a class change doubled
        /// the draws and shadow casters of a view.</summary>
        public const float SmallPartsTill = 0.10f, ArmsTill = 0.04f, DrawnTill = 0.008f;

        /// <summary>Parts too small to need a shadow or to be drawn from afar.</summary>
        static bool IsSmallPart(string name)
        {
            return name == "EyeLeft" || name == "EyeRight" || name == "Nose" || name == "Neck" || name == "Hand" || name == "Shoe";
        }

        static bool IsArm(string name)
        {
            return name == "UpperArm" || name == "Forearm";
        }

        void AddLevelsOfDetail()
        {
            Renderer[] parts = GetComponentsInChildren<Renderer>(true);
            List<Renderer> all = new List<Renderer>(parts.Length), noSmall = new List<Renderer>(parts.Length), core = new List<Renderer>(parts.Length);
            for (int i = 0; i < parts.Length; i++)
            {
                string name = parts[i].name;
                all.Add(parts[i]);
                if (IsSmallPart(name))
                {
                    parts[i].shadowCastingMode = ShadowCastingMode.Off;
                    continue;
                }

                noSmall.Add(parts[i]);
                if (!IsArm(name)) core.Add(parts[i]);
            }

            LODGroup group = gameObject.GetComponent<LODGroup>();
            if (group == null) group = gameObject.AddComponent<LODGroup>();
            group.SetLODs(new[]
            {
                new LOD(SmallPartsTill, all.ToArray()),
                new LOD(ArmsTill, noSmall.ToArray()),
                new LOD(DrawnTill, core.ToArray()),
            });
            group.RecalculateBounds();
        }

        Transform Leg(Transform hip, Color upper, Color lower, out Transform ankle)
        {
            Part(hip, "Thigh", PedestrianBody.Thigh, Vector3.zero, Vector3.one, upper);
            Transform knee = Pivot(hip, "Knee", new Vector3(0f, -PedestrianGait.ThighMetres, 0f));
            Part(knee, "Shank", PedestrianBody.Shank, Vector3.zero, Vector3.one, lower);
            ankle = Pivot(knee, "Ankle", new Vector3(0f, -PedestrianGait.ShankMetres, 0f));
            Part(ankle, "Shoe", PedestrianBody.Shoe, Vector3.zero, Vector3.one, look.shoes);
            return knee;
        }

        Transform Arm(Transform shoulder, Color sleeve)
        {
            Part(shoulder, "UpperArm", PedestrianBody.UpperArm, Vector3.zero, Vector3.one, look.shirt);
            Transform elbow = Pivot(shoulder, "Elbow", new Vector3(0f, -PedestrianBody.UpperArmMetres, 0f));
            Part(elbow, "Forearm", PedestrianBody.Forearm, Vector3.zero, Vector3.one, sleeve);
            Part(elbow, "Hand", PedestrianBody.Hand, new Vector3(0f, -PedestrianBody.ForearmMetres, 0f), Vector3.one, look.skin);
            return elbow;
        }

        static Transform Pivot(Transform parent, string name, Vector3 localPosition)
        {
            Transform pivot = new GameObject(name).transform;
            pivot.SetParent(parent, false);
            pivot.localPosition = localPosition;
            return pivot;
        }

        static void Part(Transform parent, string name, Mesh mesh, Vector3 localPosition, Vector3 scale, Color colour)
        {
            GameObject part = new GameObject(name);
            part.transform.SetParent(parent, false);
            part.transform.localPosition = localPosition;
            part.transform.localScale = scale;
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = part.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = MaterialFor(colour);
        }

        /// <summary>One shared matt material per colour, made from the render pipeline's default material (URP's
        /// Lit when URP is on), else from Unity's built-in diffuse.</summary>
        static Material MaterialFor(Color colour)
        {
            Material found;
            if (s_Materials.TryGetValue(colour, out found) && found != null)
            {
                return found;
            }

            if (s_Base == null)
            {
                RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
                s_Base = pipeline != null && pipeline.defaultMaterial != null ? pipeline.defaultMaterial : null;
            }

            Material made;
            if (s_Base != null)
            {
                made = new Material(s_Base);
            }
            else
            {
                Shader shader = Shader.Find("Standard");
                if (shader == null) shader = Shader.Find("Diffuse");
                made = new Material(shader);
            }

            made.name = "PNW person " + ColorUtility.ToHtmlStringRGB(colour);
            made.hideFlags = HideFlags.HideAndDontSave;
            made.color = colour;
            if (made.HasProperty("_Smoothness")) made.SetFloat("_Smoothness", 0.12f);
            if (made.HasProperty("_Glossiness")) made.SetFloat("_Glossiness", 0.12f);
            s_Materials[colour] = made;
            return made;
        }

        // ------------------------------------------------------------------ walking

        void Start()
        {
            if (m_Random == null) m_Random = new System.Random(GetInstanceID());
            if (m_Agent == null) m_Agent = GetComponent<NavMeshAgent>();
            m_Limbs = CampusLife.DecorOn;
            m_NextLook = Time.time + (float)m_Random.NextDouble() * LookEverySeconds;
            m_NextGround = Time.time + (float)m_Random.NextDouble() * GroundEverySeconds;
            if (!m_OnGraph) PickNext();
        }

        /// <summary>Whether the body's parts cast shadows (indoors they need not).</summary>
        public void SetCastShadows(bool cast)
        {
            Renderer[] parts = GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < parts.Length; i++)
            {
                parts[i].shadowCastingMode = cast && !IsSmallPart(parts[i].name) ? ShadowCastingMode.On : ShadowCastingMode.Off;
            }
        }

        /// <summary>Draws or hides the figure (its renderers only; it keeps moving and colliding as before).</summary>
        public void SetDrawn(bool drawn)
        {
            Renderer[] parts = GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < parts.Length; i++) parts[i].enabled = drawn;
        }

        /// <summary>Whether the limbs are moved (off in headless training; the spawner may force it).</summary>
        public void SetLimbsMoving(bool moving)
        {
            m_Limbs = moving;
        }

        /// <summary>Stops or restarts walking (dynamic_objects_enabled).</summary>
        public void SetFrozen(bool frozen)
        {
            if (m_OnGraph)
            {
                if (m_State == State.Staying) return;
                m_State = frozen ? State.Frozen : (m_RouteCount >= 2 ? State.Walking : State.Dwelling);
                return;
            }

            if (m_Agent == null || !m_Agent.isOnNavMesh) return;
            m_Agent.isStopped = frozen;
            m_State = frozen ? State.Frozen : State.Walking;
            if (!frozen && !m_HasDestination) PickNext();
        }

        /// <summary>Walking speed in m/s.</summary>
        public void SetSpeed(float speed)
        {
            walkSpeed = Mathf.Max(0.1f, speed);
            if (m_Agent != null) m_Agent.speed = walkSpeed;
        }

        void PickNext()
        {
            if (m_OnGraph)
            {
                if (m_Spawner != null) m_Spawner.PlanTrip(this);
                return;
            }

            if (m_Agent == null || !m_Agent.isOnNavMesh || m_Spawner == null) return;
            Vector3 next;
            if (m_Spawner.TryPickDestination(transform.position, m_Random, out next))
            {
                m_Destination = next;
                m_HasDestination = m_Agent.SetDestination(next);
                m_State = State.Walking;
                m_StuckSince = -1f;
            }
        }

        public System.Random Random { get { return m_Random; } }

        // ---- the route of a graph walker: filled by the spawner, then walked

        /// <summary>Starts a new route (the spawner then adds its points and crossings and calls BeginRoute).</summary>
        public void ClearRoute()
        {
            m_RouteCount = 0;
            m_CrossCount = 0;
            m_RouteLength = 0f;
            m_StartFlat = m_EndFlat = 0f;
            m_DoorA = m_DoorB = null;
        }

        /// <summary>The route's first `startMetres` and last `endMetres` go through a door: walked down its middle, with
        /// nothing in the way expected (the door's leaves, the inside of a building).</summary>
        public void SetDoorZones(float startMetres, float endMetres)
        {
            m_StartFlat = Mathf.Max(0f, startMetres);
            m_EndFlat = Mathf.Max(0f, endMetres);
        }

        /// <summary>A door on the route, `along` metres from its start: held open while the person is near it, so it is
        /// open before they reach it. At most two (a door out, a door in).</summary>
        public void AddRouteDoor(DoorController door, float along)
        {
            if (door == null) return;
            if (m_DoorA == null)
            {
                m_DoorA = door;
                m_DoorAAlong = along;
            }
            else
            {
                m_DoorB = door;
                m_DoorBAlong = along;
            }
        }

        void HoldDoors()
        {
            if (m_DoorA != null && Mathf.Abs(m_S - m_DoorAAlong) < DoorHoldMetres) m_DoorA.OpenNow();
            if (m_DoorB != null && Mathf.Abs(m_S - m_DoorBAlong) < DoorHoldMetres) m_DoorB.OpenNow();
        }

        public void AddRoutePoint(Vector3 point)
        {
            if (m_RouteCount > 0)
            {
                Vector3 step = point - m_Route[m_RouteCount - 1];
                step.y = 0f;
                float length = step.magnitude;
                if (length < 0.01f) return;
                if (m_RouteCount == m_Route.Length)
                {
                    System.Array.Resize(ref m_Route, 2 * m_RouteCount);
                    System.Array.Resize(ref m_RouteAlong, 2 * m_RouteCount);
                }

                m_RouteLength += length;
            }

            m_Route[m_RouteCount] = point;
            m_RouteAlong[m_RouteCount] = m_RouteLength;
            m_RouteCount++;
        }

        /// <summary>A street crossing on the route: its centre line is `along` metres from the route's start.</summary>
        public void AddRouteCrossing(int crossing, float along, float streetHalfWidth)
        {
            if (m_CrossCount == m_CrossIndex.Length)
            {
                System.Array.Resize(ref m_CrossIndex, 2 * m_CrossCount);
                System.Array.Resize(ref m_CrossAt, 2 * m_CrossCount);
                System.Array.Resize(ref m_CrossHalf, 2 * m_CrossCount);
            }

            m_CrossIndex[m_CrossCount] = crossing;
            m_CrossAt[m_CrossCount] = along;
            m_CrossHalf[m_CrossCount] = streetHalfWidth;
            m_CrossCount++;
        }

        /// <summary>Sets off along the route just filled in.</summary>
        public void BeginRoute(int goalNode, bool leaveOnArrival)
        {
            m_RouteVersion++;
            m_GoalNode = goalNode;
            m_LeavesOnArrival = leaveOnArrival;
            m_S = 0f;
            m_RouteHint = 0;
            m_NextCross = 0;
            m_Blocked = false;
            m_BlockedSince = -1f;
            m_WaitingToCross = false;
            if (m_RouteCount >= 2)
            {
                if (m_State != State.Frozen) m_State = State.Walking;
            }
            else
            {
                m_State = m_State == State.Frozen ? State.Frozen : State.Dwelling;
                m_DwellUntil = Time.time + 1f;
            }
        }

        Vector3 RoutePoint(float s, out Vector3 direction)
        {
            int last = m_RouteCount - 2;
            int i = Mathf.Clamp(m_RouteHint, 0, last);
            while (i < last && s > m_RouteAlong[i + 1]) i++;
            while (i > 0 && s < m_RouteAlong[i]) i--;
            m_RouteHint = i;
            float span = m_RouteAlong[i + 1] - m_RouteAlong[i];
            float t = span > 1e-6f ? Mathf.Clamp01((s - m_RouteAlong[i]) / span) : 0f;
            direction = m_Route[i + 1] - m_Route[i];
            direction.y = 0f;
            float length = direction.magnitude;
            direction = length > 1e-6f ? direction / length : transform.forward;
            return Vector3.LerpUnclamped(m_Route[i], m_Route[i + 1], t);
        }

        void Update()
        {
            float now = Time.time;
            if (m_OnGraph)
            {
                UpdateOnGraph(now, Time.deltaTime);
                return;
            }

            if (m_Agent == null || !m_Agent.isOnNavMesh || m_State == State.Frozen) return;

            if (now >= m_NextLook)
            {
                m_NextLook = now + LookEverySeconds;
                LookAtCart(now);
            }

            switch (m_State)
            {
                case State.Walking:
                    if (!m_Agent.pathPending && m_Agent.remainingDistance <= m_Agent.stoppingDistance + 0.2f)
                    {
                        m_State = State.Dwelling;
                        m_DwellUntil = now + (float)m_Random.NextDouble() * (m_Spawner != null ? m_Spawner.DwellMaxSeconds : 3f);
                    }
                    else
                    {
                        CheckStuck(now);
                    }

                    break;
                case State.Dwelling:
                    if (now >= m_DwellUntil) PickNext();
                    break;
                case State.SteppingAside:
                    break;
            }
        }

        void UpdateOnGraph(float now, float dt)
        {
            if (m_State == State.Frozen || m_State == State.Staying || dt <= 0f)
            {
                m_Velocity = Vector3.zero;
                return;
            }

            if (m_Leader != null)
            {
                FollowLeader(now, dt);
                return;
            }

            if (now >= m_NextLook)
            {
                m_NextLook = now + LookEverySeconds;
                LookAtCart(now);
                if (m_State == State.Walking) LookAhead(now);
            }

            float wantedSpeed = 0f;
            m_WaitingToCross = false;
            if (m_State == State.Dwelling)
            {
                if (now >= m_DwellUntil) PickNext();
            }
            else if (m_State == State.Walking && m_RouteCount >= 2)
            {
                wantedSpeed = m_Blocked ? 0f : walkSpeed;
                while (m_NextCross < m_CrossCount && m_S > m_CrossAt[m_NextCross] + m_CrossHalf[m_NextCross]) m_NextCross++;
                if (m_NextCross < m_CrossCount)
                {
                    // Stand back from the kerb until no car is too close to stop; once on the road, keep going.
                    float kerb = m_CrossAt[m_NextCross] - m_CrossHalf[m_NextCross] - KerbStandBack;
                    if (m_S >= kerb - 0.25f && m_S < kerb + 0.5f && m_Spawner != null && !m_Spawner.IsSafeToCross(m_CrossIndex[m_NextCross]))
                    {
                        wantedSpeed = 0f;
                        m_WaitingToCross = true;
                    }
                }
            }

            m_Speed = Mathf.MoveTowards(m_Speed, wantedSpeed, (wantedSpeed < m_Speed ? 5f : 2.5f) * dt);
            Vector3 before = transform.position;
            if (m_RouteCount >= 2)
            {
                m_S = Mathf.Min(m_RouteLength, m_S + m_Speed * dt);
                Vector3 direction;
                Vector3 at = RoutePoint(m_S, out direction);

                // Keep right of the line, less so at the two ends (a door, a meeting of paths); through a door, its middle.
                m_Side = Mathf.MoveTowards(m_Side, m_SideWanted, 1.1f * dt);
                float ends = Mathf.Clamp01(Mathf.Min(m_S - m_StartFlat, m_RouteLength - m_S - m_EndFlat) / 2.5f);
                float side = m_State == State.SteppingAside ? m_Side : m_Side * ends;
                at += new Vector3(direction.z, 0f, -direction.x) * side;

                if (now >= m_NextGround)
                {
                    m_NextGround = now + GroundEverySeconds;
                    m_YWanted = Pedestrians.GroundHeight(at, m_Y, s_Hits);
                }

                m_Y = Mathf.MoveTowards(m_Y, m_YWanted, 1.2f * dt);
                at.y = m_Y;
                Quaternion facing = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(direction, Vector3.up), 300f * dt);
                transform.SetPositionAndRotation(at, facing);
                if (m_DoorA != null) HoldDoors();

                if (m_State == State.Walking && m_S >= m_RouteLength - 0.02f)
                {
                    m_Speed = 0f;
                    if (m_StayWhenThere)
                    {
                        m_Velocity = Vector3.zero;
                        StayNow(m_StayAt, m_StayYaw, m_StaySeatY);
                        return;
                    }

                    if (m_LeavesOnArrival && m_Spawner != null)
                    {
                        m_Velocity = Vector3.zero;
                        m_Spawner.Retire(this);
                        return;
                    }

                    m_State = State.Dwelling;
                    m_DwellUntil = now + (float)m_Random.NextDouble() * (m_Spawner != null ? m_Spawner.DwellMaxSeconds : 3f);
                }
            }

            m_Velocity = (transform.position - before) / dt;
        }

        /// <summary>Something solid in the way within a few steps: walk on the other side of the line; still in
        /// the way after a while, stand; still there after that, go somewhere else.</summary>
        void LookAhead(float now)
        {
            m_Blocked = false;
            if (m_Speed < 0.05f && m_WaitingToCross) return;
            if (m_RouteLength - m_S < 2.2f + m_EndFlat || m_S < 1.2f + m_StartFlat)
            {
                m_BlockedSince = -1f;          // the last steps go up to a seat, a door or a group: furniture is expected there
                return;
            }

            Vector3 origin = transform.position + Vector3.up * (0.55f * Mathf.Max(1.2f, look.height));
            RaycastHit hit;
            bool something = Physics.SphereCast(origin, 0.2f, transform.forward, out hit, 1.3f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            if (something)
            {
                CampusSurface surface;
                bool isDoor = CampusSurface.TryGet(hit.collider, out surface) && surface.Kind == CampusSurfaceKind.Door;
                bool isPerson = hit.collider.GetComponentInParent<PedestrianFigure>() != null;
                bool isCart = hit.rigidbody != null && !hit.rigidbody.isKinematic;
                something = !isDoor && !isPerson && !isCart;
            }

            if (!something)
            {
                m_BlockedSince = -1f;
                if (now >= m_SideFlippedUntil && m_State == State.Walking) m_SideWanted = m_SideBase;
                return;
            }

            if (m_BlockedSince < 0f) m_BlockedSince = now;
            float blockedFor = now - m_BlockedSince;
            if (blockedFor < 0.3f)
            {
                m_SideWanted = -Mathf.Sign(m_SideWanted) * (m_SideBase + 0.35f);
                m_SideFlippedUntil = now + 5f;
            }
            else if (blockedFor > 1.0f)
            {
                m_Blocked = hit.distance < 0.6f;
                if (blockedFor > 5f && !m_LeavesOnArrival)
                {
                    m_BlockedSince = -1f;
                    m_Blocked = false;
                    PickNext();
                }
                else if (blockedFor > 12f)
                {
                    m_Blocked = false;                  // someone on the way to a class walks on through
                }
            }
        }

        void CheckStuck(float now)
        {
            if (m_Agent.velocity.sqrMagnitude > 0.05f * 0.05f)
            {
                m_StuckSince = -1f;
                return;
            }

            if (m_StuckSince < 0f) m_StuckSince = now;
            else if (now - m_StuckSince > 6f) PickNext();
        }

        void LookAtCart(float now)
        {
            Vector3 cartPosition, cartVelocity;
            if (m_Spawner == null || !m_Spawner.TryGetCart(out cartPosition, out cartVelocity))
            {
                if (m_State == State.SteppingAside) Resume();
                return;
            }

            Vector3 offset = transform.position - cartPosition;
            offset.y = 0f;
            cartVelocity.y = 0f;
            float cartSpeed = cartVelocity.magnitude;
            if (cartSpeed < 0.15f)
            {
                if (m_State == State.SteppingAside && now - m_AsideSince > 3f) Resume();
                return;
            }

            Vector3 along = cartVelocity / cartSpeed;
            Vector3 right = Vector3.Cross(Vector3.up, along);   // the cart's right: Cross(up, +Z) = +X
            float ahead = Vector3.Dot(offset, along);
            float lateral = Vector3.Dot(offset, right);

            if (m_State == State.SteppingAside)
            {
                if (ahead < -1f || offset.magnitude > m_Spawner.StepAsideLookAhead + 2f || now - m_AsideSince > 8f) Resume();
                return;
            }

            if (m_State != State.Walking && m_State != State.Dwelling) return;
            if (ahead <= 0f || ahead > m_Spawner.StepAsideLookAhead || Mathf.Abs(lateral) > m_Spawner.StepAsideLaneHalfWidth) return;

            float side = Mathf.Abs(lateral) < 0.1f ? (m_Random.NextDouble() < 0.5 ? -1f : 1f) : Mathf.Sign(lateral);
            if (m_OnGraph)
            {
                if (m_RouteCount < 2 || m_WaitingToCross) return;
                // Which way along my own line's right is the cart's `side`?
                Vector3 direction;
                RoutePoint(m_S, out direction);
                Vector3 myRight = new Vector3(direction.z, 0f, -direction.x);
                float sign = Vector3.Dot(myRight, right * side) >= 0f ? 1f : -1f;
                m_SideWanted = m_Side + sign * m_Spawner.StepAsideDistance;
                m_State = State.SteppingAside;
                m_AsideSince = now;
                return;
            }

            for (int attempt = 0; attempt < 2; attempt++, side = -side)
            {
                Vector3 target = transform.position + right * (side * m_Spawner.StepAsideDistance);
                NavMeshHit hit;
                if (NavMesh.SamplePosition(target, out hit, 1.0f, m_Spawner.Filter))
                {
                    m_Agent.SetDestination(hit.position);
                    m_State = State.SteppingAside;
                    m_AsideSince = now;
                    return;
                }
            }
        }

        void Resume()
        {
            if (m_OnGraph)
            {
                m_SideWanted = m_SideBase;
                m_State = m_RouteCount >= 2 && m_S < m_RouteLength - 0.02f ? State.Walking : State.Dwelling;
                return;
            }

            if (m_HasDestination)
            {
                m_Agent.SetDestination(m_Destination);
                m_State = State.Walking;
                m_StuckSince = -1f;
            }
            else
            {
                PickNext();
            }
        }

        // ------------------------------------------------------------------ staying and walking together

        /// <summary>Holds a place of Pedestrians' activities (-1, -1: none).</summary>
        public void SetStayPlace(int place, int spot)
        {
            m_StayPlace = place;
            m_StaySpot = spot;
        }

        /// <summary>At the end of the route about to begin, sit (seatY: the seat's top, Unity Y) or stand (NaN) at
        /// `at`, facing yawDegrees, until told otherwise.</summary>
        public void StayAtEnd(Vector3 at, float yawDegrees, float seatY)
        {
            m_StayWhenThere = true;
            m_StayAt = at;
            m_StayYaw = yawDegrees;
            m_StaySeatY = seatY;
        }

        /// <summary>Sits or stands at `at` now, facing yawDegrees (seatY NaN: stands).</summary>
        public void StayNow(Vector3 at, float yawDegrees, float seatY)
        {
            StayNow(at, yawDegrees, seatY, false);
        }

        /// <summary>As StayNow; groundIsAt: at.y is the floor (indoors, where a sofa or a desk would pass for ground).</summary>
        public void StayNow(Vector3 at, float yawDegrees, float seatY, bool groundIsAt)
        {
            m_StayWhenThere = false;
            m_StaySeatY = seatY;
            m_State = State.Staying;
            m_Speed = 0f;
            m_Velocity = Vector3.zero;
            m_StayPhase = (float)(m_Random != null ? m_Random.NextDouble() * 100.0 : 0.0);
            float ground = groundIsAt ? at.y : Pedestrians.GroundHeight(at, at.y, s_Hits);
            m_Y = m_YWanted = ground;
            transform.SetPositionAndRotation(new Vector3(at.x, ground, at.z), Quaternion.Euler(0f, yawDegrees, 0f));
            float s = Mathf.Max(1.2f, look.height) / ReferenceHeight;
            if (!float.IsNaN(seatY))
            {
                // Hips 6 cm above the seat's top, a little behind the point; the capsule shrinks to a seated body.
                float hip = Mathf.Max(0.25f, seatY - ground) + 0.06f * s;
                if (m_Body != null) m_Body.localPosition = new Vector3(0f, hip - PedestrianBody.HipY * s, -0.05f);
                m_StaySeatLegDrop = (hip - PedestrianBody.AnkleY * s) / s;
                if (m_Capsule != null)
                {
                    m_Capsule.height = hip + 0.82f * s;
                    m_Capsule.center = new Vector3(0f, 0.5f * m_Capsule.height, 0.12f * s);
                }
            }
            else
            {
                if (m_Body != null) m_Body.localPosition = Vector3.zero;
                RestoreCapsule();
            }

            ApplyPose(float.IsNaN(seatY) ? StandingPose(m_StayPhase) : SeatedPose(m_StaySeatLegDrop, m_StayPhase), 0f);
        }

        /// <summary>Gets up: stands where the seat is (or where they stood), ready for a route.</summary>
        public void EndStay()
        {
            m_StayWhenThere = false;
            m_StayPlace = -1;
            m_StaySpot = -1;
            if (m_Body != null) m_Body.localPosition = Vector3.zero;
            RestoreCapsule();
            if (m_State == State.Staying) m_State = State.Dwelling;
            m_DwellUntil = Time.time + 1000f;      // the spawner gives the route
            m_StaySeatY = float.NaN;
        }

        void RestoreCapsule()
        {
            if (m_Capsule == null) return;
            float h = Mathf.Max(1.2f, look.height);
            m_Capsule.height = h;
            m_Capsule.center = new Vector3(0f, 0.5f * h, 0f);
        }

        /// <summary>Walks beside `leader` (sideOffset metres to the right of the leader's own line, lagMetres behind),
        /// on the leader's route, at the leader's pace; null: walks alone again.</summary>
        public void Follow(PedestrianFigure leader, float sideOffset, float lagMetres)
        {
            m_Leader = leader;
            m_FollowSide = sideOffset;
            m_FollowLag = lagMetres;
            m_LeaderRouteVersion = -1;
            m_StayWhenThere = false;
            if (leader != null && m_State != State.Frozen) m_State = State.Walking;
        }

        void CopyRouteFrom(PedestrianFigure leader)
        {
            ClearRoute();
            for (int i = 0; i < leader.m_RouteCount; i++) AddRoutePoint(leader.m_Route[i]);
            m_RouteHint = 0;
            m_GoalNode = leader.m_GoalNode;
            m_LeavesOnArrival = leader.m_LeavesOnArrival;
            m_StartFlat = leader.m_StartFlat;
            m_EndFlat = leader.m_EndFlat;
        }

        void FollowLeader(float now, float dt)
        {
            PedestrianFigure leader = m_Leader;
            if (leader == null || !leader.isActiveAndEnabled || leader.m_State == State.Staying)
            {
                // Alone again: stand a moment, then go somewhere of one's own.
                m_Leader = null;
                m_State = State.Dwelling;
                m_DwellUntil = now + 1f + (float)m_Random.NextDouble() * 3f;
                m_Velocity = Vector3.zero;
                return;
            }

            if (leader.m_RouteVersion != m_LeaderRouteVersion)
            {
                CopyRouteFrom(leader);
                m_LeaderRouteVersion = leader.m_RouteVersion;
            }

            Vector3 before = transform.position;
            if (m_RouteCount >= 2)
            {
                m_S = Mathf.Clamp(leader.m_S - m_FollowLag, 0f, m_RouteLength);
                Vector3 direction;
                Vector3 at = RoutePoint(m_S, out direction);
                float ends = Mathf.Clamp01(Mathf.Min(m_S - m_StartFlat, m_RouteLength - m_S - m_EndFlat) / 2.5f);
                bool inDoor = m_S < m_StartFlat || m_S > m_RouteLength - m_EndFlat;
                float side = leader.m_State == State.SteppingAside ? leader.m_Side : leader.m_Side * ends;
                side += m_FollowSide * (inDoor ? 0.2f : Mathf.Max(0.45f, ends));
                at += new Vector3(direction.z, 0f, -direction.x) * side;
                if (now >= m_NextGround)
                {
                    m_NextGround = now + GroundEverySeconds;
                    m_YWanted = Pedestrians.GroundHeight(at, m_Y, s_Hits);
                }

                m_Y = Mathf.MoveTowards(m_Y, m_YWanted, 1.2f * dt);
                at.y = m_Y;
                Quaternion facing = leader.m_Speed > 0.05f
                    ? Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(direction, Vector3.up), 300f * dt)
                    : transform.rotation;
                transform.SetPositionAndRotation(at, facing);
            }

            m_Velocity = (transform.position - before) / dt;
        }

        /// <summary>A seated body: thighs level, shanks down to the ground (legDrop: hip to ankle height, metres of
        /// the 1.70 m figure), hands on the thighs, a slow small turn of the chest.</summary>
        public static GaitPose SeatedPose(float legDrop, float t)
        {
            GaitPose p = new GaitPose();
            float knee = Mathf.Asin(Mathf.Clamp01(legDrop / PedestrianGait.ShankMetres)) * Mathf.Rad2Deg;
            p.hipLeft = p.hipRight = 88f;
            p.kneeLeft = knee + 2f;
            p.kneeRight = knee - 4f;
            p.ankleLeft = p.ankleRight = Mathf.Max(0f, 88f - knee);
            p.shoulderLeft = 22f + 3f * Mathf.Sin(0.21f * t);
            p.shoulderRight = 26f;
            p.elbowLeft = 58f;
            p.elbowRight = 52f + 6f * Mathf.Sin(0.37f * t + 1f);
            p.chestTurn = 7f * Mathf.Sin(0.13f * t);
            return p;
        }

        /// <summary>Standing in a group: weight on one leg, arms down, the chest turning a little now and then.</summary>
        public static GaitPose StandingPose(float t)
        {
            GaitPose p = new GaitPose();
            float shift = Mathf.Sin(0.17f * t);
            p.hipLeft = 2f + 2f * shift;
            p.hipRight = -1f - 2f * shift;
            p.kneeLeft = 4f + 3f * Mathf.Max(0f, shift);
            p.kneeRight = 4f + 3f * Mathf.Max(0f, -shift);
            p.shoulderLeft = 6f + 4f * Mathf.Sin(0.29f * t);
            p.shoulderRight = 5f + 10f * Mathf.Max(0f, Mathf.Sin(0.41f * t + 2f));
            p.elbowLeft = 12f;
            p.elbowRight = 14f + 40f * Mathf.Max(0f, Mathf.Sin(0.41f * t + 2f));
            p.pelvisSide = 0.012f * shift;
            p.chestTurn = 9f * Mathf.Sin(0.11f * t + 0.5f);
            return p;
        }

        // ------------------------------------------------------------------ stride

        void LateUpdate()
        {
            if (!m_Limbs || hipLeft == null) return;
            if (m_State == State.Staying)
            {
                float t = (float)CampusLife.SimTime + m_StayPhase;
                ApplyPose(float.IsNaN(m_StaySeatY) ? StandingPose(t) : SeatedPose(m_StaySeatLegDrop, t), 0f);
                return;
            }
            Vector3 v = Velocity;
            v.y = 0f;
            float speed = v.magnitude;
            float dt = Time.deltaTime;
            float h = Mathf.Max(1.2f, look.height);

            // Ease the swing in and out so a stop does not freeze a leg in the air; slower walkers take shorter steps.
            float wanted = speed < 0.08f ? 0f : Mathf.Clamp(speed / FullSwingSpeed, 0.45f, 1.12f);
            m_Swing = Mathf.MoveTowards(m_Swing, wanted, 2.5f * dt);
            if (m_Swing <= 0f)
            {
                m_Phase = 0.3f;         // stands on the left foot's mid stance: both legs nearly straight
            }
            else
            {
                m_Phase = Mathf.Repeat(m_Phase + speed * dt / (StrideOfHeight * h * Mathf.Max(0.45f, m_Swing)), 1f);
            }

            ApplyPose(PedestrianGait.Pose(m_Phase, m_Swing));
        }

        /// <summary>Puts the joints where the pose says. A rotation of +a about +X takes a limb that hangs down
        /// backwards and a foot's toes down (Unity is left-handed), so forward flexion is a negative angle.</summary>
        void ApplyPose(GaitPose pose)
        {
            ApplyPose(pose, 0f);
        }

        /// <summary>Puts the joints where the pose says, the chest leaning forward `leanDegrees` about the hips.</summary>
        public void ApplyPose(GaitPose pose, float leanDegrees)
        {
            if (pelvis == null) return;
            pelvis.localPosition = new Vector3(pose.pelvisSide, -0.7f * pose.pelvisDrop, 0f);
            Quaternion turn = Quaternion.AngleAxis(leanDegrees, Vector3.right) * Quaternion.AngleAxis(pose.chestTurn, Vector3.up);
            Vector3 hip = new Vector3(0f, PedestrianBody.HipY, 0f);
            chest.localPosition = leanDegrees != 0f ? hip - turn * hip : Vector3.zero;
            chest.localRotation = turn;
            hipLeft.localRotation = Quaternion.AngleAxis(-pose.hipLeft, Vector3.right);
            hipRight.localRotation = Quaternion.AngleAxis(-pose.hipRight, Vector3.right);
            kneeLeft.localRotation = Quaternion.AngleAxis(pose.kneeLeft, Vector3.right);
            kneeRight.localRotation = Quaternion.AngleAxis(pose.kneeRight, Vector3.right);
            ankleLeft.localRotation = Quaternion.AngleAxis(pose.ankleLeft, Vector3.right);
            ankleRight.localRotation = Quaternion.AngleAxis(pose.ankleRight, Vector3.right);
            shoulderLeft.localRotation = Quaternion.AngleAxis(-pose.shoulderLeft, Vector3.right);
            shoulderRight.localRotation = Quaternion.AngleAxis(-pose.shoulderRight, Vector3.right);
            elbowLeft.localRotation = Quaternion.AngleAxis(-pose.elbowLeft, Vector3.right);
            elbowRight.localRotation = Quaternion.AngleAxis(-pose.elbowRight, Vector3.right);
        }
    }
}
