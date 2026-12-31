# Streets, marks and ramps as what they are for (campus round 7)

27 to 29 December 2026, on top of round 6. Simulation only. Nothing indoors was changed.

Jih: "some paints are indications for people to walk on and for the disabled to walk on ... it's not blobs and splats, draw what it is seen, use
logic." So the photo and the map data say where a thing is, and what it is for says what it is: a crosswalk joins two walks, an accessible
stall's hatched aisle leads to a way in, a curb ramp has a street before it and a walk above it, a driveway has a mouth and a sidewalk
goes across it.

## What changed

| Part | What |
| --- | --- |
| Public streets | about 140 driveways with flared mouths and the sidewalk carried across; verges are lawn, not scraps of concrete; crossings, ramps and walks at 173rd Street's west edge; 169th Street's north crossings; bays end in square corners |
| Wheelchair ways | ramps at 21 access aisles; the Student Union's east door with a railed switchback ramp and canopy; Powers' west door with a railed ramp; Gyte's north-east landing; ramps at Anderson and the Schneider Avenue Building; a wider bus lane ramp |
| North, core and south campus | walks as strips of one width instead of traced edges, the star plaza, islands and car parks with clean outlines, one asphalt for all car parks; car park paint that was missing (stalls, wheelchair symbols, hatched aisles) |
| Route map | links go up the real curb ramps instead of over the kerb beside them (`tools/campus_ramp_links.py`); the walkway lines stay the walks' middles |
| Ramp tops | the raised ground is cut 0.3 m past a ramp's top, so its smoothed corners no longer stand up to 45 mm out of the slope |

## The new check

`tests/campus_ways_check.py` rolls a 0.8 m wide wheelchair over the built ground, from the end of every painted crosswalk, from every blue
access aisle and from every curb ramp, and fails when it gets nowhere. On round 6 it finds 67 faults; on the first build of this round it found
29.

## Results

The final build passes every check that needs no Unity (29 December, simulation only):

| Check | Round 6 | Now |
| --- | --- | --- |
| Crosswalks, access aisles and ramps that lead nowhere (`campus_ways_check.py`) | 67 | 2, both access aisles, listed below |
| Ledges beside a ramp under a cart's wheels (`campus_graph_check.py`) | 42 | 8, 7 after round 8, none on the Student Union to Calumet Hall route |
| Curb ramps, each whole and in its kerb (`campus_ramps_check.py`) | 162 | 343, 344 after round 8 |
| Route map | 348 points, 850 links | 334 points, 792 links (336 and 800 after round 8): what stood on one ramp is one point now; the route is 325.5 m |

In Unity (30 December, simulation only): no error and no new test failure; the cart drives the 325.5 m route in 537 s, never on lawn, at most 0.34 m off the line.

What Unity's pictures still show wrong:

1. The Student Union's east door ramp ends in lawn, about 9 m from the nearest walk. The ways check missed it: it does not look at ramps that belong to a building.
2. Woodmar Avenue, (-177, -445): grass across the driveway's mouth.
3. 173rd Street's west edge, x -280: a green hairline, and the street narrows abruptly.
4. Bus lane ramp: a stub of kerb and a ledge of 18 to 55 mm at x -74.4 to -74.8, beside where the cart drives.
5. Main drive crossing, y -260: small jogs where kerbs meet the ramps' sides.
6. 169th Street: ragged grass at a driveway's mouth, two narrow drives that stop at the model's edge.
7. A street view with loose bits of kerb beside a ramp and a notch between two slabs.
8. Peregrine Hall's car park: the hatched crossing has a ramp on one side and a kerb on the other.
9. The alley at x -119 starts bluntly in lawn; small notches in the plaza walks.

## Round 8 (30 December): seven of those nine worked on

Read again on the 2023 photo, and on the 2018 laser points for heights. In the model since `feat/campus-round-8`. Unity ran it on 30 December (simulation only): no error,
no new test failure, and the cart drives the route as before.

| Item | What was found | Now |
| --- | --- | --- |
| 1 | The old ramp stood in the wrong place: the laser points show lawn 0.9 m up there. The photo shows a curved concrete ramp from the court north of it, round a planted bed, to the bay between the two low side buildings | that ramp, 1.8 m wide, 0.82 m up over 10.6 m (1 in 13), rails, landing, door, bed and the paved court at its foot |
| 1, the check | it skipped ramps that belong to a building | `campus_ways_check.py` rolls down them too (Powers' and the Student Union's). It fails on round 7's ramp and passes on this one |
| 2 | Three such crossings and the car park's ladder were compared with the photo; ramps and kerbs are where the photo has them | nothing changed; the spot in Unity's picture was not found again |
| 3 | The two drives share one paved mouth | one mouth, one dropped kerb |
| 4 | The slope stopped short of the kerb beside it | it runs on under the kerb; the ledge is at most 14 mm |
| 3, 173rd Street | The street carried on beyond the model with one fixed width and a square end | it leaves with the width it has at the edge, cut along the edge (`CampusLifeBuilder.cs`). **Not good yet:** Unity still shows a thin green line across the road there and at 169th Street |
| 5 | The photo's ramps curve with the corner; the model can only draw straight ones | the foot of the ramp follows the corner as a straight line: the west corner since round 9, the east since round 10 |
| 6 | Mouths too wide, with ragged lawn; a kerb closed off the car park behind the middle one | three mouths with the photo's curves, and a slope down into the car park |
| 7 | A round of kerb stood alone between two ramps at (-38, 280) | the two ramps meet at the plaza's corner, as the paving on the photo does. Whether this was the picture's spot is not certain |
| 9 | The alley goes through to 173rd Street | drawn to the street with its own mouth; the notch in the walk west of the Student Union filled |

A reviewer who had built nothing looked at every place. Left from that look: small steps where the lawn meets a dropped kerb, the alley south of
y -430 about 0.7 m too narrow, a kerb jog at (-75, -33), a house walk at (-177, -438) that stops 0.6 m short of the kerb.

Unity's pictures also show, for the next round: kerb ends standing as stubs on the walk at the bus lane ramp and the main crossing; a hatched
crossing with a ramp at one end only (`car_park`); a flat dark grass bank, a sliver of grass and bushes through the rail at the Student Union's ramp;
the car park north of 169th Street cut off straight, with ragged lawn; a sharp ramp corner in the asphalt at the plaza corner.

Round 9 (30 December) closes the open sides of ramps. The green line at the street edges is gone, and a kerb narrows to nothing where the ramp beside it reaches the walk.
The hatched crossing in the residence car park is as the photo has it: it leads to an island's kerb.

Round 10 (30 December): the pale line across the lawns at the model's edge was a kerb with 25 cm of asphalt that the model drew round its own rim; the lawn reaches the rim now.
Warning strips on askew ramps end square, and concrete reaches the kerb at the car park exit on Woodmar Avenue. The alley at x -119 lies where the photo has it south of y -430.

Still missing: a north-south street along the model's west edge (its east kerb is at x -277, y -195 to -520 on the photo); the model has lawn there.

## To look at on campus

The photo is from 2023 and does not show these clearly. Each is a guess in the model until someone has looked. x is metres east, y metres north of
the campus frame's origin.

| Where | What to look at |
| --- | --- |
| Student Union, east door (55, -9) | where in the bay the door is, its size and canopy; whether the curved ramp has a level rest; the wall along the bed |
| Student Union, court at (59 to 76, -3 to 7) | the paving's edges under the trees, and whether the slope north of it has a wall |
| Car park north of 169th Street (286 to 299, 461) | how it gets up to the sidewalk |
| North car park's plaza corner (-38, 280) | whether both sides of the corner slope down to the car park |
| Powers, west door | how high the ramp rises |
| Gyte, basement door by the car park (-69, 137) | since 31 Dec a stair of eight risers and a ramp that turns once go down to it, about 1.3 m (2018 lidar): count the risers, and look at the rails, the door, and the ground right before the stair, where the lidar is already one step down (y 133.0 to 133.9) |
| Gyte, west yard (-94, 127) | a yard 2.7 m below the lawn with a stair and a door: which way the stair runs, and its rails |
| Gyte, window wells (north, west and south walls, courtyard) | 1.4 to 2.05 m deep, an open drop beside the lawn: is there a rail or a grating on each, and do the basement windows reach down into them (the model's end above the edge)? |
| Gyte, south door (-115.5, 75) | a landing 1.4 m up with steps: they end on the lawn in the model; is there a path? |
| Gyte, courtyard's west side (-75.5, 91 to 104) | the ramp up to the door, about 1 m: slope, rails, and whether it is the accessible way in |
| Gyte, north-east landing | a step or level |
| Access aisles at (-81, 338), (148, 314) | the aisle ends at a kerb and the photo shows no ramp |
| All 21 aisles that got a ramp | a ramp, or level with the car park |
| Residence car park, island at (235, -496) | whether the kerb is lowered where the hatched crossing meets it |
| 169th Street, north crossings (x -268, -172, -72, 27, 127, 226, 328) | red warning strips at the ramps, yes or no |
| 173rd Street, west edge (-276, -345) and (-276, -364) | how the ramp is bent round the corner; the southern one, under the tree, is a guess as a whole |
| Street at the model's west edge (x -277, y -104 to -520) | the street's width (9 m is a guess), an upright kerb or a flat gutter, the ten driveways, and its bend to the west at y -104 |
| 172nd Street at Ontario and Wicker, 171st at Ontario | sidewalk and ramps under the trees |
| 171st Street, north side, x 76 to 215 | paving or lawn beside the kerb |
| Schneider Avenue (east y 265, 254, 118, 80; west y 280, -100) | driveways in the shade |
| Anderson, west side (-88, 348) | the level under the canopy and the yellow box |
| Student Union west walk (67, 0) to (76, 8) | does it go on to the alley |
| Round court (105, -385) | paving or mulch |
| Fitness Center, east doors (52, -438 to -462) | the paths to them |
| Calumet Hall | the plaza's and the east terrace's edges; built after the photo |
| Main drive crossing (-24, -260) | the red strip goes round the corner in a curve on the photo; the model's is straight along it |
| Main drive, corner east of it (-13 to -4, -258 to -261) | whether the kerb is lowered all along the red strip, as drawn since 31 Dec |
| Housing car park islands (211 and 219, -496) | ramps through the island, or level |
| Kerbs beside doors: Gyte Annex (-9, 136), Porter's service door (70, 102), Fitness Center (46, -483) | a 15 cm step or level |
| Student Union (55, 8), Powers walk (70, 4), Gyte (76, 42), (-76, 42), (10, 23), (-24, 77), (-24, 130) | which strips are walk and which are planting |
| Plazas (-40, 280), (-39, 280), (-25, 125), (-20, 130), (-164, 40), (43, -39) | the pattern and edges of the paving |
| Woodmar Avenue (-155, -275), (-159, 243), (-232, 330) | the east walk and lawn edges under the trees |
| Woodmar Avenue south of 173rd (y -449 east, -494, -503 east) and at y 136 | the driveway mouths under the trees |
| Schneider Avenue (y 1, 4, 103) and the walk west of it (y 290 to 307) | driveway mouths and the walk in the shade |
| Alleys at x -119 (south of 173rd; hidden by branches at y -381 to -386) and x 279 (north of y -110) | what they are paved with, how far they go |
| 169th Street corners and verge (-84, 323), (-85, 325), (-72, 283), (-41, 366), (-10, 376), (-11, 355) | island, walk or lawn |
| North-east blocks (77, 280), (117, 305), (206, 350), (287, 384), (320, 243), (337, 244), (379, 355) | walks and drives in the shade |
| North of Gyte (-123, 242), (-112, 251), (-94, 248), (-93, 245), (172, 212) | walk edges; at (172, 212) a ramp or a drain |
| Edges of the model (-265, -5), (188, -163), (196, -163), (200, -402), (110, -402), (209, -58), (281, -335) | hidden by shade |
| 171st Street at Wicker Avenue, north-east corner (237, 48); its north verge; 170th Street | paving and ramps under the trees |
| Car park paint: arrow (155, 159), bay (86, 105) | which way it points |
| Building at (-100, -300) | newer than the photo: its outline |
| Patio (75, -405) | is there a way through to the walk |
| Lamps near Griffin Hall (115, -453), (130, -448) | lamps seen as shadows only, not in the model |
