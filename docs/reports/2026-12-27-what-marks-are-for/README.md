# Streets, marks and ramps as what they are for (campus round 7)

27 December 2026, on top of round 6. Simulation only. Nothing indoors was changed.

Jih: "some paints are indications for people to walk on and for the disabled to walk on ... it's not blobs and splats, draw what it is seen, use
logic." So the photo and the map data say where a thing is, and what it is for says what it is: a crosswalk joins two walks, an accessible
stall's hatched aisle leads to a way in, a curb ramp has a street before it and a walk above it, a driveway has a mouth and a sidewalk
goes across it.

## What changed

| Part | What |
| --- | --- |
| Public streets | 101 driveways with flared mouths and the sidewalk carried across; verges are lawn, not scraps of concrete; crossings, ramps and walks at 173rd Street's west edge; 169th Street's north crossings; bays end in square corners |
| Wheelchair ways | ramps at 21 access aisles; the Student Union's east door with a railed switchback ramp and canopy; Powers' west door with a railed ramp; Gyte's north-east landing; a wider bus lane ramp |
| North, core and south campus | walks as strips of one width instead of traced edges, the star plaza, islands and car parks with clean outlines, one asphalt for all car parks |
| Route map | links go up the real curb ramps instead of over the kerb beside them (`tools/campus_ramp_links.py`); the walkway lines stay the walks' middles |
| Ramp tops | the raised ground is cut 0.3 m past a ramp's top, so its smoothed corners no longer stand up to 45 mm out of the slope |

## The new check

`tests/campus_ways_check.py` rolls a 0.8 m wide wheelchair over the built ground, from the end of every painted crosswalk, from every blue
access aisle and from every curb ramp, and fails when it gets nowhere. On round 6 it finds 67 faults; on the first build of this round it found
29. The ledges beside ramps that `tests/campus_graph_check.py` counts went from 42 to the number under Results.

## Results

RESULTS

## To look at on campus

The photo is from 2023 and does not show these clearly. Each is a guess in the model until someone has looked. x is metres east, y metres north of
the campus frame's origin.

| Where | What to look at |
| --- | --- |
| Student Union, east door (55, 8) | how high the door is above the walk (0.45 m guessed) and where the ramp turns |
| Powers, west door | how high the ramp rises |
| Gyte | which door has the accessible ramp, and how high; the entrance facing the Union is level on 2011 pictures, so no ramp is built there |
| Gyte, north-east landing | a step or level |
| Access aisles at (-81, 338), (-70, 407), (148, 314) | the aisle ends at a kerb and the photo shows no ramp |
| All 21 aisles that got a ramp | a ramp, or level with the car park |
| 169th Street, north crossings (x -268, -172, -72, 27, 127, 226, 328) | red warning strips at the ramps, yes or no |
| 173rd Street, west edge (-276, -364) | ramp and landing under the tree |
| 172nd Street at Ontario and Wicker, 171st at Ontario | sidewalk and ramps under the trees |
| 171st Street, north side, x 76 to 215 | paving or lawn beside the kerb |
| Schneider Avenue (east y 265, 254, 118, 80; west y 280, -100) | driveways in the shade |
| Anderson, west side (-88, 348) | the level under the canopy and the yellow box |
| Student Union west walk (67, 0) to (76, 8) | does it go on to the alley |
| Round court (105, -385) | paving or mulch |
| Fitness Center, east doors (52, -438 to -462) | the paths to them |
| Calumet Hall | the plaza's and the east terrace's edges; built after the photo |
