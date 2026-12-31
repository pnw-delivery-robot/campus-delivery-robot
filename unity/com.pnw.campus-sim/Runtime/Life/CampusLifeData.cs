// SPDX-License-Identifier: Apache-2.0
//
// What moves on the campus, as data: Campus/campus_life.json, written by tools/unity_life.py (docs/unity/life.md,
// "campus_life.json"). Streets cars drive with their speed limits, where walkway lines cross them, the walkway
// graph people walk, and the building doors that graph is joined to. PNW > Build Campus Scene reads the file and
// keeps it in the scene on the "CampusLife" object (CampusLifeData); Traffic and Pedestrians read it from there in
// Play mode. The file is optional: without it there is no traffic and people walk the NavMesh at random.
//
// Field names are the JSON keys (JsonUtility). Campus frame: e east, n north, metres; Unity is X east, Z north.
// Simulation only: the speed limits are chosen, 169th Street's line is approximate, and nothing here says
// anything about real traffic or real timetables at PNW.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    [Serializable]
    public sealed class CampusLifePoint
    {
        public float e;
        public float n;

        public Vector3 ToUnity()
        {
            return CampusFrame.ToUnity(e, n);
        }
    }

    /// <summary>The detailed ground model's rectangle; beyond it there is only the backdrop.</summary>
    [Serializable]
    public sealed class CampusLifeExtent
    {
        public float e0, e1, n0, n1;
        public string source;

        public bool Contains(float east, float north)
        {
            return east >= e0 && east <= e1 && north >= n0 && north <= n1;
        }
    }

    [Serializable]
    public sealed class CampusLifeStreet
    {
        public string name;
        /// <summary>Cars drive it.</summary>
        public bool traffic;
        /// <summary>The line is not from a survey or a map (169th Street, the street at the model's west edge).</summary>
        public bool approximate;
        /// <summary>The ground layer draws it, outside the model too: the backdrop only keeps its trees and houses off.</summary>
        public bool in_ground_layer;
        public float speed_mps;
        public string speed_note;
        /// <summary>Kerb to centre line, metres (chosen).</summary>
        public float half_width_m;
        /// <summary>Line to kerb, metres, left and right of the line's own direction, where the street leaves the model at its
        /// start and at its end; 0 in an older file. Only the backdrop beyond the edge is drawn with them.</summary>
        public float start_left_m;
        public float start_right_m;
        public float end_left_m;
        public float end_right_m;
        /// <summary>A car's line, right of the centre line, metres.</summary>
        public float lane_offset_m;
        public float length_m;
        public string source;
        public CampusLifePoint[] points;
    }

    /// <summary>Two traffic streets meet: an all-way stop.</summary>
    [Serializable]
    public sealed class CampusLifeJunction
    {
        public float e, n;
        public int street_a, street_b;
        public float s_a_m, s_b_m;
        public string control;
    }

    /// <summary>A walkway line crosses a traffic street's centre line.</summary>
    [Serializable]
    public sealed class CampusLifeCrossing
    {
        public int street;
        /// <summary>Metres along the street's centre line.</summary>
        public float s_m;
        public float e, n;
        public string walk_kind;
    }

    [Serializable]
    public sealed class CampusLifeWalkEdge
    {
        public int a, b;
        public string kind;
        public float length_m;
        /// <summary>The crossing this line goes over, or -1.</summary>
        public int crossing = -1;
        /// <summary>Metres along the line, from a, to the street's centre.</summary>
        public float crossing_s_m;
        public CampusLifePoint[] points;
    }

    /// <summary>A building door and the graph node just outside it.</summary>
    [Serializable]
    public sealed class CampusLifePortal
    {
        public string door;
        public string building_id;
        public int node;
        public float e, n;
        public float link_m;
        /// <summary>The door's outward normal on the ground plan (campus e, n); zero in a file of before 18 Dec.</summary>
        public float normal_e, normal_n;
        /// <summary>"glass", "solid", ... as the look layer gives it ("" when unknown).</summary>
        public string kind;
        /// <summary>The look layer the door is drawn by: "landmarks", "buildings" or "truth".</summary>
        public string layer;
    }

    [Serializable]
    public sealed class CampusLifeFile
    {
        public const string FileName = "campus_life.json";
        public const int Schema = 1;

        public int schema;
        public string layer;
        public string units;
        public string generator;
        public string generated;
        public string source_commit;
        public bool simulation_only;
        public string graph_source;
        public CampusLifeExtent extent;
        public CampusLifeStreet[] streets;
        public CampusLifeJunction[] junctions;
        public CampusLifeCrossing[] crossings;
        public CampusLifePoint[] walk_nodes;
        public CampusLifeWalkEdge[] walk_edges;
        public CampusLifePortal[] portals;
        public string[] notes;
        public string[] attribution;

        public int StreetCount { get { return streets == null ? 0 : streets.Length; } }
        public int CrossingCount { get { return crossings == null ? 0 : crossings.Length; } }
        public int JunctionCount { get { return junctions == null ? 0 : junctions.Length; } }
        public int WalkNodeCount { get { return walk_nodes == null ? 0 : walk_nodes.Length; } }
        public int WalkEdgeCount { get { return walk_edges == null ? 0 : walk_edges.Length; } }
        public int PortalCount { get { return portals == null ? 0 : portals.Length; } }

        public int TrafficStreetCount
        {
            get
            {
                int count = 0;
                for (int i = 0; i < StreetCount; i++)
                {
                    if (streets[i] != null && streets[i].traffic) count++;
                }

                return count;
            }
        }

        public static CampusLifeFile FromJson(string json)
        {
            if (string.IsNullOrEmpty(json)) throw new ArgumentException(FileName + " is empty.");
            CampusLifeFile file = JsonUtility.FromJson<CampusLifeFile>(json);
            if (file == null) throw new ArgumentException(FileName + " is not a JSON object.");
            return file;
        }

        /// <summary>The first thing wrong with the file, or null.</summary>
        public string FindProblem()
        {
            if (schema != Schema) return "schema is " + schema + ", this code reads " + Schema;
            if (units != "metres") return "units is \"" + units + "\", not \"metres\"";
            if (extent == null || extent.e1 <= extent.e0 || extent.n1 <= extent.n0) return "extent is missing or empty";
            for (int i = 0; i < StreetCount; i++)
            {
                CampusLifeStreet street = streets[i];
                if (street == null || street.points == null || street.points.Length < 2) return "streets[" + i + "] has fewer than two points";
                if (street.traffic && !(street.speed_mps > 0f)) return "streets[" + i + "] (" + street.name + ") carries traffic but has no speed";
                if (street.traffic && !(street.half_width_m > street.lane_offset_m && street.lane_offset_m > 0f)) return "streets[" + i + "] (" + street.name + ") has no room for a lane each way";
            }

            for (int i = 0; i < CrossingCount; i++)
            {
                CampusLifeCrossing crossing = crossings[i];
                if (crossing.street < 0 || crossing.street >= StreetCount || !streets[crossing.street].traffic) return "crossings[" + i + "] names a street that carries no traffic";
            }

            for (int i = 0; i < JunctionCount; i++)
            {
                CampusLifeJunction junction = junctions[i];
                if (junction.street_a < 0 || junction.street_a >= StreetCount || junction.street_b < 0 || junction.street_b >= StreetCount) return "junctions[" + i + "] names a street that is not there";
            }

            for (int i = 0; i < WalkEdgeCount; i++)
            {
                CampusLifeWalkEdge edge = walk_edges[i];
                if (edge.a < 0 || edge.a >= WalkNodeCount || edge.b < 0 || edge.b >= WalkNodeCount) return "walk_edges[" + i + "] names a node that is not there";
                if (edge.points == null || edge.points.Length < 2) return "walk_edges[" + i + "] has fewer than two points";
                if (edge.crossing >= CrossingCount) return "walk_edges[" + i + "] names a crossing that is not there";
                if (edge.kind == "indoor") return "walk_edges[" + i + "] is indoor: nobody walks through a building here";
            }

            for (int i = 0; i < PortalCount; i++)
            {
                if (portals[i].node < 0 || portals[i].node >= WalkNodeCount) return "portals[" + i + "] names a node that is not there";
            }

            return null;
        }
    }

    /// <summary>campus_life.json, kept in the built scene on the "CampusLife" object.</summary>
    [AddComponentMenu("PNW Campus Sim/Campus Life Data")]
    [DisallowMultipleComponent]
    public sealed class CampusLifeData : MonoBehaviour
    {
        public const string ObjectName = "CampusLife";

        [SerializeField] CampusLifeFile file;

        public CampusLifeFile File { get { return file; } }
        public bool HasStreets { get { return file != null && file.TrafficStreetCount > 0; } }
        public bool HasWalkGraph { get { return file != null && file.WalkEdgeCount > 0; } }

        public void Set(CampusLifeFile data)
        {
            file = data;
        }
    }

    /// <summary>A line of points on the ground plan with distances along it. Y is carried but not measured.</summary>
    public sealed class CampusPolyline
    {
        readonly Vector3[] m_Points;
        readonly float[] m_Along;

        public CampusPolyline(IList<Vector3> points)
        {
            if (points == null || points.Count < 2) throw new ArgumentException("A line needs two points.");
            m_Points = new Vector3[points.Count];
            m_Along = new float[points.Count];
            for (int i = 0; i < points.Count; i++)
            {
                m_Points[i] = points[i];
                if (i > 0)
                {
                    Vector3 step = points[i] - points[i - 1];
                    step.y = 0f;
                    m_Along[i] = m_Along[i - 1] + step.magnitude;
                }
            }
        }

        public int Count { get { return m_Points.Length; } }
        public float Length { get { return m_Along[m_Along.Length - 1]; } }
        public Vector3 this[int index] { get { return m_Points[index]; } }
        public float Along(int index) { return m_Along[index]; }

        /// <summary>The point s metres along and the direction of travel there (flat, unit length). hint is where
        /// the last call found its segment: walking forwards costs no search.</summary>
        public Vector3 Evaluate(float s, ref int hint, out Vector3 direction)
        {
            int last = m_Points.Length - 2;
            int i = Mathf.Clamp(hint, 0, last);
            while (i < last && s > m_Along[i + 1]) i++;
            while (i > 0 && s < m_Along[i]) i--;
            hint = i;
            float span = m_Along[i + 1] - m_Along[i];
            float t = span > 1e-6f ? Mathf.Clamp01((s - m_Along[i]) / span) : 0f;
            Vector3 a = m_Points[i], b = m_Points[i + 1];
            direction = b - a;
            direction.y = 0f;
            float length = direction.magnitude;
            direction = length > 1e-6f ? direction / length : Vector3.forward;
            return Vector3.LerpUnclamped(a, b, t);
        }

        /// <summary>The distance along of the point of the line nearest to p (ground plan), and how far to its
        /// right p is (negative: to the left).</summary>
        public float Project(Vector3 p, out float right)
        {
            float best = float.MaxValue, bestS = 0f;
            right = 0f;
            for (int i = 0; i + 1 < m_Points.Length; i++)
            {
                Vector3 a = m_Points[i], d = m_Points[i + 1] - a;
                d.y = 0f;
                float length2 = d.sqrMagnitude;
                float t = length2 > 1e-9f ? Mathf.Clamp01(((p.x - a.x) * d.x + (p.z - a.z) * d.z) / length2) : 0f;
                float qx = a.x + t * d.x, qz = a.z + t * d.z;
                float dist2 = (p.x - qx) * (p.x - qx) + (p.z - qz) * (p.z - qz);
                if (dist2 < best)
                {
                    best = dist2;
                    bestS = m_Along[i] + t * (m_Along[i + 1] - m_Along[i]);
                    // Right of travel is (d.z, -d.x) on the ground plan (Unity: +X east, +Z north; heading north, right is east).
                    float length = Mathf.Sqrt(length2);
                    right = length > 1e-6f ? ((p.x - qx) * d.z - (p.z - qz) * d.x) / length : 0f;
                }
            }

            return bestS;
        }

        /// <summary>This line moved metres to the right of its direction of travel (negative: left), optionally
        /// turned round, so travel along the result always goes forwards.</summary>
        public static CampusPolyline Offset(IList<Vector3> points, float metresRight, bool reversed)
        {
            int n = points.Count;
            Vector3[] moved = new Vector3[n];
            for (int k = 0; k < n; k++)
            {
                int i = reversed ? n - 1 - k : k;
                int before = reversed ? Mathf.Min(n - 1, i + 1) : Mathf.Max(0, i - 1);
                int after = reversed ? Mathf.Max(0, i - 1) : Mathf.Min(n - 1, i + 1);
                Vector3 d = points[after] - points[before];
                d.y = 0f;
                d = d.sqrMagnitude > 1e-9f ? d.normalized : Vector3.forward;
                moved[k] = points[i] + new Vector3(d.z, 0f, -d.x) * metresRight;
            }

            return new CampusPolyline(moved);
        }
    }

    /// <summary>The walkway graph of campus_life.json, ready to plan walks over. Built once, in Play mode.</summary>
    public sealed class WalkGraph
    {
        public struct Step
        {
            public int edge;
            /// <summary>Walked from its a to its b.</summary>
            public bool forward;
        }

        readonly CampusLifeFile m_File;
        readonly Vector3[] m_Nodes;
        readonly CampusPolyline[] m_Lines;
        readonly int[][] m_EdgesAt;
        readonly int[] m_Component;
        readonly int m_MainComponent;
        readonly float[] m_Cost;
        readonly int[] m_Via;
        readonly bool[] m_Done;
        readonly int[] m_HeapNode;
        readonly float[] m_HeapCost;
        int m_HeapCount;
        readonly List<int> m_MainNodes = new List<int>();
        readonly List<int> m_MainPortals = new List<int>();

        public WalkGraph(CampusLifeFile file)
        {
            m_File = file;
            int n = file.WalkNodeCount;
            m_Nodes = new Vector3[n];
            for (int i = 0; i < n; i++) m_Nodes[i] = file.walk_nodes[i].ToUnity();

            int[] degree = new int[n];
            m_Lines = new CampusPolyline[file.WalkEdgeCount];
            List<Vector3> points = new List<Vector3>();
            for (int i = 0; i < m_Lines.Length; i++)
            {
                CampusLifeWalkEdge edge = file.walk_edges[i];
                points.Clear();
                for (int k = 0; k < edge.points.Length; k++) points.Add(edge.points[k].ToUnity());
                m_Lines[i] = new CampusPolyline(points);
                degree[edge.a]++;
                degree[edge.b]++;
            }

            m_EdgesAt = new int[n][];
            for (int i = 0; i < n; i++) m_EdgesAt[i] = new int[degree[i]];
            int[] filled = new int[n];
            for (int i = 0; i < m_Lines.Length; i++)
            {
                CampusLifeWalkEdge edge = file.walk_edges[i];
                m_EdgesAt[edge.a][filled[edge.a]++] = i;
                m_EdgesAt[edge.b][filled[edge.b]++] = i;
            }

            // Connected parts; people use the biggest.
            m_Component = new int[n];
            for (int i = 0; i < n; i++) m_Component[i] = -1;
            int parts = 0, bestSize = 0;
            Stack<int> open = new Stack<int>();
            for (int start = 0; start < n; start++)
            {
                if (m_Component[start] >= 0 || m_EdgesAt[start].Length == 0) continue;
                int size = 0;
                open.Push(start);
                m_Component[start] = parts;
                while (open.Count > 0)
                {
                    int at = open.Pop();
                    size++;
                    for (int k = 0; k < m_EdgesAt[at].Length; k++)
                    {
                        int other = Other(m_EdgesAt[at][k], at);
                        if (m_Component[other] >= 0) continue;
                        m_Component[other] = parts;
                        open.Push(other);
                    }
                }

                if (size > bestSize)
                {
                    bestSize = size;
                    m_MainComponent = parts;
                }

                parts++;
            }

            for (int i = 0; i < n; i++)
            {
                if (m_Component[i] == m_MainComponent) m_MainNodes.Add(i);
            }

            for (int i = 0; i < file.PortalCount; i++)
            {
                if (m_Component[file.portals[i].node] == m_MainComponent) m_MainPortals.Add(i);
            }

            m_Cost = new float[n];
            m_Via = new int[n];
            m_Done = new bool[n];
            // Every relaxation pushes once: at most one push per edge end, plus the goal.
            m_HeapNode = new int[2 * m_Lines.Length + 2];
            m_HeapCost = new float[m_HeapNode.Length];
        }

        /// <summary>How many walkway lines meet at a node.</summary>
        public int Degree(int node) { return m_EdgesAt[node].Length; }

        /// <summary>Metres on the ground plan from p to the nearest walkway line that is not a door's link (the lines
        /// the cart's routes are planned on). Loops over every line: for building places, not for every frame.</summary>
        public float DistanceToWalkLines(Vector3 p)
        {
            float best = float.MaxValue;
            for (int k = 0; k < m_Lines.Length; k++)
            {
                if (m_File.walk_edges[k].kind == "door_link") continue;
                CampusPolyline line = m_Lines[k];
                for (int i = 0; i + 1 < line.Count; i++)
                {
                    Vector3 a = line[i], d = line[i + 1] - a;
                    d.y = 0f;
                    float length2 = d.sqrMagnitude;
                    float t = length2 > 1e-9f ? Mathf.Clamp01(((p.x - a.x) * d.x + (p.z - a.z) * d.z) / length2) : 0f;
                    float dx = p.x - (a.x + t * d.x), dz = p.z - (a.z + t * d.z);
                    float dist2 = dx * dx + dz * dz;
                    if (dist2 < best) best = dist2;
                }
            }

            return Mathf.Sqrt(best);
        }

        void Push(int node, float cost)
        {
            int i = m_HeapCount++;
            while (i > 0)
            {
                int parent = (i - 1) >> 1;
                if (m_HeapCost[parent] <= cost) break;
                m_HeapNode[i] = m_HeapNode[parent];
                m_HeapCost[i] = m_HeapCost[parent];
                i = parent;
            }

            m_HeapNode[i] = node;
            m_HeapCost[i] = cost;
        }

        int Pop(out float cost)
        {
            int top = m_HeapNode[0];
            cost = m_HeapCost[0];
            int lastNode = m_HeapNode[--m_HeapCount];
            float lastCost = m_HeapCost[m_HeapCount];
            int i = 0;
            while (true)
            {
                int child = 2 * i + 1;
                if (child >= m_HeapCount) break;
                if (child + 1 < m_HeapCount && m_HeapCost[child + 1] < m_HeapCost[child]) child++;
                if (m_HeapCost[child] >= lastCost) break;
                m_HeapNode[i] = m_HeapNode[child];
                m_HeapCost[i] = m_HeapCost[child];
                i = child;
            }

            if (m_HeapCount > 0)
            {
                m_HeapNode[i] = lastNode;
                m_HeapCost[i] = lastCost;
            }

            return top;
        }

        public CampusLifeFile File { get { return m_File; } }
        public int NodeCount { get { return m_Nodes.Length; } }
        public int EdgeCount { get { return m_Lines.Length; } }
        /// <summary>Nodes of the biggest connected part: where people are put and sent.</summary>
        public IList<int> MainNodes { get { return m_MainNodes; } }
        /// <summary>Indices into the file's portals, those in the biggest connected part.</summary>
        public IList<int> MainPortals { get { return m_MainPortals; } }
        public Vector3 Node(int index) { return m_Nodes[index]; }
        public CampusPolyline Line(int edge) { return m_Lines[edge]; }
        public CampusLifeWalkEdge Edge(int edge) { return m_File.walk_edges[edge]; }

        public int Other(int edge, int node)
        {
            CampusLifeWalkEdge e = m_File.walk_edges[edge];
            return e.a == node ? e.b : e.a;
        }

        /// <summary>The shortest walk from one node to another (Dijkstra; no allocation). False when there is none.</summary>
        public bool FindPath(int from, int to, List<Step> steps, out float metres)
        {
            steps.Clear();
            metres = 0f;
            int n = m_Nodes.Length;
            if (from < 0 || to < 0 || from >= n || to >= n || m_Component[from] != m_Component[to] || m_Component[from] < 0) return false;
            if (from == to) return true;
            for (int i = 0; i < n; i++)
            {
                m_Cost[i] = float.PositiveInfinity;
                m_Via[i] = -1;
                m_Done[i] = false;
            }

            // Planned backwards from the goal, so reading the chain from the start gives the steps in walking order.
            // A binary heap with lazy deletion (18 Dec; the linear search for the nearest open node cost about 0.3 ms a
            // path on the 415-node graph, paid by every person sent out at a class change).
            m_Cost[to] = 0f;
            m_HeapCount = 0;
            Push(to, 0f);
            bool reached = false;
            while (m_HeapCount > 0)
            {
                float best;
                int at = Pop(out best);
                if (m_Done[at] || best > m_Cost[at]) continue;
                if (at == from)
                {
                    reached = true;
                    break;
                }

                m_Done[at] = true;
                int[] edges = m_EdgesAt[at];
                for (int k = 0; k < edges.Length; k++)
                {
                    int other = Other(edges[k], at);
                    float cost = best + m_Lines[edges[k]].Length;
                    if (cost < m_Cost[other] && m_HeapCount < m_HeapNode.Length)
                    {
                        m_Cost[other] = cost;
                        m_Via[other] = edges[k];
                        Push(other, cost);
                    }
                }
            }

            if (!reached) return false;

            metres = m_Cost[from];
            int node = from;
            while (node != to)
            {
                int edge = m_Via[node];
                Step step;
                step.edge = edge;
                step.forward = m_File.walk_edges[edge].a == node;
                steps.Add(step);
                node = Other(edge, node);
            }

            return true;
        }
    }
}
