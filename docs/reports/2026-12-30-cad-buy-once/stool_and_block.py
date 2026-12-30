#!/usr/bin/env python3
"""Hand sums for the two places that lost weight on 30 Dec 2026: the 2D LiDAR's stool on two screws instead of three, and the hollow foam block.
Nothing is measured. ASSUMED: ASA 9 MPa across the layers of a print (proof.md of 24 Dec) and 1,000 MPa stiff; insulation board 170 kPa in bending (a weak grade; XPS sold as
"150" is about 240); a clamping force of 1,500 N per M5 screw in a printed foot with a metal sleeve; friction 0.15.

    python stool_and_block.py
"""
ASA, ASA_E, FOAM, CLAMP, MU = 9e6, 1000e6, 170e3, 1500.0, 0.15


def stool(push, high=0.105):
    """A push at the LiDAR's middle, `high` above the front cross rail. Two M5 screws 76 mm apart, on a foot 18 mm deep and 96 wide."""
    fore = push * high                                        # N.m, forwards or backwards: the foot turns about its edge, 9 mm from the screws
    per_screw = fore / 0.009 / 2
    side = push * high / 0.076                                # sideways: one screw is pulled, the other pressed
    z = 0.050 * 0.012**2 / 6                                  # the foot's section where the stool's body meets it: 50 wide, 12 high
    slip = 2 * CLAMP * MU / push
    return per_screw, side, fore / z / ASA, slip


def rocking(high=0.105, mass=0.18):
    """How far the scan plane turns under 1 g forwards, in degrees: the foot bends over the 10 mm between body and screws, the body is taken as stiff."""
    moment, inertia = mass * 9.81 * high, 0.050 * 0.012**3 / 12
    return 57.3 * moment * 0.010 / (ASA_E * inertia)


def block(push):
    """A push in the middle of the block's back, 1 in thick, held along both sides 205 mm apart; as a beam 215 mm high (kinder edges ignored)."""
    moment, z = push * 0.205 / 8, 0.215 * 0.0254**2 / 6
    return moment / z / FOAM


if __name__ == "__main__":
    print("2D LiDAR's stool: 5 N is 5 g on it, 50 N a careless hand")
    for n in (5, 50):
        t, s, used, slip = stool(n)
        print(f"  {n:3d} N: {t:4.0f} N on each screw fore and aft, {s:4.0f} N sideways (each clamps {CLAMP:.0f}); foot at {100 * used:.0f} % of its strength; slips at {slip:.0f} times this")
    print(f"  the scan plane turns {rocking():.3f} degrees under 1 g: {3000 * rocking() / 57.3:.1f} mm at 3 m")
    print("Foam block's back: 5 kg of food pushes with 11 N at the hardest stop, 17 with the ramp")
    for n in (17, 100, 250):
        print(f"  {n:3d} N: {100 * block(n):.0f} % of its strength")
