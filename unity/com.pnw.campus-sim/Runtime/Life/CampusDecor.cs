// SPDX-License-Identifier: Apache-2.0
//
// Marks an object that is only there to be looked at (the backdrop beyond the model's edge) and switches it off
// when decoration is off: no graphics device, or a Python trainer connected without campus_decor = 1
// (CampusLife.DecorOn). Nothing under it may carry a collider: what a ray or a wheel meets never changes.

using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Campus Decor")]
    [DisallowMultipleComponent]
    public sealed class CampusDecor : MonoBehaviour
    {
        [Tooltip("What this is, for whoever finds it in the scene.")]
        [SerializeField] string what = "";

        public string What { get { return what; } set { what = value; } }

        void Start()
        {
            // Start, not Awake: the cart's Academy has had its OnEnable by now, so a connected trainer is known.
            if (!CampusLife.DecorOn) gameObject.SetActive(false);
        }
    }

    /// <summary>
    /// Where the sun stands over the campus for a clock time: plain spherical astronomy, no refraction, good to a
    /// degree or so. Hammond is at 41.58 N; local clock time there (Central Daylight Time in the fall term) is
    /// about 50 minutes ahead of the sun. A clear day's light, not a measured lighting condition.
    /// </summary>
    public static class CampusSun
    {
        public const float LatitudeDegrees = 41.58f;
        /// <summary>16 September: early in the fall term.</summary>
        public const int DayOfYear = 259;
        /// <summary>Clock noon minus solar noon, hours, on that day in Hammond on daylight time.</summary>
        public const float ClockAheadOfSunHours = 0.83f;

        /// <summary>Compass bearing (degrees clockwise from north) and elevation of the sun at a solar hour (12 = it is due south).</summary>
        public static void Position(float latitudeDegrees, int dayOfYear, float solarHour, out float bearingDegrees, out float elevationDegrees)
        {
            float declination = 23.44f * Mathf.Deg2Rad * Mathf.Sin(2f * Mathf.PI * (284 + dayOfYear) / 365f);
            float latitude = latitudeDegrees * Mathf.Deg2Rad;
            float hourAngle = 15f * (solarHour - 12f) * Mathf.Deg2Rad;
            float east = -Mathf.Cos(declination) * Mathf.Sin(hourAngle);
            float north = Mathf.Cos(latitude) * Mathf.Sin(declination) - Mathf.Sin(latitude) * Mathf.Cos(declination) * Mathf.Cos(hourAngle);
            float up = Mathf.Sin(latitude) * Mathf.Sin(declination) + Mathf.Cos(latitude) * Mathf.Cos(declination) * Mathf.Cos(hourAngle);
            bearingDegrees = Mathf.Repeat(Mathf.Atan2(east, north) * Mathf.Rad2Deg, 360f);
            elevationDegrees = Mathf.Asin(Mathf.Clamp(up, -1f, 1f)) * Mathf.Rad2Deg;
        }

        /// <summary>The same for a campus clock hour (10.5 = 10:30 on the wall).</summary>
        public static void AtClockHour(float clockHour, out float bearingDegrees, out float elevationDegrees)
        {
            Position(LatitudeDegrees, DayOfYear, clockHour - ClockAheadOfSunHours, out bearingDegrees, out elevationDegrees);
        }
    }
}
