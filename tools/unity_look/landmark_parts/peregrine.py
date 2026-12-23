"""Peregrine Hall: a long bar of eight bays along 173rd Street, a wing of four bays to the south (a T), grey-brown.

The tall block with a gable to the north stands in the middle of the bar, behind the three-storey brick entrance
block with its arch. One-storey porches at the west end, the east end and the south end of the wing. Every number
below is in campus metres on the truth outline; where it comes from is in the notes (_halls.notes).
"""
import importlib.util
import sys
from pathlib import Path


def shared():
    """landmark_parts/_halls.py (a file whose name starts with an underscore is not run as a part)."""
    if "landmark_parts__halls" not in sys.modules:
        spec = importlib.util.spec_from_file_location("landmark_parts__halls", Path(__file__).with_name("_halls.py"))
        sys.modules["landmark_parts__halls"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["landmark_parts__halls"])
    return sys.modules["landmark_parts__halls"]


S = dict(
    name="Peregrine", key="peregrine",
    eave=12.4, ridge=14.7, ridge_bay=14.95,                 # metres over the ground; the truth layer's wall top is the eave
    siding=(172, 158, 146), link_siding=(125, 110, 100),    # sRGB: grey-brown bays, darker links
    brick_side=lambda x, y: y > -414.5,                     # brick storeys face the walk on the north side only
    # corners of the outline that are porch roofs, not walls: (first corner, last corner, what stands in for them)
    patches=[((78.15, -414.7), (78.45, -421.1), []), ((209.85, -422.6), (209.55, -415.6), []),
             ((140.65, -484.3), (146.45, -484.3), [(141.9, -484.3), (141.9, -486.2), (146.2, -486.2), (146.2, -484.3)])],
    # (G gabled | H hipped, direction of its ridge, x0, y0, x1, y1)
    bays=[("G", "y", 81.05, -427.7, 92.05, -409.1), ("H", "y", 94.95, -427.8, 106.25, -409.1),
          ("H", "y", 108.85, -427.8, 120.05, -409.3), ("G", "y", 123.05, -428.0, 134.45, -409.3),
          ("G", "y", 153.85, -428.7, 165.25, -409.4), ("H", "y", 168.05, -428.6, 179.35, -409.5),
          ("H", "y", 182.15, -428.4, 193.15, -409.65), ("G", "y", 196.45, -428.6, 207.25, -409.85),
          ("G", "x", 134.35, -440.4, 153.25, -428.9), ("H", "x", 134.45, -454.05, 153.15, -443.0),
          ("H", "x", 134.15, -468.05, 153.15, -457.0), ("G", "x", 133.85, -482.2, 153.25, -470.9)],
    # the roofs over the links, end to end: (ridge direction, x0, y0, x1, y1, end at the low side, end at the high side
    # [, ridge height]); the last one is the small bay at the wing's south end
    mains=[("x", 78.3, -424.3, 128.0, -412.6, "hip", "none"), ("x", 128.0, -425.2, 144.0, -412.85, "none", "none"),
           ("x", 144.0, -425.2, 209.7, -413.2, "none", "hip"), ("y", 137.85, -484.3, 149.4, -420.0, "hip", "none"),
           ("y", 141.9, -486.2, 146.2, -481.0, "hip", "none", 13.45)],
    tower=dict(eave=13.7, ridge=16.5, roofs=[("y", 138.25, -428.9, 149.85, -409.8, "gable", "gable")],
               outline=[(138.25, -428.9), (149.85, -428.9), (149.85, -409.8), (138.25, -409.8)],
               window_faces=[(144.05, -409.8, (0.2, 0.5, 0.8))],
               pents=[([(150.15, -409.35), (137.95, -409.35)], 0.05, 0.5, 0.45)]),
    # flue housings: x, y, size east-west and north-south, top and foot over the ground
    vents=[(x, -418.6, 1.1, 1.1, 16.5, 14.3) for x in (84.1, 102.6, 112.1, 130.8)]
    + [(x, -419.2, 1.1, 1.1, 16.5, 14.3) for x in (157.0, 175.6, 184.9, 203.6)]
    + [(143.6, y, 1.1, 1.1, 16.5, 14.3) for y in (-432.2, -450.7, -459.8, -478.5)] + [(143.9, -419.4, 2.0, 1.4, 17.6, 16.0)],
    # porch roofs: x0, y0, x1, y1, brick piers, direction of the ridge
    porches=[(75.55, -421.1, 78.3, -414.7, [(75.95, -420.7), (75.95, -415.1)], "y"),
             (209.7, -422.6, 213.25, -415.6, [(212.85, -422.2), (212.85, -416.0)], "y"),
             (139.6, -487.8, 145.6, -484.3, [(140.0, -487.4), (145.2, -487.4)], "x")],
    ends=[(144.1, -486.2)], blank=[(139.8, -484.3), (147.6, -484.3)],    # the wing's south end (parking video frame)
    doors=[(78.3, -417.9, "glass"), (209.7, -419.1, "glass"), (143.9, -486.2, "glass"),
           # floor plan, exterior only (door swings on the outer wall): the two notches where the wing meets the bar,
           # a door on the north face of two links, a double door in the wing's west end
           (138.05, -427.0, "plain"), (150.4, -424.9, "plain"), (149.55, -426.1, "plain"), (149.55, -428.15, "plain", 1.2),
           (120.8, -413.0, "glass", 0.86), (166.0, -412.9, "glass", 0.86), (134.35, -434.95, "pale", 1.9)],
           # the wing's west double door: two solid pale leaves (Street View Jul 2011, pass3_guesses.yaml sv3-08)
    block_in_outline=False,
    blocks=[dict(hide=[(137.1, -413.2, 150.9, -408.1, 10.0)], top=9.6, depth=1.6,
                 faces=[((150.9, -413.2), (150.9, -408.1), "plain"), ((150.9, -408.1), (137.1, -408.1), "arch"),
                        ((137.1, -408.1), (137.1, -413.2), "plain")],
                 windows={"arch": [(2, 0.22, 1.9, 2), (2, 0.78, 1.9, 2)]}, arch=(7.0, 4.6, 6.6), door=(3.6, 2.6, 1.7),
                 drip=[(152.2, -413.3), (152.2, -406.8), (135.8, -406.8), (135.8, -413.3)], drip_z=9.33, pitch=0.235, run=3.3,
                 cap=[(137.1, -413.2), (150.9, -413.2), (150.9, -408.1), (137.1, -408.1)])],
)


def build(kit):
    H = shared()
    H.hall(kit, S)
    H.notes(kit, S, "0.1 m east and 0.5 m north")
    kit.note("entrance block: walls x 137.1 to 150.9, north face y -408.1, roof edge 9.33 m at x 135.8 to 152.2, y -406.8, "
             "slope 0.235: it stands north of the truth outline, which follows the tall block behind it",
             "2018 lidar: 158 returns at 9.3 to 10.1 m; wall line from the roof edge less 1.3 m of eave (video frame)", "measured")
    kit.note("the double door in the wing's west end: two solid leaves painted pale like the siding, flush, no canopy, a "
             "concrete walk to it; in the east notch a white door with a glazed upper half faces east (which of the two "
             "plan doors there it is, and the other two doors, not made out); on the north face of the link east of the "
             "entrance no door was seen in Jul 2011 (the plan's door kept: the plan is newer)",
             "Street View Jul 2011, in words (worlds_src/street_view/pass3_guesses.yaml sv3-08 to sv3-10)", "seen")
    kit.note("doors from the floor plan's swings on the outer wall: in the west notch's east side (y -427.0, it was drawn in "
             "the notch's back), in the east notch's back (x 150.4, moved from 151.7) and two in its west side (y -426.1, "
             "-428.15), on the north face of the links at x 120.8 and 166.0 (as near the plan's 120.3 and 165.3 as the links, drawn 1 m too narrow, allow), a double door in the wing's west end (y -434.95); "
             "placed on the truth outline, which is the drip line, so each is within about 0.5 m of the plan's place along "
             "its wall; kinds not seen (solid in the notches, glazed elsewhere: chosen). The plan draws the end bumps as enclosed "
             "rooms with no door; kept as open porches with a single door, as worlds_src/street_view/peregrine_path.yaml "
             "records them (west end Jul 2011, east end Jul 2011 and May 2024) and two doors on the third floor of the links' south side (not drawn: no stair "
             "or balcony outside them is known)", "floor plan, exterior only (door swings on the outer wall)", "measured")
