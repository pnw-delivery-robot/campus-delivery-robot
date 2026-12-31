# Do the two fixes for lost trips work together?

| | |
| --- | --- |
| State | done, all three lines hold; by the logs the position fix does the work, the slab edge fix is not ready |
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

**Added at 14:20 UTC, when 7 of the 120 drives had ended** (a second reader found these gaps; no line changed): the side with the fixes is the local join `94688c5`, code fingerprint `adb681a16058`, `main` is
`947c51692ad8`. Joining the two pull requests needed one edit by hand in `navigation.launch.py`, where both add a setting. It is not on GitHub, because its last commit switches everything on. "Each
driven once with either side" means once with each. Line 1 is strict on purpose: a cart that comes further meets more shoves, and a drop for that reason alone will be told as such. Line 2 counts
trips that arrive as well.

## Part 2: after the run

**Simulation only, with the cart before the redraw (22.5 kg) on both sides. All three lines hold. Passed.** All 60 trips have a result on both sides.

| 60 trips each | `main` | Both fixes |
| --- | --- | --- |
| Arrived | 20 (33 of 100, 95 % range 23 to 46) | **34** (57 of 100, 44 to 68) |
| Dangerous (line 1: not more) | 0 (0 to 6) | 0 (0 to 6) |
| Ended sure of a place more than 1 m wrong (line 2: not more) | 2: 8328, jammed at an edge with its wheels turning; 8308, whose position jumped 2.1 m while it stood still, a moment after GPS had lied | 0 |
| Cured, newly lost (line 3) | | 18 and 4; chance alone would do that 0.4 times in 100 |

| Lost by | `main` | Both fixes |
| --- | --- | --- |
| Its own position | 26 | **0** |
| A slab edge: stuck at it, or held by the curb sensors | 8 | 1 |
| Stopped up to 4 m short of a slab edge for good | 0 | **15** |
| A parked thing that left enough room | 3 | 3 |
| Took over 20 minutes | 1 | 2 |
| Nothing or nearly nothing there: a ramp taken for a drop, no way seen | 1 | 3 |
| A shove, lost its place after it | 1 | 1 |
| Locked itself after a sensor was silent for a moment | 0 | 1 |

**By the logs the gain is the position fix.** `main` lost its place for good on 26 trips. With both fixes 16 of these arrive, 5 get past the place and are lost further on for another reason, and 5 (8309, 8314, 8317, 8318, 8341)
stop before they come to it, so they say nothing about the position fix. No trip ends lost over the position. Neither fix was driven alone, so this is a reading of the logs and not a proof.

**The slab edge fix is not ready, though the pair passes.** I read each of its 15 stops:

- **5 times `main` drove over that very step** (8309, 8314, 8326, 8330, 8341). All five are steps *down* of 25 to 32 mm over the whole walk. The program takes 24 mm down as its limit. In the 60 trips `main`
  met nine such steps of 25 to 34 mm and drove over seven. In a separate MuJoCo test of single
  edges none of 204 steps down of 25 to 35 mm over the whole walk holds the cart. On one half of the walk 21 of 169 hold it, and 15 more turn it off its line.
- 5 times `main` was lost at the same edge as well, and once (8317) at the same place because it had lost its position: then the cart stands on level ground and not astride the edge, and calls a person either way.
- 4 times `main` never came that far, so nobody knows.
- Once more (8354) it stopped for a step of 32 mm down where the exam had drawn 20 up and 15 down.
- It helped at 3 places where `main` got stuck at a step on one half of the walk. One of those trips arrived.

What it costs or gains by itself this run cannot say, because it was never driven alone. **Advice: the position fix on in the simulator, the slab edge fix off until its limit for steps down is raised and tried again.**
That does not weaken a stop: the curb sensors still stop the cart at a drop.

**The four trips that `main` finished and the fixes lost:** 8326 and 8330, the steps down above (32 and 27 mm); 8329, a bin that it drove up to and could not get round again, as `main` does elsewhere; 8321, a sensor silent
for a moment, after which the cart waits for Start by design. The last two have nothing to do with either fix as far as the logs show.

**What went wrong with the run:** the cloud computer became slower in the afternoon. 18 of the 138 drives were spoiled by that or by checks that I ran beside them (Nav2's loops came late, the exam's own rule) and were thrown out and
driven again, whatever their end. After the first 34 drives two ran side by side in place of three, the third only when there was room. The 11 spoiled by then were driven again among the others, not alone as the exam says; the
last 7 two at a time, under the ordinary rule for doubtful drives.

**What the exam is kind or harsh to:** it lets the cart go down any step that its curb sensors do not stop, and it parks cars by the very outlines that the position fix uses. The same trip does not always end the same.
Of the 18 trips driven again 3 changed sides: 8314 with `main` arrived in the spoiled drive and was lost in the one that counts, 8308 with both fixes was lost and then arrived, 8316 with `main` was lost and then arrived. With the
spoiled ends in their place it would be 18 cured and 5 newly lost, and line 3 would still hold.

**Do it again:** `EXAM_PROGRAM=pairs.py bash exam/version3/run.sh --before MAIN --after BOTH --seeds 8300-8359 --out DIR`. The run itself was started by a small script of mine that
puts a third drive beside two only when the computer has room; it is with the recordings (`gated.py`) and calls the same functions. The recordings, every spoiled drive too, are in the project files, `robot-exam/both-fixes/`.

**Next:** [the position fix alone, on the redrawn cart](2026-12-31-position-fix-on-the-redrawn-cart.md).
