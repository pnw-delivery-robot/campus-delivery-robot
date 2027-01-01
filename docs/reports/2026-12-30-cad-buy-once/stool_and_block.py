#!/usr/bin/env python3
"""Hand sums for the two places that lost weight on 30 Dec 2026: the 2D LiDAR's stool on two screws instead of three, and the hollow foam block.
Nothing is measured. ASSUMED: ASA 9 MPa across the layers of a print (proof.md of 24 Dec) and 1,000 MPa stiff; insulation board 170 kPa in bending (a weak grade; XPS sold as
"150" is about 240); a clamping force of 1,500 N per M5 screw in a printed foot with a metal sleeve; friction 0.15.

    python stool_and_block.py
"""
ASA, ASA_E, FOAM, CLAMP, MU = 9e6, 1000e6, 170e3, 1500.0, 0.15


def neck():
    """Section modulus, m3, of what joins the stool's body to its foot, fore and aft: the front wall, 56 wide and 6 thick, and the first 11 mm of both side walls, 6 thick.
    The two ribs over the feet are left out, so it is stronger than this."""
    parts = ((0.056, 0.006, 0.003), (0.012, 0.011, 0.0115))      # width, depth, middle from the front
    area = sum(w * d for w, d, _ in parts)
    middle = sum(w * d * at for w, d, at in parts) / area
    inertia = sum(w * d**3 / 12 + w * d * (at - middle) ** 2 for w, d, at in parts)
    return inertia / max(middle, 0.017 - middle)


def stool(push, high=0.105):
    """A push at the LiDAR's middle, `high` above the front cross rail. Two M5 screws 76 mm apart, on a foot 18 mm deep and 96 wide that lies flat on a metal strip as large."""
    fore = push * high                                        # N.m, forwards or backwards: the foot turns about its edge, 9 mm from the screws
    per_screw = fore / 0.009 / 2
    side = push * high / 0.076                                # sideways: one screw is pulled, the other pressed
    slip = 2 * CLAMP * MU / push
    return per_screw, side, push * (high - 0.010) / neck() / ASA, slip


def rocking(high=0.105, mass=0.18):
    """How far the scan plane turns under 1 g forwards, in degrees: the foot, 10 mm thick since 31 Dec (12 before), bends over the 10 mm between body and screws, the body is taken as stiff."""
    moment, inertia = mass * 9.81 * high, 0.050 * 0.010**3 / 12
    return 57.3 * moment * 0.010 / (ASA_E * inertia)


def block(push, deep=0.215):
    """A push in the middle of a 1 in board held along both sides 205 mm apart, `deep` wide: the block's back is 215, kinder edges ignored."""
    moment, z = push * 0.205 / 8, deep * 0.0254**2 / 6
    return moment / z / FOAM


def top(push, ribs=1):
    """The same for the block's top, 105 mm deep, carried by the two sides and `ribs` in the middle; a load put down in the middle of one span. The corrugated sheet glued on it is left out."""
    span = 0.205 / (ribs + 1)
    return push * span / 4 / (0.105 * 0.0254**2 / 6) / FOAM


if __name__ == "__main__":
    print("2D LiDAR's stool: 5 N is 5 g on it, 50 N a careless hand")
    for n in (5, 50):
        t, s, used, slip = stool(n)
        print(f"  {n:3d} N: {t:4.0f} N on each screw fore and aft, {s:4.0f} N sideways (each clamps {CLAMP:.0f}); print at its foot at {100 * used:.0f} % of its strength; slips at {slip:.0f} times this")
    print(f"  the scan plane turns {rocking():.3f} degrees under 1 g: {3000 * rocking() / 57.3:.1f} mm at 3 m")
    print("Foam block's back: 5 kg of food pushes with 11 N at the hardest stop, 17 with the ramp")
    for n in (17, 100, 250):
        print(f"  {n:3d} N: {100 * block(n):.0f} % of its strength")
    print("Foam block's top: a 5 kg bag put down on it is 49 N")
    for ribs in (0, 1):
        print(f"  {'with the rib' if ribs else 'without a rib'}: {100 * top(49, ribs):.0f} % of its strength")
