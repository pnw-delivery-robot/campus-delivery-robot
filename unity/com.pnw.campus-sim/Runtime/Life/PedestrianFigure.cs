// SPDX-License-Identifier: Apache-2.0
//
// One walking person: a figure built from Unity's primitives at real proportions, a NavMeshAgent that walks the
// campus walks, a procedural walk cycle, and a capsule collider so the cart's camera, LiDARs and rays see it.
// Made by Pedestrians (the spawner), which also picks where each one goes. No third-party character assets.
//
// PROPORTIONS: the Drillis and Contini segment ratios of body height H as tabulated in D. A. Winter, "Biomechanics
// and Motor Control of Human Movement" (figure 4.1): shoulder 0.818 H, chin 0.870 H, hip (greater trochanter)
// 0.530 H, knee 0.285 H, ankle 0.039 H, shoulder width 0.259 H, hip width 0.191 H, upper arm 0.186 H, forearm
// 0.146 H, hand 0.108 H, foot 0.152 H. Quoted from memory, not checked against the book in this session. H is
// drawn between 1.58 and 1.85 m (about 1.7 m on average); every person is the 1.70 m figure scaled by H / 1.70.
//
// WALK CYCLE: the phase advances with the distance walked (one cycle, two steps, per stride of 0.8 H), so the
// legs never slide; hip swing up to 25 deg, knee bend up to 45 deg in the swing phase, arms 18 deg opposite the
// legs and a little elbow bend, all scaled by speed / 1.4 m/s so a standing person stands still.
//
// STEPPING ASIDE: every 0.2 s a person looks at the cart (Pedestrians.TryGetCart). When the cart moves towards
// them and they are within its lane (1.2 m either side of its line) less than 5 m ahead, they walk 1.6 m sideways,
// to the side of the lane they are already on, and wait until it has passed, then go on to where they were going.
// Between people, NavMeshAgent's own avoidance (HighQualityObstacleAvoidance, random priority); around the cart
// also its NavMeshObstacle (PNW > Add Cart To Scene adds one, not carving).
//
// NEVER RUN IN UNITY. Unity API checked in UnityCsReference 6000.3.30f1: Modules/AI/Components/NavMeshAgent.bindings.cs
// (agentTypeID, speed, angularSpeed, acceleration, stoppingDistance, autoBraking, radius, height,
// obstacleAvoidanceType, avoidancePriority, SetDestination, Warp, ResetPath, isStopped, pathPending,
// remainingDistance, hasPath, velocity, isOnNavMesh, destination); Modules/AI/NavMesh/NavMesh.bindings.cs
// (SamplePosition(Vector3, out NavMeshHit, float, NavMeshQueryFilter), NavMeshQueryFilter); Runtime/Export/
// Scripting/GameObject.bindings.cs CreatePrimitive; Runtime/Export/Shaders/Material.bindings.cs color (sets the
// shader's [MainColor] property, else _Color) and Material(Material); Runtime/Export/RenderPipeline/
// RenderPipelineAsset.cs defaultMaterial; Runtime/Export/Graphics/GraphicsSettings.bindings.cs currentRenderPipeline;
// Modules/Physics/ScriptBindings CapsuleCollider (center, radius, height, direction), Rigidbody (isKinematic,
// useGravity).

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
            return look;
        }
    }

    [AddComponentMenu("PNW Campus Sim/Pedestrian Figure")]
    [DisallowMultipleComponent]
    public sealed class PedestrianFigure : MonoBehaviour
    {
        // Segment ratios of body height (Drillis and Contini, in Winter; see the file header).
        public const float ReferenceHeight = 1.70f;
        const float ShoulderH = 0.818f, ChinH = 0.870f, HipH = 0.530f, KneeH = 0.285f, AnkleH = 0.039f;
        const float ShoulderWidthH = 0.259f, HipWidthH = 0.191f, UpperArmH = 0.186f, ForearmH = 0.146f;
        const float HandH = 0.108f, FootH = 0.152f;

        const float HipSwingDeg = 25f, KneeBendDeg = 45f, ArmSwingDeg = 18f, ElbowBendDeg = 12f;
        const float FullSwingSpeed = 1.4f;
        const float StrideOfHeight = 0.8f;
        const float LookEverySeconds = 0.2f;

        enum State { Walking, Dwelling, SteppingAside, Frozen }

        [SerializeField] PedestrianLook look;
        [SerializeField] float walkSpeed = 1.3f;
        [SerializeField] Transform hipLeft, hipRight, kneeLeft, kneeRight, shoulderLeft, shoulderRight, elbowLeft, elbowRight;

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
        float m_Amplitude;
        System.Random m_Random;

        static readonly Dictionary<Color, Material> s_Materials = new Dictionary<Color, Material>();
        static Material s_Base;

        public PedestrianLook Look { get { return look; } }
        public float WalkSpeed { get { return walkSpeed; } }
        public NavMeshAgent Agent { get { return m_Agent; } }
        public bool IsSteppingAside { get { return m_State == State.SteppingAside; } }

        /// <summary>
        /// Builds a person standing at position (on the NavMesh) under parent. Returns null when the point is not
        /// on a NavMesh of agentTypeID.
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
            figure.BuildBody();

            float h = Mathf.Max(1.2f, look.height);

            // One capsule for the whole body: what the cart's sensors and the door triggers meet.
            CapsuleCollider capsule = root.AddComponent<CapsuleCollider>();
            capsule.direction = 1;
            capsule.height = h;
            capsule.radius = 0.22f * h / ReferenceHeight;
            capsule.center = new Vector3(0f, 0.5f * h, 0f);

            // Kinematic: moved by its NavMeshAgent, never by forces; a body so trigger zones notice it.
            Rigidbody body = root.AddComponent<Rigidbody>();
            body.isKinematic = true;
            body.useGravity = false;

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

        // ------------------------------------------------------------------ body

        void BuildBody()
        {
            float s = Mathf.Max(1.2f, look.height) / ReferenceHeight;
            float H = ReferenceHeight;
            Transform body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            body.localScale = new Vector3(s, s, s);

            float hipY = HipH * H, kneeY = KneeH * H, ankleY = AnkleH * H, shoulderY = ShoulderH * H, chinY = ChinH * H;
            float legX = 0.25f * HipWidthH * H;                 // leg centres a quarter of the hip width out: 0.08 m
            float shoulderX = 0.5f * ShoulderWidthH * H - 0.04f;  // arm centres just inside the shoulder width
            Color sleeve = look.longSleeves ? look.shirt : look.skin;

            // Pelvis and torso.
            Part(body, "Pelvis", PrimitiveType.Cube, new Vector3(0f, hipY + 0.03f, 0f), new Vector3(HipWidthH * H + 0.02f, 0.16f, 0.20f), look.trousers);
            float torsoBottom = hipY + 0.08f, torsoTop = shoulderY + 0.02f;
            Part(body, "Torso", PrimitiveType.Capsule, new Vector3(0f, 0.5f * (torsoBottom + torsoTop), 0f),
                new Vector3(ShoulderWidthH * H - 0.06f, 0.5f * (torsoTop - torsoBottom) + 0.04f, 0.22f), look.shirt);
            Part(body, "Neck", PrimitiveType.Cylinder, new Vector3(0f, 0.5f * (shoulderY + chinY) + 0.01f, 0f), new Vector3(0.10f, 0.05f, 0.10f), look.skin);

            // Head: chin at 0.870 H, top at H.
            float headHeight = H - chinY;
            Part(body, "Head", PrimitiveType.Sphere, new Vector3(0f, chinY + 0.5f * headHeight, 0.01f), new Vector3(0.155f, headHeight, 0.19f), look.skin);
            Part(body, "Hair", PrimitiveType.Sphere, new Vector3(0f, chinY + 0.64f * headHeight, -0.01f), new Vector3(0.165f, 0.72f * headHeight, 0.20f), look.hair);

            // Legs: a pivot at each hip, the thigh hanging from it, a knee pivot, the shank, the foot.
            float thigh = hipY - kneeY, shank = kneeY - ankleY;
            hipLeft = Pivot(body, "HipLeft", new Vector3(-legX, hipY, 0f));
            hipRight = Pivot(body, "HipRight", new Vector3(legX, hipY, 0f));
            kneeLeft = Leg(hipLeft, thigh, shank, ankleY);
            kneeRight = Leg(hipRight, thigh, shank, ankleY);

            // Arms: a pivot at each shoulder, upper arm, elbow pivot, forearm, hand.
            shoulderLeft = Pivot(body, "ShoulderLeft", new Vector3(-shoulderX, shoulderY - 0.03f, 0f));
            shoulderRight = Pivot(body, "ShoulderRight", new Vector3(shoulderX, shoulderY - 0.03f, 0f));
            elbowLeft = Arm(shoulderLeft, sleeve);
            elbowRight = Arm(shoulderRight, sleeve);
        }

        Transform Leg(Transform hip, float thigh, float shank, float ankleY)
        {
            Part(hip, "Thigh", PrimitiveType.Capsule, new Vector3(0f, -0.5f * thigh, 0f), new Vector3(0.14f, 0.5f * thigh + 0.04f, 0.14f), look.trousers);
            Transform knee = Pivot(hip, "Knee", new Vector3(0f, -thigh, 0f));
            Part(knee, "Shank", PrimitiveType.Capsule, new Vector3(0f, -0.5f * shank, 0f), new Vector3(0.11f, 0.5f * shank + 0.03f, 0.11f), look.trousers);
            float foot = FootH * ReferenceHeight;
            Part(knee, "Foot", PrimitiveType.Cube, new Vector3(0f, -shank - 0.5f * ankleY + 0.01f, 0.25f * foot), new Vector3(0.10f, ankleY + 0.02f, foot), look.shoes);
            return knee;
        }

        Transform Arm(Transform shoulder, Color sleeve)
        {
            float upper = UpperArmH * ReferenceHeight, fore = ForearmH * ReferenceHeight, hand = HandH * ReferenceHeight;
            Part(shoulder, "UpperArm", PrimitiveType.Capsule, new Vector3(0f, -0.5f * upper, 0f), new Vector3(0.09f, 0.5f * upper + 0.03f, 0.09f), look.shirt);
            Transform elbow = Pivot(shoulder, "Elbow", new Vector3(0f, -upper, 0f));
            Part(elbow, "Forearm", PrimitiveType.Capsule, new Vector3(0f, -0.5f * fore, 0f), new Vector3(0.075f, 0.5f * fore + 0.02f, 0.075f), sleeve);
            Part(elbow, "Hand", PrimitiveType.Sphere, new Vector3(0f, -fore - 0.4f * hand, 0f), new Vector3(0.08f, hand, 0.045f), look.skin);
            return elbow;
        }

        static Transform Pivot(Transform parent, string name, Vector3 localPosition)
        {
            Transform pivot = new GameObject(name).transform;
            pivot.SetParent(parent, false);
            pivot.localPosition = localPosition;
            return pivot;
        }

        /// <summary>
        /// A primitive scaled to size, its own collider removed (the person has one capsule). Sizes are metres: a
        /// cube is 1 m on a side, a sphere 1 m across, a capsule and a cylinder 1 m across and 2 m tall, so their
        /// Y scale is half the length.
        /// </summary>
        static void Part(Transform parent, string name, PrimitiveType type, Vector3 localPosition, Vector3 scale, Color colour)
        {
            GameObject part = GameObject.CreatePrimitive(type);
            part.name = name;
            Collider collider = part.GetComponent<Collider>();
            if (collider != null)
            {
                Object.Destroy(collider);
            }

            part.transform.SetParent(parent, false);
            part.transform.localPosition = localPosition;
            part.transform.localScale = scale;
            Renderer renderer = part.GetComponent<Renderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = MaterialFor(colour, renderer.sharedMaterial);
            }
        }

        /// <summary>One shared material per colour, made from the render pipeline's default material (URP's Lit
        /// when URP is on), or from the primitive's own when there is no pipeline asset (Built-in).</summary>
        static Material MaterialFor(Color colour, Material fallback)
        {
            Material found;
            if (s_Materials.TryGetValue(colour, out found) && found != null)
            {
                return found;
            }

            if (s_Base == null)
            {
                RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
                s_Base = pipeline != null && pipeline.defaultMaterial != null ? pipeline.defaultMaterial : fallback;
            }

            if (s_Base == null)
            {
                return fallback;
            }

            Material made = new Material(s_Base);
            made.name = "PNW person " + ColorUtility.ToHtmlStringRGB(colour);
            made.color = colour;
            s_Materials[colour] = made;
            return made;
        }

        // ------------------------------------------------------------------ walking

        void Start()
        {
            if (m_Random == null) m_Random = new System.Random(GetInstanceID());
            if (m_Agent == null) m_Agent = GetComponent<NavMeshAgent>();
            m_NextLook = Time.time + (float)m_Random.NextDouble() * LookEverySeconds;
            PickNext();
        }

        /// <summary>Stops or restarts walking (dynamic_objects_enabled).</summary>
        public void SetFrozen(bool frozen)
        {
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

        void Update()
        {
            if (m_Agent == null || !m_Agent.isOnNavMesh || m_State == State.Frozen) return;
            float now = Time.time;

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

            if (ahead <= 0f || ahead > m_Spawner.StepAsideLookAhead || Mathf.Abs(lateral) > m_Spawner.StepAsideLaneHalfWidth) return;

            float side = Mathf.Abs(lateral) < 0.1f ? (m_Random.NextDouble() < 0.5 ? -1f : 1f) : Mathf.Sign(lateral);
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

        // ------------------------------------------------------------------ walk cycle

        void LateUpdate()
        {
            if (hipLeft == null) return;
            Vector3 v = m_Agent != null ? m_Agent.velocity : Vector3.zero;
            v.y = 0f;
            float speed = v.magnitude;
            float dt = Time.deltaTime;
            float stride = StrideOfHeight * Mathf.Max(1.2f, look.height);
            m_Phase = Mathf.Repeat(m_Phase + 2f * Mathf.PI * speed * dt / stride, 2f * Mathf.PI);

            // Ease the swing in and out so a stop does not freeze a leg in the air.
            float wanted = Mathf.Clamp01(speed / FullSwingSpeed);
            m_Amplitude = Mathf.MoveTowards(m_Amplitude, wanted, 3f * dt);
            if (m_Amplitude <= 0f)
            {
                m_Phase = 0f;
            }

            float sin = Mathf.Sin(m_Phase), cos = Mathf.Cos(m_Phase);
            float hip = HipSwingDeg * m_Amplitude * sin;            // + : left foot forward
            float arm = ArmSwingDeg * m_Amplitude * sin;            // left arm goes back when the left foot goes forward
            float kneeLeftBend = KneeBendDeg * m_Amplitude * Mathf.Max(0f, cos);     // bent while the leg swings forward
            float kneeRightBend = KneeBendDeg * m_Amplitude * Mathf.Max(0f, -cos);
            float elbow = ElbowBendDeg * m_Amplitude + 5f;

            // A rotation of +a about +X takes a limb that hangs down backwards (left-handed: (0,-1,0) goes to
            // (0, -cos a, -sin a)), so a limb swings forward by a negative angle.
            hipLeft.localRotation = Quaternion.AngleAxis(-hip, Vector3.right);
            hipRight.localRotation = Quaternion.AngleAxis(hip, Vector3.right);
            kneeLeft.localRotation = Quaternion.AngleAxis(kneeLeftBend, Vector3.right);
            kneeRight.localRotation = Quaternion.AngleAxis(kneeRightBend, Vector3.right);
            shoulderLeft.localRotation = Quaternion.AngleAxis(arm, Vector3.right);
            shoulderRight.localRotation = Quaternion.AngleAxis(-arm, Vector3.right);
            elbowLeft.localRotation = Quaternion.AngleAxis(-elbow, Vector3.right);
            elbowRight.localRotation = Quaternion.AngleAxis(-elbow, Vector3.right);
        }
    }
}
