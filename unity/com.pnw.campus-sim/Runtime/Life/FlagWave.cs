// SPDX-License-Identifier: Apache-2.0
//
// A flag that waves. PNW > Build Campus Scene puts this on every layer node of category "flag" that is not static.
//
// WHAT THE NODE MUST BE (the contract for tools/unity_look, docs/unity/layers.md "Flags"): a thin sheet, its
// origin (the node's pivot) on the hoist, the edge at the pole; the fly running level away from it; cut into at
// least eight strips along the fly so it can bend; a double-sided material. No collider.
//
// THE WAVE: every vertex is moved across the sheet by a travelling wave that grows from nothing at the hoist to
// its full swing at the fly end, two waves of different length and speed on top of each other, and a little up
// and down. It is a function of the simulated time alone (CampusLife.SimTime), so a run repeats. The mesh is
// copied once in Start; a frame writes into the same arrays (no allocation). Off when decoration is off
// (CampusLife.DecorOn): the flag then hangs as it was modelled.
//
// Simulation only: no wind is modelled; the flag always flies the way it was drawn.

using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Flag Wave")]
    [DisallowMultipleComponent]
    public sealed class FlagWave : MonoBehaviour
    {
        public const string Category = "flag";

        [Tooltip("Swing of the fly end as a share of the flag's length.")]
        [SerializeField] float swing = 0.16f;
        [Tooltip("Seconds for one wave to pass.")]
        [SerializeField] float seconds = 1.15f;

        Mesh m_Mesh;
        Vector3[] m_Rest;
        Vector3[] m_Now;
        float[] m_Along;
        Vector3 m_Across;
        float m_Length;

        public float Swing { get { return swing; } }
        public float Seconds { get { return seconds; } }
        public bool IsWaving { get { return m_Mesh != null && enabled; } }

        void Start()
        {
            MeshFilter filter = GetComponent<MeshFilter>();
            if (!CampusLife.DecorOn || filter == null || filter.sharedMesh == null || !filter.sharedMesh.isReadable)
            {
                enabled = false;
                return;
            }

            Prepare(filter);
        }

        /// <summary>Copies the mesh and measures the sheet. Public so a test can wave a flag in the Editor.</summary>
        public bool Prepare(MeshFilter filter)
        {
            Mesh source = filter.sharedMesh;
            m_Rest = source.vertices;
            if (m_Rest.Length < 4) return false;
            Vector3 fly, across;
            if (!Measure(m_Rest, out fly, out across, out m_Length)) return false;
            m_Across = across;
            m_Along = new float[m_Rest.Length];
            for (int i = 0; i < m_Rest.Length; i++) m_Along[i] = Mathf.Max(0f, Vector3.Dot(m_Rest[i], fly));
            m_Now = new Vector3[m_Rest.Length];
            m_Mesh = Object.Instantiate(source);
            m_Mesh.name = source.name + " (waving)";
            m_Mesh.hideFlags = HideFlags.HideAndDontSave;
            m_Mesh.MarkDynamic();
            Bounds bounds = source.bounds;
            bounds.Expand(2f * swing * m_Length + 0.2f);
            m_Mesh.bounds = bounds;
            filter.sharedMesh = m_Mesh;
            return true;
        }

        /// <summary>
        /// The sheet's directions in the node's own frame, from its vertices: the fly runs level from the origin
        /// (the hoist) towards the middle of the sheet, `across` is level and square to it. False for a sheet
        /// with no length.
        /// </summary>
        public static bool Measure(IList<Vector3> vertices, out Vector3 fly, out Vector3 across, out float length)
        {
            Vector3 middle = Vector3.zero;
            for (int i = 0; i < vertices.Count; i++) middle += vertices[i];
            middle /= Mathf.Max(1, vertices.Count);
            fly = new Vector3(middle.x, 0f, middle.z);
            across = Vector3.zero;
            length = 0f;
            if (fly.sqrMagnitude < 1e-6f) return false;
            fly.Normalize();
            across = new Vector3(fly.z, 0f, -fly.x);
            for (int i = 0; i < vertices.Count; i++) length = Mathf.Max(length, Vector3.Dot(vertices[i], fly));
            return length > 0.05f;
        }

        /// <summary>How far across the sheet a point `along` metres from the hoist stands at time t.</summary>
        public static float Offset(float along, float length, float swing, float seconds, double t)
        {
            float share = Mathf.Clamp01(along / length);
            float turn = (float)((t / seconds) % 1.0);
            float turnB = (float)((t / (0.61 * seconds)) % 1.0);
            float a = Mathf.Sin(2f * Mathf.PI * (share * 1.15f - turn));
            float b = Mathf.Sin(2f * Mathf.PI * (share * 2.3f - turnB) + 1.3f);
            return swing * length * share * (a + 0.35f * b);
        }

        void Update()
        {
            if (m_Mesh == null) return;
            Wave(CampusLife.SimTime);
        }

        /// <summary>Writes the mesh for time t.</summary>
        public void Wave(double t)
        {
            if (m_Mesh == null) return;
            float lift = (float)((t / (0.8 * seconds)) % 1.0);
            for (int i = 0; i < m_Rest.Length; i++)
            {
                float along = m_Along[i];
                Vector3 p = m_Rest[i] + m_Across * Offset(along, m_Length, swing, seconds, t);
                float share = along / m_Length;
                p.y += 0.035f * m_Length * share * Mathf.Sin(2f * Mathf.PI * (share * 1.3f - lift));
                m_Now[i] = p;
            }

            m_Mesh.SetVertices(m_Now);
            m_Mesh.RecalculateNormals();
        }

        void OnDestroy()
        {
            if (m_Mesh != null)
            {
                if (Application.isPlaying) Destroy(m_Mesh);
                else DestroyImmediate(m_Mesh);
            }
        }
    }
}
