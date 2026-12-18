// SPDX-License-Identifier: Apache-2.0
//
// One switch for everything on the campus that is only there to be looked at: waving flags, the swinging bell,
// the trees and skyline beyond the edge of the model, limbs that swing when a person walks. It is OFF
//   * when there is no graphics device (a headless Editor or player started with -nographics), and
//   * when a Python trainer is connected through ML-Agents (Academy.IsCommunicatorOn), unless it sent
//     campus_decor = 1 (EnvironmentParametersChannel.set_float_parameter("campus_decor", 1.0)).
// campus_decor = 0 turns it off without a trainer too. So nothing decorative costs a training run a frame
// (docs/unity/life.md, "What is off in training"). Things the cart must see and avoid (people, moving cars)
// are not decoration: they have their own counts (people_count, vehicle_count, dynamic_objects_enabled).
//
// Simulation time is Time.timeAsDouble everywhere in Runtime/Life: the same step gives the same pose, whatever
// the frame rate. Checked in UnityCsReference 6000.3.30f1 Runtime/Export/Time/Time.bindings.cs (timeAsDouble),
// Runtime/Export/SystemInfo/SystemInfo.bindings.cs (graphicsDeviceType), Runtime/Export/Graphics/GraphicsEnums.cs
// (GraphicsDeviceType.Null); com.unity.ml-agents 4.2.0 Runtime/Academy.cs (IsInitialized, IsCommunicatorOn,
// EnvironmentParameters). Simulation only.

using Unity.MLAgents;
using UnityEngine;
using UnityEngine.Rendering;

namespace Pnw.CampusSim
{
    public static class CampusLife
    {
        public const string DecorParameter = "campus_decor";

        /// <summary>Seconds of simulation since Play began.</summary>
        public static double SimTime
        {
            get { return Time.timeAsDouble; }
        }

        /// <summary>True when decoration may run now. Read it in Start (every OnEnable, the cart's too, has run by then).</summary>
        public static bool DecorOn
        {
            get
            {
                bool graphics = SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null;
                bool trainer = false;
                float sent = float.NaN;
                if (Academy.IsInitialized)
                {
                    // Never Academy.Instance before IsInitialized: that would start an Academy.
                    Academy academy = Academy.Instance;
                    trainer = academy.IsCommunicatorOn;
                    sent = academy.EnvironmentParameters.GetWithDefault(DecorParameter, float.NaN);
                }

                return Decide(graphics, trainer, sent);
            }
        }

        /// <summary>The rule itself: no graphics, off; campus_decor sent, as it says; a trainer connected, off; else on.</summary>
        public static bool Decide(bool hasGraphicsDevice, bool trainerConnected, float campusDecorSent)
        {
            if (!hasGraphicsDevice) return false;
            if (!float.IsNaN(campusDecorSent)) return campusDecorSent >= 0.5f;
            return !trainerConnected;
        }

        /// <summary>A whole number from a seed and two indices, the same on every machine (no System.Random state).</summary>
        public static uint Hash(uint seed, uint a, uint b)
        {
            unchecked
            {
                uint h = seed * 0x9E3779B1u + 0x85EBCA6Bu;
                h ^= a + 0x9E3779B9u + (h << 6) + (h >> 2);
                h ^= b + 0x9E3779B9u + (h << 6) + (h >> 2);
                h ^= h >> 16;
                h *= 0x7FEB352Du;
                h ^= h >> 15;
                h *= 0x846CA68Bu;
                h ^= h >> 16;
                return h;
            }
        }

        /// <summary>Hash as a number in [0, 1).</summary>
        public static float Hash01(uint seed, uint a, uint b)
        {
            return (Hash(seed, a, b) >> 8) * (1f / 16777216f);
        }
    }
}
