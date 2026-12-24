// SPDX-License-Identifier: Apache-2.0
//
// Draws a building's interior only when a camera is near it (docs/unity/layers.md, "Interiors"; the private layer's
// spec, "Speed"). The optional, private interiors layer is hundreds of thousands of triangles in nodes of one
// building and one storey each (walls, slabs, ceilings, stairs, furniture, ceiling lights); seen through the
// see-through glass they are worth drawing only up close. PNW > Build Campus Scene (Editor/CampusInteriorsBuilder.cs)
// puts this on the interiors layer's root with one group per building and storey: its nodes and their bounds.
//
// A few times a second, for every enabled camera (the walk-around camera, the cart's cameras, a test's camera), a
// group is drawn when
//   * the camera is within DrawWithinMetres of its building's interior (closest point of the bounds), and
//   * its storey is near the camera's height: the camera's eye within StoreyNearMetres of the storey's band
//     (slab to ceiling), so from the walk the ground floor and the one above show, and inside a building the floor
//     the camera is on and the ones next to it on the stairs, and
//   * its bounds are in the camera's view.
// Only the inside is switched (walls, stairs, columns, furniture, interior doors and glass, and the people inside:
// CampusInteriorsBuilder.CulledCategories); the slabs, ceilings and glowing ceiling lights are always drawn, so a
// window seen from afar shows a lit floor as before, never the lawn under the building. Only renderers are switched (each only if
// it was on when the scene started); colliders, doors and the NavMeshes are never touched, so nothing a wheel or a ray
// meets changes. People seated inside (CampusInteriorLife) ask IsShown and
// hide with their room. Without the interiors layer this component is never made. The distances are CHOSEN.
// Simulation only.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Campus Interior Culling")]
    [DisallowMultipleComponent]
    public sealed class CampusInteriorCulling : MonoBehaviour
    {
        /// <summary>Chosen: beyond this a room behind tinted glass is a few pixels of colour.</summary>
        public const float DefaultDrawWithinMetres = 80f;
        /// <summary>Chosen: a little more than one storey, so the next floor up shows from the walk.</summary>
        public const float DefaultStoreyNearMetres = 4.5f;

        [Serializable]
        public struct Group
        {
            public string buildingId;
            public int storey;
            /// <summary>World bounds of the group's renderers.</summary>
            public Bounds bounds;
            public Transform[] nodes;
        }

        [SerializeField] Group[] groups = new Group[0];
        [SerializeField] float drawWithinMetres = DefaultDrawWithinMetres;
        [SerializeField] float storeyNearMetres = DefaultStoreyNearMetres;
        [Tooltip("Seconds between two looks at the cameras.")]
        [SerializeField] float refreshSeconds = 0.1f;

        static CampusInteriorCulling s_Active;

        Renderer[][] m_Renderers = new Renderer[0][];
        bool[] m_Shown = new bool[0];
        Bounds[] m_Building = new Bounds[0];
        readonly Dictionary<string, Dictionary<int, int>> m_Index = new Dictionary<string, Dictionary<int, int>>(StringComparer.Ordinal);
        readonly Plane[] m_Planes = new Plane[6];
        Camera[] m_Cameras = new Camera[8];
        float m_Next;

        public int GroupCount { get { return groups == null ? 0 : groups.Length; } }
        public Group GroupAt(int i) { return groups[i]; }
        public bool Shown(int i) { return i >= 0 && i < m_Shown.Length && m_Shown[i]; }
        public float DrawWithinMetres { get { return drawWithinMetres; } }
        public float StoreyNearMetres { get { return storeyNearMetres; } }

        /// <summary>How many groups are drawn now.</summary>
        public int ShownCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < m_Shown.Length; i++) if (m_Shown[i]) n++;
                return n;
            }
        }

        /// <summary>Whether a building's storey is drawn now (true when there is no culling, or the group is unknown).</summary>
        public static bool IsShown(string buildingId, int storey)
        {
            if (s_Active == null || buildingId == null) return true;
            Dictionary<int, int> storeys;
            int i;
            if (!s_Active.m_Index.TryGetValue(buildingId, out storeys) || !storeys.TryGetValue(storey, out i)) return true;
            return s_Active.m_Shown[i];
        }

        /// <summary>The editor sets the groups (CampusInteriorsBuilder) and the chosen distances.</summary>
        public void Configure(Group[] newGroups, float within, float storeyNear)
        {
            groups = newGroups ?? new Group[0];
            drawWithinMetres = within;
            storeyNearMetres = storeyNear;
        }

        void OnEnable()
        {
            s_Active = this;
            Prepare();
        }

        void OnDisable()
        {
            ShowAll();
            if (s_Active == this) s_Active = null;
        }

        /// <summary>Gathers each group's renderers (those drawn as built) and its building's bounds; OnEnable calls it.</summary>
        public void Prepare()
        {
            int n = GroupCount;
            m_Renderers = new Renderer[n][];
            m_Shown = new bool[n];
            m_Index.Clear();
            Dictionary<string, Bounds> building = new Dictionary<string, Bounds>(StringComparer.Ordinal);
            List<Renderer> list = new List<Renderer>();
            for (int g = 0; g < n; g++)
            {
                list.Clear();
                Transform[] nodes = groups[g].nodes ?? new Transform[0];
                for (int k = 0; k < nodes.Length; k++)
                {
                    if (nodes[k] == null) continue;
                    foreach (Renderer r in nodes[k].GetComponentsInChildren<Renderer>(true))
                    {
                        if (r.enabled) list.Add(r);          // only what is drawn in the scene as built (never a collision-only node)
                    }
                }

                m_Renderers[g] = list.ToArray();
                m_Shown[g] = true;
                string id = groups[g].buildingId ?? "";
                Dictionary<int, int> storeys;
                if (!m_Index.TryGetValue(id, out storeys)) m_Index[id] = storeys = new Dictionary<int, int>();
                storeys[groups[g].storey] = g;
                Bounds b;
                if (building.TryGetValue(id, out b)) { b.Encapsulate(groups[g].bounds); building[id] = b; }
                else building[id] = groups[g].bounds;
            }

            m_Building = new Bounds[n];
            for (int g = 0; g < n; g++) m_Building[g] = building[groups[g].buildingId ?? ""];
        }

        void LateUpdate()
        {
            if (Time.unscaledTime < m_Next) return;
            m_Next = Time.unscaledTime + refreshSeconds;
            RefreshNow();
        }

        /// <summary>Looks at every enabled camera now and switches the groups (tests call it before they render).</summary>
        public void RefreshNow()
        {
            int count = Camera.allCamerasCount;
            if (m_Cameras.Length < count) m_Cameras = new Camera[count * 2];
            count = Camera.GetAllCameras(m_Cameras);
            for (int g = 0; g < m_Shown.Length; g++)
            {
                bool show = false;
                for (int c = 0; c < count && !show; c++) show = Sees(m_Cameras[c], g);
                Set(g, show);
            }
        }

        /// <summary>Whether a camera at this pose would draw group g (no view test when the camera is null).</summary>
        public bool Sees(Camera camera, int g)
        {
            if (camera == null || !camera.enabled) return false;
            Vector3 eye = camera.transform.position;
            float within = drawWithinMetres;
            if (m_Building[g].SqrDistance(eye) > within * within) return false;
            Bounds b = groups[g].bounds;
            float below = b.min.y - eye.y, above = eye.y - b.max.y;
            if (Mathf.Max(below, above) > storeyNearMetres) return false;
            GeometryUtility.CalculateFrustumPlanes(camera, m_Planes);
            return GeometryUtility.TestPlanesAABB(m_Planes, b);
        }

        void Set(int g, bool show)
        {
            if (m_Shown[g] == show) return;
            m_Shown[g] = show;
            Renderer[] rs = m_Renderers[g];
            for (int i = 0; i < rs.Length; i++) if (rs[i] != null) rs[i].enabled = show;
        }

        void ShowAll()
        {
            for (int g = 0; g < m_Shown.Length; g++) Set(g, true);
        }
    }
}
