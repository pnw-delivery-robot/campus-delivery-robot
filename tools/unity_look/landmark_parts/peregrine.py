"""Peregrine Hall: a long bar of eight bays along 173rd Street, a wing of four bays to the south (a T), grey-brown.

The tall block with a gable to the north stands in the middle of the bar, behind the three-storey brick entrance
block with its arch. At the west end, the east end and the south end of the wing a narrow stair bay stands out, four
storeys high; on the ground its hall runs on a little further, and a one-storey porch stands beside it. Every number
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
    patches=[((78.15, -414.7), (78.45, -421.1), [(78.15, -417.08), (77.7, -417.08), (77.7, -419.69), (78.45, -419.69)]),
             ((209.85, -422.6), (209.55, -415.6), [(209.85, -420.71), (210.3, -420.71), (210.3, -418.11), (209.55, -418.11)]),
             ((140.65, -484.3), (146.45, -484.3), [(142.17, -484.3), (142.17, -485.31), (144.8, -485.31), (144.8, -484.3)])],
    # how far inside the drip line the wall under each of its sides stands, in the outline's order after the patches
    # (floor plan, exterior only: its outer wall, 24 Dec 2026; 0 on a side that is a wall itself), metres
    eaves=[
          0, 0, 0, 0.61, 0.47, 0.71, 1.06, 0.85, 0.82, 0.73, 0.85, 0.82, 0.56, 0.85, 0.74, 1.1, 0.65, 0.93, 0.74,
          0.78, 0.63, 0.96, 0.92, 1.04, 0.74, 1.25, 0.74, 0.83, 1.01, 0.94, 0.56, 0.52, 1.0, 0.88, 0.27, 0.61, 1.08,
          0.92, 1.2, 0, 0, 0, 0.84, 1.32, 0.4, 0.72, 0.49, 1.12, 0.78, 0.79, 0.78, 0.81, 1.1, 0.84, 0.56, 1.2, 1.02,
          0.83, 1.03, 0.68, 1.15, 0.4, 1.15, 0.66, 1.21, 0.69, 0.84, 0.74, 0.83, 0.58, 1.02, 0.94, 1.05, 0.67, 0.8,
          0.83, 0.88, 0.56, 0.63, 0.93, 1.23, 0, 0, 0, 0.87, 0.62, 0.66, 0.61, 0.49, 0.82, 0.78, 0.6, 0.37, 0.71,
          0.31, 0.49, 0.04, 0.5, 0.29, 0.58, 1.02, 1.38, 0.91, 1.06, 0.89, 1.29, 1.09, 0.59, 0.69, 0.86, 0.58, 0.91,
          0.88, 0.94, 0.98, 1.13, 1.07, 1.22, 0.77, 0.67],
    # (G gabled | H hipped, direction of its ridge, x0, y0, x1, y1); no bay ends inside its wall: the wall's top would
    # stand out of the roof
    bays=[("G", "y", 81.05, -427.7, 92.05, -409.1), ("H", "y", 94.95, -427.8, 106.25, -409.1),
          ("H", "y", 108.85, -427.8, 120.05, -409.3), ("G", "y", 123.05, -428.0, 134.45, -409.3),
          ("G", "y", 153.85, -428.7, 165.25, -409.4), ("H", "y", 168.05, -428.6, 179.35, -409.5),
          ("H", "y", 182.15, -428.4, 193.15, -409.65), ("G", "y", 196.45, -428.6, 207.25, -409.85),
          ("G", "x", 134.35, -440.4, 153.25, -428.7), ("H", "x", 134.45, -454.05, 153.15, -442.8),
          ("H", "x", 134.15, -468.05, 153.15, -456.9), ("G", "x", 133.85, -482.4, 153.25, -470.7)],
    # the roofs over the links, end to end: (ridge direction, x0, y0, x1, y1, end at the low side, end at the high side
    # [, ridge height]); the last one is the small bay at the wing's south end
    mains=[("x", 78.3, -424.3, 128.0, -412.6, "hip", "none"), ("x", 128.0, -425.2, 144.0, -412.85, "none", "none"),
           ("x", 144.0, -425.2, 209.7, -413.2, "none", "hip"), ("y", 137.85, -484.3, 149.4, -420.0, "hip", "none"),
           ("y", 142.17, -485.31, 144.8, -481.0, "hip", "none", 13.45),
           # the stair bays at the bar's two ends (floor plan, exterior only), their ridges as low as the south bay's
           ("x", 77.7, -419.69, 82.0, -417.08, "hip", "none", 13.45), ("x", 206.0, -420.71, 210.3, -418.11, "none", "hip", 13.45)],
    tower=dict(eave=13.7, ridge=16.5, roofs=[("y", 138.25, -428.9, 149.85, -409.8, "gable", "gable", 0.8, 0.4)],
               outline=[(139.4, -428.1), (148.7, -428.1), (148.7, -410.2), (139.4, -410.2)],
               window_faces=[(144.05, -409.8, (0.2, 0.5, 0.8))],
               pents=[([(150.15, -409.35), (137.95, -409.35)], 0.05, 0.5, 0.85)]),
    # flue housings: x, y, size east-west and north-south, top and foot over the ground
    vents=[(x, -418.6, 1.1, 1.1, 16.5, 14.3) for x in (84.1, 102.6, 112.1, 130.8)]
    + [(x, -419.2, 1.1, 1.1, 16.5, 14.3) for x in (157.0, 175.6, 184.9, 203.6)]
    + [(143.6, y, 1.1, 1.1, 16.5, 14.3) for y in (-432.2, -450.7, -459.8, -478.5)] + [(143.9, -419.4, 2.0, 1.4, 17.6, 16.0)],
    # porch roofs: x0, y0, x1, y1, brick piers, direction of the ridge
    porches=[(74.7, -420.24, 79.36, -414.08, [(75.5, -414.83)], "y"), (208.66, -421.28, 213.33, -415.14, [(212.55, -415.89)], "y"),
             (139.15, -488.29, 145.36, -483.68, [(139.87, -487.54)], "x")],
    # the ground floor's stair halls under those roofs: x0, y0, x1, y1; the middle of the side open to the building; the
    # door out to the porch (x, y, kind) and the light beside it
    end_halls=[(75.26, -419.69, 77.7, -417.08), (210.3, -420.71, 212.74, -418.11), (142.17, -487.75, 144.8, -485.31)],
    hall_open=[(77.7, -418.385), (210.3, -419.41), (143.485, -485.31)],
    hall_doors=[(75.98, -417.08, "plain", 77.06, -417.08), (212.05, -418.11, "plain", 210.95, -418.11),
                (142.17, -486.96, "plain", 142.17, -485.93)],
    ends=[(143.485, -485.31), (77.7, -418.385), (210.3, -419.41)],           # south: parking video frame; plan: all three
    # no window beside the stair bays (south: parking video frame; west and east: floor plan, exterior only)
    blank=[(139.96, -484.3), (146.88, -484.3), (78.15, -414.79), (78.45, -421.85), (209.85, -423.0), (209.55, -415.6)],
    doors=[  # floor plan, exterior only (door swings on the outer wall): the two notches where the wing meets the bar,
           # a door on the north face of two links, a double door in the wing's west end
           (138.96, -426.5, "plain"), (149.5, -423.94, "plain"), (148.92, -426.6, "plain"), (148.92, -428.88, "plain", 1.2),
           (120.87, -413.74, "glass", 0.86), (165.1, -414.1, "glass", 0.86), (135.24, -434.43, "pale", 1.9)],
           # the wing's west double door: two solid pale leaves (Street View Jul 2011, pass3_guesses.yaml sv3-08)
    block_in_outline=False,
    blocks=[dict(hide=[(137.8, -413.9, 150.35, -407.45, 10.0)], top=9.6, depth=2.0,
                 faces=[((150.35, -413.98), (150.35, -407.45), "plain"), ((150.35, -407.45), (137.8, -407.45), "arch"),
                        ((137.8, -407.45), (137.8, -413.86), "plain")],
                 windows={"arch": [(2, 0.22, 1.9, 2), (2, 0.78, 1.9, 2)]}, arch=(7.0, 4.6, 6.6), door=(3.6, 2.6, 1.7),
                 drip=[(152.2, -414.0), (152.2, -406.8), (135.8, -406.8), (135.8, -414.0)], drip_z=9.33, pitch=0.235, run=3.3,
                 cap=[(137.8, -413.9), (150.35, -413.9), (150.35, -407.45), (137.8, -407.45)])],
)


def build(kit):
    H = shared()
    H.hall(kit, S)
    H.notes(kit, S, "0.1 m east and 0.5 m north")
    kit.note("entrance block: walls x 137.1 to 150.9, north face y -407.3, roof edge 9.33 m at x 135.8 to 152.2, y -406.8, "
             "slope 0.235: it stands north of the truth outline, which follows the tall block behind it; the porch behind the "
             "arch is 2.0 m deep", "2018 lidar: 158 returns at 9.3 to 10.1 m; the north wall from the roof edge less the "
             "plan's 0.5 m of eave, the doors' line behind the arch: floor plan, exterior only", "measured")
    kit.note("three stair bays, 2.7 m wide: they stand out 1.7 m from the west, east and south ends over all four storeys, "
             "a double window on each upper floor; on the ground their halls run 4.2 m out, with one door and one window onto "
             "an open porch beside them on one square pier, one hipped roof over hall and porch (6.3 m by 4.7 m). They were "
             "drawn as open porches with nothing above. Street View shows the porch, its one pier at the outer corner and "
             "its single door (worlds_src/street_view/peregrine_path.yaml), as the plan does; the truth outline has the "
             "same roofs about 1.2 m off the plan's place, so they stand past it. Siding, 2.75 m walls: chosen",
             "floor plan, exterior only; Street View Jul 2011 and May 2024, in words", "measured")
    kit.note("the double door in the wing's west end: two solid leaves painted pale like the siding, flush, no canopy, a "
             "concrete walk to it; in the east notch a white door with a glazed upper half faces east (which of the two "
             "plan doors there it is, and the other two doors, not made out); on the north face of the link east of the "
             "entrance no door was seen in Jul 2011 (the plan's door kept: the plan is newer)",
             "Street View Jul 2011, in words (worlds_src/street_view/pass3_guesses.yaml sv3-08 to sv3-10)", "seen")
    kit.note("doors from the floor plan's swings on the outer wall: in the west notch's east side (y -427.0, it was drawn in "
             "the notch's back), in the east notch's back (x 150.4, moved from 151.7) and two in its west side (y -426.1, "
             "-428.15), on the north face of the links at x 120.8 and 166.0 (as near the plan's 120.3 and 165.3 as the links, drawn 1 m too narrow, allow), a double door in the wing's west end (y -434.95); "
             "placed on the truth outline, which is the drip line, so each is within about 0.5 m of the plan's place along "
             "its wall; kinds not seen (solid in the notches, glazed elsewhere: chosen). Not drawn: "
             "two doors on the third floor of the links' south side (no stair "
             "or balcony outside them is known)", "floor plan, exterior only (door swings on the outer wall)", "measured")
