# People from a class timetable, walked by SUMO

| | |
| --- | --- |
| State | kept: walking speed and cart pass, the shape of a day fails |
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

**Simulation only, and the crowd is invented.** 60 random days (seeds 401 to 460), which the repairs never saw. The cart
drives at 0.55 m/s, its normal speed since 26 December.

| Pass line | Result |
| --- | --- |
| 1. Shape of a day | **failed.** 3,820 walks compared, 0 % inside the band; the middle walk has 0.28 of the 4-hour count the formula expects. The busiest hour starts between 10:00 and 12:00 on 58 of 60 days |
| 2. Walking speed | passed, 1.32 m/s. This is mostly an input, so it shows only that SUMO does not slow people down wrongly |
| 3. The cart | **passed.** No trip of 60 stands still for 60 s, but one came close (52 s). The middle trip is 2.3 % slower than on an empty campus (579 s for 325.5 m), the slowest 11 %; 6 short stops in the middle trip |

**More people than we think?** With 2 times the people 0 of 20 trips got stuck and the middle trip was 2.1 % slower; with 3
times 0 of 20 and 3.2 %. These runs were added afterwards, so they are no pass line.

**Again on 30 December**, on the corrected campus and with the redrawn cart's width and braking read from `params/cart.yaml`; only the trips, seeds 401 to 460, and 501 to 520 for more people:
0 of 60 stuck, the longest stand 4 s, the middle trip 2.0 % slower, the slowest 5.9 %. With 2 and 3 times the people 0 of 20 each, 2.4 % and 2.2 %. The width
changed little: the old cart on the same campus gives the same middle trip within 0.1 %; single trips differ by up to 1.6 %, the longest stand by up to 1.5 s. The braking makes no difference here, because
either value stops the cart within one step of 0.25 s. So the shorter stand comes from what else changed since 26 December, most likely the corrected map. The longest stand is still at the corner named below.

**The first time, at the old speed of 0.80 m/s** (seeds 101 to 160): 1 of 60 stuck, for 132 s, and the middle trip 1.3 % slower. Both that trip and
the 52 s one stood at the same corner, 70 m west and 79 m south of the map's origin: the place to watch on a real test.

**What went wrong**

- *Line 1.* Our people bunch at class changes much more than on the five campuses of 1993. Two rounds of repairs (people who
  come late, leave early, classes off the main pattern; all from published numbers or marked as guesses) moved the
  middle walk from 0.19 to 0.24 to 0.28. A third round would only turn guesses until the number fits, so we stopped. Either PNW,
  where most drive in for classes, really bunches more, or our timetable is too tidy. The real class times or one count decide it.
- *A false pass.* The first cart trip "arrived" after 5 seconds: SUMO had dropped the cart because its start fell between two
  time steps. Arrival is now checked by place.
- *People locked face to face.* With SUMO's default strips, people on 2 m walks jammed for minutes (about 3,000 jams in one test). Keeping a third
  of the strips for the other direction stops it.
- *A number that did nothing.* Errands between classes were drawn for each day but never walked. Tidying the code showed it; the
  number is gone and all runs above were done after that.
- *Whole days with 2 and 3 times the people* were too slow to compute, so those runs cover only the time around the trip.

**Do not read into it:** SUMO lets people brush past the cart closer than real people would, so these runs say nothing about
contact or safety. No sensor is simulated, nobody walks in a group, stands around or crosses between cars, and walk widths
are the ones the campus is drawn with.

**Kept or dropped:** kept, for "where and when is it busy, and does the cart still get through". Not for absolute numbers of people until
somebody has counted.

**Do it again:** `python tools/campus_crowds check --campus DIR --out DIR --seeds 401-460`, with `--seeds 501-520 --people 2` (or 3) for more people.

**Next:** the real timetable, one 30-minute count, then the same people in Unity ([how](../campus-crowds.md)).
