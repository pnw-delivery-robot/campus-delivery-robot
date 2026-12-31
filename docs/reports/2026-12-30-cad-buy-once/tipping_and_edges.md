# What tips this cart, and what it gets stuck on (30 Dec 2026)

**Simulation only: nothing was pushed, driven or measured.** Asked by the project lead: it may not get stuck or tip over; tipping counts as never acceptable.
Model: the MuJoCo cart of 24 Dec ([`setup.sh`](sims/setup.sh) builds it), with today's weights and, for the first time, the two small front wheels.

## Tipping

**Two things tip it: a hard push by a person, and driving off a kerb at an angle. The redraw cures neither.**

- **The two trips of the frozen exam that tipped** (`trip-7123`, `trip-7128`, the cart before this one): somebody pushes 335 N sideways for a quarter of a second, 0.73 m up; somebody leans on it from behind with 118 N for 4.5 seconds. Played again with this cart in the exam's own model ([`replay_tips.py`](sims/replay_tips.py)): it tips in both, too.
- **1,500 trips with something wrong in each,** bumps, gusts, nudges, misplaced food, one weak wheel: **0 tipped.** (This model has no brakes in it: a stop is the resistors alone.) Without the two small front wheels in the model 13 did; with them the same 13 stay up. With everything two or three times worse than guessed, 2 and 15 of 300 tip, all from a nudge of 30 to 57 N on the move.
- **How hard a push it takes,** standing, brakes locked ([`pushes.py`](sims/pushes.py)):

| Steady push for 2 s, empty cart | Newton | About |
| --- | --- | --- |
| from the side, at the lower rails' top (0.40 m) | 168 | 17 kg |
| from the side, at the bucket's rim (0.61 m) | **85** | 9 kg |
| from the side, at the stop button (0.66 m) | about 77 | 8 kg |
| from the side, at the top of the mast (0.80 m) | 59 | 6 kg |
| from behind, 0.65 m | 103 | 10 kg |
| from the front, 0.65 m | 84 | 9 kg |

**At worst about 60 N at the rim, 55 on a 1:12 side slope:** the sum by hand with a caster turned inward and the wheels standing on their middles; the simulator's casters trail and its tyres are square, and a push of 6 s instead of 2 tips it at 70 N. Plan with 55. From behind and 20 to 40 degrees to one side 86 N is enough once the small front wheels grip sideways as real ones do (the model lets them slide).
**A slap is enough, too:** 200 N sideways at 0.67 m tips the empty cart in 0.10 s, 150 N in 0.16, 100 N in 0.30; with 5 kg of food 0.14, 0.21 and 0.45. So the stop button faces up since 30 Dec: a hand that hits it pushes the cart onto the ground.
A short shove (0.3 s) takes about 105 N there. 5 kg of food adds 13 N or so. Grip, 10 % more or less weight and a middle 20 to 30 mm elsewhere change these by a tenth at most. **So where and how hard people push matters most, and nobody has measured it.**

**Lighter means easier to push over, and that is a price of the brakes' target.** Sum by hand, a slow push from the side at the box's rim, casters turned inward (31 Dec):

| | 27 Dec, 22.51 kg | 30 Dec, 20.56 kg | with the near sensors, 20.57 kg |
| --- | --- | --- | --- |
| Empty | 68.5 N | 61.8 N | 61.7 N |
| 5 kg of food in the middle | 80.9 N | 72.2 N | 72.1 N |
| 5 kg of food badly placed | 77.9 N | 67.2 N | 67.1 N |

So the redrawn cart goes over with about a tenth less push than the one before. The two back sensors and the holes made for them change nothing. Looked for something light and cheap that raises it, found nothing worth buying: small wheels beside the rear corners touch the ground too late (0 to 7 N more, 0.3 kg, and the brakes fall to 1.98), casters 9 mm further out give 1.4 N, drive wheels 20 mm further out on each side 3 N.

Twelve screws fewer take 0.1 to 0.2 N off each, and the attack rounds of 31 Dec (20.31 kg) as much as 1 N in all.

**Off a kerb,** one wheel first ([`drops.py`](sims/drops.py)); the trips above have edges and bumps, no drops:

| Drop | Forwards at 0.55 m/s, met at 10 to 45 degrees | Backwards at 0.2 m/s, 10 to 45 degrees |
| --- | --- | --- |
| 8 cm | leans 15 degrees at most | leans 24 at most |
| 10 cm | leans 21 | **badly placed food: tips**; else leans 26 |
| 12 cm | empty stays up; with 5 kg it tips in 2 of 8 | empty stays up; with 5 kg it tips in 7 of 8 |
| 15 cm, a usual kerb (6 in) | empty stays up; **with 5 kg it tips in 7 of 8** | with 5 kg 7 of 8, empty 2 of 4 |
| 20 cm | **tips, empty or loaded** | tips nearly always |

Straight off (90 degrees) it stays up forwards from all of these; backwards it does not from 15 cm with badly placed food. **8 cm is the last height that never tipped it.** Stopping the motors once it leans does not save it. Until 31 Dec the curb sensors looked straight ahead, and when it drifted over an edge at under about 10 degrees, the wheel was over before they saw it. Now they look 18 degrees outward and by the sums the cart stands in time at every angle ([how](../../../cart_sensors/docs/curb-sensors.md)); nobody has tried it. **So the route still keeps half a metre from every drop over 8 cm, kerbs are crossed at ramps only, and nobody drives it backwards near one: nothing looks behind.** The model leaves out the drive plates' low edges: take the heights as rough.

**With a rider it runs away:** both brakes balance about 51 kg in all on 1:12. An empty cart with a 31 kg child on it rolls down; a 20 kg child leaves a factor of 1.26 on 1:12, 0.85 on 1:8.

**What would help, and why it is not drawn.** Wheels 40 mm further out on each side: 85 becomes 101 N; a metre wide: 124. Heavier (23 kg): 96. None stops a leaning adult, and the first two do not fit the 560 mm limit.
**What was changed:** the stop button faces up and sits 50 mm lower. **What is left to people:** somebody walks beside it, a "do not lean, sit or climb" label on the rim, no driving in gusts over 12 m/s, a daily look that the foam block is in its place.

## Slab edges

Eleven of the 13 trips that got stuck in the exam's first 44 ended at a raised slab edge of 15 to 40 mm. Those heights are guesses; the real route has not been measured.
1,000 random edges, 10 to 45 mm, grip 0.4 to 0.9, 0 to 5 kg of food, up to 40 degrees askew, one or both sides ([`edges.py`](sims/edges.py), [`edges_table.py`](sims/edges_table.py)). Stuck:

| Edge, mm | Straight (under 10 degrees), 0.55 m/s | Askew or at 0.3 m/s | From a stand, casters 0 to 25 cm before the edge |
| --- | --- | --- | --- |
| 10 to 15 | 0 of 15 | 0 of 83 | 0 of 39 |
| 15 to 20 | 0 of 20 | 2 of 89 | 4 of 42 |
| 20 to 25 | 0 of 20 | 9 of 74 | 13 of 52 |
| 25 to 30 | 3 of 13 | 19 of 72 | 21 of 45 |
| 30 to 35 | 5 of 14 | 31 of 74 | 37 of 46 |
| 35 to 45 | 24 of 28 | 132 of 152 | 114 of 122 |

**Count on 20 mm when it moves and 15 mm from a stand.** None tipped at an edge.

- **The casters are not the only ones that jam:** of the 410 stuck, 191 hung at the front drive wheels, 111 at the casters, 108 at the small front wheels. By hand: from a stand a driven wheel climbs its radius x (1 - cos(atan(grip))), that is 14 mm at a grip of 0.6 and 19 at 0.75. The exam's body model takes it that the drive wheels climb everything.
- **8 in casters gain nothing** (245 of 400 edges crossed; 241 with the 6 in ones), nor does a higher motor current (241) or the battery further forward (241). More grip does (277 with 0.2 more).
- **Driving helps as much and costs nothing:** meet an edge straight, at full speed, and do not stop just before it.
- Softer or harder contact in the model moves the total by 4 to 10 points of a hundred, not the order.

## Kept as an idea: a rear axle that gives

Both casters on one beam that can rock about 4 degrees, or on a stiff spring, so that all four wheels stay loaded when one stands on an edge. Same casters.

| | As drawn | Rocking rear axle |
| --- | --- | --- |
| Stuck, edges of 15 to 25 mm | 28 of 257, 11 % | 3 of 257, 1 % |
| Stuck, edges of 25 to 30 mm | 43 of 130, 33 % | 11 of 130, 8 % |
| Steady push that tips it, from the side / from a rear corner, 2.5 kg of food | 84 / 89 N | 75 to 82 / 82 to 89 N |
| Short shove from a rear corner | 129 N | 105 to 112 N |

It would weigh 0.1 to 0.45 kg and cost about 40 USD (both guessed). The brakes have nothing to spare: with it they hold 1.99 to 1.96 times the cart's pull, under our aim of 2. For 2.0 each brake would have to hold 2.01 to 2.04 N.m, not the 2.0 its maker states; the next size up was priced at about 325 USD more for both.
**So it is not drawn.** It is worth it only if real edges over 20 mm turn up on the route, and it brings the cart nearer to tipping.
