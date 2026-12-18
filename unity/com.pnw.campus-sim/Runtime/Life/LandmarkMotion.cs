// SPDX-License-Identifier: Apache-2.0
//
// A node of the landmarks layer that moves (campus_landmarks_manifest.json "motions", docs/unity/layers.md):
//   swing  to and fro about an axis through the node's own origin: angle = degrees x sin(2 pi t / seconds)
//   spin   round and round: one turn (or `degrees`) every `seconds`
// and when it moves:
//   Always     all the time
//   OnTheHour  for ringSeconds (20 s) from every full hour of the scene's CampusClock, and whenever Ring() is
//              called; still otherwise. This is the bell: it does not swing for ever.
//   OnDemand   only after Ring() (the walk-around camera's B key calls RingAll()).
// The pose is a function of simulation time alone (CampusLife.SimTime, and the clock, which runs on it): no
// state is integrated, so a given step always shows the same pose. Update allocates nothing and, while the node
// is at rest, writes nothing. Off when decoration is off (CampusLife.DecorOn): headless and training runs.
//
// The axis is kept in the node's own frame. PNW > Build Campus Scene (Editor/CampusLayerLoader.cs) turns the
// manifest's campus-frame axis (east, north, up) into it. A ringing bell also sounds when the scene has an
// AudioListener: a struck-bell tone made here from five partials, nobody's recording.
//
// Unity API checked in UnityCsReference 6000.3.30f1: Runtime/Export/Math/Quaternion.cs AngleAxis;
// Runtime/Transform/ScriptBindings/Transform.bindings.cs localRotation; Modules/Audio/Public/ScriptBindings/
// Audio.bindings.cs AudioClip.Create(string, int, int, int, bool), SetData(float[], int), AudioSource.PlayOneShot.
// Simulation only: amplitude, period and tone are chosen.

using System.Collections.Generic;
using UnityEngine;

namespace Pnw.CampusSim
{
    public enum LandmarkMotionKind
    {
        Swing = 0,
        Spin = 1,
    }

    public enum LandmarkMotionWhen
    {
        Always = 0,
        OnTheHour = 1,
        OnDemand = 2,
    }

    [AddComponentMenu("PNW Campus Sim/Landmark Motion")]
    [DisallowMultipleComponent]
    public sealed class LandmarkMotion : MonoBehaviour
    {
        public const float DefaultRingSeconds = 20f;
        const float RiseSeconds = 2f;
        const float FallSeconds = 5f;

        [SerializeField] LandmarkMotionKind kind = LandmarkMotionKind.Swing;
        [SerializeField] LandmarkMotionWhen when = LandmarkMotionWhen.Always;
        [Tooltip("The axis in this object's own frame.")]
        [SerializeField] Vector3 localAxis = Vector3.right;
        [Tooltip("Swing: amplitude either side of rest. Spin: degrees per period (0 = a full turn).")]
        [SerializeField] float degrees = 9f;
        [Tooltip("Period, seconds.")]
        [SerializeField] float seconds = 2.2f;
        [Tooltip("How long it moves each time it rings, seconds.")]
        [SerializeField] float ringSeconds = DefaultRingSeconds;
        [Tooltip("Sound a bell tone at each swing while ringing.")]
        [SerializeField] bool sound = true;
        [SerializeField] Quaternion restRotation = Quaternion.identity;
        [SerializeField] bool hasRest;

        static readonly List<LandmarkMotion> s_All = new List<LandmarkMotion>();
        static AudioClip s_BellClip;

        double m_DemandStart = double.NegativeInfinity;
        bool m_AtRest = true;
        AudioSource m_Audio;
        int m_LastStrike = -1;

        public LandmarkMotionKind Kind { get { return kind; } }
        public LandmarkMotionWhen When { get { return when; } }
        public Vector3 LocalAxis { get { return localAxis; } }
        public float Degrees { get { return degrees; } }
        public float Seconds { get { return seconds; } }
        public float RingSeconds { get { return ringSeconds; } }
        public Quaternion RestRotation { get { return restRotation; } }

        /// <summary>Called by the scene builder. The object's rotation at that moment is its rest pose.</summary>
        public void Configure(LandmarkMotionKind motionKind, LandmarkMotionWhen motionWhen, Vector3 axisInOwnFrame, float motionDegrees,
            float periodSeconds, float ringForSeconds)
        {
            kind = motionKind;
            when = motionWhen;
            localAxis = axisInOwnFrame.sqrMagnitude > 1e-12f ? axisInOwnFrame.normalized : Vector3.right;
            degrees = motionDegrees;
            seconds = Mathf.Max(0.05f, periodSeconds);
            ringSeconds = ringForSeconds > 0f ? ringForSeconds : DefaultRingSeconds;
            restRotation = transform.localRotation;
            hasRest = true;
        }

        void OnEnable()
        {
            if (!hasRest)
            {
                restRotation = transform.localRotation;
                hasRest = true;
            }

            s_All.Add(this);
        }

        void OnDisable()
        {
            s_All.Remove(this);
        }

        void Start()
        {
            if (!CampusLife.DecorOn)
            {
                enabled = false;
                return;
            }

            if (sound && kind == LandmarkMotionKind.Swing && when != LandmarkMotionWhen.Always
                && Object.FindFirstObjectByType<AudioListener>() != null)
            {
                m_Audio = gameObject.AddComponent<AudioSource>();
                m_Audio.playOnAwake = false;
                m_Audio.spatialBlend = 1f;
                m_Audio.rolloffMode = AudioRolloffMode.Linear;
                m_Audio.minDistance = 15f;
                m_Audio.maxDistance = 400f;
                m_Audio.clip = BellClip();
            }
        }

        /// <summary>Rings now, for ringSeconds (on demand).</summary>
        [ContextMenu("Ring")]
        public void Ring()
        {
            m_DemandStart = CampusLife.SimTime;
            m_LastStrike = -1;
        }

        /// <summary>Rings everything in the scene that rings. Returns how many.</summary>
        public static int RingAll()
        {
            int rung = 0;
            for (int i = 0; i < s_All.Count; i++)
            {
                if (s_All[i] != null && s_All[i].when != LandmarkMotionWhen.Always && s_All[i].isActiveAndEnabled)
                {
                    s_All[i].Ring();
                    rung++;
                }
            }

            return rung;
        }

        /// <summary>True while it is ringing (always false for one that always moves).</summary>
        public bool IsRinging
        {
            get
            {
                double since;
                return when != LandmarkMotionWhen.Always && TrySecondsRinging(CampusLife.SimTime, out since);
            }
        }

        void Update()
        {
            Apply(CampusLife.SimTime);
        }

        /// <summary>Puts the node in its pose for a simulation time (what Update does each frame). Allocates nothing;
        /// writes nothing while it stays at rest. Public so a test can step it without Play mode.</summary>
        public void Apply(double simTime)
        {
            float angle;
            double since;
            if (!TryAngle(simTime, out angle, out since))
            {
                if (!m_AtRest)
                {
                    transform.localRotation = restRotation;
                    m_AtRest = true;
                    m_LastStrike = -1;
                }

                return;
            }

            transform.localRotation = restRotation * Quaternion.AngleAxis(angle, localAxis);
            m_AtRest = false;

            if (m_Audio != null && since >= 0.0)
            {
                // One strike each time the bell passes through rest: twice a period.
                int strike = (int)(since / (0.5 * seconds));
                if (strike != m_LastStrike)
                {
                    m_LastStrike = strike;
                    float loud = RingEnvelope(since, ringSeconds);
                    if (loud > 0.25f) m_Audio.PlayOneShot(m_Audio.clip, loud);
                }
            }
        }

        /// <summary>The angle about the axis at a simulation time; false when it rests. since: seconds into the ring, or -1.</summary>
        public bool TryAngle(double simTime, out float angle, out double since)
        {
            since = -1.0;
            if (when == LandmarkMotionWhen.Always)
            {
                angle = kind == LandmarkMotionKind.Swing ? SwingAngle(simTime, degrees, seconds) : SpinAngle(simTime, degrees, seconds);
                return true;
            }

            if (!TrySecondsRinging(simTime, out since))
            {
                angle = 0f;
                since = -1.0;
                return false;
            }

            float envelope = RingEnvelope(since, ringSeconds);
            angle = kind == LandmarkMotionKind.Swing
                ? envelope * SwingAngle(since, degrees, seconds)
                : SpinAngle(since, degrees, seconds);
            return envelope > 0f;
        }

        /// <summary>Seconds of simulation since this ring began: the later of the last call of Ring() and, for
        /// OnTheHour, the last full hour of the scene's clock. False when neither is within ringSeconds.</summary>
        bool TrySecondsRinging(double simTime, out double since)
        {
            double ofDay;
            float scale;
            bool clock = CampusClock.TryGetSecondsOfDay(out ofDay, out scale);
            return RingingSince(when, simTime, m_DemandStart, ringSeconds, clock, ofDay, scale, out since);
        }

        /// <summary>
        /// The rule of when something rings, as a pure function: seconds since the ring began, from the later of the last
        /// demand (Ring() at demandStart) and, for OnTheHour with a clock, the last full hour of that clock (secondsOfDay,
        /// running clockScale campus seconds per simulated second). False when neither is within ringForSeconds, and for
        /// Always (which never "rings": it moves all the time).
        /// </summary>
        public static bool RingingSince(LandmarkMotionWhen when, double simTime, double demandStart, float ringForSeconds,
            bool hasClock, double secondsOfDay, float clockScale, out double since)
        {
            since = -1.0;
            if (when == LandmarkMotionWhen.Always) return false;
            double sinceDemand = simTime - demandStart;
            bool ringing = sinceDemand >= 0.0 && sinceDemand < ringForSeconds;
            if (ringing) since = sinceDemand;
            if (when == LandmarkMotionWhen.OnTheHour && hasClock && clockScale > 0f)
            {
                double sinceHour = CampusClock.SecondsIntoHour(secondsOfDay) / clockScale;
                if (sinceHour < ringForSeconds && (!ringing || sinceHour < since))
                {
                    since = sinceHour;
                    ringing = true;
                }
            }

            return ringing;
        }

        /// <summary>degrees x sin(2 pi t / period).</summary>
        public static float SwingAngle(double t, float amplitudeDegrees, float periodSeconds)
        {
            double phase = t / periodSeconds;
            phase -= System.Math.Floor(phase);
            return amplitudeDegrees * (float)System.Math.Sin(2.0 * System.Math.PI * phase);
        }

        /// <summary>The angle of a spin after t seconds, 0 to 360: `degreesPerPeriod` (a full turn when 0) every period.</summary>
        public static float SpinAngle(double t, float degreesPerPeriod, float periodSeconds)
        {
            double per = System.Math.Abs(degreesPerPeriod) < 1e-6f ? 360.0 : degreesPerPeriod;
            double angle = (t / periodSeconds * per) % 360.0;
            return (float)(angle < 0.0 ? angle + 360.0 : angle);
        }

        /// <summary>How hard a ringing bell swings, 0 to 1: it builds up over 2 s, and dies away over the last 5 s.</summary>
        public static float RingEnvelope(double sinceStart, float ringForSeconds)
        {
            if (sinceStart < 0.0 || sinceStart >= ringForSeconds) return 0f;
            float rise = Mathf.Clamp01((float)sinceStart / RiseSeconds);
            float fall = Mathf.Clamp01((float)(ringForSeconds - sinceStart) / FallSeconds);
            return Mathf.SmoothStep(0f, 1f, rise) * Mathf.SmoothStep(0f, 1f, fall);
        }

        /// <summary>A struck bell, 2.5 s: hum, prime, tierce, quint and nominal of a minor-third bell, each dying away.</summary>
        static AudioClip BellClip()
        {
            if (s_BellClip != null) return s_BellClip;
            const int rate = 22050;
            const float length = 2.5f;
            const float prime = 392f;
            float[] ratio = { 0.5f, 1f, 1.2f, 1.5f, 2f };
            float[] level = { 0.30f, 0.34f, 0.18f, 0.08f, 0.10f };
            float[] decay = { 0.9f, 1.4f, 2.2f, 3.0f, 3.6f };
            float[] data = new float[(int)(rate * length)];
            for (int i = 0; i < data.Length; i++)
            {
                float t = i / (float)rate;
                float sample = 0f;
                for (int k = 0; k < ratio.Length; k++)
                {
                    sample += level[k] * Mathf.Exp(-decay[k] * t) * Mathf.Sin(2f * Mathf.PI * prime * ratio[k] * t);
                }

                data[i] = sample * Mathf.Clamp01(t * 400f);
            }

            s_BellClip = AudioClip.Create("PNW bell (synthesised)", data.Length, 1, rate, false);
            s_BellClip.SetData(data, 0);
            return s_BellClip;
        }
    }
}
