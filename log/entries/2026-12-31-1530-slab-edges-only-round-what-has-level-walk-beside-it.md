## 2026-12-31 (slab edges: never stand before an edge for good) · Claude, for Jih · feat/slab-edges
Goal: on the trip exam's 40 whole trips with the redrawn cart, steering round slab edges lost to `main`: 17 arrive, 21 without it. It stood for good before steps up of 21 to 33 mm over the whole walk that the cart gets over.
Did: `edge_marks.py` makes a wall only of an edge with 0.95 m of level walk beside it; every other edge is met as without the program. No way for 8 s (high edges 10 s) lifts the walls. The limits for up and down, `edge_climbs`, `edge_drops`
and `sunken.py` are gone: they only served to refuse. Off unless `slab_edges:=true`; the drop-off stop, the obstacle stop and the safety monitor are not touched.
Found: from 3,000 simulated climbs, a step up over the whole walk is taken up to 30 mm at 0.55 m/s (0 of 179 stuck), and up to 20 mm at 0.3 m/s or from a stand. So standing before an edge is the worst way to meet it.
Result, SIMULATION ONLY, fresh seeds, each stretch with and without: at 24 edges on half of the walk 20 arrive, 16 without; at 14 steps up over the whole walk 9, 10 without; on 12 stretches without an edge 9, 8 without, and no false wall. That is worth
about 5 of 100 whole trips at most, more than 40 trips could show, so no exam was asked for and the idea rests.
Checked by an agent who had not written it: six weak spots, five repaired before the last 24 stretches; the sixth (an edge found anew under another name) was only seen when constructed.
Still wrong: one drive lost to an edge that was not there, at a sharp bend. Edges over the whole walk stay: no steering helps there.
Evidence: `docs/reports/2026-12-30-slab-edges/`; `cd cart_navigation && python -m pytest -q test`.
Not done: whole trips by somebody else, a Raspberry Pi's speed, a real L2 before a real 2 cm step.
Next: the route walk. If no edge over 20 mm stands on the route, this is not needed.
