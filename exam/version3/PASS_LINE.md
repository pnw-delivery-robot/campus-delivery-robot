# The pass line of the trip exam, version 3

Written on 30 December 2026, before any trip of this version was judged. Simulation only.

**Everything in [version 2's pass line](../PASS_LINE.md) holds here, but for the one rule about spoiled drives below**: what passes, what is lost, what is dangerous, at most 4 of 100 lost and none
dangerous, and what is real and what is not. No number that was guessed changed. Version 2 stays as it was frozen; so does its result.

## What changed

Only how a lifted slab is drawn for the lidars and the curb sensors (`campus.py` here). Version 2 drew each as one straight board of 1.5 m. The simulated wheels felt the ground
plus every slab lifted there. The two are the same on level ground, and not the same

- over the top of a kerb ramp: the board stuck out over the slope, by up to 11 cm;
- at the foot of a ramp: the board lay under the slope, so the sensors saw 8 to 15 mm less than the wheels felt;
- where a slab reaches past the kerb beside the walk: the board hung level over it;
- where two slabs overlap: the sensors saw the higher one, the wheels climbed the sum of both.

Now the sensors see the ground that the wheels feel to within 1 mm, except within one drawn cell (25 by 50 mm) of a joint or a kerb. `exam/tests/test_version3.py` tries two such places.
Whoever worked on the slab edges found the fault; the author of version 2 checked it.

**Seeds.** 8400 to 8499, never driven before. 8300 to 8359 went to the first comparison of two fixes in this version, 8500 to 8539 go to the second. Whoever checks something else takes seeds from 8600 on.

**Do not compare a count of this version with the 68 of 100 of version 2.** The trips are others and so is the ground.

**Frozen again on 30 December**, after the first drives with this version had begun: `pairs.py` and `causes_after.py`, which judge a comparison, are now held by the checksums too. The world, the
rules, the guesses and the seeds are the same. **And again on 31 December**, before the second comparison (`main` at `84afbca`, the redrawn cart of 20.6 kg; the first one had the cart of 22.5 kg at `6a46978`): the
cart and the commit in `FROZEN.json` are the new ones, and `pairs.py` says more about what is missing or was spoiled. How it judges has not changed.

**One rule is another than in version 2, for comparisons only:** there a spoiled trip is driven again alone. In a comparison it is driven again two at a time first, and alone if it is spoiled once more. The slowest part of
a comparison is the driving, and a drive that is not in doubt by the exam's own measure is as good beside another one. The exam itself keeps version 2's rule.
