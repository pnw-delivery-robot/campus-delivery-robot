// SPDX-License-Identifier: Apache-2.0
//
// The campus's clock: the time of day in the simulation. It starts at startHour when Play begins and runs with
// simulation time (Time.timeAsDouble x timeScale), so the same step is always the same time of day. The bell
// (LandmarkMotion) rings on its full hours, and classes start on the hour and the half hour (CampusRhythm).
// PNW > Build Campus Scene puts one on the "CampusLife" object, set to 09:49:00: a class change begins a minute after
// Play starts and the bell rings eleven minutes in (B rings it at once). Without a clock in the scene the bell only rings on demand and people
// walk as before.
//
// The day is a weekday unless "weekend" is ticked or Python sends campus_weekend = 1 (CampusRhythm: no classes).
// Python may set it: environment parameter clock_start_hour (hours, 0 to 24), read at every Academy reset.
// Simulation only: nothing here says when PNW's classes change or when its bell rings.

using System.Globalization;
using Unity.MLAgents;
using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Campus Clock")]
    [DisallowMultipleComponent]
    public sealed class CampusClock : MonoBehaviour
    {
        public const string StartHourParameter = "clock_start_hour";
        public const double DaySeconds = 86400.0;

        [Tooltip("Time of day when Play begins, in hours (9.8167 = 09:49:00).")]
        [Range(0f, 24f)]
        [SerializeField] float startHour = 9.8167f;
        [Tooltip("Seconds of campus time per second of simulation.")]
        [SerializeField] float timeScale = 1f;
        [Tooltip("A day without classes (CampusRhythm). Off: a weekday of the fall term.")]
        [SerializeField] bool weekend;

        static CampusClock s_Active;
        float m_ActiveStartHour;
        bool m_ActiveWeekend;

        /// <summary>True on a day without classes: the inspector's tick, or campus_weekend from Python.</summary>
        public bool Weekend { get { return m_ActiveWeekend; } }

        /// <summary>The scene clock's day kind; a weekday when the scene has no clock.</summary>
        public static bool WeekendNow { get { return s_Active != null && s_Active.m_ActiveWeekend; } }

        public float StartHour { get { return startHour; } }
        public float TimeScale { get { return timeScale; } }

        /// <summary>The clock of the loaded scene, or null.</summary>
        public static CampusClock Active { get { return s_Active; } }

        void OnEnable()
        {
            s_Active = this;
            m_ActiveStartHour = startHour;
            m_ActiveWeekend = weekend;
        }

        void OnDisable()
        {
            if (s_Active == this) s_Active = null;
        }

        void Start()
        {
            m_ActiveStartHour = startHour;
            m_ActiveWeekend = weekend;
            if (Academy.IsInitialized)
            {
                float sent = Academy.Instance.EnvironmentParameters.GetWithDefault(StartHourParameter, float.NaN);
                if (!float.IsNaN(sent)) m_ActiveStartHour = Mathf.Repeat(sent, 24f);
                float day = Academy.Instance.EnvironmentParameters.GetWithDefault(CampusRhythm.WeekendParameter, float.NaN);
                if (!float.IsNaN(day)) m_ActiveWeekend = day >= 0.5f;
            }
        }

        /// <summary>Makes the day a weekend (true) or a weekday from now on.</summary>
        public void SetWeekend(bool isWeekend)
        {
            weekend = isWeekend;
            m_ActiveWeekend = isWeekend;
        }

        public void Set(float hour, float scale)
        {
            startHour = Mathf.Repeat(hour, 24f);
            timeScale = Mathf.Max(0f, scale);
            m_ActiveStartHour = startHour;
        }

        /// <summary>Puts the clock at `hour` now (not at the start of the simulation), running `scale` times faster.</summary>
        public void SetNow(float hour, float scale)
        {
            timeScale = Mathf.Max(0f, scale);
            double start = hour * 3600.0 - CampusLife.SimTime * timeScale;
            start %= DaySeconds;
            if (start < 0.0) start += DaySeconds;
            startHour = (float)(start / 3600.0);
            m_ActiveStartHour = startHour;
        }

        /// <summary>Seconds since midnight now.</summary>
        public double SecondsOfDay
        {
            get { return SecondsOfDayAt(m_ActiveStartHour, timeScale, CampusLife.SimTime); }
        }

        /// <summary>The time of day of the scene's clock; false when the scene has none.</summary>
        public static bool TryGetSecondsOfDay(out double seconds, out float scale)
        {
            if (s_Active == null)
            {
                seconds = 0.0;
                scale = 1f;
                return false;
            }

            seconds = s_Active.SecondsOfDay;
            scale = s_Active.timeScale;
            return true;
        }

        /// <summary>Seconds of campus time since midnight of the day Play began (not wrapped at midnight).</summary>
        public double TotalSeconds
        {
            get { return m_ActiveStartHour * 3600.0 + CampusLife.SimTime * timeScale; }
        }

        /// <summary>The hour of the day now, 0 to 24.</summary>
        public float HourOfDay
        {
            get { return (float)(SecondsOfDay / 3600.0); }
        }

        /// <summary>Seconds of campus time since midnight of the first day; false when the scene has no clock.</summary>
        public static bool TryGetTotalSeconds(out double seconds)
        {
            seconds = s_Active != null ? s_Active.TotalSeconds : 0.0;
            return s_Active != null;
        }

        /// <summary>Seconds since midnight after simSeconds of simulation, for a clock started at startHour.</summary>
        public static double SecondsOfDayAt(float startHour, float timeScale, double simSeconds)
        {
            double s = (startHour * 3600.0 + simSeconds * timeScale) % DaySeconds;
            return s < 0.0 ? s + DaySeconds : s;
        }

        /// <summary>Seconds since the last full hour.</summary>
        public static double SecondsIntoHour(double secondsOfDay)
        {
            double s = secondsOfDay % 3600.0;
            return s < 0.0 ? s + 3600.0 : s;
        }

        /// <summary>"09:58:30".</summary>
        public static string Format(double secondsOfDay)
        {
            int total = (int)System.Math.Floor(secondsOfDay);
            return (total / 3600 % 24).ToString("00", CultureInfo.InvariantCulture) + ":"
                + (total / 60 % 60).ToString("00", CultureInfo.InvariantCulture) + ":"
                + (total % 60).ToString("00", CultureInfo.InvariantCulture);
        }
    }
}
