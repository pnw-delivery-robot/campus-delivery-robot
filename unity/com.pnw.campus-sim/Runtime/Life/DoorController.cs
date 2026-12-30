// SPDX-License-Identifier: Apache-2.0
//
// One door of the buildings layer (docs/unity/layers.md, "doors"): opens its leaves when the cart, a person or the
// walk-around camera comes near, and closes them again a little after the last one has gone.
//
// HOW: PNW > Build Campus Scene puts one DoorController per door entry of campus_buildings_manifest.json on a new
// object at the door's middle, with a BoxCollider trigger reaching triggerDepth metres in front of the wall and
// behind it, across the opening plus a margin. Each leaf turns about its own local up axis through its local
// origin, which the contract makes the hinge, by up to open_deg, in the direction the manifest's "swing" says
// (worked out once by the builder from which side of the wall is inside the building). The layer's glTF
// animation is not used: this works with or without it, and the builder turns off any Animator or Animation
// glTFast added. The leaves carry their colliders with them: each leaf has a kinematic Rigidbody and is turned
// with Rigidbody.MoveRotation, so a leaf pushes a dynamic body aside instead of jumping through it.
//
// WHO OPENS IT: a non-kinematic Rigidbody (the cart), anything with a PedestrianFigure, or a WalkAroundCamera.
// The door's own leaves (kinematic) and the campus (no Rigidbody) never do. The trigger is static (no Rigidbody on
// it): Unity sends trigger messages between a static trigger and a collider on a dynamic or kinematic Rigidbody
// (the unity-physics skill: "at least one of the pair needs a rigidbody"; the people are kinematic bodies for this
// reason). The walk-around camera is a CharacterController with no Rigidbody, so its feet are checked against the
// zone directly every physics step instead of relying on trigger messages.
//
// Door positions are estimates (approximate: true in the manifest, with the words they came from); the cart never
// goes indoors (D-018). Simulation only.
//
// Compiles in Unity 6000.3.30f1 since 10 Dec 2026, run in Play mode since 17 Dec (log/LOG.md). Unity API, each checked in UnityCsReference 6000.3.30f1: Modules/Physics/ScriptBindings/
// Collider.bindings.cs attachedRigidbody, isTrigger, enabled; BoxCollider.bindings.cs center, size;
// Rigidbody.bindings.cs isKinematic, useGravity, MoveRotation, interpolation; Runtime/Transform localRotation,
// parent, rotation; Runtime/Export/Time/Time.bindings.cs fixedDeltaTime, fixedTime; MonoBehaviour messages
// OnTriggerEnter(Collider) / OnTriggerExit(Collider) (Unity Manual 6000.3, "Collider interactions").

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Door Controller")]
    [DisallowMultipleComponent]
    [RequireComponent(typeof(BoxCollider))]
    public sealed class DoorController : MonoBehaviour
    {
        [Header("From the buildings manifest")]
        [SerializeField] string doorId = "";
        [SerializeField] string buildingId = "";
        [Tooltip("Where the position came from; \"approximate\" doors are placed from words, not measured.")]
        [SerializeField] string source = "";
        [SerializeField] bool approximate = true;

        [Header("Leaves")]
        [Tooltip("The leaf nodes. Each turns about its own local up axis through its local origin (the hinge).")]
        [SerializeField] Transform[] leaves = new Transform[0];
        [Tooltip("Each leaf's local rotation when closed, as imported.")]
        [SerializeField] Quaternion[] closedRotations = new Quaternion[0];
        [Tooltip("+1 or -1 per leaf: which way about its local up the leaf turns to open (set by the scene builder from \"swing\").")]
        [SerializeField] float[] openSigns = new float[0];
        [Tooltip("Where the manifest puts each leaf's hinge, in world space (for the tests and the gizmo).")]
        [SerializeField] Vector3[] manifestHinges = new Vector3[0];

        [Header("Motion")]
        [Tooltip("How far each leaf turns when open, degrees (the manifest's open_deg).")]
        [SerializeField] float openDegrees = 90f;
        [Tooltip("Seconds from closed to open (the layer's own animation length when it has one).")]
        [SerializeField] float openSeconds = 1.2f;
        [Tooltip("Seconds the door stays open after the last one has left the zone.")]
        [SerializeField] float closeDelaySeconds = 2f;

        [Header("Who opens it")]
        [SerializeField] bool openForRigidbodies = true;
        [SerializeField] bool openForPedestrians = true;
        [SerializeField] bool openForWalkAroundCamera = true;

        readonly HashSet<Collider> m_Inside = new HashSet<Collider>();
        readonly List<Collider> m_Stale = new List<Collider>();
        Rigidbody[] m_Bodies = new Rigidbody[0];
        float m_Openness;
        float m_LastOccupiedTime = float.NegativeInfinity;

        public string DoorId { get { return doorId; } }
        public string BuildingId { get { return buildingId; } }
        public bool Approximate { get { return approximate; } }
        public string Source { get { return source; } }
        public float OpenDegrees { get { return openDegrees; } }
        public float OpenSeconds { get { return openSeconds; } }
        public float CloseDelaySeconds { get { return closeDelaySeconds; } set { closeDelaySeconds = Mathf.Max(0f, value); } }

        /// <summary>0 closed, 1 fully open.</summary>
        public float Openness { get { return m_Openness; } }

        public int LeafCount { get { return leaves == null ? 0 : leaves.Length; } }

        /// <summary>The leaf's Transform.</summary>
        public Transform GetLeaf(int i) { return leaves[i]; }

        /// <summary>+1 or -1: the sense the leaf turns about its local up to open.</summary>
        public float GetOpenSign(int i) { return openSigns != null && i < openSigns.Length ? openSigns[i] : 1f; }

        /// <summary>The manifest's hinge for a leaf in world space, as the builder recorded it.</summary>
        public Vector3 GetManifestHinge(int i)
        {
            return manifestHinges != null && i < manifestHinges.Length ? manifestHinges[i] : leaves[i].position;
        }

        /// <summary>How many openers stand in the zone now.</summary>
        public int OccupantCount
        {
            get
            {
                Prune();
                return m_Inside.Count;
            }
        }

        /// <summary>Called by PNW &gt; Build Campus Scene.</summary>
        public void Configure(string id, string building, string sourceText, bool isApproximate, Transform[] leafNodes,
            float[] signs, Vector3[] hingesWorld, float degrees, float seconds)
        {
            doorId = id ?? "";
            buildingId = building ?? "";
            source = sourceText ?? "";
            approximate = isApproximate;
            leaves = leafNodes ?? new Transform[0];
            openSigns = signs ?? new float[leaves.Length];
            manifestHinges = hingesWorld ?? new Vector3[0];
            openDegrees = degrees > 0f ? degrees : 90f;
            openSeconds = seconds > 0f ? seconds : 1.2f;
            closedRotations = new Quaternion[leaves.Length];
            for (int i = 0; i < leaves.Length; i++)
            {
                closedRotations[i] = leaves[i] != null ? leaves[i].localRotation : Quaternion.identity;
            }
        }

        /// <summary>
        /// Which way a leaf must turn about its local up so that its free edge swings to the side of the wall
        /// swingTowardsWorld points to (the outside for "out", the inside for "in"): +1 or -1. The free edge is
        /// taken as the leaf's mesh centre seen from its hinge. Turning by +angle about up in Unity takes a
        /// horizontal direction d towards Cross(up, d) (left-handed: +90 deg about +Y takes +X to -Z).
        /// </summary>
        public static float OpenSignFor(Vector3 hingeWorld, Vector3 leafCentreWorld, Vector3 leafUpWorld, Vector3 swingTowardsWorld)
        {
            Vector3 up = leafUpWorld.sqrMagnitude > 1e-8f ? leafUpWorld.normalized : Vector3.up;
            Vector3 d = Vector3.ProjectOnPlane(leafCentreWorld - hingeWorld, up);
            Vector3 towards = Vector3.ProjectOnPlane(swingTowardsWorld, up);
            if (d.sqrMagnitude < 1e-8f || towards.sqrMagnitude < 1e-8f)
            {
                return 1f;
            }

            return Vector3.Dot(Vector3.Cross(up, d), towards) >= 0f ? 1f : -1f;
        }

        void Awake()
        {
            BoxCollider zone = GetComponent<BoxCollider>();
            zone.isTrigger = true;
            if (closedRotations == null || closedRotations.Length != LeafCount)
            {
                closedRotations = new Quaternion[LeafCount];
                for (int i = 0; i < LeafCount; i++)
                {
                    closedRotations[i] = leaves[i] != null ? leaves[i].localRotation : Quaternion.identity;
                }
            }

            m_Bodies = new Rigidbody[LeafCount];
            for (int i = 0; i < LeafCount; i++)
            {
                if (leaves[i] == null) continue;
                Rigidbody body = leaves[i].GetComponent<Rigidbody>();
                if (body == null && leaves[i].GetComponentInChildren<Collider>(true) != null)
                {
                    // A collider that moves needs a kinematic body (unity-physics skill: "a collider that moves every
                    // frame should get a kinematic rigidbody"). The builder adds it; this covers a hand-made door.
                    body = leaves[i].gameObject.AddComponent<Rigidbody>();
                }

                if (body != null)
                {
                    body.isKinematic = true;
                    body.useGravity = false;
                    body.interpolation = RigidbodyInterpolation.Interpolate;
                }

                m_Bodies[i] = body;
            }
        }

        void OnTriggerEnter(Collider other)
        {
            if (IsOpener(other))
            {
                m_Inside.Add(other);
            }
        }

        void OnTriggerExit(Collider other)
        {
            m_Inside.Remove(other);
        }

        /// <summary>Whether this collider opens the door: see the file header.</summary>
        public bool IsOpener(Collider other)
        {
            if (other == null || other.isTrigger) return false;
            Rigidbody body = other.attachedRigidbody;
            if (openForPedestrians && other.GetComponentInParent<PedestrianFigure>() != null) return true;
            if (openForWalkAroundCamera && other.GetComponentInParent<WalkAroundCamera>() != null) return true;
            if (openForRigidbodies && body != null && !body.isKinematic) return true;
            return false;
        }

        /// <summary>
        /// The walk-around camera's feet inside the zone, checked directly: whether a CharacterController without a
        /// Rigidbody raises trigger messages is not in the C# source, so the walker does not depend on them.
        /// </summary>
        bool WalkerInZone()
        {
            if (!openForWalkAroundCamera) return false;
            WalkAroundCamera walker = WalkAroundCamera.Current;
            if (walker == null || walker.Flying) return false;
            BoxCollider zone = GetComponent<BoxCollider>();
            Vector3 local = transform.InverseTransformPoint(walker.transform.position + Vector3.up * 0.5f) - zone.center;
            Vector3 half = 0.5f * zone.size;
            return Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z;
        }

        /// <summary>OnTriggerExit does not come when a collider is disabled or destroyed inside the zone.</summary>
        void Prune()
        {
            m_Stale.Clear();
            foreach (Collider c in m_Inside)
            {
                if (c == null || !c.enabled || !c.gameObject.activeInHierarchy) m_Stale.Add(c);
            }

            for (int i = 0; i < m_Stale.Count; i++)
            {
                m_Inside.Remove(m_Stale[i]);
            }
        }

        void FixedUpdate()
        {
            Prune();
            float now = Time.fixedTime;
            if (m_Inside.Count > 0 || WalkerInZone()) m_LastOccupiedTime = now;
            bool wantOpen = now - m_LastOccupiedTime <= closeDelaySeconds;
            float step = openSeconds > 0f ? Time.fixedDeltaTime / openSeconds : 1f;
            float target = wantOpen ? 1f : 0f;
            float next = Mathf.MoveTowards(m_Openness, target, step);
            if (next == m_Openness) return;   // at rest, open or closed: nothing to move
            m_Openness = next;
            Apply(m_Openness);
        }

        /// <summary>Sets every leaf to this much open (0 to 1), eased at both ends.</summary>
        public void Apply(float openness)
        {
            float eased = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(openness));
            for (int i = 0; i < LeafCount; i++)
            {
                Transform leaf = leaves[i];
                if (leaf == null) continue;
                Quaternion local = closedRotations[i] * Quaternion.AngleAxis(GetOpenSign(i) * openDegrees * eased, Vector3.up);
                Rigidbody body = m_Bodies != null && i < m_Bodies.Length ? m_Bodies[i] : null;
                if (body != null && Application.isPlaying)
                {
                    Quaternion parent = leaf.parent != null ? leaf.parent.rotation : Quaternion.identity;
                    body.MoveRotation(parent * local);
                }
                else
                {
                    leaf.localRotation = local;
                }
            }
        }

        /// <summary>Opens now and keeps it open for the close delay, as if someone had just walked through.</summary>
        public void OpenNow()
        {
            m_LastOccupiedTime = Time.fixedTime;
        }

        void OnDrawGizmosSelected()
        {
            BoxCollider zone = GetComponent<BoxCollider>();
            if (zone != null)
            {
                Gizmos.matrix = transform.localToWorldMatrix;
                Gizmos.color = new Color(0.2f, 0.6f, 1f, 0.6f);
                Gizmos.DrawWireCube(zone.center, zone.size);
                Gizmos.matrix = Matrix4x4.identity;
            }

            for (int i = 0; i < LeafCount; i++)
            {
                if (leaves[i] == null) continue;
                Gizmos.color = Color.yellow;
                Gizmos.DrawLine(leaves[i].position, leaves[i].position + leaves[i].up * 2.1f);
            }
        }
    }
}
