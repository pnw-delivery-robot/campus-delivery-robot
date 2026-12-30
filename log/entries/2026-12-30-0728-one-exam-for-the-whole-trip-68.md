## 2026-12-30 (one exam for the whole trip: 68 of 100 lost) · Claude, for Jih · feat/whole-trip-exam
Goal: Jih, 29 Dec: "Build one repeatable exam for the whole SULB to Calumet Hall trip using the code on main today [...] Write the pass line and freeze the exam before running it."
Did: `exam/`: Nav2, the position program, route_feed and the safety monitor from a checkout of this repo, unchanged and in real time, in a simulated campus with slab edges, shoves, GPS gaps of 5, 10, 20
and 40 s, GPS lies, people and parked objects. Every guess is in `exam/guesses.yaml`. Rules, seeds and code were frozen by checksum (`exam/freeze.py`) before the run. Nothing on main was changed.
Result, simulation only, main at `ddb6b2e`, seeds 7100 to 7199: 68 of 100 trips lost (95 % range 58 to 76), 4 of them dangerous (1.6 to 9.8), all after shoves, which it deals out seven times as often as thought. The line was 4 and none: **not passed**. Slab edges cost
23 trips; other parked cars than on the map 16, GPS lies 14; standing at a parked object or on an open walk 5; shoves 4; GPS gaps 3; the top of a kerb ramp taken for a drop 2; 1 unclear.
In 27 of the 34 trips lost over the position, the position was right to within 0.5 m when the cart called a person.
Mistakes of mine on the way: version 1 was stopped after 9 trips because simulated walkers got stuck against the cart; the frozen rules that name a cause named 20 trips wrongly, so the ranking above is a second
one, made after the run (`exam/causes_after.py`); the frozen one stands beside it in the report. Which trips were lost is the same in both.
A second agent checked the numbers and the text and found ten faults; they are corrected.
Evidence: `docs/reports/2026-12-30-trip-exam/`; `python -m pytest exam/tests`, 103 passed; the drives' recordings are in the project files, not here.
Not done: no fix, as asked. The causes rest on guesses (BLOCKERS). The redrawn cart and a Raspberry Pi's speed are not in it. How often the same trip ends differently was not measured.
Next: a fix is compared on paired trips with development seeds, then confirmed by somebody else on seeds from 7200 on.
