# Can the cart steer round the edges between slabs?

30 December 2026. **Simulation only, not tested on hardware.** It is off: `slab_edges:=true` switches it on. Nothing that stops the cart was changed.

In the [trip exam](../2026-12-30-trip-exam/README.md) raised and sunken slabs ended 23 of 100 trips, more than anything else. Jih, 30 December: "i dont want the
robot getting stuck or tipped".

> **Repaired on 31 December.** Sixty whole trips driven by somebody else showed a fault in the first version: it stopped for good at steps down that the cart takes. The
> tables here are the first version's; what changed, with its own numbers, is under [Steps down, repaired](#steps-down-repaired-31-december).

## The answer

Yes, where part of the walk is level. That was 6 of the 23 lost trips. In 11 more the edge covers the whole walk and is too much for the cart: it now stops short of it and calls a
person. Those trips still fail, but no wheel is stuck. Five are smaller edges over the whole walk, which it meets as before, and one is a fault of the exam (below).

| Where the exam's trips were lost | Today's code | With the edges |
| --- | --- | --- |
| Edge on part of the walk, 6 places: got past it | 1 of 18 drives | **24 of 24** |
| The same drives: arrived 20 m further on | 1 of 18 | 21 of 24 |
| Edge over the whole walk, too high or too deep, 12 places, one drive each | 11 ended at the edge, most of them on top of it; 1 arrived | **12 of 12 stopped with the wheels 1.0 to 4.0 m before it** and called a person |
| 32 places where the exam's trip had gone well | 26 of 32 arrived | 24 of 32 arrived |

The twelfth place is trip 7185, which the exam counts as "no way through" beside a parked object; it is a step of 58 mm. The one that arrived with today's code is a step down of 33 mm (trip
7163), near the limit of what the curb sensors call a drop. There the new program gives up a trip that can go well.

The three drives that did not arrive lost their place 14 m after the edge, all in trip 7148, where 73 % of the parked cars had changed. In the last row six
drives fail either way: they begin in the middle of a trip and lose their place. **One of the other two is a real loss:** the cart waited 30 s before a 25 mm step down that
it took in the end, came to the next edge, 27 mm up, too slowly and jammed. Today's code took both (trip 7118). The other (7179) had no edge near it: people stood where the
piece ends, and Nav2 gave up on the last metres.

These are pieces of the exam's trips, 30 m or so around the place, not whole trips, and the program was built while looking at these same trips. The fair
test is somebody else's, on fresh seeds from 7200 on.

## What it does

1. **Finds the step.** The 3D lidar's points of the last 5 s are laid on each other with the wheels' help. Along many lines across the way it asks: does the ground
   on the far side lie higher or lower than on the near side? Averaging makes 2 cm visible under 1.2 cm of noise. It sees a step from about 1.5 cm, 3 to 4 m ahead.
2. **Decides.** An edge with level walk beside it becomes a wall for the planner, so the cart passes on the level side. An edge the cart cannot take becomes a wall
   even if nothing is free beside it: the planner finds no way and a person is called, metres before a wheel stands against it. An edge it can take, over the whole
   walk, is no wall.
3. **Gives way.** If something else blocks the level side and Nav2 finds no way for 8 s, the walls of edges it can take go for 6 s.

The walls go to the planner's and the controller's maps and nowhere else. The collision monitor and the safety monitor never hear of them.

What the cart takes at its usual speed is a setting, `edge_climbs`. **These drives were made with the exam's cart, the one before 30 December's redraw: 28 mm up.** CAD's
simulation gives the redrawn cart 20 mm, so that is what the program starts with now. That cart will go round more edges, and call a person at more of them. It was not driven
here. Down it was 24 mm for both. That was wrong: see the next part.

## Steps down, repaired (31 December)

The trip exam's author drove 60 fresh whole trips with this program and the position fix, old cart, against the main of that day ([pull request
127](https://github.com/pnw-delivery-robot/campus-delivery-robot/pull/127)). 34 arrived, 20 without. But 15 ended stopped short of an edge, and at five of those, steps down of 25 to 32 mm,
the other side simply drove over.

**What was wrong:** one limit of 24 mm for steps down, taken from what the curb sensors might call a drop. It is not what the cart can take, and the curb sensors do their own stopping.

**The limits now,** for the redrawn cart in `params/cart.yaml`, simulation only:

| | Limit | Why |
| --- | --- | --- |
| Step up | 20 mm (`edge_climbs`), as before | casters, small front wheels and drive wheels jam above it ([CAD's drives](../2026-12-30-cad-buy-once/tipping_and_edges.md#slab-edges)) |
| Step down over the whole walk | **40 mm** (`edge_drops`), was 24 | see the next table |
| Step down that ends on the walk, no room beside it | 24 mm, as before | one side stands low, the other high: of 240 drives for each height 3 to 20 in 100 hung at the low part's border, at any height |
| Step down into a sunken slab or a gutter that comes up again by more than 18 mm | 20 mm | it would roll in and not get out |

Driven off a step in MuJoCo ([`steps_down.py`](steps_down.py)): slopes to 1:12, 40 degrees askew, grip 0.4 to 0.9, 5 kg of badly placed food, hard braking with the wheels
on both sides of the edge and on again from a stand, two hardnesses of contact.

| Step down | Got off it | Largest tilt |
| --- | --- | --- |
| 15 to 40 mm | 1,200 of 1,200 | 8 degrees |
| 50 mm | 200 of 200 | 10 degrees |
| 60 mm | 163 of 200, the rest hung at it | 12 degrees |
| 80 mm | 111 of 200, the rest hung at it | 17 degrees |

None tipped. In a second set with everything bad at once (1:12 downhill, badly placed food, hard braking) 40 mm gave 9 degrees. The cart before the redraw does the same.

**It must not roll into a hole.** The first checker found that: the ordinary sidewalk slab that has sunk by 3 cm. The cart rolls in and hangs at the far edge. So `sunken.py` asks, once a step down is
found, whether a step up behind it is needed to explain the ground. A ramp explains it better? Then it is none.

| Made-up drives with rough, sloping ground and people ([`sunken_drives.py`](sunken_drives.py)) | |
| --- | --- |
| Slabs sunk by 27 to 40 mm, 0.3 to 2.5 m long: a wall until the end | 62 of 65 |
| Single steps down of 22 to 38 mm: no wall | 99 of 100 |

**In the whole chain,** with Nav2 and the exam's people and sensors, pieces of about 20 to 35 m:

| | Today's code | This, before the repair | Now |
| --- | --- | --- | --- |
| The 9 stretches of the 60 trips where it stopped at a step down (the exam's cart): got past | not driven in pieces | 0 of 9 | **8 of 9,** 16 of 16 drives; the ninth loses its place before the step |
| 20 fresh steps down of 22 to 49 mm over the whole walk (redrawn cart): arrived | 14 | 6 | **14** |
| 16 more, 22 to 36 mm | 11 | not driven | **11** |
| 10 fresh steps, up or down, on one half of the walk: arrived | 8 | not driven | 8 |
| 6 sunken slabs of 28 to 33 mm, 1 to 2 m long | 4 hung at the far edge, 1 got over, 1 stopped before it | not driven | **5 stopped before it,** 1 rolled in |

**What still stops it, of the 15 trips.** Six are steps up of 31 to 58 mm over the whole walk: 8315, 8317, 8319, 8328, 8352, 8358. **No steering saves those.** Four are too high for that cart at any speed, the
other two are a matter of luck with the grip. They need a smoother route or a person. The other nine were eight steps down and one that was not there: two crossing edges, 20 mm up and 15 down, read as one of 33 mm.
Eight of these nine are passed now, among them two edges that cross, 43 mm together (8311). The ninth is 8309.

**Not touched:** the curb sensors' drop-off stop, the safety monitor, the collision monitor. Above about 34 mm the curb sensors often stop the cart at a step down, with this program or without.

**Who tried to break it:** two more agents. The first found the sunken slab and that a step of 60 mm can hang the cart on hard ground (40 keeps its margin). In about 3,000 drives nothing tipped it but
shoves of 100 N. The second made the check for sunken slabs miss 38 of 100 on rough, askew ground and see one in short ramps; both are repaired, with its own drives as the measure.

**Still wrong:** a sunken slab longer than 2.5 m is seen only from inside. One of six in the whole chain was seen too late. A ramp of 30 cm or shorter behind a step looks like a step up. A half step with less than 0.5 m of level
walk beside it counts as a whole one.

## What was tried

| | Result |
| --- | --- |
| Finding edges: 136 made-up drives with the exam's sensors | 132 right. One 30 mm edge is a wall by design; three times a wall was invented just behind an edge of 40 to 48 mm |
| Drives without any edge, past ramps, bins and bicycles | no wall in 48 |
| An edge the cart cannot take, over the whole walk | stopped short of it in 40 of 40 made-up drives |
| Meeting an edge squarely through a "gate" | **thrown away:** an attacker's drives stopped at it in 17 of 18, and it gained nothing in 15 |

## Three lost trips that say nothing about the cart

While looking for causes, a fault in the exam's made-up campus turned up. It draws a lifted slab as one straight board.

- **Trips 7131 and 7192:** the board reaches over the top of a kerb ramp and hangs in the air, up to 5 cm over the ground that the wheels feel. The sensors see its end as a drop, rightly.
- **Trip 7137:** two boards lie over each other. The wheels climb both, 45 mm; the sensors see one, 28 mm.

The exam is frozen and stays as it is. In its next version the boards have to follow the ground.

## Who tried to break it

Two agents who had not written it. The first broke a good deal. The worst four, repaired and tried again with its own scripts:

| What broke | Before | Now |
| --- | --- | --- |
| Someone stands in the way for 9 s, then the cart drives over the edge after all | 9 of 10 | 1 of 10 |
| A board is taken away and its wall stays | stayed | gone, 2 of 2 |
| A stone 6 cm high closes a walk with a metre free beside it | 11 of 16 | 0 of 16 |
| The program dies and its last walls stay for good | stayed | Nav2 stops the cart after 2 s, the program starts again |

The second found nothing that weakens a stop, and three small faults: an edge read too low at first stayed no wall, one read too high at first stayed a wall, and
a crash when no ground is in sight. They are corrected and are tests now. It also compared Nav2's settings with the switch off: the same as before, to the byte.

## What is still wrong

- **Tall steps read 3 to 5 mm low** while the cart drives. An edge of 33 to 36 mm can pass for one it takes.
- **Uneven paving:** waves of 4 mm (rms) gave no false wall in 14 drives, 6 mm gave some in 3 of 14. None closed the walk. A smooth hump of 5 cm with a slope of 12 to
  17 % does close it, 4 of 4: a person is called.
- **Two different steps side by side,** say 60 mm up on the right and 35 mm down on the left: only the surer one is told. The cart still stopped a metre short, 3 of 3.
- A wall that is lifted stays in somebody's shadow until they leave.
- **Slanted edges it can take** are met as they come. CAD's rule says that costs 0.4 mm of height for each degree over 15.
- It takes 22 ms for each turn of the lidar here, 0.12 to 0.35 s on a Raspberry Pi 5 by estimate. **Never measured on a Pi.**

## What the simulation flatters

The slabs are perfectly flat, the lidar's noise has no bias, and the pavement has no real roughness. How high real edges stand on the route nobody has measured; the
exam's heights are guesses. **The Unitree L2 was never tried on a real 2 cm step. That test comes before this is switched on:** put the lidar on a table 0.8 m up,
a 2 cm board on the floor 3 m ahead, and look at `/nav/edges_seen`.

## Do it again

```bash
cd cart_navigation && python -m pytest -q test/test_slab_edges.py
python docs/reports/2026-12-30-slab-edges/sunken_drives.py slab 600 635     # from the repository's top folder
# RUN: the exam's recorded trips. CHECKOUT: with slab_edges "true" and edge_climbs "0.028" as defaults in navigation.launch.py, for the exam's cart
bash exam/quick.sh RUN --out OUT --repo CHECKOUT --jobs 2 --trips 7102 7115 7124 7135 7144 7148
```
