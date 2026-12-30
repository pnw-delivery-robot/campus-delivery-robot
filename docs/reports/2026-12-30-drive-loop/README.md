# The loop that learns from every drive, proven on the exam's own drives

**Simulation only. No cart exists, and no real drive was read.** Asked for on 29 Dec: code that watches every drive, so that somebody can read what went
wrong and keep improving. What it is and how to run it: [tools/drive_loop](../../../tools/drive_loop/README.md). It changes no driving program and no rule: it
reads, scores and proposes.

**From the cart's own log alone, the kind a real drive will leave, it names the true cause of a lost drive in 21 of 27 drives it had not seen before, and in 12 of 12
with faults that somebody else had planted.** Today's main still makes
17 of the 18 mistakes that it learned.

## How it was tried

| What | Result |
|---|---|
| The exam's 100 trips, scored with the exam's rules and truth | 68 lost, 4 dangerous, the same cause as [causes-after.md](../2026-12-30-trip-exam/causes-after.md) 68 of 68 times. The loop asks the exam's own program for it, so this only shows that nothing gets lost on the way |
| The 68 lost stretches driven again (main at `ddb6b2e`) with the cart's real recorder running | 56 lost again, 11 arrived, 1 spoiled by the computer. The true cause comes from the exam, the reading from the recording |
| Reading written on 29 of those 56, then tried on the 27 it had not seen | 21 right, 1 narrowed down to two or three causes, 5 wrong |
| 18 drives with faults planted by a separate agent, who kept the answers | 12 of 12 lost drives named right, 6 of 6 arrivals seen as arrived |
| All 56 after the reading was improved with them in hand | 48 right, 6 narrowed down, 2 wrong. That is no test: the rules had seen them |
| The exam's own track without wheels, GPS metres and lean | 36 of 68 right, 23 narrowed down, 9 wrong. So these topics are on the recorder's list now |
| Three agents who tried to break it | 40 findings, all repaired, nearly all with a test; what needs ROS to try (`live.py`) has none |

What it still gets wrong: when the curb sensors report a drop, the log cannot tell a tall edge from a slope down (4 drives), so it says both. One drive was lost because parked
cars had changed, and the log says the GPS was fine. One was lost with nothing in the log that says why.

## The cases it made

From the 68 lost trips it took 24, at most two for each cause and way of losing, and each was driven three times more with the same programs. **18 came back for the same cause at least twice** and are
the first list, [learned_v1.json](../../../tools/drive_loop/cases/learned_v1.json): 6 slab edges, 5 without a way through, 3 shoves, 3 lost places (other parked cars, a GPS lie, a GPS gap) and 1
stop for nothing. The other six: one is like another on the list, one arrived two times of three, and four were lost every time but by the exam's own word for
another reason: they lose their place, and which reason comes first differs from drive to drive.

Main of 30 December (`6a46978`, with the route program that waits for Start) was then given the 18 cases once each, recorder running: **17 lost, 2 of them dangerous, 1 arrived** (a parked sign at 136 m). So
today's main still makes these mistakes, as expected: none of the merged changes was aimed at them. The cart's own log named 16 of the 17 causes and narrowed the last one down; the reading knew these
stretches already, so this only shows that it understands the newer program.

## What it costs

Measured with made-up messages at the real rates on a quiet cloud computer, 45 s each; `python tests/cart_log_check.py --cost 45` does it again. A Raspberry Pi 5 is
reckoned at 2.1 to 3.1 times slower; nothing was measured on one.

| The recorder writes down | One core of the cloud computer | One core of a Pi 5, reckoned | MB an hour | Memory |
|---|---|---|---|---|
| what it did before | 5.8 % | 12 to 18 % | 75 | 75 MB |
| also mission, position and GPS in campus metres | 6.6 % | 14 to 20 % | 87 | 76 MB |
| also the tilt sensor, 100 times a second: the list now | 7.2 and 8.5 % | 15 to 26 % | 130 | 76 MB |

That is 1 to 2 % of the whole Pi, which has four cores, more than before. Without the tilt sensor's line a push and a fall stay unseen, and all four dangerous trips of the exam were pushes. If the
real Pi turns out short of time, that line in `log_topics.yaml` is the one to take out. Reading the drives happens on a laptop, not on the cart.

A small log is 10 to 16 KB for a drive of two to ten minutes. The recordings are 2 to 3 MB for each.

## What goes into the log, and what never does

Speeds asked and rolled, where the cart believes it is, where the GPS puts it, how it leans, and the words of its programs, five times a second. No pictures, no
lidar points, no distances to anybody, no names, addresses or words of people. The way the cart goes is written down only while it drives itself: when a person takes it, the drive ends 5 s later.
A check refuses any other field, and any word that our programs do not say.

## What to know before leaning on it

- **The samples are small.** 21 of 27 means that between 59 and 89 of 100 such readings would be right.
- **The faults are the simulator's.** A real drive will be lost in ways that nobody planted. Then it says that the log shows no trouble, or names the nearest thing it
  knows, so somebody should read the first ten real pages beside the recording.
- **A cart cannot know** that it touched somebody or left the walk. The person beside it writes that down.
- **A case made from a real drive holds guesses**, such as the height of an edge, and says which. A pushed cart, a dead sensor or a dead motor becomes no case.
- **The recorder's new topics have senders only in part:** `/gps`, `/imu` and `/odom` come from programs in open pull requests, and nothing was tried on hardware.
- Lost trips may stay the same in number and yet be others: the page compares the same trips one by one, and says "could be luck" unless luck alone would do it less than 5 times in 100.
