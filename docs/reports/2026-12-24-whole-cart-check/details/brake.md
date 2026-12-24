# Brake: full stop and hold, also with a dead battery

Nothing is built, bought or tested. Sums: `brake/calc.py`. Drawing: `brake/brake.svg`, `.png`. **(A)** = assumed.

## 1. Verdict

A small spring-applied brake on each wheel shaft, between the two bearing blocks, is the only option here that stops the cart, holds it on the ramp and stays on without power. **Pick: StepperOnline SWB-03, 24 V, 2.0 N·m, one per wheel: about $110 and 1.2 kg.** It does not drop in: the drive side's screws, collars and spacers change. Its length and hub fixing are not on the drawing I read: **buy one and measure before cutting**.

## 2. Sums

Cart 20.16 + 5 = 25.16 kg, wheel radius 96 mm. All by hand.

| Question | Number | Pass line | Result with 2.0 N·m per wheel |
|---|---|---|---|
| Hold on 1:12, per wheel | 0.98 N·m; twice: **1.97** | 1.97 | margin 2.03 |
| Hold on 1:8, twice | 2.94 N·m | 2.94 | **margin 1.36, not 2** (1.58 with motor friction) |
| Stop, brakes only | loaded: flat 1.9, down 1:12 1.1 m/s², 0.23 m from 0.60; empty flat 2.4 | 2.2 | passes loaded; empty just over |
| Brakes + 1.5 ohm together at 0.60, loaded | flat 4.5, down **3.65** | tips at 4.24 / 3.41 (bad cargo) | **fails on paper** (3.1 / 2.5 if the rotors' inertia (A) is counted) |
| Shaft twist (bending adds 6 MPa) | 31 MPa | soft steel (A) yields at 7.6 N·m | 3.8x; motor stall, 9.18 N·m, loads it more |
| One brake only, 1:12 | needs 1.97 N·m, 20.5 N grip | 2.0 N·m; wet grip 28 N | holds, **no margin**; slides on wet 1:8 |

**One brake only:** no run-away, but the cart swings round the locked wheel by 52° (nose up) to 128° (nose down), sweeping 0.74 m: at about 13 cm/s with the 1.5 ohm resistor on the free wheel, freely without.

**Resistors: keep them.** They tame the one-brake fault. Let the brakes clamp 0.5 s later (capacitor C1), so the two never add at full speed. If C1 fails open the 3.65 case returns: time it monthly.

## 3. Options

Cost and kg for the whole cart (now 20.16 kg, limit 22.0).

| Option | Stops and holds? | Cost | kg | Power | Fit, making, weather | Unsafe and hidden |
|---|---|---|---|---|---|---|
| **A. [SWB-03](https://www.omc-stepperonline.com/dc-electromagnetic-brake-24v-2-0nm-283oz-in-for-nema-23-24-stepper-motor-swb-03)**: 56 mm, 8 mm bore, 0.4 kg, $32.67 | yes, up to 1.0 m/s | ~$110 (A) | ~1.2 | 23 W, 2.0 A: 20 % of the battery in 2 h | new plates (drawing); medium; open brake, needs a printed cover | oil or ice on the disc, wear, stuck release switch |
| **B. Miki Pulley [BXW-04-10H](https://www.mikipulley.co.jp/EN/Products/ElectoromagneticClutchesAndBrakes/SpringActuatedTypeBrakes/BXW/option/index.html)**: 12 V, 2.0 N·m, 65 x 33.9 mm, 0.6 kg, lever option | yes | [quote only](https://www.motion.com/products/sku/13721067) | ~1.6 | 23 W, no converter | 10 mm bore needs a sleeve; 1.1 mm too long | as A |
| C. Inertia Dynamics [FSBR015](https://hvhindustrial.com/pdfs/Manual-Release-Type-FSBR.pdf): 12 V, 8 mm bore, hand lever | 1.69 N·m: 1.7x on 1:12 | not found | 1.9: **over 22** | 17 W | larger | as A |
| D. Spring pad on the tyre, held off by a magnet | dry only | ~$40 (A) | ~0.6 (A) | ~6 W (A) | 34-68 N more on the shaft; re-cock by hand | wet, mud, tyre wear |
| E. Pin into a notched disc | locks solid, **only below 0.06 m/s** | ~$25 (A) | ~0.3 (A) | ~10 W (A) | disc under 39 mm fits; easy to make | pin rides on a land; shock |
| F. Locking casters | by hand only | ~$20 | 0 | 0 | easy | forgotten |

**Pin shock (E):** at the 0.13 m/s creep 4.3 N·m into the gearbox and 6.7 into the shaft; at 0.60, 20 and 6.7. The shaft's cautious line is 3.8.
Wheelchair and scooter brakes: found only as whole motors; ours are locked in, which also rules out a worm gear.

## 4. Recommended: A. Runner-up: B (12 V, full maker's data, lever)

**Where** (drawing A, B): between the blocks, 32.8 mm free. New per side: brake plate and outer plate (1/8 in, water jet); four M5 screws on 68 x 24 mm with tube spacers replace the four M4 x 70; four new holes in the drive plate. **The collars go**: the brake's hub and a ring at the wheel hub must keep the wheel in. Not checked in CAD or FEA.

**Wiring** (drawing C): loop after K4 → F11 3 A → S5 → [12 to 24 V converter](https://www.elexp.com/products/78dccon12v24v-72w-converter-regulator) ($16.95) → C1 22 mF → both coils, a diode across each, amber lamp. No new relay that could weld. The loop carries 2 A more: check F6, the button and K4.

**Manual release:** S5, spring-return changeover, guarded. Held, it feeds the converter from the battery, never K1 to K3; let go, the brakes clamp. Held while driving it defeats them. Dead battery: lift the front (about 15 kg) and roll on the casters.

**Bench test** (pass lines are my proposals)

| # | Do | Pass |
|---|---|---|
| 1 | Sample: measure length, hub, bore on the REX shaft | under 32.8 mm; hub grips |
| 2 | Unpowered, pull at the tread with a scale, 5 times, each side; repeat with the disc misted | no slip below **2.1 kg** |
| 3 | Battery side at 10.5 V | both release, wheels free; 0.48 A (+-10 %) each |
| 4 | Open the loop, time the click | 0.4 to 0.6 s; under 0.1 s without C1 |
| 5 | 1:12, 5 kg, power off, both ways, 10 min; then pull downhill 2.1 kg | under 5 mm |
| 6 | 0.60 m/s down 1:12: stop button, then S1 off | stops in 0.35 m, casters stay down |
| 7 | One brake held off by a bench supply | no run-away; note the swing |
| Daily | Stop pressed | lamp out, cart cannot be pushed |

## 5. Verified and assumed

**Read on the maker's page or drawing, through a page summariser:** SWB-03 torque, voltage, 11.5 W, 56 mm, 8 mm round bore, three M4 on a 48 mm circle, 0.4 kg, price; BXW table; [FSB](https://hvhindustrial.com/pdfs/Spring-Applied-Brakes-Type-FSB.pdf) and FSBR data; converter price.
**Not found, so only a test settles:** SWB-03 length (32 mm taken from the BXW-03 it resembles), hub fixing on the REX shaft, pull-in and drop-out voltage, timing, torque when wet, wear; prices for B and C.
**Assumed:** rotor inertia 1e-5 kg·m², shaft steel 205 MPa, drop-out 8 V, small-part prices and weights; motor friction 0.33 N·m from round 1.
