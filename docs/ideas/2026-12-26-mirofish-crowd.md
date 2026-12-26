# MiroFish's crowd engine: what changes a normal day?

| | |
| --- | --- |
| State | running |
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

Not run yet.
