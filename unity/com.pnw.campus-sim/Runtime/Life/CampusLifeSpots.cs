// SPDX-License-Identifier: Apache-2.0
//
// The seats of the campus's benches and tables (CampusSeat, CampusActivities), written on "CampusLife" by
// PNW > Build Campus Scene from the props layer. Its own file: Unity finds a MonoBehaviour by its file's name.
// Simulation only.

using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>The seats of the scene, written by PNW > Build Campus Scene.</summary>
    [AddComponentMenu("PNW Campus Sim/Campus Life Spots")]
    [DisallowMultipleComponent]
    public sealed class CampusLifeSpots : MonoBehaviour
    {
        [SerializeField] CampusSeat[] seats = new CampusSeat[0];

        public int SeatCount { get { return seats == null ? 0 : seats.Length; } }
        public CampusSeat Seat(int index) { return seats[index]; }

        public void Set(CampusSeat[] all)
        {
            seats = all ?? new CampusSeat[0];
        }
    }

}
