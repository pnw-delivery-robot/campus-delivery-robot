// SPDX-License-Identifier: Apache-2.0
//
// The friction of every campus surface kind, in one table. PNW > Build Campus Scene makes one PhysicsMaterial
// asset per row (Assets/Settings/CampusPhysics/<Name>.asset) and puts it on every collider of that kind, so this
// table is the only place the numbers live; docs/unity/life.md prints it.
//
// EVERY NUMBER HERE IS CHOSEN, NOT MEASURED. They are plausible values for the material named (rubber or a shoe
// on it), picked so that walks, roads and curbs grip alike, grass a little less, smooth metal and glass least.
// Nobody measured anything on PNW's campus.
//
// What they act on, so they are not over-read: the cart's wheel colliders carry a frictionless material with
// Combine = Minimum (CartAgent.ConfigureBody), so these values never touch the cart's drive; the cart's speed
// comes from its drive model, and the lawn's hold on the cart comes from LawnDrag, not from this table. People
// (PedestrianFigure) are kinematic and the walk-around camera is a CharacterController: neither uses friction.
// What does: the cart's body box scraping a wall, a bench or a car, and anything dynamic someone adds later.
//
// PhysicsMaterial in Unity 6 (UnityCsReference 6000.3 Modules/Physics/ScriptBindings/PhysicsMaterial.bindings.cs):
// dynamicFriction, staticFriction, bounciness, frictionCombine, bounceCombine; PhysicsMaterialCombine
// { Average, Multiply, Minimum, Maximum }.

namespace Pnw.CampusSim
{
    /// <summary>One row of the table: a surface kind and its friction.</summary>
    public struct CampusFriction
    {
        public CampusSurfaceKind kind;

        /// <summary>Asset name: Campus_&lt;Name&gt;.</summary>
        public string name;

        public float dynamicFriction;
        public float staticFriction;
        public float bounciness;

        /// <summary>What the surface is, in words.</summary>
        public string what;

        public CampusFriction(CampusSurfaceKind kind, string name, float dynamicFriction, float staticFriction, float bounciness, string what)
        {
            this.kind = kind;
            this.name = name;
            this.dynamicFriction = dynamicFriction;
            this.staticFriction = staticFriction;
            this.bounciness = bounciness;
            this.what = what;
        }
    }

    public static class CampusPhysicsMaterials
    {
        /// <summary>Said wherever the numbers are shown.</summary>
        public const string Provenance = "chosen, not measured";

        /// <summary>Combine mode for every campus material: Average, Unity's default.</summary>
        public const string CombineNote = "friction and bounce combine: Average (Unity's default)";

        /// <summary>The table. Structure (canopies, walls, the bell tower) uses the Building row.</summary>
        public static readonly CampusFriction[] Table =
        {
            new CampusFriction(CampusSurfaceKind.Walk, "Walk", 0.70f, 0.80f, 0f, "concrete walkway, dry"),
            new CampusFriction(CampusSurfaceKind.Lawn, "Lawn", 0.35f, 0.45f, 0f, "mown grass, dry (the cart's lawn resistance is LawnDrag, not this)"),
            new CampusFriction(CampusSurfaceKind.Road, "Road", 0.70f, 0.80f, 0f, "asphalt, dry"),
            new CampusFriction(CampusSurfaceKind.Curb, "Curb", 0.70f, 0.80f, 0f, "concrete curb face and top"),
            new CampusFriction(CampusSurfaceKind.Building, "Building", 0.50f, 0.60f, 0f, "brick, concrete and glass walls, roofs, floors"),
            new CampusFriction(CampusSurfaceKind.Door, "Door", 0.30f, 0.40f, 0f, "glass and aluminium door leaf"),
            new CampusFriction(CampusSurfaceKind.Vehicle, "Vehicle", 0.30f, 0.40f, 0f, "painted steel and glass of a parked car"),
            new CampusFriction(CampusSurfaceKind.Furniture, "Furniture", 0.45f, 0.55f, 0f, "painted metal, wood and concrete benches, bins, posts"),
            new CampusFriction(CampusSurfaceKind.Tree, "Tree", 0.60f, 0.70f, 0f, "tree bark"),
        };

        /// <summary>The row for a surface kind. False for None and Unknown, which get no material.</summary>
        public static bool TryGet(CampusSurfaceKind kind, out CampusFriction row)
        {
            CampusSurfaceKind lookFor = kind == CampusSurfaceKind.Structure ? CampusSurfaceKind.Building : kind;
            for (int i = 0; i < Table.Length; i++)
            {
                if (Table[i].kind == lookFor)
                {
                    row = Table[i];
                    return true;
                }
            }

            row = default(CampusFriction);
            return false;
        }
    }
}
