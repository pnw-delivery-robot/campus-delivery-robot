// SPDX-License-Identifier: Apache-2.0
//
// The campus's lamps light at dusk and go out at dawn. PNW > Build Campus Scene finds every lamp head of the look
// layers (the glass of the landmarks layer's walk lamps and column lights, material "lamp_glass"; the lens of the
// props layer's lamp posts and car park light poles, material "lens") and puts a light under each, switched off,
// in the "CampusLamps" object. In Play mode each group of lamps (one renderer of the layer: lamps are merged into a
// few meshes by place) switches on when the sun goes below its group's threshold, between 0.5 and 2.5 degrees
// below the horizon (a photocell does not switch at one instant everywhere), and off again when the sun comes
// back above it in the morning. The glass glows (a MaterialPropertyBlock on the glass's slot; no asset is written).
//
// A function of the clock alone (CampusClock, CampusSun): the same step, the same lamps. DECORATION: the object
// carries CampusDecor, so with decoration off (a trainer connected, no graphics device) it is switched off and no
// lamp ever lights. No collider: lights and glow never change what a ray or a wheel meets.
//
// The light's colour, strength and reach are CHOSEN to look like warm white LED lamps on screen; not measured.
// Simulation only.
//
// Unity API: Light (type Spot / Point, range, spotAngle, innerSpotAngle, intensity, color, shadows), Renderer.
// SetPropertyBlock(MaterialPropertyBlock, int materialIndex) (Runtime/Export/Graphics/Renderer.bindings.cs).

using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Campus Lamps")]
    [DisallowMultipleComponent]
    public sealed class CampusLamps : MonoBehaviour
    {
        public const string ObjectName = "CampusLamps";
        public const uint Seed = 20261217u;
        /// <summary>The highest and lowest sun elevation at which a group switches, degrees.</summary>
        public const float SwitchHighest = -0.5f, SwitchLowest = -2.5f;
        public static readonly Color GlowColour = new Color(1f, 0.82f, 0.60f);
        public const float GlowStrength = 4.5f;

        [Tooltip("The glass renderers, one per group.")]
        [SerializeField] Renderer[] glass = new Renderer[0];
        [Tooltip("For each glass renderer, which of its material slots is the glass.")]
        [SerializeField] int[] glassSlot = new int[0];
        [Tooltip("The lights, switched off in the scene.")]
        [SerializeField] Light[] lights = new Light[0];
        [Tooltip("For each light, its group (index into glass).")]
        [SerializeField] int[] lightGroup = new int[0];

        bool[] m_On = new bool[0];
        MaterialPropertyBlock m_Block;
        static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor");
        static readonly int EmissiveFactor = Shader.PropertyToID("emissiveFactor");

        public int GroupCount { get { return glass == null ? 0 : glass.Length; } }
        public int LightCount { get { return lights == null ? 0 : lights.Length; } }
        public Light LampLight(int index) { return lights[index]; }
        public int LightGroup(int index) { return lightGroup[index]; }
        public Renderer Glass(int group) { return glass[group]; }
        public bool IsGroupOn(int group) { return m_On != null && group >= 0 && group < m_On.Length && m_On[group]; }

        /// <summary>How many groups are lit now.</summary>
        public int GroupsOn
        {
            get
            {
                int n = 0;
                for (int i = 0; m_On != null && i < m_On.Length; i++) if (m_On[i]) n++;
                return n;
            }
        }

        public void Configure(Renderer[] glassRenderers, int[] slots, Light[] lampLights, int[] groups)
        {
            glass = glassRenderers;
            glassSlot = slots;
            lights = lampLights;
            lightGroup = groups;
        }

        /// <summary>The sun elevation (degrees) below which this group is lit. Fixed per group.</summary>
        public static float SwitchElevation(int group)
        {
            return Mathf.Lerp(SwitchHighest, SwitchLowest, CampusLife.Hash01(Seed, (uint)group, 7u));
        }

        /// <summary>Lit or not, for a sun at this elevation.</summary>
        public static bool IsLit(float sunElevationDegrees, int group)
        {
            return sunElevationDegrees < SwitchElevation(group);
        }

        void Start()
        {
            Prepare();
            Refresh(true);
        }

        void Prepare()
        {
            if (m_On == null || m_On.Length != GroupCount) m_On = new bool[GroupCount];
            if (m_Block == null) m_Block = new MaterialPropertyBlock();
        }

        void Update()
        {
            Refresh(false);
        }

        static float SunElevationNow()
        {
            CampusDaylight daylight = CampusDaylight.Active;
            if (daylight != null && daylight.Running) return daylight.State.sunElevation;
            CampusClock clock = CampusClock.Active;
            float bearing, elevation;
            CampusSun.AtClockHour(clock != null ? clock.HourOfDay : CampusDaylight.BuiltHour, out bearing, out elevation);
            return elevation;
        }

        void Refresh(bool force)
        {
            SetFor(SunElevationNow(), force);
        }

        /// <summary>Lights the lamps for this clock hour now, Play or not (the Editor's pictures).</summary>
        public int PreviewAt(float clockHour)
        {
            Prepare();
            float bearing, elevation;
            CampusSun.AtClockHour(clockHour, out bearing, out elevation);
            SetFor(elevation, true);
            return GroupsOn;
        }

        void SetFor(float sunElevation, bool force)
        {
            for (int g = 0; g < GroupCount; g++)
            {
                bool on = IsLit(sunElevation, g);
                if (!force && on == m_On[g]) continue;
                m_On[g] = on;
                Renderer r = glass[g];
                if (r != null && g < glassSlot.Length)
                {
                    m_Block.Clear();
                    Color glow = on ? GlowColour * GlowStrength : Color.black;
                    m_Block.SetColor(EmissionColor, glow);
                    m_Block.SetColor(EmissiveFactor, glow);
                    r.SetPropertyBlock(m_Block, glassSlot[g]);
                }

                for (int i = 0; i < LightCount; i++)
                {
                    if (lightGroup[i] == g && lights[i] != null) lights[i].enabled = on;
                }
            }
        }
    }
}
