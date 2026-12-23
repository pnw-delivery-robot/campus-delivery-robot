// SPDX-License-Identifier: Apache-2.0
//
// The rhythm of a teaching day on the campus, as functions of the clock alone (CampusClock): when classes start and
// end, how many people walk between buildings at each class change, how many walk about in between, and how busy
// classrooms, the library, dining and offices are. Pedestrians (outside), CampusInteriorLife (inside, when the private
// interiors layer is loaded) and nothing else read it.
//
// THE DAY (a weekday by default; CampusClock's "weekend" or the environment parameter campus_weekend = 1 makes it a
// Saturday-like day without classes):
//   * classes start on the hour and on the half hour, from 08:00 to 20:30, and last 50 minutes, so a class that
//     starts at 10:00 ends at 10:50 and one that starts at 10:30 ends at 11:20;
//   * a CLASS CHANGE is the ten minutes from one class's end to the next start (10:50 to 11:00): people come out of
//     building doors in its first six minutes and walk to another building's door, going in before the start;
//   * how many: Starts(hour) is the share of the day's busiest start that starts at that time (most from 10:00 to
//     13:00, fewer early and late, a few evening classes until 20:30, none after); a half-hour start is half an
//     hour's. Out of doors come those whose class ended (Starts 50 minutes before), into doors go those whose class
//     starts; the smaller of the two walk from building to building, the rest leave the campus (morning: arrive)
//     through a far end of the walkway graph (a car park, a street);
//   * in between, a few people walk about (Ambient): quiet during class, busiest over lunch, thin after 18:00,
//     nearly nobody at night.
//
// EVERY NUMBER HERE IS CHOSEN to look like a campus day; none is PNW's timetable or a count of its people
// (docs/unity/life.md, "The day's rhythm"). Simulation only.

using UnityEngine;

namespace Pnw.CampusSim
{
    public static class CampusRhythm
    {
        public const string WeekendParameter = "campus_weekend";

        /// <summary>Classes start every half hour.</summary>
        public const double StartEverySeconds = 1800.0;
        /// <summary>A class lasts 50 minutes: it ends ten minutes before a start.</summary>
        public const double ClassSeconds = 3000.0;
        /// <summary>From a class's end to the next start.</summary>
        public const double ChangeSeconds = 600.0;
        /// <summary>People come out of the doors over the first six minutes of a change.</summary>
        public const double OutSeconds = 360.0;
        /// <summary>The first and the last start of the day, clock hours.</summary>
        public const float FirstStart = 8f, LastStart = 20.5f;
        /// <summary>A start on the half hour has this share of an hour's.</summary>
        public const float HalfHourShare = 0.5f;
        /// <summary>Walkers about between changes, against their number in a change: "quiet during class".</summary>
        public const float InClassQuiet = 0.55f;

        /// <summary>Share of the busiest start's classes that start at this clock hour (a start time: 8.0, 8.5, ...).</summary>
        public static float Starts(float startHour, bool weekend)
        {
            if (weekend) return 0f;
            float h = Mathf.Round(startHour * 2f) / 2f;
            if (h < FirstStart - 0.01f || h > LastStart + 0.01f) return 0f;
            float share;
            if (h < 9f) share = Mathf.Lerp(0.55f, 0.8f, h - 8f);
            else if (h < 10f) share = Mathf.Lerp(0.8f, 1f, h - 9f);
            else if (h <= 13f) share = 1f;
            else if (h < 16f) share = Mathf.Lerp(1f, 0.55f, (h - 13f) / 3f);
            else if (h < 18f) share = Mathf.Lerp(0.55f, 0.3f, (h - 16f) / 2f);
            else share = Mathf.Lerp(0.3f, 0.12f, (h - 18f) / 2.5f);
            bool onTheHour = Mathf.Abs(h - Mathf.Floor(h)) < 0.01f;
            return onTheHour ? share : HalfHourShare * share;
        }

        /// <summary>The start a time of day leads up to: the next half-hour mark at or after it, seconds of the day.</summary>
        public static double NextStart(double secondsOfDay)
        {
            return System.Math.Ceiling(secondsOfDay / StartEverySeconds - 1e-9) * StartEverySeconds;
        }

        /// <summary>
        /// Whether a time of day is in a class change, and if so: the start it leads to (seconds of the day, may be
        /// 86400) and the seconds since the classes before it ended.
        /// </summary>
        public static bool InChange(double secondsOfDay, out double start, out double sinceEnd)
        {
            start = NextStart(secondsOfDay);
            sinceEnd = secondsOfDay - (start - ChangeSeconds);
            if (start - secondsOfDay < 1e-6) sinceEnd = ChangeSeconds;   // exactly at the start: the change is over
            return sinceEnd >= 0.0 && sinceEnd < ChangeSeconds;
        }

        /// <summary>Share of the busiest change coming out of doors at the change before `startSeconds` (whose
        /// classes started 50 minutes earlier, i.e. one start before).</summary>
        public static float Out(double startSeconds, bool weekend)
        {
            return Starts((float)((startSeconds - ChangeSeconds - ClassSeconds) / 3600.0), weekend);
        }

        /// <summary>Share of the busiest change going in at the start `startSeconds`.</summary>
        public static float In(double startSeconds, bool weekend)
        {
            return Starts((float)(startSeconds / 3600.0), weekend);
        }

        /// <summary>
        /// How many of a change of `people` (its size at the busiest start) should have come out of doors
        /// `sinceEnd` seconds after the classes ended: most early, all by OutSeconds.
        /// </summary>
        public static int Due(int people, double sinceEnd)
        {
            if (people <= 0 || sinceEnd < 0.0) return 0;
            if (sinceEnd >= OutSeconds) return people;
            double x = sinceEnd / OutSeconds;
            return Mathf.Min(people, 1 + (int)(people * (1.0 - (1.0 - x) * (1.0 - x))));
        }

        /// <summary>Walkers about at this hour against the inspector's count (0 to 1.2): quiet during class, most over
        /// lunch, thin after 18:00, nearly none at night. The class changes come on top.</summary>
        public static float Ambient(double secondsOfDay, bool weekend)
        {
            float h = (float)(secondsOfDay / 3600.0) % 24f;
            float a;
            if (h < 6f) a = 0.08f;
            else if (h < 7f) a = Mathf.Lerp(0.08f, 0.25f, h - 6f);
            else if (h < 8f) a = Mathf.Lerp(0.25f, 0.8f, h - 7f);
            else if (h < 11f) a = 0.8f;
            else if (h < 11.5f) a = Mathf.Lerp(0.8f, 1.2f, (h - 11f) * 2f);
            else if (h < 13.5f) a = 1.2f;
            else if (h < 14f) a = Mathf.Lerp(1.2f, 0.8f, (h - 13.5f) * 2f);
            else if (h < 17f) a = 0.8f;
            else if (h < 18f) a = Mathf.Lerp(0.8f, 0.45f, h - 17f);
            else if (h < 21f) a = Mathf.Lerp(0.45f, 0.25f, (h - 18f) / 3f);
            else if (h < 23f) a = Mathf.Lerp(0.25f, 0.08f, (h - 21f) / 2f);
            else a = 0.08f;
            if (weekend) return 0.35f * a;
            double start, sinceEnd;
            bool change = InChange(secondsOfDay, out start, out sinceEnd);
            bool teaching = h >= FirstStart && h < LastStart + 1f;
            return teaching && !change ? InClassQuiet * a : a;
        }

        /// <summary>Walkers about now for an inspector count: at least one while anyone is about.</summary>
        public static int AmbientCount(int count, double secondsOfDay, bool weekend)
        {
            if (count <= 0) return 0;
            return Mathf.Max(1, Mathf.RoundToInt(count * Ambient(secondsOfDay, weekend)));
        }

        /// <summary>Share of classrooms in use at this time (0 to 1).</summary>
        public static float InClass(double secondsOfDay, bool weekend)
        {
            if (weekend) return 0f;
            double latest = System.Math.Floor(secondsOfDay / StartEverySeconds) * StartEverySeconds;
            float share = 0f;
            for (int back = 0; back < 2; back++)
            {
                double s = latest - back * StartEverySeconds;
                if (secondsOfDay < s + ClassSeconds) share += Starts((float)(s / 3600.0), false);
            }

            return Mathf.Clamp01(share / (1f + HalfHourShare) * 1.4f);
        }

        /// <summary>Share of library seats taken (0 to 1): open 07:30 to 22:00, fullest in the afternoon.</summary>
        public static float Library(float hour, bool weekend)
        {
            hour = Mathf.Repeat(hour, 24f);
            if (hour < 7.5f || hour >= 22f) return 0f;
            float s = hour < 10f ? Mathf.Lerp(0.15f, 0.45f, (hour - 7.5f) / 2.5f)
                : hour < 17f ? Mathf.Lerp(0.45f, 0.6f, (hour - 10f) / 7f)
                : Mathf.Lerp(0.6f, 0.2f, (hour - 17f) / 5f);
            return weekend ? 0.4f * s : s;
        }

        /// <summary>Share of dining seats taken (0 to 1): breakfast, a full lunch at noon, an early supper.</summary>
        public static float Dining(float hour, bool weekend)
        {
            hour = Mathf.Repeat(hour, 24f);
            float s = 0f;
            if (hour >= 7.5f && hour < 10f) s = 0.15f;
            else if (hour >= 10.75f && hour < 11.5f) s = Mathf.Lerp(0.2f, 0.75f, (hour - 10.75f) / 0.75f);
            else if (hour >= 11.5f && hour < 13.25f) s = 0.75f;
            else if (hour >= 13.25f && hour < 14f) s = Mathf.Lerp(0.75f, 0.15f, (hour - 13.25f) / 0.75f);
            else if (hour >= 14f && hour < 16.5f) s = 0.1f;
            else if (hour >= 16.5f && hour < 19f) s = 0.3f;
            return weekend ? 0.3f * s : s;
        }

        /// <summary>Share of office seats taken (0 to 1): office hours.</summary>
        public static float Office(float hour, bool weekend)
        {
            hour = Mathf.Repeat(hour, 24f);
            if (weekend || hour < 7.5f || hour >= 18.5f) return 0f;
            if (hour < 9f) return Mathf.Lerp(0.15f, 0.5f, (hour - 7.5f) / 1.5f);
            if (hour < 12f || (hour >= 13f && hour < 16.5f)) return 0.5f;
            if (hour < 13f) return 0.3f;
            return Mathf.Lerp(0.5f, 0.05f, (hour - 16.5f) / 2f);
        }

        /// <summary>Whether a building's lights are on everywhere (a day of work): 06:30 to 18:30 on a weekday,
        /// 08:00 to 17:00 at a weekend. Outside it only stairs, corridors and rooms in use are lit.</summary>
        public static bool DayLights(float hour, bool weekend)
        {
            hour = Mathf.Repeat(hour, 24f);
            return weekend ? hour >= 8f && hour < 17f : hour >= 6.5f && hour < 18.5f;
        }
    }
}
