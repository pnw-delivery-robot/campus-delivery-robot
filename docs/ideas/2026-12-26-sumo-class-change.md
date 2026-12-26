# People from a class timetable, walked by SUMO

| | |
| --- | --- |
| State | running |
| Who | an agent, asked by jih |
| Tool and version | Eclipse SUMO 1.29.0 (`eclipse-sumo` on PyPI), https://sumo.dlr.de, EPL-2.0 |
| Where it ran | computer only: SUMO on the route graph of this repo. Not Unity, not the bench, not the real cart |

## Part 1: before the run

**We think this could work because** the walking people in our Unity campus follow numbers somebody chose, so a good
trip there says little about a busy campus. A class timetable decides when and where people walk, and SUMO can walk
them on our own map and count them per walk and quarter hour, which is also what Andre's rerouting needs.

**What we compare it with:** counts from five other US campuses (short counts, Transportation Research
Record 1405, 1993, paper 7), walking speeds measured from video at two universities (ETH Zurich, University of Cyprus),
and the same cart trip on an empty campus.

**Pass lines** (every number a person chose is drawn again for each day, from its low to its high value):

1. *Shape of a day.* From a 5-minute count that starts 10 minutes before the busiest class start, the 1993 formula
   predicts the 4 hours around it. On the walks with 20 or more people in those 5 minutes, the simulated 4-hour count is
   inside the formula's own error band (23 %) on at least half of them. The campus' busiest hour starts between
   10:00 and 12:00.
2. *Walking speed.* The mean speed of people walking freely is between 1.2 and 1.5 m/s (measured: 1.21 to 1.53 at three
   places; 0.85 in a dense, standing crowd).
3. *The cart.* 60 trips from the Student Union to Calumet Hall that leave in a weekday's busiest class change, each on
   another random day: at most 3 stand still for 60 s or more in one go because of people, and the middle trip is at
   most 25 % slower than on an empty campus.

**We drop it if:** line 1 or 2 still fails after three rounds of repairs that do not touch the pass lines, or one
campus day takes more than 30 minutes to compute.

**What a pass would not prove:** that PNW has this many people on these walks. The class times, buildings and shares are
partly guesses until someone counts, and the comparison campuses are bigger and in the south. SUMO's people walk in
narrow strips and give way politely; the cart's sensors are not simulated, only its stopping rule. Nothing here is
evidence about the real cart.

Written on 2026-12-26, commit: the one that adds this file.

## Part 2: after the run

Not run yet.
