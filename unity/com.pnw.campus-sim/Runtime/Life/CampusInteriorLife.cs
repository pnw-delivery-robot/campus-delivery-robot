// SPDX-License-Identifier: Apache-2.0
//
// Life inside the buildings, only when the optional private interiors layer is loaded (docs/unity/layers.md,
// "Interiors"): a few people sitting or standing in rooms, and the ceiling lights switched with the day. PNW > Build
// Campus Scene (Editor/CampusInteriorsBuilder.cs, BuildLife, step 11) finds the seats in the layer's furniture, groups
// them into rooms, gives each room a use from what the layer's manifest says its building has (teaching, library,
// dining, offices; read in code from the manifest, nothing about rooms is in this repository), and splits every
// storey's ceiling lights into groups: over stairs, a chosen share of the rest as corridor lights, over each room, and
// the rest. This component then follows the clock (CampusClock, CampusRhythm):
//   * people: a classroom is in use for a class with a chance that follows how many classes start at that time;
//     while it is, most of its seats are taken and someone stands at the front; the library fills through the day,
//     dining at noon, offices in office hours. At most maxPeople in all and perRoom in a room, ground floors first.
//     Figures are the people's bodies (PedestrianFigure), pooled, seated or standing, casting no shadow;
//   * lights: stairs and corridor lights always on; the rest on through the working day (CampusRhythm.DayLights),
//     and after it only over rooms in use. A group switches by swapping its renderer's material (on: the glowing
//     light, off: an unlit panel).
// Decoration (CampusLife.DecorOn): off in training; then nothing moves and every light stays as saved (on).
// Every use and number is CHOSEN; nothing here is how PNW's rooms are used. Simulation only.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>What a room of seats is used for (from its building's rooms in the interiors manifest and its seats).</summary>
    public enum InteriorUse
    {
        Teaching = 0,
        Library = 1,
        Dining = 2,
        Office = 3,
        Lounge = 4,
    }

    public enum InteriorLightMode
    {
        /// <summary>Stairs and corridors: on day and night.</summary>
        Always = 0,
        /// <summary>Over a room: on through the working day and while the room is in use.</summary>
        Room = 1,
        /// <summary>The rest: on through the working day.</summary>
        General = 2,
    }

    /// <summary>Where one person sits (seatY: the seat's top) or stands (seatY NaN), on the floor at `at`.</summary>
    [Serializable]
    public struct InteriorSpot
    {
        public Vector3 at;
        /// <summary>Unity yaw, degrees (0 north, 90 east).</summary>
        public float yaw;
        public float seatY;
        public int room;
    }

    [Serializable]
    public struct InteriorRoom
    {
        public InteriorUse use;
        public int firstSpot;
        public int spotCount;
        public int storey;
        public string buildingId;
    }

    [Serializable]
    public struct InteriorLightGroup
    {
        public Renderer renderer;
        public InteriorLightMode mode;
        /// <summary>The room it hangs over (Room mode), else -1.</summary>
        public int room;
    }

    [AddComponentMenu("PNW Campus Sim/Campus Interior Life")]
    [DisallowMultipleComponent]
    public sealed class CampusInteriorLife : MonoBehaviour
    {
        public const string ObjectName = "CampusInteriorLife";
        public const uint Seed = 20261219u;
        /// <summary>Seconds of the clock per slot of the library, dining, office and lounge schedules.</summary>
        public const double SlotSeconds = 900.0;
        /// <summary>Share of a classroom's seats taken while a class is on (chosen).</summary>
        public const float ClassFill = 0.7f;
        /// <summary>Chance a classroom has a class when the busiest number of classes run (chosen).</summary>
        public const float RoomInUseAtPeak = 0.6f;

        [SerializeField] InteriorSpot[] spots = new InteriorSpot[0];
        [SerializeField] InteriorRoom[] rooms = new InteriorRoom[0];
        [SerializeField] InteriorLightGroup[] lights = new InteriorLightGroup[0];
        [SerializeField] Material lightOn;
        [SerializeField] Material lightOff;
        [Tooltip("At most this many people inside, in all.")]
        [SerializeField] int maxPeople = 40;
        [Tooltip("At most this many in one room.")]
        [SerializeField] int perRoom = 10;
        [Tooltip("At most this many people put down or taken away per second (spreads the cost).")]
        [SerializeField] int changesPerUpdate = 6;

        bool m_Running;
        float m_NextUpdate;
        PedestrianFigure[] m_At = new PedestrianFigure[0];
        bool[] m_Hidden = new bool[0];
        bool[] m_Wanted = new bool[0];
        bool[] m_RoomInUse = new bool[0];
        bool[] m_LightOn = new bool[0];
        int[] m_RoomOrder = new int[0];
        readonly List<PedestrianFigure> m_Pool = new List<PedestrianFigure>();
        System.Random m_Random;
        int m_Made;
        double m_LastDay = double.NaN;

        public int SpotCount { get { return spots == null ? 0 : spots.Length; } }
        public int RoomCount { get { return rooms == null ? 0 : rooms.Length; } }
        public int LightGroupCount { get { return lights == null ? 0 : lights.Length; } }
        public InteriorSpot Spot(int i) { return spots[i]; }
        public InteriorRoom Room(int i) { return rooms[i]; }
        public InteriorLightGroup LightGroup(int i) { return lights[i]; }
        public Material LightOnMaterial { get { return lightOn; } }
        public Material LightOffMaterial { get { return lightOff; } }
        public int MaxPeople { get { return maxPeople; } }
        public int PerRoom { get { return perRoom; } }
        public bool Running { get { return m_Running; } }

        /// <summary>Whether someone is at a spot now.</summary>
        public bool Taken(int spot) { return spot >= 0 && spot < m_At.Length && m_At[spot] != null; }

        /// <summary>People inside now (seated, standing).</summary>
        public void CountPeople(out int seated, out int standing)
        {
            seated = standing = 0;
            for (int i = 0; i < m_At.Length; i++)
            {
                if (m_At[i] == null) continue;
                if (float.IsNaN(spots[i].seatY)) standing++;
                else seated++;
            }
        }

        /// <summary>Light groups lit now, of all.</summary>
        public int LightsOn
        {
            get
            {
                int n = 0;
                for (int i = 0; i < LightGroupCount; i++)
                {
                    Renderer r = lights[i].renderer;
                    if (r != null && r.sharedMaterial == lightOn) n++;
                }

                return n;
            }
        }

        /// <summary>Called by PNW &gt; Build Campus Scene.</summary>
        public void Configure(InteriorSpot[] allSpots, InteriorRoom[] allRooms, InteriorLightGroup[] groups, Material on, Material off)
        {
            spots = allSpots ?? new InteriorSpot[0];
            rooms = allRooms ?? new InteriorRoom[0];
            lights = groups ?? new InteriorLightGroup[0];
            lightOn = on;
            lightOff = off;
        }

        void Start()
        {
            m_Running = CampusLife.DecorOn;
            if (!m_Running)
            {
                enabled = false;
                return;
            }

            m_At = new PedestrianFigure[SpotCount];
            m_Hidden = new bool[SpotCount];
            m_Wanted = new bool[SpotCount];
            m_RoomInUse = new bool[RoomCount];
            m_LightOn = new bool[LightGroupCount];
            for (int i = 0; i < m_LightOn.Length; i++) m_LightOn[i] = lights[i].renderer != null && lights[i].renderer.sharedMaterial == lightOn;

            // Ground floors first (seen through the windows), then the order of a hash.
            m_RoomOrder = new int[RoomCount];
            for (int i = 0; i < m_RoomOrder.Length; i++) m_RoomOrder[i] = i;
            Array.Sort(m_RoomOrder, (a, b) =>
            {
                int byStorey = Mathf.Abs(rooms[a].storey).CompareTo(Mathf.Abs(rooms[b].storey));
                return byStorey != 0 ? byStorey : CampusLife.Hash(Seed, (uint)a, 7u).CompareTo(CampusLife.Hash(Seed, (uint)b, 7u));
            });
            m_Random = new System.Random(unchecked((int)Seed));
            Refresh(true);
        }

        void Update()
        {
            HideWithTheirRoom();
            if (Time.time < m_NextUpdate) return;
            m_NextUpdate = Time.time + 1f;
            // A clock put to another time (more than ten minutes on at once) is followed at once, not a few a second.
            double day;
            float scale;
            bool jumped = CampusClock.TryGetSecondsOfDay(out day, out scale) && !double.IsNaN(m_LastDay)
                && Math.Abs(day - m_LastDay) > 600.0 + 2.0 * scale;
            Refresh(jumped);
        }

        /// <summary>Brings people and lights to what the clock says now (all at once, or a few changes).</summary>
        public void Refresh(bool all)
        {
            double day;
            float scale;
            if (!CampusClock.TryGetSecondsOfDay(out day, out scale)) return;
            m_LastDay = day;
            bool weekend = CampusClock.WeekendNow;
            float hour = (float)(day / 3600.0);
            double total;
            CampusClock.TryGetTotalSeconds(out total);

            for (int r = 0; r < RoomCount; r++) m_RoomInUse[r] = RoomInUse(rooms[r].use, r, day, weekend);

            // Who is wanted where: in room order, up to perRoom a room and maxPeople in all.
            for (int i = 0; i < m_Wanted.Length; i++) m_Wanted[i] = false;
            int people = 0;
            for (int o = 0; o < m_RoomOrder.Length && people < maxPeople; o++)
            {
                int r = m_RoomOrder[o];
                if (!m_RoomInUse[r]) continue;
                InteriorRoom room = rooms[r];
                float share = SeatShare(room.use, day, weekend);
                long slot = room.use == InteriorUse.Teaching ? (long)Math.Floor(total / CampusRhythm.StartEverySeconds) : (long)Math.Floor(total / SlotSeconds);
                int inRoom = 0;
                for (int k = 0; k < room.spotCount && inRoom < perRoom && people < maxPeople; k++)
                {
                    int s = room.firstSpot + k;
                    bool standing = float.IsNaN(spots[s].seatY);
                    bool wanted = standing ? room.use == InteriorUse.Teaching : CampusLife.Hash01(Seed + 1u, (uint)s, (uint)slot) < share;
                    if (!wanted) continue;
                    m_Wanted[s] = true;
                    inRoom++;
                    people++;
                }
            }

            int changes = all ? int.MaxValue : changesPerUpdate;
            for (int s = 0; s < m_At.Length && changes > 0; s++)
            {
                if (m_Wanted[s] == (m_At[s] != null)) continue;
                if (m_Wanted[s]) PutDown(s);
                else TakeAway(s);
                changes--;
            }

            bool dayLights = CampusRhythm.DayLights(hour, weekend);
            for (int g = 0; g < LightGroupCount; g++)
            {
                InteriorLightGroup group = lights[g];
                bool on = LightWanted(group.mode, dayLights, group.room >= 0 && group.room < m_RoomInUse.Length && m_RoomInUse[group.room]);
                if (on == m_LightOn[g] || group.renderer == null) continue;
                m_LightOn[g] = on;
                Material[] materials = group.renderer.sharedMaterials;
                for (int m = 0; m < materials.Length; m++) materials[m] = on ? lightOn : lightOff;
                group.renderer.sharedMaterials = materials;
            }
        }

        /// <summary>Whether a light group is on: stairs and corridors always; the rest by day; a room's also while in use.</summary>
        public static bool LightWanted(InteriorLightMode mode, bool dayLights, bool roomInUse)
        {
            switch (mode)
            {
                case InteriorLightMode.Always: return true;
                case InteriorLightMode.Room: return dayLights || roomInUse;
                default: return dayLights;
            }
        }

        /// <summary>Whether a room is in use at this time: a classroom for a class (a hash of the room and the
        /// class's start against how many classes start then), the rest while their kind of place is open.</summary>
        public static bool RoomInUse(InteriorUse use, int room, double secondsOfDay, bool weekend)
        {
            float hour = (float)(secondsOfDay / 3600.0);
            switch (use)
            {
                case InteriorUse.Teaching:
                    double latest = Math.Floor(secondsOfDay / CampusRhythm.StartEverySeconds) * CampusRhythm.StartEverySeconds;
                    for (int back = 0; back < 2; back++)
                    {
                        double start = latest - back * CampusRhythm.StartEverySeconds;
                        if (start < 0.0 || secondsOfDay >= start + CampusRhythm.ClassSeconds) continue;
                        float chance = RoomInUseAtPeak * CampusRhythm.Starts((float)(start / 3600.0), weekend);
                        if (CampusLife.Hash01(Seed + 2u, (uint)room, (uint)(start / 60.0)) < chance) return true;
                    }

                    return false;
                case InteriorUse.Library: return CampusRhythm.Library(hour, weekend) > 0f;
                case InteriorUse.Dining: return CampusRhythm.Dining(hour, weekend) > 0.05f;
                case InteriorUse.Office: return CampusRhythm.Office(hour, weekend) > 0f;
                default: return CampusActivities.Busy(hour) * (weekend ? 0.35f : 1f) > 0.2f;
            }
        }

        /// <summary>Share of a room's seats taken while it is in use.</summary>
        public static float SeatShare(InteriorUse use, double secondsOfDay, bool weekend)
        {
            float hour = (float)(secondsOfDay / 3600.0);
            switch (use)
            {
                case InteriorUse.Teaching: return ClassFill;
                case InteriorUse.Library: return 0.8f * CampusRhythm.Library(hour, weekend);
                case InteriorUse.Dining: return CampusRhythm.Dining(hour, weekend);
                case InteriorUse.Office: return CampusRhythm.Office(hour, weekend);
                default: return 0.3f * CampusActivities.Busy(hour);
            }
        }

        void PutDown(int s)
        {
            PedestrianFigure person;
            if (m_Pool.Count > 0)
            {
                person = m_Pool[m_Pool.Count - 1];
                m_Pool.RemoveAt(m_Pool.Count - 1);
                person.gameObject.SetActive(true);
            }
            else
            {
                PedestrianLook look = PedestrianLook.Random(m_Random);
                look.backpack = false;
                person = PedestrianFigure.Create(transform, "Inside " + (++m_Made), spots[s].at, spots[s].yaw, look, 1.2f, -1, m_Random.Next(), null);
                person.SetCastShadows(false);
            }

            person.StayNow(spots[s].at, spots[s].yaw, spots[s].seatY, true);
            m_At[s] = person;
            m_Hidden[s] = !Drawn(s);
            if (m_Hidden[s]) person.SetDrawn(false);
        }

        /// <summary>Whether the room of a spot is drawn now (CampusInteriorCulling: near a camera).</summary>
        bool Drawn(int s)
        {
            int r = spots[s].room;
            return r < 0 || r >= RoomCount || CampusInteriorCulling.IsShown(rooms[r].buildingId, rooms[r].storey);
        }

        /// <summary>People inside are drawn with their room's storey and hidden with it (renderers only).</summary>
        void HideWithTheirRoom()
        {
            for (int s = 0; s < m_At.Length; s++)
            {
                if (m_At[s] == null) continue;
                bool hide = !Drawn(s);
                if (hide == m_Hidden[s]) continue;
                m_Hidden[s] = hide;
                m_At[s].SetDrawn(!hide);
            }
        }

        void TakeAway(int s)
        {
            PedestrianFigure person = m_At[s];
            m_At[s] = null;
            if (person == null) return;
            if (m_Hidden[s]) person.SetDrawn(true);
            m_Hidden[s] = false;
            person.EndStay();
            person.gameObject.SetActive(false);
            m_Pool.Add(person);
        }
    }
}
