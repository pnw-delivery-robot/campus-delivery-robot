"""University Services and the central heating and cooling plant.

University Services is a long low shed of tan ribbed metal under a shallow white gable; its glazed entrance near
the west end of the south wall is the one two walks run to: the design studio's, under a pale flat canopy with the
studio's name in pale letters over it (Street View, May 2024). The building the map calls "Purdue University Police" is PNW's Central Heating
and Cooling plant: a brick box with a pale entrance frame of narrow windows on the west and three flues on the roof.
Its node keeps the map's name; nothing here letters it.

Heights are the 2018 lidar's; where windows and doors stand along the outer walls is the floor plan's (exterior only,
D-026); the look is from PNW's campus video, Street View and the 2023 aerial, looked at, not copied. Simulation only.
"""

import math

TAN, TAN_TOP = "metal_ribbed_tan", "metal_ribbed_pale"
POST = (0.16, 0.12, 0.09)  # dark brown steel posts of the north wall
EAVES, RISE, FASCIA = 6.7, 1.0, 0.35  # University Services: ridge at 8.05 m
VENTS = ((124.9, 356.4), (136.8, 358.4), (146.6, 358.2), (157.6, 358.4), (142.2, 354.3), (132.5, 343.3))
BRICK, PALE = "brick_red_brown", "stone_pale"
P_ROOF, P_TOP, FLUE_TOP = 7.0, 7.5, 12.4  # the plant
FLUES = ((53.0, 288.6), (58.8, 288.6), (64.5, 288.6))
SKY = (
    (49.85, 292.4),
    (55.7, 292.4),
    (61.45, 292.4),
    (55.7, 283.3),
    (61.45, 283.3),
    (49.85, 275.65),
    (55.7, 275.65),
    (61.45, 275.65),
    (61.45, 269.65),
)


def services(kit):
    b = kit.building("University Services")
    g = b["ground_u"]
    kit.replaces_building(b)
    m, hit = kit.mesh(), kit.mesh()
    ring = [(114.25, 337.7), (176.85, 338.1), (176.65, 369.9), (114.05, 369.5)]  # counter-clockwise from the south-west

    def win(spans, z0=1.0, z1=2.4, **kw):
        return [dict(s0=a, s1=c, z0=g + z0, z1=g + z1, frame="frame_dark", recess=0.08, **kw) for a, c in spans]

    def door(a, c, mat="glass_dark", h=2.3, **kw):
        return dict(s0=a, s1=c, z0=g, z1=g + h, fill="door", door=mat, frame="frame_dark", recess=0.1, **kw)

    south = [door(13.3, 14.25)] + win([(14.3, 15.16), (15.38, 17.21)], 0.0, 2.3, cols=1)  # the west (studio) entrance
    south += win([(s, s + 1.12) for s in (20.88, 24.69, 28.35, 31.85, 35.51, 38.88)])
    south += win([(42.11, 43.54)], 0.0, 2.3) + [door(43.62, 44.52)] + win([(44.55, 44.91)], 0.0, 2.3)   # (21 Dec plan swings)
    south += win([(45.54, 46.71), (58.97, 60.19)])
    east = win([(2.79, 4.01), (5.84, 7.06), (27.48, 28.7)]) + [door(8.7, 10.3, "door_grey", cols=2)]
    east += [door(a, a + 4.0, "door_overhead", h=4.0) for a in (14.0, 21.0)]
    west = win([(17.42, 18.57)]) + [door(19.28, 20.18, "door_grey")]
    band = [(g + 5.0, g + EAVES, TAN_TOP)]
    edges = {
        0: dict(openings=south),
        1: dict(openings=east, zones=band + [(g - 0.3, g + 1.0, "concrete_light")]),
        3: dict(openings=west),
    }
    kit.shell(m, hit, ring, g - 0.3, g + EAVES, TAN, edges=edges, zones=band, coping=None, roof="ceiling")
    # the studio entrance: a pale flat canopy over the glazing and the studio's name in pale letters above it (Street
    # View May 2024, in words: worlds_src/street_view/pass3_guesses.yaml); sizes and heights chosen
    L0 = math.dist(ring[0], ring[1])
    d0 = ((ring[1][0] - ring[0][0]) / L0, (ring[1][1] - ring[0][1]) / L0)
    n0 = (d0[1], -d0[0])                                   # out of the south wall

    def on_s(s, out=0.0):
        return (ring[0][0] + d0[0] * s + n0[0] * out, ring[0][1] + d0[1] * s + n0[1] * out)
    kit.box(m, "precast_cream", (*on_s(15.25, 0.5), g + 2.75), (4.6, 1.0, 0.35), math.degrees(math.atan2(d0[1], d0[0])))
    kit.sign(m, "PNW DESIGN STUDIO", on_s(13.0), on_s(17.5), g + 3.15, g + 3.55, rgb=(0.86, 0.83, 0.74))
    cx, cy = sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4
    lx, ly = math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2])
    yaw = math.degrees(math.atan2(ring[1][1] - ring[0][1], ring[1][0] - ring[0][0]))
    kit.gable_roof(
        m,
        "roof_membrane",
        (cx, cy),
        (lx, ly),
        yaw,
        g + EAVES,
        RISE,
        overhang=0.5,
        fascia=FASCIA,
        gable=TAN_TOP,
        soffit="frame_dark",
    )

    def zr(y):
        return g + EAVES + FASCIA + RISE * (1 - abs(y - cy) / (ly / 2 + 0.5))

    for x, y in VENTS:
        kit.cyl(m, "steel_grey", (x, y, zr(y) - 0.05), 0.3, 0.7, 10)
    kit.box(m, "steel_silver", (145.9, 341.8, zr(341.8) + 0.2), (3.4, 2.4, 0.5))  # the roof unit on the south slope
    nw_, ne_ = ring[3], ring[2]  # posts up the north wall: twelve bays
    yaw_n = math.degrees(math.atan2(nw_[1] - ne_[1], nw_[0] - ne_[0]))
    for k in range(13):
        f = min(max(k / 12, 0.003), 0.997)
        x, y = ne_[0] + f * (nw_[0] - ne_[0]), ne_[1] + f * (nw_[1] - ne_[1])
        kit.box(m, POST, (x, y + 0.07, g + (EAVES - 0.3) / 2), (0.3, 0.14, EAVES + 0.3), yaw_n,
                faces=[(0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1)])
    kit.node("lmk_services_shed", m, "building", building_id=b["id"])
    kit.prism(hit, "steel_grey", ring, g + EAVES, g + EAVES + FASCIA + RISE)
    kit.collider("lmk_services_shed_collision", hit, building_id=b["id"])

    kit.note(
        "University Services: eaves 6.7 m, ridge about 8.05 m (lidar: eaves 6.3 to 7.1, ridge 7.2 to 8.2), "
        "ridge east-west; roof "
        "vents and the unit on the south slope from the aerial",
        "2018 lidar (USGS 3DEP), 2023 aerial (Indiana GIO, CC0)",
        "measured",
    )
    kit.note(
        "University Services: south wall: glazed entrance 13.3 to 17.2 m from the west corner, six 1.1 m "
        "windows, a second door at "
        "44 m (moved 0.67 m east with its side lights onto the plan's swing, 21 Dec); east wall: three windows and a double door; west wall: one window and one door",
        "floor plan, exterior only",
        "measured",
    )
    kit.note(
        "University Services: tan ribbed metal with a paler top quarter, pale concrete base on the east, "
        "white roof, dark deep "
        "eaves, two grey overhead doors on the east; no second row of windows for the part upper floor; dark posts "
        "dividing the north wall into bays (twelve, the count a guess)",
        "PNW campus video frames and Street View (looked at only)",
        "seen",
    )
    kit.note(
        "University Services: window and door heights, the overhead doors' places and size; the studio "
        "canopy's depth and height and the letters' size and height",
        "chosen",
        "guess",
    )
    kit.note(
        "University Services: the glazed entrance near the west end of the south wall is the design studio's: a glass "
        "door at the west end of its glazing, a pale flat canopy over it and PNW DESIGN STUDIO in pale letters above "
        "the canopy; the second south door (about 44 m) is a glass door with a side light (agrees with the plan)",
        "Street View May 2024, in words (worlds_src/street_view/pass3_guesses.yaml sv3-04, sv3-05)",
        "seen",
    )


def plant(kit):
    b = kit.building("Purdue University Police")
    g = b["ground_u"]
    kit.replaces_building(b)
    m, hit = kit.mesh(), kit.mesh()
    sw, se, ne, nw = (46.1, 264.31), (69.7, 264.51), (69.7, 310.01), (45.9, 309.81)
    ring = [sw, se, ne, nw]
    top = [(g + P_TOP - 0.2, g + P_TOP, PALE)]

    def door(a, c):
        return dict(s0=a, s1=c, z0=g, z1=g + 2.15, fill="door", door="door_grey", frame="frame_grey", recess=0.08)

    edges = {1: dict(openings=[door(21.0, 21.9)]), 2: dict(openings=[door(1.4, 2.3), door(14.9, 15.8), door(21.4, 22.3)])}
    kit.shell(
        m,
        hit,
        ring,
        g - 0.3,
        g + P_TOP,
        BRICK,
        edges=edges,
        parapet=P_TOP - P_ROOF,
        zones=top,
        coping=None,
        open_edges=(3,),
        roof="roof_membrane",
    )
    # the west wall by hand: brick, with the pale entrance frame (a door and eight narrow windows between fins) let into it
    L = math.dist(nw, sw)
    d = ((sw[0] - nw[0]) / L, (sw[1] - nw[1]) / L)

    def W(s):
        return (nw[0] + s * d[0], nw[1] + s * d[1])

    f0, f1, fh = 17.7, 27.5, 3.3
    kit.facade(m, BRICK, W(0), W(f0), g - 0.3, g + P_TOP, zones=top)
    kit.facade(m, BRICK, W(f1), W(L), g - 0.3, g + P_TOP, s_uv=f1, zones=top)
    kit.facade(m, BRICK, W(f0), W(f1), g + fh, g + P_TOP, s_uv=f0, zones=top)
    ops = [dict(s0=0.4, s1=1.3, z0=g, z1=g + 2.2, fill="door", door="glass_dark", frame="frame_dark", recess=0.15)]
    ops += [
        dict(s0=2.3 + 0.96 * i, s1=2.8 + 0.96 * i, z0=g + 0.5, z1=g + 2.9, frame="frame_dark", recess=0.2) for i in range(8)
    ]
    kit.facade(m, PALE, W(f0), W(f1), g - 0.3, g + fh, ops)
    kit.facade(hit, "steel_grey", nw, sw, g - 0.3, g + P_TOP)
    kit.facade(m, BRICK, sw, nw, g + P_ROOF, g + P_TOP)  # the parapet's back
    for k in range(1, 8):  # thin pale strips up the west wall
        s = L * k / 8
        if not f0 - 0.3 < s < f1 + 0.3:
            kit.box(m, PALE, (*W(s), g + (P_TOP - 0.3) / 2), (0.2, 0.06, P_TOP + 0.3), math.degrees(math.atan2(d[1], d[0])))
    for x, y in FLUES:  # three flues in a row, and the roof lights
        kit.cyl(m, "steel_dark", (x, y, g + P_ROOF), 0.45, FLUE_TOP - P_ROOF, 14)
        kit.cyl(m, "steel_dark", (x, y, g + FLUE_TOP - 0.5), 0.62, 0.5, 14)
        kit.box(m, "steel_grey", (x, y, g + P_ROOF + 0.3), (1.8, 1.8, 0.6))
        for dx, dy in ((2.4, 2.0), (-2.4, 2.0), (2.4, -2.0), (-2.4, -2.0)):  # four guy wires (their shadows, aerial)
            kit.beam(m, "steel_grey", (x + dx, y + dy, g + P_ROOF + 0.05), (x, y, g + P_ROOF + 3.6), 0.025)
    for x, y in SKY:
        kit.box(m, "concrete_pale", (x, y, g + P_ROOF + 0.25), (1.3, 1.6, 0.5))
    # outside: the cooling plant on the east, the fenced compound on the south with its two units and four bollards
    cool, cool_hit = kit.mesh(), kit.mesh()  # its own nodes: it stands 2 to 8 m off the wall
    kit.box(cool, (0.2, 0.27, 0.25), (74.5, 276.5, g + 1.3), (6.0, 5.0, 2.6))
    kit.box(cool_hit, "steel_grey", (74.5, 276.5, g + 1.3), (6.0, 5.0, 2.6))
    kit.node("lmk_services_cooling", cool)
    kit.collider("lmk_services_cooling_collision", cool_hit)
    for x, rgb in ((59.0, (0.72, 0.72, 0.7)), (64.5, (0.25, 0.45, 0.42))):
        kit.box(m, rgb, (x, 261.9, g + 1.1), (3.6, 1.8, 2.2))
    x0, x1, y0, y1 = 55.5, 67.5, 259.6, 264.3
    for a, c in (((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        for z in (1.0, 2.0):
            kit.beam(m, "steel_grey", (*a, g + z), (*c, g + z), 0.05, 0.05)
        n = max(2, int(math.dist(a, c) / 2.4) + 1)
        for i in range(n):
            t = i / (n - 1)
            kit.cyl(m, "steel_grey", (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, g), 0.04, 2.05, 6)
    kit.prism(hit, "steel_grey", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], g - 0.3, g + 2.2)
    for i in range(4):
        kit.cyl(m, (0.75, 0.55, 0.03), (56.5 + 3.3 * i, 258.9, g), 0.08, 1.0, 8)
    kit.node("lmk_services_plant", m, "building", building_id=b["id"])
    kit.collider("lmk_services_plant_collision", hit, building_id=b["id"])

    kit.note(
        "heating plant: roof 7.0 m, parapet 7.5 m; three flues to 12.4 m in an east-west row; the cooling "
        "plant east of it 2.6 m; "
        "the compound south of it 2.2 to 3 m; roof lights from the aerial; four guy wires to each flue, anchored about "
        "2.4 m east or west and 2 m north or south of it (their shadows in the 2023 aerial; height on the flue a guess)",
        "2018 lidar (USGS 3DEP), 2023 aerial (Indiana GIO, CC0)",
        "measured",
    )
    kit.note(
        "heating plant: west wall: an entrance frame 17.7 to 27.5 m from the north corner with a door and "
        "eight narrow windows; "
        "three doors on the north wall, one on the east",
        "floor plan, exterior only",
        "measured",
    )
    kit.note(
        "heating plant: red-brown brick with thin pale strips and a pale top course, pale frame round the "
        "entrance windows, a "
        "fenced compound and yellow bollards on the south; that it is the heating and cooling plant, not the police",
        "Street View and PNW's campus map (looked at only), research/buildings.md",
        "seen",
    )
    kit.note(
        "heating plant: the frame's height, window and door heights, the fence (rails, no mesh), the units' "
        "sizes and colours",
        "chosen",
        "guess",
    )


def build(kit):
    services(kit)
    plant(kit)
