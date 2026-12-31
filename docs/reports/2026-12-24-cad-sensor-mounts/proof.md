# What is proven, on the computer only

**Older drawing (24 to 27 Dec 2026).** The cart was redrawn on 30 Dec to fit $3,500: read [that page](../2026-12-30-cad-buy-once/README.md) for the cart as it is now. The words, numbers and pictures below are kept as they were.

Models: `cad/src/sensor_mounts.py`, `hybrid_frame.py`, `drive_mount.py`, all part of `cart.py`. Strength: `proof/fea_models.py`, `proof/run_fea.py` (CalculiX, static, linear, automatic mesh).

## Strength, 50 N (11 lb) at the sensor

Lowest of three directions. Goal chosen for this load: 2. Yield used: ASA 9 MPa (across the layers), 6061-T6 241, rail 205, 6063-T52 tube 110 MPa.

| Part | Peak, MPa | Safety factor | |
| --- | --- | --- | --- |
| 2D LiDAR stand, print | 3.1 | 2.9 | ok. It had a third foot then; on its two front feet alone, since 30 Dec: 4.4 MPa, 2.1 by hand ([sums](../2026-12-30-cad-buy-once/stool_and_block.py)) |
| Curb-sensor block, print | 3.8 | 2.4 | ok. Hollow since 30 Dec: 4.2 MPa, 2.1. Turned 18 degrees outward since 31 Dec, on a foot of 11 mm: 3.6 MPa, 2.5, a millimetre from the bolt holes; 5.1 MPa, 1.75, at their very edge, which the sum holds rigid |
| Camera plate | 41 | 5.9 | ok |
| 3D LiDAR plate and cheeks, foot tee | under 30 | over 8 | ok. On two screws a side to the post since 31 Dec (three before), and touching only under the screw heads: 28 MPa, 8.5; one of them lost: 69 MPa, 3.5 |
| Post, 20 x 40 | 45 | 4.6 | ok |
| Square tube | 37 | 3.0 | ok |
| Side corner brackets | 81 | 1.8 (145 MPa assumed) | under 2 in one corner, only when the post's end is left loose |
| **Front corner brackets** | 89 to 124 | **1.2 to 1.6** | **open**: a peak in a sharp corner of a simplified wedge, so not a number to trust either way |

By hand, the front brackets: 50 N x 0.427 m = 21 N.m; over about 25 mm that is 850 N, 425 N each, against 1,176 N MISUMI allows for the HBLFSN5. The
one-sided-tab version has no load on the page we read. Earlier versions: printed 3D LiDAR holder 0.6, printed curb block 1.2, post on a 20 x 20 rail 0.9
at the front bracket.

At 5 g (R7) the loads are 5 N on the 2D LiDAR, 3 N on the camera and about 30 N at the 3D LiDAR, so about 60 % of the table or less. Prints pass 4.

## Drive plates, 1/4 in 6061 (`fea_drive.py`, `run_fea_drive.py`)

Load where the tyre meets the ground. 111 N is the most a drive wheel carries standing still (D-030's estimate).

| Case, per wheel | Drive plate, lowest factor | Thin motor plate | Tie rails | Motor shaft, if it were soft steel | Moves at the ground, mm |
| --- | --- | --- | --- | --- | --- |
| Standing, 111 N | 14 | 9.7 | 9.9 | 3.2 | 0.3 |
| Bump, 333 N up, both wheels | 4.8 | 3.2 | 3.3 | 1.1 | 0.9 |
| Bump, one wheel | 5.5 | 3.5 | 3.6 | 1.1 | 0.9 |
| Skid sideways, 100 N, with 111 N up | 6.6 | 4.4 | 3.8 | **0.6** | 1.3 |
| Hard braking, 46 N, with 111 N up | 17 | 7.7 | 10 | 2.0 | 0.5 |

**This table is the drive side before the brake.** The one after it is what is drawn now.

### With the brake between the bearings (fourth round, 24 Dec)

A brake 32 mm long (assumed) sits between the two bearing blocks. The blocks are screwed to their own small plates, and four M4 x 65 carry the outer one. Same loads, same material guesses. Lowest factors:

| Case, per wheel | Outer plate | Long screws (as 6 mm posts) | Tie rails | Motor shaft, if it were soft steel | Moves at the ground, mm |
| --- | --- | --- | --- | --- | --- |
| Standing | 11 | 13 | 8.7 | 3.1 | 0.3 |
| Bump, both wheels | 3.8 | 4.3 | 2.9 | 1.04 | 0.8 |
| Bump, one wheel | 4.0 | 4.4 | 2.8 | 1.04 | 0.8 |
| Skid sideways | 5.2 | 5.7 | 2.9 | **0.6** | 1.1 |
| Hard braking | 6.4 | 6.9 | over 7.2 | 1.8 | 0.4 |

Run again after the inner block went from four screws to three and the brake plate grew to 70 x 60: practically the same numbers. The brake plate's lowest is 5.1. "Over" means it was not among the nine weakest parts, so it is only known to be better than the number.

| | Before | With the brake |
| --- | --- | --- |
| Between the middles of the two bearings | 42 mm | **48.4 mm** |
| Wheel's middle outside the outer bearing block | 8.8 mm | **6.5 mm** |
| Shaft by hand, bump 333 N | 87 MPa | **64 MPa** |
| Shaft by hand, sideways skid 100 N | about 285 | **about 285, still not safe if the steel is soft** |

So the long screws got stronger, the tie rails a little weaker (2.8 at the least, still above the goal of 2), and the shaft is not cured: only test 0 settles that. The brake is not counted as carrying anything. Its hub's grip on the shaft, and the thin collar's grip, are not in this model.
Third round, with the real wheel: the outer bearing block now sits inside the hollow wheel, so the wheel's middle is only 8.8 mm outside it instead of 38.

**The motor's shaft.** goBILDA does not publish its steel, so it is compared with soft 304 stainless (205 MPa), a cautious guess.

| | By hand, first layout | By hand, before the brake | Model, peak at the glued bearing |
| --- | --- | --- | --- |
| Bump, 333 N | 376 MPa | **87 MPa** | 193 |
| Skid sideways, 100 N | about 285 | about 285 | 336 |

So bumps look fine now. **A hard sideways skid does not:** the push acts at the ground, 96 mm below the shaft, and no bearing position changes that. 100 N is about
all the grip one wheel has. Good gearbox steel would hold it, soft steel would bend. Test 11 checks for it. Until then: no kerb hits from the side.

Peaks at glued edges still rose with a finer mesh, so read them as "about". Plates touch the rail only at their screws; screws do not slip in the model. The long M4
screws are drawn as 6 mm posts: factor 3.3 in the bump, about 2.4 for the screw's own thinner core. They must be tight.

31 Dec 2026: the plate is 80 mm wide below the middle, 110 before, 20 g lighter. Run again side by side: a one-wheel bump leaves the ties at 2.6 instead of 2.9 (a peak at a glued edge) and the plate itself at 5.9 instead of 6.6; a skid and braking change nothing that counts.

Second round, 24 Dec: the plate's top notch is wider (it clears a corner bracket with 30 mm legs) and two rail screws moved. Run again: one-wheel bump 3.4 at the long screws, thin plate 3.5; skid 0.61 at the
shaft, tie 3.9. The drive plate itself is not among the nine weakest parts (over 4.2). The shaft result is unchanged: only test 0 settles it.

## Rear mast (`fea_rear_mast`)

Since the ninth round a 20 x 20 rail again (see the round 9 report), on two flat foot plates. What follows was written for the 20 x 40 rail of the eighth round. The corner brackets are gone: the mast passes **behind** the cross rails, so a bracket there never had a slot under both its legs. In the model plates, mast and rails touch only at
the screws. 50 N at its top: moves 2.6 mm fore and aft (was 3.9), 0.5 sideways (was 3.2). Lowest factor **4.0, in the upper foot plate** (was 0.9 to 1.3 in the brackets), mast 4.7, rail 6.6. Scaled by hand to 100 N at the button: about
2.7. Screws do not slip in the model; test 12 checks that.

## Movement (R6): just met on the computer

2.1 mm at 50 N fore and aft, 0.6 mm sideways. With about 0.6 kg moving at the top: 0.25 mm of sag, 32 Hz. Asked: at most 0.28 mm, about 30 Hz. The model
glues joints that are bolts in reality, so the real one is softer and may miss. Hand sum on the model's numbers; no vibration analysis was run.
By hand, 2.5 of the 3.1 mm of the version before were the 20 x 20 post itself bending, so a stiffer foot would not have helped much.

## Bucket on two angles (by hand)

Two 3/4 x 3/4 x 1/8 in 6061 angles carry the bucket across the top rails. Bucket 1 kg + 5 kg cargo, as if all in the middle of the angles, at a 3 g bump: 0.36 mm of sag, about 30 MPa of 241. A flat bar of the same width would sag about 8 mm standing still and reach 241 MPa in the bump: rejected.

## Checked by the model each time it runs

- No two parts overlap, screws in their threads excepted; the check is first shown a deliberate clash and must catch it.
- Nothing in the 2D LiDAR's plane, the camera's picture or the curb sensors' cones. The 2D LiDAR stand and the curb blocks are inside the 3D LiDAR's
  view, but they hide only ground the cart itself already hides (up to 5 mm beyond its edge).
- Screw depths in the sensors: 3.5 of 4 mm, 4.0 to 4.8 of 6.5 mm, 4.8 of 6 mm.
- Prints 159 g (limit 300). Highest point 868 mm (limit 875). Front 129 mm (the frame's edge is 130).
- `cad model dfm`: thinnest printed wall 3.0 mm; both prints fit 250 mm.

## Requirements that are not met or not shown

| | |
| --- | --- |
| R6 stays still | met by a little, with glued joints; test 5 |
| R8 nothing comes loose | front brackets open; bolts slipping was not modelled |
| R19 rounded 2 mm | plates are 3.2 mm thick: file the edges instead |
| R20 cheap (a wish) | about $467 read so far, without motors, with tube, sheet, wheels, hubs and brakes; relays and switches not priced |
| R11, R12, R15 heat, plugs, loosening | only by trying: `tests.md` 6 to 8. A right-angle USB-C cable is likely needed under the camera |
