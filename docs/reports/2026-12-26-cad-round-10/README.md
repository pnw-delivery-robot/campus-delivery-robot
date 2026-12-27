# Tenth CAD round, closed: rubber casters, 23 kg, and one command that checks everything

**Drawing, hand sums and automatic checks only. Provisional (D-031). Nothing made, bought, weighed or tested; nobody contacted.**
What the review council found and what was done about each finding is in the second half of [the ninth round's page](../2026-12-25-cad-round-9/README.md). This page has the decision that ended the round, the numbers at the new weight and what is open.
How the whole cart works and why each part was chosen: [`docs/cart-explained.md`](../../cart-explained.md).

## Decided (D-032, 26 Dec, by the project lead)

- **Rubber rear casters**, Blickle LKPA-VPA 150G, 1.0 kg each, same plate and holes as the nylon ones. Friction 0.8 is an estimate.
- **The empty cart may weigh 23.0 kg** (was 22.0; that number once meant the cart with cargo).

| | |
| --- | --- |
| Mass, empty / with 5 kg | 22.51 / 27.51 kg; 0.49 kg under the limit, about 2.6 kg of it still guessed |
| Centre of mass, empty | 115 mm behind the drive axle, 243 mm up |
| Weight on the driven wheels, empty | 71 % |
| Size | 759.7 x 554.0 x 867.7 mm (limit 760 x 560 x 875) |

## Every check that depends on the weight

| Check | Result at 22.51 / 27.51 kg | |
| --- | --- | --- |
| Mass under the limit | 22.51 of 23.0 kg | pass |
| Drawing (`check_all.py`): 635 parts, 208 screws, cut files, lists | no part inside another, every screw reachable | pass |
| Body mass and layout (`placement_search`, `placement_eval`) | agrees, 18.85 kg; no part on another | pass |
| Battery (`power_budget`) | worst case 28.2 of 30 A; 97 W and 2.4 h on the flat; 127 W up 1:12 | pass |
| **Tipping forward, cargo badly placed, braking down 1:12** | 2.46 m/s², **1.12 times** what the brakes may do; aim 1.5, fails at 1.0 (was 1.02 in the ninth round) | **below the aim** |
| Tipping forward, other cases | 4.64 empty, 4.52 loaded, 3.69 loaded down 1:12 | pass |
| Side slope that tips it | 37.8° empty, 29.6° with badly placed cargo | pass |
| Push on the mast: casters lift / over the front wheels | 36 / 87 N empty, 44 / 98 N with 2.5 kg | figures for test 14 |
| **Two brakes hold the loaded cart on 1:12** | 1.08 N·m a wheel needed, 2.0 given: **1.86 times**; `brake.md` aims at 2 | **below the aim** |
| One brake alone, loaded, 1:12 | 0.93 times | **does not hold**, known: do not drive with one dead |
| Test 13's pull of 2.1 kg, loaded | slips at about 1.96 kg on paper (empty 2.38) | **may fail as drawn** |
| Motor, loaded, steady up 1:12 | 1.40 N·m, 1.7 A: 1.64 times under Pololu's rule of 2.29, only 1.07 under our own warm estimate of 1.5 | pass, thin by our estimate |
| E-stop by the resistors alone, 0.60 m/s, flat | 2.0 m/s², 1.63 times under tipping | pass |
| Creep on 1:12 with the resistors alone | 8 cm/s, 14.7 with half the friction; line 15 | pass, thin |
| Anti-tip wheel, standing rating | 6.9 times the loaded cart, 2.33 times the 800 N shove | pass |
| Anti-tip arm alone at 800 N | least factor 1.98 by hand | pass |
| Hard shove (own flat model, **simulation only**) | about 1,007 N peak at 32 N·s. **At 34 N·s the cart goes over the front wheels; at 21.93 kg it did not** | worse |
| Runaway motor, metres to standstill (**simulation only**) | 0.48 to 0.81 m from 0.55 m/s, at most 2 cm more than before | not good enough beside people, as before |
| `cart_base` / `cart_perception` / `unity_bridge` tests | 104 / 18 / 63 passed | pass |

The aims and fail lines in `tools/weight_checks.py` are ours, except the brakes' 2, which is `brake.md`'s.

## Also changed

- **`python tools/check_cart.py`** runs all of the above and the wiring checks, one line each, and exits 1 on a fault. `--quick` needs no CAD program; CI runs it. It also compares the wiring drawing, the CAD's places and the parts list with each other. On its first runs it found the 3D LiDAR's converter drawn too small on the wiring drawing and nine resistors and zeners the parts list did not name, one of them (R34) missing from the count; all put right.
- The start test's words (`heartbeat.py`) name K11 and K9 where they used to blame K8 and the green button. Its timing and what it stops are unchanged.
- The motor driver has no top speed of its own any more: it must be given `drivetrain.max_speed`.
- Parts list: Electrical's last cable lengths, terminals and extensions; the committed copy and cut files are now compared with the model.
- One shared tube function in the CAD instead of three copies; the drawing is the same to the last number.

## Open, worst first

1. **Tipping forward: 1.12 where we want 1.5.** Cargo low and to the rear, no hard braking downhill, until the battery can move back.
2. **Brakes: 1.86 where we want 2**, with the maker's dry figure. Measure one brake (test 0a) before cutting a drive plate. Lighter cart, stronger brake, or a lower aim: the team's choice.
3. The motor's warm limit is our guess, and the cart is 7 % under it on a long ramp. Test on a stand.
4. **Two parts have no place yet.** The GPS receiver board: no housing is drawn; the wire list assumes the mast's top (1.70 m of cable), the open mast is no place for a bare board. The 3D LiDAR's USB-to-Ethernet adapter: the wire list assumes (95, 30, 225) beside the 2D LiDAR; not drawn, not checked against its neighbours.
5. Weigh the first parts: 0.49 kg of margin against about 2.6 kg of guesses.
6. No trip was simulated again with the rubber casters' friction and the new weight.
7. Drafts and guesses of the ninth round's page still stand: lid, covers, D1's height, the caster plate's thickness, the Jetson converter's holes.
