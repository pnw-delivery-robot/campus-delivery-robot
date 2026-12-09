# Lawshe Hall's west front: the covered walk opened (8 Dec 2026)

Simulation inputs only. Sizes are estimates until someone measures them.

`python tools/campus_surface.py lines` found the walk beside the west car park running 29 m inside a solid
wall (x = -127, y -141 to -169): the model had Lawshe Hall as one block. Street View (Jul 2011; a camera stood
under the roof there) shows what is really there: a flat soffit with recessed lights on square brick piers,
open to the car park, with glazed entrance doors set back under it.

Built (`worlds_src/pnw_hammond_building_details.yaml`, `C.H. Lawshe Hall`):

- an open ground floor on the strip of the lidar roof outline that stands 4.2 m out from the rest of the west
  front: x -127.6 to -123.35, y -169.3 to -140.45, clear height 3.0 m (estimated);
- 6 square brick piers along the roof edge (count from Street View; positions spread evenly, size estimated).

The walk's line now runs under the roof, between the piers and the wall (`path_corrections`, estimated): it
used to pass through the pier row. The route graph keeps its ids; one link got four corners.

`west_front.jpg`: the front from the car park, and the lane under the roof looking south.

Lines through solid buildings: 308 m before, 280 m now. What is left is Peregrine Path's indoor part north
of the Student Union.

`tools/campus_walk_fit.py` no longer reads the photo under a roof outline. Beside this hall's cream wall the
photo shows the wall leaning, as a light strip, and the fit of PR #34 took that for 2.7 m of concrete walk.

Not known, not built: how deep the recess really is (the soffit looked at least 6 m deep), the doors, the
planting bed with boulders outside the piers, and whether the walk runs under the roof for its whole length.

## Checks (simulation only)

| Check | Result |
|---|---|
| `tests/campus_buildings_check.py`, `campus_walk_lines_check.py` | pass |
| `tests/campus_curb_test.py` | 6 of 6 (`curb_test.json`) |
| `tests/campus_route_drive.py --torque 2.26 --grip 0.5` | Calumet Hall reached in 420.1 s of simulated time; 308.3 m on pavement, 42.1 m on car surface, 0.3 m on lawn (`route_drive.json`) |
| `bash tests/ros_smoke.sh` | pass |
| `tests/campus_covered_walkway_test.py` | 4 of 4 (`covered_walkway_test.json`). It does not drive under this roof: its four cases are at the Student Union, Gyte and the service drive |
