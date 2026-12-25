"""Griffin Hall: a bar of seven bays along 173rd Street, a wing of five bays to the south (an L), cream; and the pavilion.

The tall block stands in the corner of the L, with gables to the west, north, south and east; the three-storey brick
entrance block with its arch wraps its west and north sides and faces west. One-storey porches at the east end and
the south end. The pavilion is the open shelter in the court. Every number is in campus metres on the truth
outline; where it comes from is in the notes (_halls.notes).
"""
import importlib.util
import math
import sys
from pathlib import Path


def shared():
    """landmark_parts/_halls.py (a file whose name starts with an underscore is not run as a part)."""
    if "landmark_parts__halls" not in sys.modules:
        spec = importlib.util.spec_from_file_location("landmark_parts__halls", Path(__file__).with_name("_halls.py"))
        sys.modules["landmark_parts__halls"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["landmark_parts__halls"])
    return sys.modules["landmark_parts__halls"]


# the corner where the wing, the bar and the tall block meet on the court side is cut across (floor plan, exterior
# only: a double door's swings on a wall at 45 degrees there): the wall runs from 1.8 m south of the corner on the wing's
# east wall to 1.8 m east of it on the bar's south wall, the full height of the walls, a flat roof over the corner
CORNER = [(267.45, -404.9), (269.25, -403.08)]

S = dict(
    name="Griffin", key="griffin",
    eave=12.9, ridge=15.2, ridge_bay=15.3,
    siding=(226, 220, 202), link_siding=(198, 180, 134),    # sRGB: pale greige-cream bays (H 0:09, 0:34), tan links
    brick_side=lambda x, y: y > -393.0 or x < 256.5,        # brick storeys face 173rd Street and the west walk
    patches=[((271.25, -387.2), (255.75, -406.1), [(255.75, -391.1), (255.75, -403.05)]),      # the entrance block's eaves
             ((256.85, -480.9), (263.25, -483.4), [(260.0, -480.9), (260.0, -483.4)]),         # south porch
             ((376.85, -400.9), (373.55, -394.5), [(376.85, -396.4), (373.55, -396.4)]),       # east porch
             ((267.45, -403.1), (267.45, -403.1), CORNER)],     # the court corner of the tall block: a door across it
    # how far inside the drip line the wall under each of its sides stands, in the outline's order after the patches
    # (floor plan, exterior only: its outer wall, 24 Dec 2026; 0 on a side that is a wall itself), metres
    eaves=[
          1.83, 1.18, 0.71, 0.61, 0.35, 1.05, 0.82, 1.17, 1.34, 1.53, 0.84, 0.83, 1.11, 1.22, 0.67, 0.7, 0.79, 1.18,
          0.49, 0.55, 0.76, 0.84, 0.72, 0.72, 1.04, 0.93, 0.54, 0.63, 1.01, 0.8, 0.85, 0.32, 0.38, 0.72, 0.22, 0.65,
          0.38, 0.73, 0.79, 0.75, 0.55, 0.5, 0.62, 1.02, 0.83, 0.86, 0.54, 1.08, 0.71, 0.72, 0.67, 0.8, 0.59, 0.78,
          0.59, 0.51, 0.46, 0.54, 0.31, 0.67, 0.95, 0.81, 0.1, 0.2, 0.7, 0.5, 0.47, 0.74, 0.56, 1.13, 0.48, 0.44,
          0.93, 0.85, 0.74, 1.04, 0.99, 1.06, 0.9, 1.29, 1.05, 1.1, 0.66, 1.21, 1.22, 1.19, -0.44, 0.76, 0.34, 0.73,
          0.81, 0.14, 0.01, 0.45, 0.56, 0.5, 0.56, 0.26, 0.73, 0.79, 0.14, 0.4, 0.49, 1.06, 0.88, 0.21, 0.65, 1.04,
          1.04],
    # no bay ends inside its wall: the wall's top would stand out of the roof
    bays=[("G", "y", 274.55, -406.2, 285.15, -387.5), ("H", "y", 288.55, -406.9, 300.05, -387.8),
          ("H", "y", 303.15, -406.7, 314.45, -387.65), ("G", "y", 317.35, -406.7, 328.15, -387.5),
          ("H", "y", 331.95, -406.7, 342.75, -387.7), ("H", "y", 345.95, -407.0, 357.05, -388.1),
          ("G", "y", 360.75, -407.05, 371.65, -388.35),
          ("G", "x", 252.1, -420.7, 270.65, -409.7), ("H", "x", 251.95, -434.45, 270.35, -423.5),
          ("G", "x", 251.55, -449.65, 270.45, -438.4), ("H", "x", 251.25, -463.9, 270.15, -452.2),
          ("G", "x", 251.35, -478.6, 270.25, -466.8)],
    # the bar, its narrower east end, two links that stand further south, the wing, its south end and the small bay there
    mains=[("x", 268.0, -403.6, 373.55, -391.4, "none", "hip"), ("x", 366.0, -403.65, 376.85, -396.4, "none", "hip", 14.45),
           ("y", 300.05, -404.85, 303.15, -400.0, "hip", "none", 13.5), ("y", 357.05, -404.8, 360.75, -400.0, "hip", "none", 13.6),
           ("y", 254.9, -476.0, 267.3, -405.0, "none", "none"), ("y", 254.55, -480.9, 266.05, -470.0, "hip", "none"),
           ("y", 260.0, -483.4, 266.05, -477.0, "hip", "none", 14.4)],
    tower=dict(eave=13.85, ridge=16.85,
               roofs=[("y", 255.75, -410.8, 267.45, -391.1, "gable", "gable", 0.7, 0.1),
                      ("x", 255.75, -403.05, 275.7, -391.1, "gable", "gable", 0.2, 0.7)],
               outline=[(256.45, -410.1), (266.4, -410.1), (266.4, -401.87), (275.0, -401.87), (275.0, -391.2), (255.95, -391.2),
                        (255.95, -403.05), (256.45, -403.05)],
               flush=[(256.0, -391.2, 271.25, -391.1)],   # the bar's north eave stops where the tall block's wall stands flush
               window_faces=[(255.75, -397.08, (0.25, 0.5, 0.75))],
               pents=[([(255.0, -391.2), (255.0, -403.05)], 1.5, 2.0, 0.95)]),
    vents=[(x, y, 1.1, 1.1, 16.8, 14.8) for x, y in ((297.7, -397.5), (305.3, -397.6), (326.4, -397.1), (333.6, -397.1),
                                                    (355.0, -398.1), (362.3, -398.1), (261.9, -432.8), (261.8, -440.1),
                                                    (261.7, -461.4), (261.6, -468.7))]
    + [(272.6, -396.8, 1.4, 1.4, 18.2, 16.4), (261.5, -408.2, 1.4, 1.4, 18.2, 16.4)],
    porches=[(376.85, -400.9, 379.65, -394.5, [(378.1, -399.45), (378.15, -394.85)], "y"),
             (373.2, -396.4, 377.0, -394.5, [(373.35, -394.85)], "x"),
             (256.85, -485.3, 263.25, -479.65, [(257.4, -484.75), (262.35, -484.75), (257.55, -479.98)], "y")],
    # (the piers and the doors behind them: floor plan, exterior only, 25 Dec 2026; two piers stood in front of doors)
    ends=[(263.0, -483.4)], blank=[(257.3, -480.9)],                     # the wing's south end, as Peregrine's
    doors=[(374.93, -396.72, "glass"),                              # under the east porch, looking north (floor plan)
           (259.6, -481.5, "plain"),                                 # under the south porch, looking west (floor plan)
           (252.01, -472.7, "pale", 1.85),                               # the wing's west double door (floor plan): pale (seen)
           (267.2, -402.55, "glass", 1.85, 1.6)],   # across the corner
    block_in_outline=True,
    blocks=[dict(hide=[(252.75, -405.6, 256.45, -387.95, 10.4), (252.75, -391.2, 270.55, -387.95, 99.0)], top=9.95, depth=2.15,
                 faces=[((252.75, -405.6), (256.45, -405.6), "plain"), ((270.55, -391.91), (270.55, -387.95), "plain"),
                        ((270.55, -387.95), (252.75, -387.95), "north"), ((252.75, -387.95), (252.75, -405.6), "arch")],
                 windows={"arch": [(2, 0.11, 1.9, 2), (2, 0.53, 1.9, 2), (2, 0.90, 1.9, 2), (1, 0.11, 0.95, 1), (1, 0.90, 0.95, 1),
                                   (0, 0.11, 0.95, 1), (0, 0.90, 0.95, 1)],
                          "north": [(k, f, w, n) for k in range(3) for f, w, n in ((0.28, 0.95, 1), (0.55, 1.9, 2), (0.88, 0.95, 1))]},
                 arch_at=8.85, arch=(5.9, 4.4, 6.05), door=(3.8, 2.7, 1.75),
                 drip=[(271.25, -391.95), (271.25, -387.2), (252.35, -387.3), (252.35, -406.1), (256.5, -406.1)],
                 drip_z=9.7, pitch=0.235, run=(3.5, 3.95, 3.45, 3.5),     # up to the walls behind it
                 cap=[(252.75, -405.6), (256.45, -405.6), (256.45, -403.05), (255.95, -403.05), (255.95, -391.2), (270.55, -391.2),
                      (270.55, -387.95), (252.75, -387.95)])],
)

# the pavilion: a square shelter turned 45 degrees in the court between the halls
PAV = dict(c=(304.5, -440.0), half=6.3, edge=2.7, step=3.75, apex=5.0, upper=3.3, over=0.25, gap=0.3)


def pavilion(kit, H):
    """An open shelter: a two-tier pyramid roof on eight posts over a concrete floor."""
    cx, cy = PAV["c"]
    g = kit.ground(cx, cy)
    look, hit = kit.mesh(), kit.mesh()
    r = math.sqrt(0.5)

    def at(u, v, z):                                         # the pavilion's own axes: u to the north-east, v to the north-west
        return (cx + (u - v) * r, cy + (u + v) * r, g + z)

    def tier(h0, h1, z0, z1):                                # four planes from a square of half-side h0 up to one of h1
        for k in range(4):
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
            q = [(c * h0 - s * h0, s * h0 + c * h0, z0), (c * h0 + s * h0, s * h0 - c * h0, z0),
                 (c * h1 + s * h1, s * h1 - c * h1, z1), (c * h1 - s * h1, s * h1 + c * h1, z1)]
            H.face(kit, look, PAV_ROOF, [at(*p) for p in (q if h1 > 0 else q[:3])], (0, 0, 1))
            if z0 < 3.0:
                H.face(kit, look, "frame_white", [at(q[0][0], q[0][1], z0 - 0.2), at(q[1][0], q[1][1], z0 - 0.2), at(*q[1]), at(*q[0])],
                       ((c - s) * r, (c + s) * r, 0))
    a, u = PAV["half"], PAV["upper"]
    mid = PAV["edge"] + (PAV["apex"] - PAV["edge"]) * (a - u) / a - 0.25
    tier(a, u, PAV["edge"], mid)
    o, low = u + PAV["over"], mid + PAV["gap"]
    tier(o, 0.0, low, PAV["apex"])
    # the lantern between the two roofs: four boards on the lower roof's inner edge up to the upper roof's soffit, a dark
    # louvre in each, and the upper roof's edge and soffit
    for k in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        out = ((c - s) * r, (c + s) * r, 0)

        def side(h, v, z, c=c, s=s):                         # h out from the middle, v along the side
            return at(c * h - s * v, s * h + c * v, z)
        top = low - 0.1
        H.face(kit, look, "frame_white", [side(u, -u, mid - 0.02), side(u, u, mid - 0.02),
                                           side(u, u, top), side(u, -u, top)], out)
        H.face(kit, look, "steel_dark", [side(u + 0.01, v, z) for v, z in ((-u + 0.15, mid + 0.05), (u - 0.15, mid + 0.05),
                                                                         (u - 0.15, top - 0.03), (-u + 0.15, top - 0.03))], out)
        H.face(kit, look, "frame_white", [side(o, -o, top), side(o, o, top), side(o, o, low), side(o, -o, low)], out)
        H.face(kit, look, "frame_white", [side(u, -u, top), side(u, u, top), side(o, o, top), side(o, -o, top)], (0, 0, -1))
    H.face(kit, look, (0.62, 0.60, 0.55), [at(-a, -a, PAV["edge"] - 0.2), at(a, -a, PAV["edge"] - 0.2), at(a, a, PAV["edge"] - 0.2),
                                           at(-a, a, PAV["edge"] - 0.2)], (0, 0, -1))
    p = a - 0.6
    for pu, pv in ((-p, -p), (0, -p), (p, -p), (p, 0), (p, p), (0, p), (-p, p), (-p, 0)):
        x, y, _ = at(pu, pv, 0)
        for m in (look, hit):
            kit.box(m, "steel_dark", (x, y, g + (PAV["edge"] - 0.2) / 2), (0.2, 0.2, PAV["edge"] - 0.2), yaw_deg=45)
    kit.node("lmk_griffin_pavilion", look, "landmark")
    kit.collider("lmk_griffin_pavilion_collision", hit)
    kit.note("pavilion: square about 12.6 m a side turned 45 degrees at (304.5, -440.0), roof edge 2.7 m, top 5.0 m, two tiers",
             "2018 lidar (USGS 3DEP), 2023 orthophoto 15 cm looked at", "measured")
    kit.note("pavilion: eight posts, their places and size, white fascia (its floor is the ground layer's)",
             "posts not seen", "guess")
    kit.note("pavilion: how the two roofs join, a low lantern with dark louvres, 0.3 m from roof to roof, the "
             "upper roof 0.25 m "
             "past it: chosen; no public photo of the pavilion from the ground was found, the aerial shows only the upper "
             "roof's shadow on the lower one", "2023 orthophoto 15 cm looked at; the rest chosen", "guess")
    kit.note("pavilion roof blue, bluer than the halls' teal roofs",
             "2023 orthophoto and the University Village video, frame at 0:35, looked at", "seen")


PAV_ROOF = (0.055, 0.19, 0.30)          # flat blue metal, bluer than the halls' roofs (2023 aerial, H 0:35 frame)


def build(kit):
    H = shared()
    H.hall(kit, S)
    H.notes(kit, S, "0.3 m west and 0.9 m north")
    kit.note("entrance block: its roof edge is the truth outline (9.7 m, slope 0.235); the brick walls are set 1.3 m inside it "
             "under the eaves (x 253.65, y -388.6); arch on the west face at y -397.2; the tall block's west gable stands on a "
             "green band 1.5 m high", "2018 lidar for the roof; video frame of the west front for the rest", "seen")
    kit.note("the porches' brick piers, 0.6 m square, and the two doors under the porches (centres x 374.93 and y -481.5)",
             "floor plan, exterior only (piers and door swings outside the outer wall)", "measured")
    kit.note("a double door in the west face of the wing at y -471.77 (two swings)",
             "floor plan, exterior only (door swing on the outer wall)", "measured")
    kit.note("that door is solid and pale like Peregrine's wing door, at the foot of the brick, a walk to it (seen through "
             "trees); the east porch's door not made out in the porch's shade",
             "Street View May 2024, in words (worlds_src/street_view/pass3_guesses.yaml sv3-11, sv3-12)", "seen")
    kit.note("windows of the entrance block's north face (three to a storey)", "floor plan, exterior only (D-026)", "stated")
    g, E = kit.building(S["name"])["ground_u"], S["eave"]
    top = kit.mesh()                                          # the cut corner's flat roof at the wall top
    H.face(kit, top, H.ROOF, [(*CORNER[0], g + E), (*CORNER[1], g + E), (267.45, -403.08, g + E)], (0, 0, 1))
    kit.node("lmk_griffin_corner_roof", top, "landmark")
    kit.note("the court corner of the tall block cut across at 45 degrees (2.55 m) with a double glazed door in it; the "
             "east porch's door looks north under the porch roof (x 374.9; it was drawn in the east end wall)",
             "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("the cut corner the full height of the walls, its flat roof; the doors' kind", "chosen", "guess")
    pavilion(kit, H)
