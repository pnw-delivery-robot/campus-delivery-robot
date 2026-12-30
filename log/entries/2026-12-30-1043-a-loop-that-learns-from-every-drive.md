## 2026-12-30 (a loop that learns from every drive) · Claude · feat/drive-learning-loop
Goal: something that watches every drive, so that a person or an agent can read what went wrong and keep improving. Started once the trip exam was done.
Did: `tools/drive_loop/`: every drive, simulated now and real later, leaves one small log; it is scored with the exam's rules, its cause is named, one page says what failed, how often and what
changed, and a failure becomes a case that is kept only if it fails again. It proposes and changes nothing. The recorder's list has five more topics, all that tell why a trip was lost.
Result, simulation only: with the exam's truth the same causes as its own list, 68 of 68. From the cart's recording alone: 21 of 27 drives it had not seen, 12 of 12 with faults planted by somebody else.
24 of the 68 lost trips became cases and were driven three times more: 18 were lost again for the same cause and are the first list, `tools/drive_loop/cases/learned_v1.json`. Main at `6a46978` loses 17 of those 18, driven once each.
The recorder now costs 7 to 9 % of one core of a cloud computer (6 % before) and 130 MB an hour (75 before); for a Raspberry Pi 5 that is reckoned, not measured.
Mistakes of mine on the way: I first tuned the reading on drives I then counted; the 27 above were kept apart for that reason. The first page compared trips that were not the same ones, and one trip with
a person's help could count as four. Three agents who tried to break it found 40 such faults; they are repaired.
Evidence: `docs/reports/2026-12-30-drive-loop/`; `python -m pytest tools/tests/test_drive_loop.py`, 61 passed.
Not done: no real drive was read, no driving program was changed. The recorder was not tried on a Raspberry Pi.
Next: when the cart drives, read its first ten pages beside the recordings and correct the reading.
