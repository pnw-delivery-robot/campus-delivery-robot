// SPDX-License-Identifier: Apache-2.0
//
// A few people on bicycles: half ride the walkway graph (campus_life.json, the lines people walk; across a street
// only where a walkway line crosses it, after waiting at the kerb like a walker), half ride the traffic streets at
// the kerb, 3.3 m right of the centre line, round and round (out of sight past the model's edge they start again).
// Every rider slows for what is ahead of them (a person, the cart, a car, another rider: a sphere cast along the
// way, ten times a second) and stops short of it; on a walk, when held up for a while, they pass on the other side.
// They never steer round the cart and never go onto lawn.
//
// THE BICYCLE AND RIDER are made in code: tubes for the frame, wheels that turn with the distance ridden, cranks
// and pedals, and a PedestrianFigure body seated on the saddle whose feet follow the pedals (two-link leg IK). One
// box collider round bicycle and rider, on a kinematic body, so the cart's camera and rays see them; no
// CampusSurface mark (like people).
//
// HOW MANY: the environment parameter cyclist_count when Python sent it; otherwise the inspector's count while
// decoration is on, and none when it is off (a trainer connected, no graphics device). dynamic_objects_enabled = 0
// makes them stand. DETERMINISTIC: where they start and the speeds come from the seed (CampusLife.Hash); trips from
// a System.Random of the seed. Speeds (4 to 5.5 m/s) and sizes are chosen. Simulation only.

using System.Collections.Generic;
using Unity.MLAgents;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Cyclists")]
    [DisallowMultipleComponent]
    public sealed class Cyclists : MonoBehaviour
    {
        public const string ObjectName = "CampusCyclists";
        public const string CountParameter = "cyclist_count";
        public const float StreetOffset = 3.3f;
        public const float WheelRadius = 0.34f;
        public const float CrankLength = 0.17f;
        public const float GearRatio = 2.3f;
        public static readonly Vector3 BottomBracket = new Vector3(0f, 0.29f, 0f);

        [Range(0, 32)]
        [SerializeField] int count = 6;
        [SerializeField] int seed = 20261219;
        [SerializeField] CampusLifeData data;

        sealed class Rider
        {
            public Transform root;
            public Transform wheelFront, wheelRear, crank;
            public PedestrianFigure body;
            public float hipY, hipZ, scale;
            public bool street;
            public CampusPolyline line;           // a street lane, or the route on the walks
            public readonly List<Vector3> route = new List<Vector3>();
            public int[] crossIndex = new int[4];
            public float[] crossAt = new float[4];
            public float[] crossHalf = new float[4];
            public int crossCount, nextCross;
            public int goalNode;
            public float s, v, cruise, side, sideWanted, sideUntil;
            public float limit;                   // what the way ahead allows now
            public int hint;
            public float distance;
            public float blockedSince = -1f;
            public float nextLook, nextGround;
            public float y, yWanted;
            public bool waiting;
            public System.Random random;
        }

        readonly List<Rider> m_Riders = new List<Rider>();
        CampusPolyline[] m_StreetLanes = new CampusPolyline[0];
        WalkGraph m_Graph;
        Pedestrians m_People;
        readonly List<WalkGraph.Step> m_Steps = new List<WalkGraph.Step>();
        static readonly RaycastHit[] s_Hits = new RaycastHit[12];
        static readonly RaycastHit[] s_Ahead = new RaycastHit[8];
        bool m_Frozen;
        bool m_Subscribed;
        bool m_Limbs;
        int m_Active;

        static Mesh s_Wheel, s_Crank;
        static readonly Dictionary<Color, Material> s_Materials = new Dictionary<Color, Material>();
        static readonly Color[] FrameColours =
        {
            new Color(0.07f, 0.07f, 0.08f), new Color(0.55f, 0.08f, 0.08f), new Color(0.10f, 0.20f, 0.42f),
            new Color(0.80f, 0.80f, 0.78f), new Color(0.18f, 0.32f, 0.20f), new Color(0.55f, 0.56f, 0.58f),
        };

        public int ActiveCount { get { return m_Active; } }
        public int RiderCount { get { return m_Riders.Count; } }
        public Transform RiderTransform(int index) { return m_Riders[index].root; }
        public bool RidesStreet(int index) { return m_Riders[index].street; }
        public float RiderSpeed(int index) { return m_Riders[index].v; }
        public float RiderDistance(int index) { return m_Riders[index].distance; }

        public void Configure(CampusLifeData lifeData)
        {
            data = lifeData;
        }

        /// <summary>How many ride: cyclist_count when sent, else the inspector's while decoration is on, else none.</summary>
        public static int DecideCount(int inspector, bool decorOn, float sent)
        {
            if (!float.IsNaN(sent)) return Mathf.Clamp(Mathf.RoundToInt(sent), 0, 64);
            return decorOn ? Mathf.Max(0, inspector) : 0;
        }

        void Start()
        {
            if (data == null) data = Object.FindFirstObjectByType<CampusLifeData>();
            m_People = Object.FindFirstObjectByType<Pedestrians>();
            m_Limbs = CampusLife.DecorOn;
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

        public void Respawn()
        {
            for (int i = 0; i < m_Riders.Count; i++)
            {
                if (m_Riders[i].root != null) Destroy(m_Riders[i].root.gameObject);
            }

            m_Riders.Clear();
            float sent = float.NaN;
            m_Frozen = false;
            if (Academy.IsInitialized)
            {
                EnvironmentParameters parameters = Academy.Instance.EnvironmentParameters;
                sent = parameters.GetWithDefault(CountParameter, float.NaN);
                m_Frozen = parameters.GetWithDefault(Pedestrians.IndustryNavDynamicObjectsParameter, 1f) < 0.5f;
            }

            int wanted = DecideCount(count, CampusLife.DecorOn, sent);
            CampusLifeFile file = data != null ? data.File : null;
            if (file == null || wanted == 0)
            {
                m_Active = 0;
                return;
            }

            if (m_Graph == null && file.WalkEdgeCount > 0)
            {
                m_Graph = new WalkGraph(file);
                if (m_Graph.MainNodes.Count < 2) m_Graph = null;
            }

            List<CampusPolyline> lanes = new List<CampusPolyline>();
            List<Vector3> points = new List<Vector3>();
            for (int i = 0; i < file.StreetCount; i++)
            {
                if (!file.streets[i].traffic) continue;
                points.Clear();
                for (int k = 0; k < file.streets[i].points.Length; k++) points.Add(file.streets[i].points[k].ToUnity());
                lanes.Add(CampusPolyline.Offset(points, StreetOffset, false));
                lanes.Add(CampusPolyline.Offset(points, StreetOffset, true));
            }

            m_StreetLanes = lanes.ToArray();
            for (int i = 0; i < wanted; i++)
            {
                bool street = (i % 2 == 1 && m_StreetLanes.Length > 0) || m_Graph == null;
                if (street && m_StreetLanes.Length == 0) continue;
                Rider rider = MakeRider(i, street);
                m_Riders.Add(rider);
            }

            m_Active = m_Riders.Count;
            Debug.Log("[Cyclists] " + m_Active + " riding (" + (m_Active - (m_Active / 2)) + " on the walks, the rest at the kerb of the streets)"
                + (m_Frozen ? ", standing (dynamic_objects_enabled = 0)" : "") + ". Speeds are chosen. Simulation only.");
        }

        // ------------------------------------------------------------------ making one

        Rider MakeRider(int index, bool street)
        {
            uint u = (uint)index;
            Rider r = new Rider();
            r.random = new System.Random(seed + 7919 * index);
            r.street = street;
            r.cruise = street ? 5.0f + 1.0f * CampusLife.Hash01((uint)seed, u, 1u) : 3.8f + 1.4f * CampusLife.Hash01((uint)seed, u, 1u);
            r.side = r.sideWanted = street ? 0f : 0.55f;

            GameObject root = new GameObject("Cyclist " + (index + 1));
            root.transform.SetParent(transform, false);
            r.root = root.transform;

            Color frame = FrameColours[CampusLife.Hash((uint)seed, u, 2u) % (uint)FrameColours.Length];
            PedestrianLook look = PedestrianLook.Random(new System.Random(seed + 31 * index));
            look.backpack = look.backpack && CampusLife.Hash01((uint)seed, u, 3u) < 0.7f;
            r.scale = Mathf.Max(1.2f, look.height) / PedestrianFigure.ReferenceHeight;

            // The saddle where this rider's legs reach the bottom pedal with the knee a little bent.
            float reach = 0.94f * (PedestrianGait.ThighMetres + PedestrianGait.ShankMetres) * r.scale;
            r.hipZ = -0.19f;
            float lowPedal = BottomBracket.y - CrankLength + 0.09f * r.scale;
            r.hipY = lowPedal + Mathf.Sqrt(Mathf.Max(0.1f, reach * reach - r.hipZ * r.hipZ));
            BuildBicycle(r, frame, r.hipY - 0.07f * r.scale);

            r.body = PedestrianFigure.CreatePreview(root.transform, "Rider", Vector3.zero, 0f, look, 0f);
            Transform rider = r.body.transform;
            rider.localPosition = Vector3.zero;
            rider.localRotation = Quaternion.identity;
            if (r.body.BodyRoot != null) r.body.BodyRoot.localPosition = new Vector3(0f, r.hipY - PedestrianBody.HipY * r.scale, r.hipZ);
            Pose(r, 0f);

            BoxCollider box = root.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.86f, 0.10f);
            box.size = new Vector3(0.62f, 1.72f, 1.80f);
            Rigidbody body = root.AddComponent<Rigidbody>();
            body.isKinematic = true;
            body.useGravity = false;

            if (street)
            {
                int lane = (int)(CampusLife.Hash((uint)seed, u, 4u) % (uint)m_StreetLanes.Length);
                r.line = m_StreetLanes[lane];
                r.s = CampusLife.Hash01((uint)seed, u, 5u) * r.line.Length;
            }
            else
            {
                IList<int> nodes = m_Graph.MainNodes;
                int node = nodes[(int)(CampusLife.Hash((uint)seed, u, 6u) % (uint)nodes.Count)];
                r.goalNode = node;
                PlanTrip(r);
            }

            r.v = m_Frozen ? 0f : 0.6f * r.cruise;
            r.limit = r.cruise;
            Place(r, 0f, true);
            return r;
        }

        void BuildBicycle(Rider r, Color frameColour, float saddleY)
        {
            if (s_Wheel == null) s_Wheel = WheelMesh();
            if (s_Crank == null) s_Crank = CrankMesh();
            Material frameMat = MaterialFor(frameColour), dark = MaterialFor(new Color(0.05f, 0.05f, 0.05f));
            Material metal = MaterialFor(new Color(0.62f, 0.63f, 0.65f));

            Vector3 bb = BottomBracket, rear = new Vector3(0f, WheelRadius, -0.42f), front = new Vector3(0f, WheelRadius, 0.62f);
            Vector3 seatTop = new Vector3(0f, 0.78f, -0.15f), headTop = new Vector3(0f, 0.80f, 0.47f), headLow = new Vector3(0f, 0.62f, 0.52f);
            Vector3 saddle = new Vector3(0f, saddleY, r.hipZ + 0.02f), bar = new Vector3(0f, saddleY + 0.06f, 0.50f);
            Tubes frame = new Tubes();
            frame.Tube(bb, seatTop, 0.017f);
            frame.Tube(seatTop, headTop, 0.016f);
            frame.Tube(bb, headLow, 0.020f);
            frame.Tube(headLow, headTop, 0.021f);
            frame.Tube(bb, rear, 0.011f, 0.06f);
            frame.Tube(seatTop, rear, 0.010f, 0.06f);
            frame.Tube(headLow, front, 0.012f, 0.05f);
            Tubes parts = new Tubes();
            parts.Tube(seatTop, saddle - new Vector3(0f, 0.03f, 0f), 0.012f);
            parts.Tube(headTop, bar, 0.013f);
            parts.Tube(bar + new Vector3(-0.28f, 0f, 0f), bar + new Vector3(0.28f, 0f, 0f), 0.012f);
            Tubes black = new Tubes();
            black.Box(saddle + new Vector3(0f, 0f, 0.03f), new Vector3(0.15f, 0.05f, 0.27f));
            black.Tube(bar + new Vector3(-0.28f, 0f, 0f), bar + new Vector3(-0.18f, 0f, 0f), 0.017f);
            black.Tube(bar + new Vector3(0.18f, 0f, 0f), bar + new Vector3(0.28f, 0f, 0f), 0.017f);

            AddPart(r.root, "Frame", frame.ToMesh("bicycle frame"), frameMat);
            AddPart(r.root, "Parts", parts.ToMesh("bicycle parts"), metal);
            AddPart(r.root, "Saddle", black.ToMesh("bicycle saddle"), dark);
            r.wheelFront = AddPart(r.root, "WheelFront", s_Wheel, dark);
            r.wheelFront.localPosition = front;
            r.wheelRear = AddPart(r.root, "WheelRear", s_Wheel, dark);
            r.wheelRear.localPosition = rear;
            r.crank = AddPart(r.root, "Crank", s_Crank, metal);
            r.crank.localPosition = bb;
        }

        static Transform AddPart(Transform parent, string name, Mesh mesh, Material material)
        {
            GameObject part = new GameObject(name);
            part.transform.SetParent(parent, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = part.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            return part.transform;
        }

        static Material MaterialFor(Color colour)
        {
            Material found;
            if (s_Materials.TryGetValue(colour, out found) && found != null) return found;
            RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
            Material basis = pipeline != null ? pipeline.defaultMaterial : null;
            Material made = basis != null ? new Material(basis) : new Material(Shader.Find("Standard"));
            made.name = "PNW bicycle " + ColorUtility.ToHtmlStringRGB(colour);
            made.hideFlags = HideFlags.HideAndDontSave;
            made.color = colour;
            if (made.HasProperty("_Smoothness")) made.SetFloat("_Smoothness", 0.35f);
            s_Materials[colour] = made;
            return made;
        }

        /// <summary>A tyre (a ring of tube round the X axis), a rim and eight spokes, centred on the hub.</summary>
        static Mesh WheelMesh()
        {
            Tubes t = new Tubes();
            const int around = 20;
            for (int k = 0; k < around; k++)
            {
                float a0 = 2f * Mathf.PI * k / around, a1 = 2f * Mathf.PI * (k + 1) / around;
                Vector3 p0 = new Vector3(0f, Mathf.Sin(a0), Mathf.Cos(a0)), p1 = new Vector3(0f, Mathf.Sin(a1), Mathf.Cos(a1));
                t.Tube(p0 * (WheelRadius - 0.018f), p1 * (WheelRadius - 0.018f), 0.019f);
                t.Tube(p0 * (WheelRadius - 0.045f), p1 * (WheelRadius - 0.045f), 0.008f);
            }

            for (int k = 0; k < 8; k++)
            {
                float a = 2f * Mathf.PI * k / 8f;
                t.Tube(Vector3.zero, new Vector3(0f, Mathf.Sin(a), Mathf.Cos(a)) * (WheelRadius - 0.05f), 0.0025f, 0f, 4);
            }

            t.Tube(new Vector3(-0.05f, 0f, 0f), new Vector3(0.05f, 0f, 0f), 0.02f);
            return t.ToMesh("bicycle wheel");
        }

        /// <summary>Two crank arms opposite each other and their pedals, turning about the X axis.</summary>
        static Mesh CrankMesh()
        {
            Tubes t = new Tubes();
            t.Tube(new Vector3(-0.09f, 0f, 0f), new Vector3(0.09f, 0f, 0f), 0.02f);
            t.Box(new Vector3(0.06f, 0f, 0f), new Vector3(0.006f, 0.10f, 0.10f));
            for (int side = -1; side <= 1; side += 2)
            {
                Vector3 arm = new Vector3(0.09f * side, -side * CrankLength, 0f);
                t.Tube(new Vector3(0.09f * side, 0f, 0f), arm, 0.011f);
                t.Box(arm + new Vector3(0.05f * side, 0f, 0f), new Vector3(0.09f, 0.02f, 0.07f));
            }

            return t.ToMesh("bicycle crank");
        }

        /// <summary>Thin straight tubes and boxes in one mesh.</summary>
        sealed class Tubes
        {
            readonly List<Vector3> m_V = new List<Vector3>();
            readonly List<Vector3> m_N = new List<Vector3>();
            readonly List<int> m_T = new List<int>();

            public void Tube(Vector3 a, Vector3 b, float radius, float bend = 0f, int sides = 6)
            {
                Vector3 axis = b - a;
                if (axis.sqrMagnitude < 1e-8f) return;
                Vector3 u = Vector3.Cross(axis, Mathf.Abs(axis.normalized.x) < 0.9f ? Vector3.right : Vector3.up).normalized;
                Vector3 w = Vector3.Cross(axis.normalized, u);
                int first = m_V.Count;
                for (int k = 0; k < sides; k++)
                {
                    float t = 2f * Mathf.PI * k / sides;
                    Vector3 n = u * Mathf.Cos(t) + w * Mathf.Sin(t);
                    m_V.Add(a + n * radius); m_N.Add(n);
                    m_V.Add(b + n * radius); m_N.Add(n);
                }

                for (int k = 0; k < sides; k++)
                {
                    int i0 = first + 2 * k, i1 = first + 2 * ((k + 1) % sides);
                    m_T.Add(i0); m_T.Add(i0 + 1); m_T.Add(i1 + 1);
                    m_T.Add(i0); m_T.Add(i1 + 1); m_T.Add(i1);
                }
            }

            public void Box(Vector3 centre, Vector3 size)
            {
                Vector3 h = 0.5f * size;
                Vector3[] axes = { Vector3.right, Vector3.up, Vector3.forward };
                for (int a = 0; a < 3; a++)
                {
                    for (int sgn = -1; sgn <= 1; sgn += 2)
                    {
                        Vector3 n = axes[a] * sgn;
                        Vector3 p = axes[(a + 1) % 3], q = axes[(a + 2) % 3];
                        Vector3 c = centre + Vector3.Scale(n, h);
                        Vector3 dp = Vector3.Scale(p, h), dq = Vector3.Scale(q, h);
                        int i = m_V.Count;
                        m_V.Add(c - dp - dq); m_V.Add(c + dp - dq); m_V.Add(c + dp + dq); m_V.Add(c - dp + dq);
                        for (int k = 0; k < 4; k++) m_N.Add(n);
                        if (sgn > 0) { m_T.Add(i); m_T.Add(i + 2); m_T.Add(i + 1); m_T.Add(i); m_T.Add(i + 3); m_T.Add(i + 2); }
                        else { m_T.Add(i); m_T.Add(i + 1); m_T.Add(i + 2); m_T.Add(i); m_T.Add(i + 2); m_T.Add(i + 3); }
                    }
                }
            }

            public Mesh ToMesh(string name)
            {
                Mesh mesh = new Mesh();
                mesh.name = name;
                mesh.hideFlags = HideFlags.DontSave;
                mesh.SetVertices(m_V);
                mesh.SetNormals(m_N);
                mesh.SetTriangles(m_T, 0);
                mesh.RecalculateBounds();
                return mesh;
            }
        }

        // ------------------------------------------------------------------ the rider's legs

        /// <summary>
        /// Hip and knee flexion (degrees, PedestrianGait's signs) that put the ankle `down` metres below and
        /// `forward` metres in front of the hip, for a leg of the 1.70 m figure: two-link IK, knee forward.
        /// </summary>
        public static void LegIk(float forward, float down, out float hipFlexion, out float kneeFlexion)
        {
            float l1 = PedestrianGait.ThighMetres, l2 = PedestrianGait.ShankMetres;
            float d = Mathf.Clamp(Mathf.Sqrt(forward * forward + down * down), 0.25f, l1 + l2 - 0.002f);
            float phi = Mathf.Atan2(forward, down) * Mathf.Rad2Deg;
            float knee = Mathf.Acos(Mathf.Clamp((l1 * l1 + l2 * l2 - d * d) / (2f * l1 * l2), -1f, 1f)) * Mathf.Rad2Deg;
            float alpha = Mathf.Acos(Mathf.Clamp((l1 * l1 + d * d - l2 * l2) / (2f * l1 * d), -1f, 1f)) * Mathf.Rad2Deg;
            kneeFlexion = 180f - knee;
            hipFlexion = phi + alpha;
        }

        void Pose(Rider r, float crankAngle)
        {
            if (r.crank != null) r.crank.localRotation = Quaternion.AngleAxis(crankAngle * Mathf.Rad2Deg, Vector3.right);
            float s = r.scale;
            GaitPose p = new GaitPose();
            for (int side = 0; side < 2; side++)
            {
                // Right pedal at the bottom when the crank angle is 0; the left opposite. Ankle 9 cm above the pedal.
                float a = crankAngle + (side == 0 ? Mathf.PI : 0f);
                float py = BottomBracket.y - CrankLength * Mathf.Cos(a) + 0.09f * s;
                float pz = BottomBracket.z + CrankLength * Mathf.Sin(a) - 0.03f;
                float hip, knee;
                LegIk((pz - r.hipZ) / s, (r.hipY - py) / s, out hip, out knee);
                float toes = 6f + 10f * Mathf.Sin(a);
                if (side == 0) { p.hipLeft = hip; p.kneeLeft = knee; p.ankleLeft = hip - knee + toes; }
                else { p.hipRight = hip; p.kneeRight = knee; p.ankleRight = hip - knee + toes; }
            }

            p.shoulderLeft = p.shoulderRight = 52f;
            p.elbowLeft = p.elbowRight = 24f;
            r.body.ApplyPose(p, 24f);
        }

        // ------------------------------------------------------------------ riding

        void PlanTrip(Rider r)
        {
            IList<int> nodes = m_Graph.MainNodes;
            for (int attempt = 0; attempt < 10; attempt++)
            {
                int to = nodes[r.random.Next(nodes.Count)];
                float metres;
                if (to == r.goalNode || !m_Graph.FindPath(r.goalNode, to, m_Steps, out metres)) continue;
                if ((metres < 150f || metres > 700f) && attempt < 9) continue;
                r.route.Clear();
                r.crossCount = 0;
                r.route.Add(m_Graph.Node(r.goalNode));
                float along = 0f;
                CampusLifeFile file = m_Graph.File;
                for (int k = 0; k < m_Steps.Count; k++)
                {
                    WalkGraph.Step step = m_Steps[k];
                    CampusPolyline line = m_Graph.Line(step.edge);
                    CampusLifeWalkEdge edge = m_Graph.Edge(step.edge);
                    for (int i = 0; i < line.Count; i++)
                    {
                        Vector3 p = line[step.forward ? i : line.Count - 1 - i];
                        Vector3 last = r.route[r.route.Count - 1];
                        if ((p - last).sqrMagnitude < 1e-4f) continue;
                        r.route.Add(p);
                    }

                    if (edge.crossing >= 0 && edge.crossing < file.CrossingCount && r.crossCount < r.crossAt.Length)
                    {
                        r.crossIndex[r.crossCount] = edge.crossing;
                        r.crossAt[r.crossCount] = along + (step.forward ? edge.crossing_s_m : line.Length - edge.crossing_s_m);
                        r.crossHalf[r.crossCount] = file.streets[file.crossings[edge.crossing].street].half_width_m;
                        r.crossCount++;
                    }

                    along += line.Length;
                }

                if (r.route.Count < 2) continue;
                r.line = new CampusPolyline(r.route);
                r.goalNode = to;
                r.s = 0f;
                r.hint = 0;
                r.nextCross = 0;
                return;
            }
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (m_Active == 0 || dt <= 0f) return;
            float now = Time.time;
            for (int i = 0; i < m_Riders.Count; i++)
            {
                Rider r = m_Riders[i];
                if (r.line == null) continue;
                if (!m_Frozen) Ride(r, now, dt);
                Place(r, dt, false);
            }
        }

        void Ride(Rider r, float now, float dt)
        {
            if (now >= r.nextLook)
            {
                r.nextLook = now + 0.1f;
                LookAhead(r, now);
            }

            float wanted = Mathf.Min(r.cruise, r.limit);
            r.waiting = false;
            if (!r.street)
            {
                // Slow for bends: the way 4 m on against the way now.
                Vector3 d0, d1;
                int h = r.hint;
                r.line.Evaluate(r.s, ref h, out d0);
                int h2 = h;
                r.line.Evaluate(Mathf.Min(r.line.Length, r.s + 4f), ref h2, out d1);
                float bend = Vector3.Angle(d0, d1);
                wanted = Mathf.Min(wanted, Mathf.Lerp(r.cruise, 1.8f, Mathf.InverseLerp(15f, 80f, bend)));

                while (r.nextCross < r.crossCount && r.s > r.crossAt[r.nextCross] + r.crossHalf[r.nextCross]) r.nextCross++;
                if (r.nextCross < r.crossCount)
                {
                    float kerb = r.crossAt[r.nextCross] - r.crossHalf[r.nextCross] - 1.2f;
                    float toKerb = kerb - r.s;
                    if (toKerb > -0.3f && toKerb < 12f)
                    {
                        bool safe = m_People == null || m_People.IsSafeToCross(r.crossIndex[r.nextCross]);
                        if (!safe)
                        {
                            wanted = Mathf.Min(wanted, Traffic.SpeedForRoom(Mathf.Max(0f, toKerb), 2.0f));
                            r.waiting = toKerb < 0.5f;
                        }
                    }
                }

                // The end of the trip: slow, stop, and set off again somewhere else.
                float left = r.line.Length - r.s;
                wanted = Mathf.Min(wanted, Traffic.SpeedForRoom(left, 1.5f) + 0.2f);
            }

            float rate = wanted < r.v ? 3.0f : 1.0f;
            r.v = Mathf.MoveTowards(r.v, wanted, rate * dt);
            float step = r.v * dt;
            r.s += step;
            r.distance += step;
            if (r.s >= r.line.Length)
            {
                if (r.street)
                {
                    r.s -= r.line.Length;
                    r.hint = 0;
                }
                else
                {
                    PlanTrip(r);
                }
            }

            r.side = Mathf.MoveTowards(r.side, r.sideWanted, 0.8f * dt);
            if (!r.street && now > r.sideUntil) r.sideWanted = 0.55f;
        }

        /// <summary>Something in the way: slow to stop short of it; on a walk, held up a while, pass on the other side.</summary>
        void LookAhead(Rider r, float now)
        {
            r.limit = r.cruise;
            Vector3 forward = r.root.forward;
            float reach = Traffic.StoppingDistance(Mathf.Max(r.v, 1.5f), 2.5f) + 3.0f;
            Vector3 origin = r.root.position + Vector3.up * 0.9f + forward * 0.95f;
            int n = Physics.SphereCastNonAlloc(origin, 0.35f, forward, s_Ahead, reach, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float nearest = float.MaxValue;
            for (int k = 0; k < n; k++)
            {
                Collider c = s_Ahead[k].collider;
                if (c == null || c.transform.IsChildOf(r.root)) continue;
                if (s_Ahead[k].distance <= 0f) continue;                       // overlapping at the start: beside, not ahead
                bool person = c.GetComponentInParent<PedestrianFigure>() != null;
                Rigidbody body = s_Ahead[k].rigidbody;
                bool moving = body != null;                                     // the cart, a car, another rider, a door leaf
                CampusSurface surface;
                bool mark = CampusSurface.TryGet(c, out surface);
                bool solid = mark && (surface.Kind == CampusSurfaceKind.Vehicle || surface.Kind == CampusSurfaceKind.Furniture);
                if (!person && !moving && !solid) continue;
                nearest = Mathf.Min(nearest, s_Ahead[k].distance);
            }

            if (nearest == float.MaxValue)
            {
                r.blockedSince = -1f;
                return;
            }

            r.limit = Traffic.SpeedForRoom(Mathf.Max(0f, nearest - 1.0f), 2.5f);
            if (r.street) return;
            if (r.blockedSince < 0f) r.blockedSince = now;
            if (now - r.blockedSince > 1.2f && now > r.sideUntil)
            {
                r.sideWanted = -0.7f;
                r.sideUntil = now + 5f;
                r.blockedSince = -1f;
            }
        }

        void Place(Rider r, float dt, bool snap)
        {
            Vector3 direction;
            Vector3 at = r.line.Evaluate(r.s, ref r.hint, out direction);
            at += new Vector3(direction.z, 0f, -direction.x) * r.side;
            float now = Time.time;
            if (snap || now >= r.nextGround)
            {
                r.nextGround = now + 0.1f;
                r.yWanted = Pedestrians.GroundHeight(at, snap ? 0.3f : r.y, s_Hits);
                if (snap) r.y = r.yWanted;
            }

            r.y = Mathf.MoveTowards(r.y, r.yWanted, 1.5f * Mathf.Max(dt, 0f));
            at.y = r.y;
            Quaternion facing = Quaternion.LookRotation(direction, Vector3.up);
            if (!snap) facing = Quaternion.RotateTowards(r.root.rotation, facing, 140f * dt);
            r.root.SetPositionAndRotation(at, facing);

            float spin = r.distance / WheelRadius;
            if (r.wheelFront != null) r.wheelFront.localRotation = Quaternion.AngleAxis(spin * Mathf.Rad2Deg, Vector3.right);
            if (r.wheelRear != null) r.wheelRear.localRotation = Quaternion.AngleAxis(spin * Mathf.Rad2Deg, Vector3.right);
            if (m_Limbs || snap) Pose(r, spin / GearRatio);
        }
    }
}
