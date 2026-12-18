// SPDX-License-Identifier: Apache-2.0
//
// Day and night on the campus: the sun moves with the campus clock (CampusClock) and the light, the sky, the haze
// and the ambient light follow it, from a clear noon through a warm low sun to dusk and a dark night with the
// lamps on (CampusLamps). Everything is a function of the clock alone: the same simulation step gives the same
// light. PNW > Build Campus Scene puts one on the "CampusLife" object with the scene's "Sun" and sky; the day values
// are the ones the builder gives the built scene (10:00), so Play starting at 09:49 does not jump.
//
// DECORATION: it only runs while decoration is on (CampusLife.DecorOn). In a training run (a trainer connected, or
// no graphics device) the light stays as built, a fixed 10:00 sun, whatever the clock says: the camera's images do
// not change with the time of day unless campus_decor = 1 is sent.
//
// Where the sun stands: CampusSun (Hammond, 16 September, daylight time). The colours, intensities and the
// thresholds below are CHOSEN to look like a clear day on screen; nothing here is measured light. Simulation only.
//
// Unity API: RenderSettings.ambientSkyColor / ambientEquatorColor / ambientGroundColor / fogColor / fogDensity /
// skybox (Runtime/Export/Graphics/GraphicsManagers.bindings.cs), Light.intensity / color / shadows, Material(Material).

using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>The light of one moment.</summary>
    public struct DaylightState
    {
        public float hour;
        public float sunBearing;
        public float sunElevation;
        public float sunIntensity;
        public Color sunColour;
        public Color ambientSky;
        public Color ambientEquator;
        public Color ambientGround;
        public Color fogColour;
        public float skyExposure;
        /// <summary>0 in full daylight, 1 at night (sun 10 degrees or more below the horizon).</summary>
        public float night;
    }

    [AddComponentMenu("PNW Campus Sim/Campus Daylight")]
    [DisallowMultipleComponent]
    public sealed class CampusDaylight : MonoBehaviour
    {
        // The built scene's daylight (CampusLifeBuilder.AddSky, CampusSceneBuilder.AddLighting).
        public static readonly Color DaySunColour = new Color(1f, 0.957f, 0.839f);
        public const float DaySunIntensity = 1.2f;
        public static readonly Color DayAmbientSky = new Color(0.62f, 0.71f, 0.84f);
        public static readonly Color DayAmbientEquator = new Color(0.52f, 0.56f, 0.58f);
        public static readonly Color DayAmbientGround = new Color(0.33f, 0.33f, 0.28f);
        public static readonly Color DayHaze = new Color(0.72f, 0.81f, 0.90f);
        public const float DaySkyExposure = 1.22f;

        static readonly Color LowSunColour = new Color(1f, 0.62f, 0.36f);
        static readonly Color DuskAmbientSky = new Color(0.30f, 0.30f, 0.42f);
        static readonly Color DuskAmbientEquator = new Color(0.34f, 0.26f, 0.26f);
        static readonly Color DuskHaze = new Color(0.52f, 0.44f, 0.46f);
        static readonly Color NightAmbientSky = new Color(0.085f, 0.095f, 0.140f);
        static readonly Color NightAmbientEquator = new Color(0.070f, 0.070f, 0.090f);
        static readonly Color NightAmbientGround = new Color(0.040f, 0.038f, 0.036f);
        static readonly Color NightHaze = new Color(0.070f, 0.075f, 0.100f);

        [SerializeField] Light sun;
        [Tooltip("The scene's sky material (copied at Play, never written).")]
        [SerializeField] Material sky;
        [Tooltip("Seconds of simulation between updates of the light.")]
        [SerializeField] float updateEverySeconds = 0.5f;

        Material m_Sky;
        LightShadows m_SunShadows = LightShadows.Soft;
        double m_NextUpdate = double.NegativeInfinity;
        DaylightState m_State;
        bool m_Running;

        static CampusDaylight s_Active;

        /// <summary>The daylight of the loaded scene, or null.</summary>
        public static CampusDaylight Active { get { return s_Active; } }

        /// <summary>The light now (in a training run: the built scene's 10:00).</summary>
        public DaylightState State { get { return m_State; } }

        /// <summary>True when the light follows the clock (decoration is on).</summary>
        public bool Running { get { return m_Running; } }

        public Light Sun { get { return sun; } }

        public void Configure(Light sunLight, Material skyMaterial)
        {
            sun = sunLight;
            sky = skyMaterial;
        }

        void OnEnable()
        {
            s_Active = this;
            m_State = Evaluate(BuiltHour);
        }

        void OnDisable()
        {
            if (s_Active == this) s_Active = null;
        }

        /// <summary>The clock hour the built scene's light stands for.</summary>
        public const float BuiltHour = 10f;

        void Start()
        {
            m_Running = CampusLife.DecorOn;
            if (!m_Running) return;
            if (sun != null) m_SunShadows = sun.shadows == LightShadows.None ? LightShadows.Soft : sun.shadows;
            if (sky != null)
            {
                m_Sky = new Material(sky);
                m_Sky.name = sky.name + " (Play)";
                RenderSettings.skybox = m_Sky;
            }

            Refresh();
        }

        void OnDestroy()
        {
            if (m_Sky != null) Destroy(m_Sky);
        }

        void Update()
        {
            if (!m_Running || CampusLife.SimTime < m_NextUpdate) return;
            Refresh();
        }

        void Refresh()
        {
            m_NextUpdate = CampusLife.SimTime + updateEverySeconds;
            CampusClock clock = CampusClock.Active;
            m_State = Evaluate(clock != null ? clock.HourOfDay : BuiltHour);
            Apply(m_State, sun, m_Sky, m_SunShadows);
        }

        /// <summary>Puts the light of this hour into the open scene now, Play or not (the Editor's pictures). The sky
        /// is a copy; nothing is written to an asset. Returns the light it put.</summary>
        public DaylightState PreviewAt(float clockHour)
        {
            if (m_Sky == null && sky != null)
            {
                m_Sky = new Material(sky);
                m_Sky.hideFlags = HideFlags.DontSave;
                RenderSettings.skybox = m_Sky;
            }

            m_State = Evaluate(clockHour);
            Apply(m_State, sun, m_Sky, LightShadows.Soft);
            return m_State;
        }

        /// <summary>The light of a clock hour (0 to 24). A function of the hour alone.</summary>
        public static DaylightState Evaluate(float clockHour)
        {
            DaylightState s = new DaylightState();
            s.hour = Mathf.Repeat(clockHour, 24f);
            CampusSun.AtClockHour(s.hour, out s.sunBearing, out s.sunElevation);
            float e = s.sunElevation;

            // Day (1) above 20 deg; low sun (warm) between 20 and 0; dusk to -6 (civil twilight); night below -10.
            float day = Mathf.InverseLerp(0f, 20f, e);
            float twilight = Mathf.InverseLerp(-10f, 0f, e);
            s.night = 1f - twilight;

            s.sunIntensity = DaySunIntensity * Smooth(Mathf.InverseLerp(-1f, 14f, e));
            s.sunColour = Color.Lerp(LowSunColour, DaySunColour, Smooth(day));

            Color sky = Color.Lerp(DuskAmbientSky, DayAmbientSky, Smooth(Mathf.InverseLerp(-2f, 15f, e)));
            Color equator = Color.Lerp(DuskAmbientEquator, DayAmbientEquator, Smooth(Mathf.InverseLerp(-2f, 15f, e)));
            Color ground = Color.Lerp(DayAmbientGround * 0.55f, DayAmbientGround, Smooth(Mathf.InverseLerp(-2f, 15f, e)));
            Color haze = Color.Lerp(DuskHaze, DayHaze, Smooth(Mathf.InverseLerp(-3f, 12f, e)));
            float dark = Smooth(Mathf.InverseLerp(-2f, -10f, e));
            s.ambientSky = Color.Lerp(sky, NightAmbientSky, dark);
            s.ambientEquator = Color.Lerp(equator, NightAmbientEquator, dark);
            s.ambientGround = Color.Lerp(ground, NightAmbientGround, dark);
            s.fogColour = Color.Lerp(haze, NightHaze, dark);
            s.skyExposure = Mathf.Lerp(DaySkyExposure, 0.30f, dark) * Mathf.Lerp(0.85f, 1f, Smooth(day));
            return s;
        }

        static float Smooth(float x)
        {
            x = Mathf.Clamp01(x);
            return x * x * (3f - 2f * x);
        }

        /// <summary>Puts a state into the scene's render settings, the sun and the sky material.</summary>
        public static void Apply(DaylightState s, Light sunLight, Material skyMaterial, LightShadows shadowsWhenUp)
        {
            if (sunLight != null)
            {
                // A light shines along its +Z: away from the sun. Below the horizon it has no strength (and casts nothing),
                // but keeps pointing from where the sun is, which is what the procedural sky reads.
                sunLight.transform.rotation = Quaternion.Euler(s.sunElevation, s.sunBearing + 180f, 0f);
                sunLight.intensity = s.sunIntensity;
                sunLight.color = s.sunColour;
                LightShadows wanted = s.sunIntensity > 0.02f ? shadowsWhenUp : LightShadows.None;
                if (sunLight.shadows != wanted) sunLight.shadows = wanted;
            }

            RenderSettings.ambientSkyColor = s.ambientSky;
            RenderSettings.ambientEquatorColor = s.ambientEquator;
            RenderSettings.ambientGroundColor = s.ambientGround;
            RenderSettings.fogColor = s.fogColour;
            if (skyMaterial != null && skyMaterial.HasProperty("_Exposure")) skyMaterial.SetFloat("_Exposure", s.skyExposure);
            if (skyMaterial != null && skyMaterial.HasProperty("_GroundColor")) skyMaterial.SetColor("_GroundColor", s.fogColour * 0.91f);
        }
    }
}
