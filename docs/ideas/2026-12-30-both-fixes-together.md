# Do the two fixes for lost trips work together?

| | |
| --- | --- |
| State | running |
| Who | Claude, for Jih, who asked for it on 29 December 2026: "A separate agent that did not write the fix reruns the exam on fresh seeds" |
| Tool and version | our own [trip exam, version 3](../../exam/version3/PASS_LINE.md) |
| Where it ran | computer only: the trip exam. Never on the cart |

## Part 1: before the run

**We think this could work because** each fix was tried alone and helped: the position fix (pull request 128) on 24 whole trips, the slab edge fix (pull request 127) on
pieces of trips that its author had looked at. Nobody has driven the two together, nor the second one on a whole trip.

**What we compare it with:** today's `main` (`6a46978`). The other side is the same `main` with both pull requests (127 at `f359544`, 128 at `d79ab4c`) joined and their four switches on: `slab_edges`,
`cars_out`, `witnesses` and `unsure_for` 90 s. Whoever runs this wrote the exam and neither fix.

**The runs:** 60 trips, seeds 8300 to 8359, which nobody has used, each driven once with either side: 120 drives. The number is fixed now and does not change with what comes out.

**Pass line.** Keep both on in the simulator only if all three hold:

1. Not more dangerous trips than with `main`. Every trip that is dangerous only with the fixes is read and told, also if the cart just came further and met a shove there.
2. Not more trips than with `main` end sure of a place more than 1 m wrong.
3. More trips cured than newly lost, by so much that chance alone would do it less than 5 times in 100 (exact McNemar test).

The exam's own line, at most 4 of 100 lost and none dangerous, stays the goal. This comparison is not expected to reach it.

**Also told, whatever comes out:** the causes on both sides by `causes_after.py`, corrected by reading the log where a cart stops short of an edge and the script has no word for that; each trip that `main` finishes and
the fixes lose, with its reason.

**We drop it if:** line 1 or 2 fails. If only line 3 fails, we cannot tell.

**What a pass would not prove:** anything about the real walk. How high the edges stand, how many cars change places and how often GPS lies are guesses that nobody has measured. Neither the L2 on a real
2 cm step nor the load on a Raspberry Pi 5 has been tried.

Written on 30 December 2026, commit: the one that added this page.

## Part 2: after the run

Not run yet.
