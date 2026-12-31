# The curb sensors turned outward: no new stops for nothing, but holes are missed

31 December 2026. Asked for in Jih's loop of attacks on the cart. Simulation only.

- **Pull request 145 turns both curb sensors 18 degrees outward, and the simulations did not know.** `tests/false_stops/world.py` and a new version 4 of the trip exam now look where `params/cart.yaml` turns them. Versions 2 and 3 of the exam are untouched.
- **On the route nothing changes:** 493 stops for nothing before and 491 after on 120 trips that drove by themselves, 202 and 208 on 80 drives by hand.
- **A kerb met almost along the way is caught now:** 16 of 16 went over it before, 0 of 16 after.
- **Holes 30 to 50 cm wide in the casters' track are not:** 1 of 180 went in before, 32 of 180 after. So the turn should not go in like this. A third sensor in the middle would close the gap; it is neither drawn nor bought.
- [The report](../../docs/reports/2026-12-31-curb-sensors-outward/README.md)
