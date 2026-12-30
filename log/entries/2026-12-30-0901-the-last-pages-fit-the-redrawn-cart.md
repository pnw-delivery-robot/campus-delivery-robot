## 2026-12-30 (the last pages fit the redrawn cart) · Claude, for Jih · docs/fit-redrawn-cart
Goal: Jih, 30 Dec: "update documentation, look for stale code". Pages that pull request 101 (the redrawn cart) left with the old one, and that no check can catch.
Did: `cart_base/README.md` (one brake alone does not hold, badly placed cargo lifts the casters at 3.5 m/s², K12 has no message yet), `cart_perception/README.md` (it still said that no motor program exists and nothing sends `/odom`), `docs/sensors.md` and three skills (GPS is the
LG290P, no camera in the first build, choose from `docs/parts-list.csv` and not from the old order plan). The CAD skill's list of 24 Dec is gone: all of it is drawn, except a rainproof electronics box and the camera bracket (no camera is bought).
The crowd simulation (`tools/campus_crowds/cart.py`) takes the cart's half width and braking from `params/cart.yaml` instead of two old copies (0.265 m, 2.5 m/s²).
Evidence, simulation only: 60 class changes again, 0 stuck, middle trip 2.0 % slower than on an empty campus; old and new cart on the same campus agree within 0.1 % on the middle trip, single trips within 1.6 %. `sim_runaway.py` again with the
lighter cart: no figure moved by more than 2 cm. `cart_base`'s 263 tests and the checks on links, sizes and speeds pass.
A separate agent attacked it and found twelve faults, among them "one brake only just balances": the simulation shows the cart creeping on. They are corrected.
