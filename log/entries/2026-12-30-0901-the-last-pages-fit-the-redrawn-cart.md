## 2026-12-30 (the last pages fit the redrawn cart) · Claude, for Jih · docs/fit-redrawn-cart
Goal: Jih, 30 Dec: "update documentation, look for stale code". Pages that pull request 101 (the redrawn cart) left with the old one, and that no check can catch.
Did: `cart_base/README.md` (the RoboClaw is the 2x15A, one brake alone only just balances, the runaway table is worked out again, K12 has no message yet), `docs/sensors.md` and three skills (GPS is the
LG290P, no camera in the first build, choose from `docs/parts-list.csv` and not from the old order plan). The CAD skill's list of 24 Dec is gone: all of it is drawn.
The crowd simulation (`tools/campus_crowds/cart.py`) takes the cart's half width and braking from `params/cart.yaml` instead of two old copies (0.265 m, 2.5 m/s²).
Evidence, simulation only: 60 class changes again, 0 stuck, middle trip 2.0 % slower than on an empty campus; old and new cart on the same campus agree within 0.1 %. `sim_runaway.py` again with the
lighter cart: no figure moved by more than 2 cm. `cart_base`'s 104 tests and the checks on links, sizes and speeds pass.
