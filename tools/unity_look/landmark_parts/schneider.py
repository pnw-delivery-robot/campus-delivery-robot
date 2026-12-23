"""The Schneider Avenue Building (PNW, 2450 169th Street, east of Schneider Avenue): a low flat-roofed brick building of
two blocks, the long wing and the west block under one roof and the east block with its north part 0.35 m higher, the
east block's roof reaching 1.6 to 1.8 m past its south and east walls; the west entrance on Schneider Avenue, window
rows on the east block's south, east and north walls. Ground HVAC units south-east of it.

Outline and heights: the truth outline (OpenStreetMap's shape set on the 2018 lidar, worlds_src/pnw_hammond_extra.yaml);
roof levels and overhangs: the 2018 lidar; where windows and doors stand on the outer walls: Purdue's facilities floor
plans, exterior only (D-026). The site falls 3.5 m from 169th Street to the south end, the model's ground is flat:
heights are over the median ground round the walls, and one row of windows stands for both floors. Brick colour, window
heights and frames are guesses (no clear picture of the walls). Collision is the two blocks as plain prisms.
Simulation only.
"""
import math

BRICK = "brick_buff@0.74,0.64,0.58"
FASCIA = "steel_dark"                      # a dark flat fascia (Street View May 2024)
# the truth outline (18 Dec 2026), as two blocks, counter-clockwise; A: the long south wing and the west block
A = [(359.87, 361.84), (370.55, 361.84), (370.55, 392.29), (370.55, 423.88), (359.91, 423.88), (359.91, 412.3),
     (348.48, 412.3), (348.48, 385.62), (359.87, 385.62)]
B = [(370.55, 392.29), (395.52, 392.29), (395.52, 410.27), (383.33, 410.27), (383.33, 425.56), (372.05, 425.56),
     (372.05, 423.88), (370.55, 423.88)]
TOP_A, TOP_B, FASCIA_D = 4.85, 5.2, 0.45        # roof tops over the ground, the fascia's depth
# how far the roof reaches past each wall (lidar); 0 where the other block joins
OVER_A = (0.3, 0.9, 0.0, 0.3, 0.3, 0.3, 0.3, 0.6, 0.3)
OVER_B = (1.7, 1.6, 0.3, 1.8, 0.3, 0.3, 0.3, 0.0)
SILL, HEAD = 0.9, 2.4                            # the window row over the ground (guess)
# windows and doors on the outer walls, floor plan (exterior only): (from, to) along each wall in campus metres
WIN_B_SOUTH_X = (372.38, 373.56, 375.39, 376.58, 377.76, 378.93, 380.91, 382.10, 383.28, 384.46, 385.63, 386.81,
                 387.99, 389.17, 390.49, 391.67, 392.86, 394.03)                          # each 1.02 m wide
WIN_B_EAST_Y = ((397.88, 398.95), (399.08, 400.15), (400.27, 401.34), (401.48, 402.55), (402.68, 403.75),
                (403.88, 404.94))
DOOR_B_EAST_Y = ((396.68, 397.60), (405.22, 406.13))       # 23 Dec: were 1.1 m south and 0.7 m north of the plan's
WIN_B_NORTH_X = ((383.26, 384.27), (384.47, 385.49), (385.69, 386.71), (386.91, 387.93), (388.13, 389.15),
                 (389.35, 390.37), (390.57, 391.58), (391.79, 392.81), (393.01, 394.03), (394.23, 395.24))
WIN_NE_EAST_Y = ((410.37, 411.14), (411.26, 412.30), (412.43, 413.47), (413.59, 414.63), (414.76, 415.80),
                 (415.92, 416.96))
WIN_NE_NORTH_X = ((375.96, 376.98), (377.18, 378.19), (378.40, 379.41), (379.62, 380.64), (380.84, 381.85),
                  (382.06, 383.07))
WIN_A_WEST_Y = ((405.20, 406.01), (402.46, 403.27), (400.59, 402.41), (398.73, 400.54), (396.86, 398.67))
DOOR_A_WEST_Y = (403.32, 405.15)                                                          # a pair of leaves
WIN_A_SOUTH_X = ((354.57, 356.59), (356.64, 358.66))
DOOR_A_NORTH_X = (364.65, 365.46)
DOOR_A_END_X, WIN_A_END_X = (364.80, 365.83), (364.66, 365.71)                           # the south end
PIERS_Y = (368.2, 374.0, 379.8, 385.6, 391.4)    # brick piers on the long wing's side walls, 0.3 m wide, 0.15 m proud
# roof units where the 2023 aerial shows them, on block A or B; sizes from their shadows (+/- 0.5 m)
ROOF_UNITS = (((366.0, 410.5), (2.0, 3.0, 1.2), "A"), ((384.0, 399.5), (2.5, 2.5, 1.2), "B"),
              ((360.5, 388.0), (1.5, 1.5, 0.9), "A"), ((364.5, 375.0), (2.0, 1.5, 1.0), "A"))
SOUTH_CANOPY = ((365.3, 360.9), (2.4, 1.8), 2.7)                                          # centre, size, top
GROUND_UNITS = ((370.0, 349.0), (3.0, 5.0, 2.2))                                          # HVAC by the south block


def _offset_ring(ring, over):
    """The ring with each edge pushed out (right of travel) by its own distance; parallel neighbours get a step."""
    n = len(ring)
    out = []
    for i in range(n):
        a, p, b = ring[i - 1], ring[i], ring[(i + 1) % n]
        d0 = ((p[0] - a[0]) / math.dist(a, p), (p[1] - a[1]) / math.dist(a, p))
        d1 = ((b[0] - p[0]) / math.dist(p, b), (b[1] - p[1]) / math.dist(p, b))
        n0, n1 = (d0[1], -d0[0]), (d1[1], -d1[0])
        o0, o1 = over[i - 1], over[i]
        cr = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(cr) < 1e-6:                                         # straight on: a step between the two offsets
            out += [(p[0] + o0 * n0[0], p[1] + o0 * n0[1]), (p[0] + o1 * n1[0], p[1] + o1 * n1[1])]
            continue
        q0 = (p[0] + o0 * n0[0], p[1] + o0 * n0[1])
        q1 = (p[0] + o1 * n1[0], p[1] + o1 * n1[1])
        t = ((q1[0] - q0[0]) * d1[1] - (q1[1] - q0[1]) * d1[0]) / cr
        out.append((q0[0] + t * d0[0], q0[1] + t * d0[1]))
    return out


def build(kit):
    b = kit.building("Schneider Avenue Building")
    fp = [(p["e"], p["n"]) if isinstance(p, dict) else tuple(p) for p in b["footprint"]]
    if any(min(math.dist(p, c) for c in A + B) > 0.1 for p in fp):
        raise ValueError("schneider: the truth outline moved; this part is drawn on the outline of 18 Dec 2026")
    g = b["ground_u"]
    kit.replaces_building(b)
    m, hit = kit.mesh(), kit.mesh()

    def win(s0, s1, **kw):
        q = dict(s0=s0, s1=s1, z0=g + SILL, z1=g + HEAD, frame="frame_black", fw=0.06, recess=0.1, sill="concrete_pale")
        q.update(kw)
        return q

    def door(s0, s1, cols=1):
        return dict(s0=s0, s1=s1, z0=g, z1=g + 2.25, fill="door", door="door_dark", frame="frame_black", cols=cols,
                    recess=0.12)

    # ---- block A: the long south wing and the west block --------------------------------------------------------
    end = [door(DOOR_A_END_X[0] - 359.87, DOOR_A_END_X[1] - 359.87),
           win(WIN_A_END_X[0] - 359.87, WIN_A_END_X[1] - 359.87, z0=g + 2.75, z1=g + 3.75)]
    north = [door(370.55 - DOOR_A_NORTH_X[1], 370.55 - DOOR_A_NORTH_X[0])]
    # the west front (Street View May 2024): one glazed band from the ground to under the fascia, two tiers of panes,
    # the entrance a pair of glass doors with a light over them; the tiers' split and the band's top are chosen
    top_w = g + TOP_A - FASCIA_D - 0.2
    west = [win(412.3 - y1, 412.3 - y0, z0=g + 0.05, z1=top_w, rows=2, sill=None) for y0, y1 in WIN_A_WEST_Y]
    west.append(dict(door(412.3 - DOOR_A_WEST_Y[1], 412.3 - DOOR_A_WEST_Y[0], cols=2), door="glass_dark", z1=top_w))
    south = [win(x0 - 348.48, x1 - 348.48) for x0, x1 in WIN_A_SOUTH_X]
    wall_a = TOP_A - FASCIA_D
    kit.shell(m, None, A, g - 0.3, g + wall_a, BRICK, edges={0: dict(openings=end), 3: dict(openings=north),
              6: dict(openings=west), 7: dict(openings=south)}, open_edges=(2,), coping=None, roof="roof_membrane")
    for y in PIERS_Y:                                   # piers on both long walls of the wing (plan, exterior only)
        for x, s in ((370.55, 1), (359.87, -1)):
            if y < 385.6 or x > 360:
                kit.box(m, BRICK, (x + s * 0.075, y, g + wall_a / 2 - 0.15), (0.15, 0.3, wall_a + 0.3))
    ring = _offset_ring(A, OVER_A)
    kit.prism(m, FASCIA, ring, g + wall_a, g + TOP_A, top="roof_membrane", bottom=FASCIA)

    # ---- block B: the east block and its north part, 0.35 m higher ----------------------------------------------
    south = [win(x - 370.55, x - 370.55 + 1.02) for x in WIN_B_SOUTH_X]
    east = [win(y0 - 392.29, y1 - 392.29) for y0, y1 in WIN_B_EAST_Y]
    east += [door(y0 - 392.29, y1 - 392.29) for y0, y1 in DOOR_B_EAST_Y]
    north = [win(395.52 - x1, 395.52 - x0) for x0, x1 in WIN_B_NORTH_X]
    ne_east = [win(y0 - 410.27, y1 - 410.27) for y0, y1 in WIN_NE_EAST_Y]
    wall_b = TOP_B - FASCIA_D
    # the north part's north face (Street View May 2024, from 169th St): six tall windows in one band, two tiers of
    # panes, their foot hidden by shrubs (drawn from 0.45 m, chosen), up to under the fascia
    ne_north = [win(383.33 - x1, 383.33 - x0, z0=g + 0.45, z1=g + wall_b - 0.2, rows=2, sill=None)
                for x0, x1 in WIN_NE_NORTH_X]
    kit.shell(m, None, B, g - 0.3, g + wall_b, BRICK, edges={0: dict(openings=south), 1: dict(openings=east),
              2: dict(openings=north), 3: dict(openings=ne_east), 4: dict(openings=ne_north)}, open_edges=(7,),
              coping=None, roof="roof_membrane")
    kit.facade(m, BRICK, B[7], B[0], g + wall_a, g + wall_b)       # the step over block A's roof, facing west
    # a pale name board with dark letters on the brick west of those windows (seen; its size and height chosen)
    kit.sign(m, "UNIVERSITY POLICE", (375.5, 425.56), (372.6, 425.56), g + 1.7, g + 2.4, rgb=(0.12, 0.1, 0.08),
             back=(0.78, 0.72, 0.6), proud=0.04)
    ring = _offset_ring(B, OVER_B)
    kit.prism(m, FASCIA, ring, g + wall_b, g + TOP_B, top="roof_membrane", bottom=FASCIA)

    # ---- roof units, the south door's canopy, the HVAC units on the ground --------------------------------------
    for (x, y), (sx, sy, sz), blk in ROOF_UNITS:
        z = g + (TOP_B if blk == "B" else TOP_A)
        kit.box(m, "steel_grey", (x, y, z + sz / 2), (sx, sy, sz))
    (cx, cy), (sx, sy), top = SOUTH_CANOPY
    kit.box(m, "concrete_pale", (cx, cy, g + top - 0.15), (sx, sy, 0.3))
    for dx in (-sx / 2 + 0.15, sx / 2 - 0.15):
        kit.cyl(m, "steel_dark", (cx + dx, cy - sy / 2 + 0.2, g), 0.06, top - 0.3, 8)
    kit.node("lmk_schneider_walls", m, "building", building_id=b["id"])
    kit.prism(hit, "steel_grey", A, g - 0.3, g + TOP_A)
    kit.prism(hit, "steel_grey", B, g - 0.3, g + TOP_B)
    kit.collider("lmk_schneider_collision", hit, building_id=b["id"])
    yard, yard_hit = kit.mesh(), kit.mesh()                      # HVAC units by the south building, not this one
    (ux, uy), (sx, sy, sz) = GROUND_UNITS
    gu = kit.ground(ux, uy)
    kit.box(yard, (0.62, 0.63, 0.62), (ux, uy, gu + sz / 2), (sx, sy, sz))
    kit.box(yard_hit, "steel_grey", (ux, uy, gu + sz / 2), (sx, sy, sz))
    kit.node("lmk_schneider_yard", yard, "landmark")
    kit.collider("lmk_schneider_yard_collision", yard_hit, surface="structure")

    lid = "2018 lidar (USGS 3DEP, EPT points), research/geodata.md"
    kit.note("roofs: the east block and its north part 192.44 m, the long wing and the west block 192.10 m, over a median "
             "ground of 187.25 m round the walls: 5.2 and 4.85 m. The ground falls from 188.0 m at 169th Street to "
             "184.6 m at the south end: from 169th Street the building is about 1 m lower than drawn, from the "
             "south 2.5 m higher", lid, "measured")
    kit.note("roof past the walls: 1.7 m south and 1.6 m east of the east block, 1.8 m east of its north part, 0.9 m "
             "east of the long wing, 0.6 m south of the west block, about 0.3 m elsewhere (roof returns at full roof "
             "height that far past the walls); four roof units; a canopy 2.7 m high over the south door; HVAC units "
             "2.2 m high on the ground east of the south building", lid + "; 2023 aerial at 15 cm", "measured")
    kit.note("where windows and doors stand on the outer walls: 18 windows along the east block's south wall, six "
             "and two doors on its east wall, ten on its north wall, six on the north part's east and six on its "
             "north wall, the west entrance (a pair of leaves) between five windows on the west wall, two on the "
             "west block's south wall, a door on the north end and a door with a window over it on the south end; "
             "piers every 5.8 m on the long wing's side walls", "floor plan, exterior only", "measured")
    kit.note("the door on the south end belongs to the lower floor, 3.4 m under 169th Street's ground, where the real site "
             "is that much lower; on the model's flat ground it is drawn at the ground like the others, which are the "
             "upper floor's", "floor plan, exterior only; " + lid + "; drawn at the ground: chosen", "guess")
    kit.note("the name: Schneider Avenue Building (OpenStreetMap way 434951729, building=university); the address "
             "2450 169th St", "OpenStreetMap through Nominatim (ODbL), 18 Dec 2026", "stated")
    kit.note("brick colour (brown-buff), window sill and head heights (one row for both floors) except on the west "
             "front, roof unit sizes", "research notes (Street View, blurred), chosen", "guess")
    kit.note("west front: pale buff brick under a dark flat fascia; the windows and the entrance are one glazed band in "
             "dark frames from the ground to under the fascia, two tiers of panes; the entrance a pair of glass doors "
             "with a small flat canopy (not drawn); a name plaque and a round emblem on the brick (not drawn); the "
             "building stands above a retaining wall along the Schneider Ave sidewalk",
             "Street View May 2024, in words (worlds_src/street_view/pass3_guesses.yaml sv3-17)", "seen")
    kit.note("north part's north face, from 169th Street: six tall windows in one band (the plan's six), two tiers of "
             "panes, the dark fascia over them; a pale board reading UNIVERSITY POLICE on the brick west of them: the "
             "campus police are in this building's north part (May 2024)",
             "Street View May 2024, in words (worlds_src/street_view/pass3_guesses.yaml sv3-18)", "seen")
