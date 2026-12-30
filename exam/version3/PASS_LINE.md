# The pass line of the trip exam, version 3

Written on 30 December 2026, before any trip of this version was judged. Simulation only.

**Everything in [version 2's pass line](../PASS_LINE.md) holds here word for word**: what passes, what is lost, what is dangerous, at most 4 of 100 lost and none
dangerous, and what is real and what is not. No number that was guessed changed. Version 2 stays as it was frozen; so does its result.

## What changed

Only how a lifted slab is drawn for the lidars and the curb sensors (`campus.py` here). Version 2 drew each as one straight board of 1.5 m. The simulated wheels felt the ground
plus every slab lifted there. The two are the same on level ground, and not the same

- where a slab lies over the top or the foot of a kerb ramp: the board stuck out over the slope, up to 11 cm above what the wheels felt;
- where two slabs overlap: the sensors saw the higher one, the wheels climbed the sum of both.

Now the sensors see the ground that the wheels feel, everywhere. `exam/tests/test_version3.py` holds that. The slab edge session found it; version 2's author checked it.

**Seeds.** 8400 to 8499, never driven before. 8300 to 8359 go to the first comparison of two fixes in this version. Whoever checks a later fix takes seeds from 8500 on.

**Do not compare a count of this version with the 68 of 100 of version 2.** The trips are others and so is the ground.
