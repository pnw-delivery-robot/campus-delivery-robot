# The pass line of the trip exam, version 4

Written on 31 December 2026, before any trip of this version was driven. Simulation only.

**Everything in [version 3's pass line](../version3/PASS_LINE.md) holds here:** what passes, what is lost, what is dangerous, at most 4 of 100 lost and none dangerous. No number that was guessed changed. Versions 2
and 3 stay as they were frozen; so do their results.

## What changed

Only where the two curb sensors look (`sensors.py` here). Versions 2 and 3 read from `params/cart.yaml` where a curb sensor sits and how far it looks down, and not how far it is turned to the side. With pull request 145 both are turned
18 degrees outward, and versions 2 and 3 would go on simulating them straight ahead. With a turn of 0 the readings are the same to the last digit (`exam/tests/test_version4.py`).

**Use this version for every cart whose curb sensors are turned.** A comparison that began with version 3 is ended with version 3.

**Seeds.** 8700 to 8799, never driven before.

**Do not compare a count of this version with the 68 of 100 of version 2:** the trips, the ground and the cart are others.
