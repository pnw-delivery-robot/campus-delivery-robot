# The cart for 3,500 USD, drawn to be bought and built once (30 Dec 2026)

**Provisional. Drawing, sums and one old simulation only: nothing is bought, cut, weighed or tested.**
Jih, 29 Dec: 3,500 USD in all, stop circuit, cutting and tools included, no tax and no shipping. The lab lends the tools, a band saw and a drill press.

| | Before (27 Dec) | Now | Aim |
| --- | --- | --- | --- |
| Price of everything | about 4,000, cutting and tools not in it | **3,125 USD**, about 640 of it in lines with a guess | 3,500 |
| Empty weight | 22.51 kg | **20.57 kg**, about 2.6 of it guessed | 23 |
| Tipping: badly placed food behind the block, hard stop down a 1:12 ramp | 1.12 | **1.58** | 1.5 |
| Two brakes holding the full cart on 1:12 | 1.86 | **2.00, nothing to spare** | 2 |
| One brake alone | 0.93 | 1.00: does not hold | - |

Check it: `python tools/check_cart.py` (everything), `python tools/budget_check.py` (the money). The list to buy from: [`docs/parts-list.csv`](../../parts-list.csv).
Build it: [`build.md`](../2026-12-24-cad-sensor-mounts/build.md), [cut files, saw list, layouts](../2026-12-24-cad-sensor-mounts/make/README.md), [tests](../2026-12-24-cad-sensor-mounts/tests.md).

## What changed

- **Balance:** a 130 mm stiff foam block fills the front of the cargo box. Without it: 1.15. With 5 kg put on top of it: 1.26, so nothing goes there. It leaves 226 x 256 mm for food. The battery is the 15 Ah one, further back.
- **Frame:** one kind of rail, ten 1 m bars, sawn by hand. The front post goes down through the floor and is screwed straight into two cross rails; so is the rear mast. The square tube, five foot plates and the camera plate are gone.
- **Stop button:** a hard slap (200 N) nearly bent the lighter mast, so a 235 mm offcut stands beside it, on the side a slap pushes to: 1.3 times to yield, 2.1 before a joint slips. To the other sides the mast is alone: 1.1 ([sums](post_and_mast.py)).
- **Brakes:** as before, but drawn the way their maker's drawing shows: own screws into a threaded plate, hub filed and put on first. Places for four brake resistors, not two, so that one loose wire does not swing the cart, and for relay K12. **Their wires are not in the wire list yet** (electrical group).
- **Plates:** all from one 1/8 in and one 1/4 in sheet, straight cuts and round holes, with printable layouts. The bearing plates of a side are drilled as one stack.
- **Places** for the GPS board, the borrowed Jetson (the cart drives and stops without it) and the remote stop's receiver.
- **Not bought in this build:** camera, headlights, rear light. The camera's place stays free.

**Different from the parts group's list, paid inside it:** the SSI box (+17.16) instead of the Sterilite, which is 222 mm wide inside at the floor, too narrow for a 9 in meal box, and heavy enough to put the brakes under 2; a second corrugated sheet instead of HDPE (-6.17); a cheaper roll of ASA (-6.00). Together +4.99.

## Four driven wheels later: what would be thrown away

On hold (Jih). If it comes: both casters (41), the motor controller, which is too small for four motors (100), the two rails beside the casters and the floor sheet (10). **About 150 USD lost.** Frame, post, mast, box, anti-tip arms, stop circuit, brakes and both drive sides stay. It would add two more drive sides without brakes and a larger controller, about 435 USD and 2 kg: **3,560 in all, over the budget,** and the two brakes would be under 2.

## What is still a guess, worst first

| # | Guess | If it is wrong | Settled by |
| --- | --- | --- | --- |
| 1 | **The brakes hold 2.0 N.m,** their maker's word | anything under 2.0 misses the aim; under 1.0 the full cart rolls on a ramp | test 0a, before any plate is cut |
| 2 | **The filed hub holds on the motor's shaft** | the drive side is drawn again | test 0a |
| 3 | **The motor's shaft stands a sideways skid**; its steel is published nowhere | a new axle, a new drive side | test 0 |
| 4 | **There is no remote stop.** Today, losing the gamepad while it drives itself does not stop it. 45 USD and a place are kept, nothing is designed | nobody may let it drive itself | Electrical, before the first drive by itself |
| 5 | **The casters weigh 1.0 kg each**; the shop gives no weight | any more in all and the brakes are under 2 | the scale, on the first day |
| 6 | The rail's slot, bore and strength; the nuts and brackets that go with it. No maker's name, no figures | other rail or brackets (about 60 USD), before sawing | tests 2 and 2b |
| 7 | The anti-tip wheels, sawn by us: 179 kg standing by our sum, no rating | they crack in the first real shove | press one in the vice; test 14 |
| 8 | The stop circuit's two boards are not laid out, so the tray and the switch panel are cut last; relays 782-2C-12D must close at 9.6 V | 44 USD for other relays | the bench, `wiring.md` section 9 |
| 9 | Lips on the route | the cart stops at them | an hour with a ruler |
| 10 | The GPS antenna's size, holes and bands | another antenna, 78 USD | when it comes |
| 11 | The foam block stays in the box, nothing on top of it | tipping 1.15 or 1.26 instead of 1.58 | the words on it, and a look before each drive |
| 12 | About 640 USD in lines with a guess: screws, wire, straps, connectors | the 375 left absorb it | the orders |

**One thing the drawing cannot promise:** a cart that finishes its trips. In the 24 Dec simulation (1,500 trips, something wrong with the cart in each, same trips for both) this cart fails as often as the one before: 12.2 and 12.1 %; tipped or rolled away in 17 and 16. So the redraw made it no worse and no better. The frozen exam of the whole campus trip still has to judge it.

## How it was checked

`cad/src/check_all.py`: 562 parts, none inside another; every cut file read back; a hex key reaches 177 of 185 screws in the build order (the other eight have no head drawn: four on the 3D LiDAR, put in on the desk, four behind the foam block); every rail fits on ten bars and every plate on its sheet; battery, lid and tray come out; what can be adjusted was moved and touches nothing. `tools/check_cart.py`: wiring, lists, weight, tipping, brakes, power, money, program tests. [`review.md`](review.md): what two other agents found when they tried to break it.
