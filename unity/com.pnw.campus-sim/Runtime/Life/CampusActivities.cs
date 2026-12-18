// SPDX-License-Identifier: Apache-2.0
//
// People who stop: who sits on which bench or table seat, and which groups stand talking outside which door, at
// every moment of the campus clock. PNW > Build Campus Scene writes the seats (CampusLifeSpots, on "CampusLife")
// from the props layer's benches and tables; Pedestrians (Pedestrians.cs) brings people out of the nearest door to
// a seat that is taken, sits them down, and sends them off to another building when it is free again; groups come
// out of a door, stand by it, and leave together.
//
// THE SCHEDULE is a function of the clock alone: the day is cut into slots of SlotSeconds of campus time; in each
// slot a seat is taken, or a door has a group of 2 or 3, when a hash of (seat or door, slot) is below a chance that
// follows how busy the campus is at that hour (Busy: nobody from 22:00 to 07:00, most from 10:00 to 14:00) times
// the crowd setting. The same slot always has the same people sitting in the same seats.
//
// HOW MANY: the environment parameter campus_crowd (0: nobody stops, 1: as here, up to 3) when Python sends it;
// otherwise 1 while decoration is on, else 0 (a training run sees only walkers, as before).
//
// Seat places are where the props generator (tools/unity_look/props.py) puts its seats: "typical, not measured".
// The busy-ness profile and the chances are CHOSEN. Simulation only: nothing about PNW's real timetable.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>One seat: where a person's hips go, which way they face, how high the seat's top is.</summary>
    [Serializable]
    public struct CampusSeat
    {
        /// <summary>The point under the hips, on the ground (Unity).</summary>
        public Vector3 at;
        /// <summary>Which way a sitter faces, Unity yaw degrees (0 north, 90 east).</summary>
        public float yaw;
        /// <summary>The seat's top, Unity Y.</summary>
        public float seatY;
        /// <summary>Seats of one bench or table share a place.</summary>
        public int place;
        public string furniture;
    }

    public static class CampusActivities
    {
        public const string CrowdParameter = "campus_crowd";
        /// <summary>Campus seconds per slot of the schedule.</summary>
        public const double SlotSeconds = 480.0;
        /// <summary>Chance a seat is taken in a slot at the busiest hour, crowd 1.</summary>
        public const float SeatChance = 0.30f;
        /// <summary>Chance a door has a group outside it in a slot at the busiest hour, crowd 1.</summary>
        public const float DoorGroupChance = 0.10f;
        public const uint Seed = 20261218u;

        /// <summary>How busy the campus is at a clock hour, 0 to 1 (chosen: a weekday of the fall term).</summary>
        public static float Busy(float hour)
        {
            hour = Mathf.Repeat(hour, 24f);
            if (hour < 7f || hour >= 22.5f) return 0f;
            if (hour < 9f) return Mathf.Lerp(0.1f, 0.65f, (hour - 7f) / 2f);
            if (hour < 10f) return Mathf.Lerp(0.65f, 1f, hour - 9f);
            if (hour < 14f) return 1f;
            if (hour < 17f) return Mathf.Lerp(1f, 0.6f, (hour - 14f) / 3f);
            if (hour < 20f) return Mathf.Lerp(0.6f, 0.3f, (hour - 17f) / 3f);
            return Mathf.Lerp(0.3f, 0f, (hour - 20f) / 2.5f);
        }

        /// <summary>campus_crowd when sent (0 to 3), else 1 while decoration is on, else 0.</summary>
        public static float DecideCrowd(bool decorOn, float sent)
        {
            if (!float.IsNaN(sent)) return Mathf.Clamp(sent, 0f, 3f);
            return decorOn ? 1f : 0f;
        }

        /// <summary>The slot a clock time (seconds since midnight of the first day) falls in.</summary>
        public static long Slot(double totalClockSeconds)
        {
            return (long)Math.Floor(totalClockSeconds / SlotSeconds);
        }

        /// <summary>The hour of the day at the middle of a slot.</summary>
        public static float HourOfSlot(long slot)
        {
            double s = (slot + 0.5) * SlotSeconds;
            s %= 86400.0;
            if (s < 0.0) s += 86400.0;
            return (float)(s / 3600.0);
        }

        /// <summary>Whether a seat is taken in a slot.</summary>
        public static bool SeatTaken(int seat, long slot, float crowd)
        {
            float chance = SeatChance * Busy(HourOfSlot(slot)) * crowd;
            return chance > 0f && CampusLife.Hash01(Seed, (uint)seat, (uint)slot) < chance;
        }

        /// <summary>How many stand outside a door in a slot: 0, 2 or 3.</summary>
        public static int DoorGroup(int portal, long slot, float crowd)
        {
            float chance = DoorGroupChance * Busy(HourOfSlot(slot)) * crowd;
            if (!(chance > 0f) || CampusLife.Hash01(Seed + 1u, (uint)portal, (uint)slot) >= chance) return 0;
            return CampusLife.Hash01(Seed + 2u, (uint)portal, (uint)slot) < 0.6f ? 2 : 3;
        }

        /// <summary>
        /// The seats of one piece of furniture of the props layer, from its kind, place (campus e, n, ground u) and
        /// yaw (degrees anticlockwise from east, the props layer's local +x). Local frame as in tools/unity_look/props.py:
        /// x forward along the long side, y left, z up. Empty for a kind without seats.
        /// </summary>
        public static void SeatsOf(string kind, float e, float n, float u, float yawDegrees, int place, List<CampusSeat> into)
        {
            switch (kind)
            {
                case "bench":           // back on the -y side: three sit facing +y
                    for (int k = -1; k <= 1; k++) Add(into, kind, e, n, u, yawDegrees, place, 0.50f * k, -0.06f, 90f, 0.45f);
                    break;
                case "slab_bench":      // backless: two facing +y at the ends, one facing -y in the middle
                    Add(into, kind, e, n, u, yawDegrees, place, -0.42f, 0.08f, 90f, 0.45f);
                    Add(into, kind, e, n, u, yawDegrees, place, 0.42f, 0.08f, 90f, 0.45f);
                    Add(into, kind, e, n, u, yawDegrees, place, 0f, -0.08f, -90f, 0.45f);
                    break;
                case "round_table":     // four seats 0.80 m from the centre, facing it
                    for (int k = 0; k < 4; k++)
                    {
                        float a = 90f * k;
                        Add(into, kind, e, n, u, yawDegrees, place, 0.84f * Mathf.Cos(a * Mathf.Deg2Rad), 0.84f * Mathf.Sin(a * Mathf.Deg2Rad), a + 180f, 0.465f);
                    }

                    break;
                case "picnic_table":    // benches at y = +-0.62, two a side, facing the table
                    for (int k = -1; k <= 1; k += 2)
                    {
                        Add(into, kind, e, n, u, yawDegrees, place, 0.45f * k, -0.66f, 90f, 0.46f);
                        Add(into, kind, e, n, u, yawDegrees, place, 0.45f * k, 0.66f, -90f, 0.46f);
                    }

                    break;
            }
        }

        static void Add(List<CampusSeat> into, string kind, float e, float n, float u, float yawDegrees, int place, float x, float y, float facingLocalDegrees, float seatHeight)
        {
            float a = yawDegrees * Mathf.Deg2Rad;
            float c = Mathf.Cos(a), s = Mathf.Sin(a);
            float pe = e + c * x - s * y, pn = n + s * x + c * y;
            // Campus bearing anticlockwise from east -> Unity yaw clockwise from north.
            float facing = yawDegrees + facingLocalDegrees;
            CampusSeat seat = new CampusSeat();
            seat.at = CampusFrame.ToUnity(pe, pn, u);
            seat.yaw = Mathf.Repeat(90f - facing, 360f);
            seat.seatY = u + seatHeight;
            seat.place = place;
            seat.furniture = kind;
            into.Add(seat);
        }

        /// <summary>Unity yaw (degrees, 0 north, 90 east) of a flat direction.</summary>
        public static float YawOf(Vector3 direction)
        {
            return Mathf.Atan2(direction.x, direction.z) * Mathf.Rad2Deg;
        }
    }
}
