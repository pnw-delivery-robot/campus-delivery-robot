# MiroFish's crowd engine: what changes a normal day?

| | |
| --- | --- |
| State | dropped: too slow on our processor, and its students copied each other |
| Who | an agent, asked by jih |
| Tool and version | MiroFish (https://github.com/666ghj/MiroFish, AGPL-3.0) runs on OASIS (`camel-oasis` 0.2.5, https://github.com/camel-ai/oasis, Apache-2.0). We run OASIS itself, with the Qwen3 language model on our own processor |
| Where it ran | computer only |

## Part 1: before the run

**We think this could work because** a timetable knows a normal Tuesday but not a snow warning or free food at the
Student Union. In MiroFish, made-up people with a language model read news, talk to each other and change their minds.
Their answers could say how many still come, when, and to which building. MiroFish itself has no map, no positions and no
walking (checked in its code), so SUMO still does the walking.

**Why not MiroFish as it is:** it needs a paid language model and an account at Zep. Neither is approved. Its engine,
OASIS, runs without both. Its licence also keeps its code out of this repo.

**What we compare it with:** a short hand-written table of the same what-ifs (`params/campus_day.yaml`, `what_ifs`).

**Pass line:** 24 made-up students, 5 what-ifs (normal day, heavy snow warning, free lunch at the Student Union at noon,
career fair in one building, classes moved online for the day), each run 3 times.

1. The direction is right in at least 12 of the 15 runs: fewer people come for snow and online, more at the named
   building for lunch and the fair, and a normal day stays within 15 points of what each made-up student's own
   timetable says.
2. The three repeats of a what-if differ by at most 15 points in the share that comes to campus.

**We drop it if:** it misses either line, or one what-if takes more than 30 minutes on our processor.

**What a pass would not prove:** that real PNW students would do this. It would only show the made-up ones are sensible and
steady enough to suggest what-ifs. A 2026 study of 500 such people per city (arXiv 2606.13835) found believable reasons for
trips but wrong distances and places.

Written on 2026-12-26, commit: the one that adds this file.

## Part 2: after the run

**Result: dropped by its own rule.** After more than 30 minutes the first of the five what-ifs (a normal day) was still not finished: 57
of its 72 answers were in. So neither pass line has a result; we cannot say whether its directions would have been right.

**What we saw on the way:** the made-up students copied each other. 19 of the first 24 comments under the library reminder said they
would study *biology*, whatever their own subject, because one of the first had. For a crowd forecast that is a
fault: one early comment sets what everybody plans.

**What went wrong**

- The bigger model (Qwen3-4B) was slower still, so the run used the small one (Qwen3-1.7B, its hidden thinking switched off). A paid model
  on somebody's server would be faster and might copy less. We have not tried it.
- Each new comment makes the next student's reading longer, so 1,000 students would be out of reach here, not only 24.
- OASIS 0.2.5 needed three older packages and two workarounds to start without internet (the comments in `talk.py`).

**An extra, added after the drop, so no pass line counts:** the same students, news and question with Qwen3-4B, but each answers alone, without
OASIS and without any talk (`talk.py --no-talk`). About 2 minutes per what-if.

| What-if (3 runs each) | Come to campus | Student Union at noon | Nelson building |
| --- | --- | --- | --- |
| normal | 75 % | 21 to 29 % | 0 % |
| snow warning | 71 to 79 % | 0 % | 0 % |
| free lunch at the union | 75 % | 29 to 38 % | 0 to 4 % |
| career fair | 88 to 96 % | 0 % | 88 to 96 % |
| classes online | 0 % | 0 % | 0 % |

By the same yardstick 12 of 15 directions are right; wrong are two snow days and one
free lunch. The biggest difference between repeats is 8 points in who comes to campus. That is not a reason to trust it: on two of three snow days no fewer students came than on a normal day, and on a normal
day each only repeats its own timetable.

**Kept or dropped:** MiroFish and its engine dropped. The simple question to each student stays as an optional tool for thinking up what-ifs. Its
answers do not change any number in `params/campus_day.yaml`.

**Do it again:** `python tools/campus_crowds/talk.py --out DIR` (add `--no-talk` for the extra); how to start the model: [campus crowds](../campus-crowds.md).

**Next:** nothing, unless somebody approves a paid model.
