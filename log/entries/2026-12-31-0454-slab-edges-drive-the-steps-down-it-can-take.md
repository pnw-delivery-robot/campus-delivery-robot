## 2026-12-31 (slab edges: the steps down it can take are driven) · Claude, for Jih · feat/slab-edges
Goal: in 60 fresh whole trips by the trip exam's author, steering round slab edges stopped the cart for good at five steps down of 25 to 32 mm that the main of that day drove over.
Did: steps up and steps down have limits of their own in `edge_marks.py`: 20 mm up as before, 40 mm down over the whole walk (`edge_drops`, was 24), 24 mm where the step ends on the walk. New `sunken.py`: a step
down into a sunken slab that the cart could not climb out of stays a wall. Still off unless `slab_edges:=true`; the curb sensors' stop and the safety monitor are not touched.
Result, SIMULATION ONLY: 8 of the 9 stretches where it had stopped at a step down are passed, 16 of 16 drives; the ninth loses its place before the step. At 36 fresh steps down 25 drives arrive, 25 with today's code; the first
version arrived at 6 of the first 20, now 14. Of 6 sunken slabs it stops before 5; today's code hangs in 4. In 1,400 simulated drives off steps up to 50 mm nothing tipped or hung; at 60 mm 37 of 200 hung.
Checked by two agents who had not written it. The first found the sunken slab, the second broke the first check for it; both repaired.
Of the 15 trips that ended short of an edge, 6 are steps up of 31 to 58 mm over the whole walk: no steering saves them.
Evidence: `docs/reports/2026-12-30-slab-edges/` (`steps_down.py`, `sunken_drives.py`); `cd cart_navigation && python -m pytest -q test`.
Not done: whole trips on fresh seeds (somebody else's), a Raspberry Pi's speed, a real L2 before a real 2 cm step.
Next: the exam thread's run with the redrawn cart.
