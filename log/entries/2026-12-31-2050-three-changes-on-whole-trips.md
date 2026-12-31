## 2026-12-31 (three changes on whole trips) · Claude, for Jih · docs/redrawn-cart-trips
**Simulation only.** Goal: say which waiting changes help or hurt whole trips with the redrawn cart, before Jih says yes to any.
Did: exam version 3, 40 fresh trips (seeds 8500 to 8539), 200 drives in pairs, then every trip that ended differently once more with both sides (35 drives). The plan and the pass lines were written before the drives.
Found: 9 of 40 arrive with `main` as it was without the position fix, 21 with it. On top of it: the guard (143) 20, more distance to parked things (131) 21, slab edges (127) 17. None dangerous.
143 and 131 hold their lines, and nothing that they made worse came back in the second drives. 127 fails: it stops before steps of 20 to 25 mm that the cart drives over. It stays off.
51 of the 58 trips still lost end at an edge, 44 of these at 30 mm or more. Edges under 25 mm are almost harmless.
Not shown: the guard's gain, because no trip has the cart backing up. Edge heights on campus are guesses.
Record: `docs/ideas/2026-12-31-position-fix-on-the-redrawn-cart.md`. No code changed.
