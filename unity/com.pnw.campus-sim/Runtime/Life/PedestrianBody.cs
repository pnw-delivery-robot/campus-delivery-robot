// SPDX-License-Identifier: Apache-2.0
//
// The shapes a walking person is made of, and how the limbs move in one stride. Used by PedestrianFigure.
//
// SHAPES: every part is a loft, a row of ellipses joined into one smooth closed skin (12 sides, shared vertices,
// so the shading is round, not faceted): torso, pelvis, neck, head, hair in a few cuts, tapered thigh, shank,
// upper arm and forearm, hand, shoe, backpack. Stylised on purpose: a nose and two dark eyes say which way a
// person faces, there is no mouth and nobody is recognisable. Made once in code and shared by everyone; no
// third-party character assets. Sizes are for the 1.70 m reference figure of PedestrianFigure (Drillis and
// Contini's segment ratios), which scales them per person.
//
// STRIDE (PedestrianGait): the hip, the knee and the foot's pitch over one stride, from heel strike of the left
// foot to its next heel strike, as ten evenly spaced keys each, joined by a closed Catmull-Rom curve. The shapes
// are the textbook ones (hip flexed about 30 deg at heel strike and extended about 10 deg before toe-off; a
// small knee bend as the leg takes the weight, about 60 deg in mid swing; the foot flat through stance, heel up
// before toe-off, toes up for the next heel strike), written from memory and tuned by eye, not measured on
// anyone. The right leg is the left half a stride later. The pelvis is carried at the height the longer leg
// reaches, so the standing foot stays on the ground; arms swing against the legs; the chest turns a little
// against the pelvis.
//
// Simulation only.

using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>One moment of a stride, degrees and metres, for the 1.70 m figure at full swing.</summary>
    public struct GaitPose
    {
        /// <summary>Hip flexion: + swings the thigh forward.</summary>
        public float hipLeft, hipRight;
        /// <summary>Knee flexion: + folds the shank back.</summary>
        public float kneeLeft, kneeRight;
        /// <summary>Ankle, relative to the shank: + points the toes down.</summary>
        public float ankleLeft, ankleRight;
        /// <summary>Shoulder flexion: + swings the arm forward.</summary>
        public float shoulderLeft, shoulderRight;
        /// <summary>Elbow flexion: + brings the forearm forward.</summary>
        public float elbowLeft, elbowRight;
        /// <summary>How far the pelvis is below its standing height, metres (>= 0).</summary>
        public float pelvisDrop;
        /// <summary>Pelvis to the left (-) or right (+), metres.</summary>
        public float pelvisSide;
        /// <summary>Chest yaw against the pelvis, degrees.</summary>
        public float chestTurn;
    }

    public static class PedestrianGait
    {
        public const int Keys = 10;
        public const float ThighMetres = (0.530f - 0.285f) * 1.70f;
        public const float ShankMetres = (0.285f - 0.039f) * 1.70f;

        static readonly float[] Hip = { 28f, 22f, 12f, 2f, -8f, -14f, -6f, 14f, 28f, 31f };
        static readonly float[] Knee = { 5f, 16f, 12f, 6f, 8f, 22f, 44f, 62f, 42f, 12f };
        static readonly float[] ToesDown = { -14f, 0f, 0f, 0f, 2f, 14f, 30f, 16f, 0f, -12f };

        /// <summary>A closed Catmull-Rom curve through evenly spaced keys; phase 0..1 is one turn.</summary>
        public static float Curve(float[] keys, float phase)
        {
            int n = keys.Length;
            float x = (phase - Mathf.Floor(phase)) * n;
            int i = (int)x;
            if (i >= n) i = n - 1;
            float t = x - i;
            float p0 = keys[(i + n - 1) % n], p1 = keys[i], p2 = keys[(i + 1) % n], p3 = keys[(i + 2) % n];
            return 0.5f * ((2f * p1) + (-p0 + p2) * t + (2f * p0 - 5f * p1 + 4f * p2 - p3) * t * t + (-p0 + 3f * p1 - 3f * p2 + p3) * t * t * t);
        }

        public static float HipAt(float phase) { return Curve(Hip, phase); }
        public static float KneeAt(float phase) { return Mathf.Max(0f, Curve(Knee, phase)); }
        public static float ToesDownAt(float phase) { return Curve(ToesDown, phase); }

        /// <summary>How far below the hip a leg's ankle is, metres, with these joint angles.</summary>
        public static float LegReach(float hipDegrees, float kneeDegrees)
        {
            return ThighMetres * Mathf.Cos(hipDegrees * Mathf.Deg2Rad) + ShankMetres * Mathf.Cos((hipDegrees - kneeDegrees) * Mathf.Deg2Rad);
        }

        /// <summary>The pose phase (0..1, 0 = left heel strike) into a stride. swing 0 stands still, 1 is a full
        /// walking stride; between, every angle is scaled.</summary>
        public static GaitPose Pose(float phase, float swing)
        {
            GaitPose pose = new GaitPose();
            float right = phase + 0.5f;
            pose.hipLeft = swing * HipAt(phase);
            pose.hipRight = swing * HipAt(right);
            pose.kneeLeft = swing * KneeAt(phase);
            pose.kneeRight = swing * KneeAt(right);

            // The foot's pitch is given against the ground; the ankle makes up for what hip and knee already turned.
            pose.ankleLeft = swing * ToesDownAt(phase) + pose.hipLeft - pose.kneeLeft;
            pose.ankleRight = swing * ToesDownAt(right) + pose.hipRight - pose.kneeRight;

            float reach = Mathf.Max(LegReach(pose.hipLeft, pose.kneeLeft), LegReach(pose.hipRight, pose.kneeRight));
            pose.pelvisDrop = Mathf.Max(0f, ThighMetres + ShankMetres - reach);

            float turn = 2f * Mathf.PI * phase;
            float cos = Mathf.Cos(turn);
            pose.pelvisSide = -0.016f * swing * Mathf.Sin(turn);         // over the left foot while it stands (phase 0.25)
            pose.shoulderLeft = swing * (3f - 21f * cos);                 // back at left heel strike, forward at right
            pose.shoulderRight = swing * (3f + 21f * cos);
            pose.elbowLeft = 9f + swing * (9f + 8f * (1f - cos));
            pose.elbowRight = 9f + swing * (9f + 8f * (1f + cos));
            pose.chestTurn = 5f * swing * cos;
            return pose;
        }
    }

    /// <summary>The meshes, made once.</summary>
    public static class PedestrianBody
    {
        public struct Ring
        {
            public float t, rx, rz, cx, cz;

            public Ring(float along, float halfWidth, float halfDepth, float centreDepth = 0f, float centreSide = 0f)
            {
                t = along;
                rx = halfWidth;
                rz = halfDepth;
                cz = centreDepth;
                cx = centreSide;
            }
        }

        public const int Sides = 12;
        public const int HairStyles = 5;

        static Mesh s_Pelvis, s_Torso, s_Neck, s_Head, s_Eye, s_Nose, s_Thigh, s_Shank, s_UpperArm, s_Forearm, s_Hand, s_Shoe, s_Pack;
        static Mesh[] s_Hair;

        public static Mesh Pelvis { get { Ensure(); return s_Pelvis; } }
        public static Mesh Torso { get { Ensure(); return s_Torso; } }
        public static Mesh Neck { get { Ensure(); return s_Neck; } }
        public static Mesh Head { get { Ensure(); return s_Head; } }
        public static Mesh Eye { get { Ensure(); return s_Eye; } }
        public static Mesh Nose { get { Ensure(); return s_Nose; } }
        public static Mesh Thigh { get { Ensure(); return s_Thigh; } }
        public static Mesh Shank { get { Ensure(); return s_Shank; } }
        public static Mesh UpperArm { get { Ensure(); return s_UpperArm; } }
        public static Mesh Forearm { get { Ensure(); return s_Forearm; } }
        public static Mesh Hand { get { Ensure(); return s_Hand; } }
        public static Mesh Shoe { get { Ensure(); return s_Shoe; } }
        public static Mesh Pack { get { Ensure(); return s_Pack; } }
        public static Mesh Hair(int style) { Ensure(); return s_Hair[Mathf.Clamp(style, 0, HairStyles - 1)]; }

        public const float UpperArmMetres = 0.186f * 1.70f, ForearmMetres = 0.146f * 1.70f, HandMetres = 0.108f * 1.70f;
        public const float HipY = 0.530f * 1.70f, ShoulderY = 0.818f * 1.70f, ChinY = 0.870f * 1.70f, AnkleY = 0.039f * 1.70f;

        static void Ensure()
        {
            if (s_Pelvis != null) return;
            float hip = HipY;

            // Heights are metres above the ground of the standing 1.70 m figure; +Z is forward.
            s_Pelvis = Loft("person pelvis", new[]
            {
                new Ring(hip - 0.075f, 0.060f, 0.050f), new Ring(hip - 0.050f, 0.150f, 0.098f), new Ring(hip + 0.02f, 0.166f, 0.108f),
                new Ring(hip + 0.10f, 0.150f, 0.100f), new Ring(hip + 0.15f, 0.132f, 0.090f), new Ring(hip + 0.17f, 0.060f, 0.040f),
            }, false);
            s_Torso = Loft("person torso", new[]
            {
                new Ring(hip + 0.09f, 0.070f, 0.050f), new Ring(hip + 0.11f, 0.142f, 0.096f), new Ring(hip + 0.19f, 0.136f, 0.094f),
                new Ring(hip + 0.33f, 0.158f, 0.112f, 0.008f), new Ring(hip + 0.44f, 0.176f, 0.108f, 0.004f), new Ring(ShoulderY + 0.012f, 0.170f, 0.092f),
                new Ring(ShoulderY + 0.040f, 0.110f, 0.070f), new Ring(ShoulderY + 0.058f, 0.052f, 0.050f),
            }, false);
            s_Neck = Loft("person neck", new[]
            {
                new Ring(ShoulderY + 0.03f, 0.050f, 0.052f), new Ring(ChinY + 0.03f, 0.046f, 0.050f, 0.004f),
            }, false);

            float chin = ChinY, top = 1.70f;
            s_Head = Loft("person head", new[]
            {
                new Ring(chin - 0.004f, 0.022f, 0.026f, 0.030f), new Ring(chin + 0.012f, 0.048f, 0.060f, 0.016f), new Ring(chin + 0.045f, 0.064f, 0.080f, 0.006f),
                new Ring(chin + 0.095f, 0.073f, 0.092f), new Ring(chin + 0.140f, 0.075f, 0.096f, -0.002f), new Ring(chin + 0.180f, 0.068f, 0.090f, -0.004f),
                new Ring(top - 0.022f, 0.050f, 0.068f, -0.006f), new Ring(top - 0.002f, 0.020f, 0.028f, -0.006f),
            }, false);
            s_Eye = Ball("person eye", 0.0105f, 0.0125f, 0.006f);
            s_Nose = Ball("person nose", 0.011f, 0.019f, 0.013f);

            s_Hair = new Mesh[HairStyles];
            // 0 short: a cap over the top and the back of the head, off the face.
            s_Hair[0] = Loft("person hair short", new[]
            {
                new Ring(chin + 0.050f, 0.040f, 0.030f, -0.066f), new Ring(chin + 0.085f, 0.074f, 0.058f, -0.046f), new Ring(chin + 0.140f, 0.080f, 0.086f, -0.020f),
                new Ring(chin + 0.185f, 0.073f, 0.092f, -0.010f), new Ring(top - 0.012f, 0.054f, 0.072f, -0.008f), new Ring(top + 0.008f, 0.020f, 0.030f, -0.008f),
            }, false);
            // 1 long: the same cap carried down behind the shoulders.
            s_Hair[1] = Loft("person hair long", new[]
            {
                new Ring(ShoulderY - 0.10f, 0.050f, 0.016f, -0.098f), new Ring(ShoulderY - 0.04f, 0.088f, 0.030f, -0.092f), new Ring(chin + 0.020f, 0.086f, 0.046f, -0.066f),
                new Ring(chin + 0.085f, 0.080f, 0.062f, -0.046f), new Ring(chin + 0.140f, 0.082f, 0.088f, -0.020f), new Ring(chin + 0.185f, 0.074f, 0.093f, -0.010f),
                new Ring(top - 0.012f, 0.055f, 0.073f, -0.008f), new Ring(top + 0.009f, 0.020f, 0.030f, -0.008f),
            }, false);
            // 2 a bun: the short cap and a knot behind the crown.
            s_Hair[2] = Join("person hair bun", s_Hair[0], Ball("bun", 0.040f, 0.038f, 0.040f), new Vector3(0f, chin + 0.165f, -0.108f));
            // 3 cropped: a thin cap.
            s_Hair[3] = Loft("person hair cropped", new[]
            {
                new Ring(chin + 0.075f, 0.040f, 0.028f, -0.060f), new Ring(chin + 0.105f, 0.072f, 0.056f, -0.040f), new Ring(chin + 0.150f, 0.0775f, 0.088f, -0.014f),
                new Ring(chin + 0.185f, 0.070f, 0.090f, -0.008f), new Ring(top - 0.016f, 0.050f, 0.068f, -0.007f), new Ring(top + 0.003f, 0.018f, 0.026f, -0.007f),
            }, false);
            // 4 a knitted hat, low over the forehead (takes the shirt's or the bag's colour).
            s_Hair[4] = Loft("person hat", new[]
            {
                new Ring(chin + 0.118f, 0.050f, 0.060f, -0.004f), new Ring(chin + 0.126f, 0.081f, 0.101f, -0.004f), new Ring(chin + 0.165f, 0.080f, 0.100f, -0.005f),
                new Ring(top - 0.010f, 0.062f, 0.080f, -0.007f), new Ring(top + 0.016f, 0.026f, 0.034f, -0.008f),
            }, false);

            // Limbs hang from their joint at the origin.
            s_Thigh = Limb("person thigh", PedestrianGait.ThighMetres, 0.080f, 0.056f);
            s_Shank = Limb("person shank", PedestrianGait.ShankMetres, 0.055f, 0.037f);
            s_UpperArm = Limb("person upper arm", UpperArmMetres, 0.049f, 0.039f);
            s_Forearm = Limb("person forearm", ForearmMetres, 0.039f, 0.029f);
            s_Hand = Loft("person hand", new[]
            {
                new Ring(0.012f, 0.012f, 0.020f), new Ring(-0.010f, 0.020f, 0.034f), new Ring(-0.075f, 0.018f, 0.038f), new Ring(-0.140f, 0.012f, 0.026f), new Ring(-0.158f, 0.005f, 0.010f),
            }, false);

            // The shoe: origin at the ankle joint, sole AnkleY below it, a loft from heel to toe.
            float sole = -AnkleY;
            s_Shoe = Loft("person shoe", new[]
            {
                new Ring(-0.078f, 0.020f, 0.022f, sole + 0.040f), new Ring(-0.064f, 0.040f, 0.040f, sole + 0.041f), new Ring(-0.020f, 0.047f, 0.046f, sole + 0.046f),
                new Ring(0.060f, 0.050f, 0.036f, sole + 0.036f), new Ring(0.140f, 0.049f, 0.026f, sole + 0.026f), new Ring(0.180f, 0.036f, 0.020f, sole + 0.020f),
                new Ring(0.192f, 0.014f, 0.010f, sole + 0.016f),
            }, true);

            s_Pack = Loft("person backpack", new[]
            {
                new Ring(hip + 0.150f, 0.060f, 0.030f, -0.150f), new Ring(hip + 0.170f, 0.128f, 0.068f, -0.160f), new Ring(hip + 0.300f, 0.134f, 0.074f, -0.166f),
                new Ring(hip + 0.440f, 0.124f, 0.064f, -0.156f), new Ring(hip + 0.490f, 0.090f, 0.044f, -0.142f), new Ring(hip + 0.505f, 0.040f, 0.020f, -0.138f),
            }, false);
        }

        static Mesh Limb(string name, float length, float top, float bottom)
        {
            return Loft(name, new[]
            {
                new Ring(0.55f * top, 0.45f * top, 0.45f * top), new Ring(0.25f * top, 0.90f * top, 0.90f * top), new Ring(-0.10f * length, top, top),
                new Ring(-0.60f * length, 0.5f * (top + bottom), 0.5f * (top + bottom)), new Ring(-length, bottom, bottom),
                new Ring(-length - 0.5f * bottom, 0.5f * bottom, 0.5f * bottom),
            }, false);
        }

        static Mesh Ball(string name, float rx, float ry, float rz)
        {
            const int rings = 5;
            Ring[] r = new Ring[rings];
            for (int i = 0; i < rings; i++)
            {
                float a = Mathf.PI * (i + 0.5f) / rings - 0.5f * Mathf.PI;
                r[i] = new Ring(ry * Mathf.Sin(a), rx * Mathf.Cos(a), rz * Mathf.Cos(a));
            }

            return Loft(name, r, false);
        }

        /// <summary>
        /// A closed skin through a row of ellipses. Along Y (alongZ false): each ring is at height t, half-width
        /// rx across (X), half-depth rz fore and aft (Z), its centre at (cx, t, cz). Along Z (alongZ true): each
        /// ring is at z = t, half-width rx (X), half-height rz (Y), its centre at (cx, cz, t).
        /// </summary>
        public static Mesh Loft(string name, Ring[] rings, bool alongZ)
        {
            int n = rings.Length;
            Vector3[] vertices = new Vector3[n * Sides + 2];
            for (int j = 0; j < n; j++)
            {
                Ring ring = rings[j];
                for (int k = 0; k < Sides; k++)
                {
                    float a = 2f * Mathf.PI * k / Sides;
                    float x = ring.cx + ring.rx * Mathf.Cos(a), w = ring.cz + ring.rz * Mathf.Sin(a);
                    vertices[j * Sides + k] = alongZ ? new Vector3(x, w, ring.t) : new Vector3(x, ring.t, w);
                }
            }

            int first = n * Sides, last = first + 1;
            vertices[first] = alongZ ? new Vector3(rings[0].cx, rings[0].cz, rings[0].t) : new Vector3(rings[0].cx, rings[0].t, rings[0].cz);
            vertices[last] = alongZ ? new Vector3(rings[n - 1].cx, rings[n - 1].cz, rings[n - 1].t) : new Vector3(rings[n - 1].cx, rings[n - 1].t, rings[n - 1].cz);

            int[] triangles = new int[((n - 1) * Sides * 2 + 2 * Sides) * 3];
            int at = 0;
            for (int j = 0; j + 1 < n; j++)
            {
                for (int k = 0; k < Sides; k++)
                {
                    int a = j * Sides + k, b = j * Sides + (k + 1) % Sides, c = a + Sides, d = b + Sides;
                    triangles[at++] = a; triangles[at++] = c; triangles[at++] = b;
                    triangles[at++] = b; triangles[at++] = c; triangles[at++] = d;
                }
            }

            for (int k = 0; k < Sides; k++)
            {
                int a = k, b = (k + 1) % Sides;
                triangles[at++] = first; triangles[at++] = a; triangles[at++] = b;
                int c = (n - 1) * Sides + k, d = (n - 1) * Sides + (k + 1) % Sides;
                triangles[at++] = last; triangles[at++] = d; triangles[at++] = c;
            }

            Mesh mesh = new Mesh();
            mesh.name = name;
            mesh.hideFlags = HideFlags.HideAndDontSave;
            mesh.vertices = vertices;
            mesh.triangles = triangles;
            mesh.RecalculateNormals();

            // Which way round a ring goes depends on the axis and on whether t rises or falls: turn the skin
            // outwards when the normals came out pointing at the middle.
            Vector3[] normals = mesh.normals;
            Vector3 middle = mesh.bounds.center;
            float outward = 0f;
            for (int i = 0; i < first; i++) outward += Vector3.Dot(normals[i], vertices[i] - middle);
            if (outward < 0f)
            {
                for (int i = 0; i < triangles.Length; i += 3)
                {
                    int swap = triangles[i + 1];
                    triangles[i + 1] = triangles[i + 2];
                    triangles[i + 2] = swap;
                }

                mesh.triangles = triangles;
                mesh.RecalculateNormals();
            }

            mesh.RecalculateBounds();
            return mesh;
        }

        static Mesh Join(string name, Mesh a, Mesh b, Vector3 bOffset)
        {
            CombineInstance[] parts = new CombineInstance[2];
            parts[0].mesh = a;
            parts[0].transform = Matrix4x4.identity;
            parts[1].mesh = b;
            parts[1].transform = Matrix4x4.Translate(bOffset);
            Mesh mesh = new Mesh();
            mesh.name = name;
            mesh.hideFlags = HideFlags.HideAndDontSave;
            mesh.CombineMeshes(parts, true, true);
            return mesh;
        }
    }
}
