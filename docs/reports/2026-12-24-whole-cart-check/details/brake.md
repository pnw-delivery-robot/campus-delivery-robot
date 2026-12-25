# Brake: full stop and hold, also with a dead battery

Nothing is built, bought or tested. Drawing: [`brake.png`](../brake.png); every contact: [`wiring.png`](../wiring.png), panel 4. **(A)** = assumed.

**Changed 24 Dec, fourth round:** the brakes also clamp when the Raspberry Pi hangs (relay K8), and a current sensor in each coil's lead shows an open coil at once: [`wiring.md`](wiring.md), section 12.

**Changed after a third review, 24 Dec:** a relay (K7) now stops the motors when the brakes have no 24 V; C1 is charged through a resistor; the screws behind the brake moved. Sections 1 to 3 are the first proposal, with the cart at 20.16 kg. It is 21.20 kg now, 26.20 loaded: each wheel needs **1.02 N·m** to hold on 1:12, so two brakes hold **1.95 times** that and one alone **0.98: not enough**.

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

**Resistors: keep them.** They tame the one-brake fault. Let the brakes clamp about 0.6 s later (capacitor C1), so the two never add at full speed. If C1 fails open the 3.65 case returns: time it monthly.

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

**Where** (drawing A, B): between the two bearing blocks, 36 mm between the plates. The brake (32 mm, assumed) and a thin collar fill it, with 1.2 mm of air. The collar stops the wheel going out, a ring at the wheel hub stops it going in. Drawn and checked in the CAD.

**Wiring** (drawing C): stop loop after K4 → F11 4 A → S5 → [12 to 24 V converter](https://www.elexp.com/products/78dccon12v24v-72w-converter-regulator) ($16.95) → both coils, with a diode across each, C1 through R5, K7 and the amber lamp. The loop carries 2.2 A more, 2.7 A with a low battery: F6 becomes 5 A, its wire 18 AWG. **Open for Electrical:** the E-stop contact then opens about 3 A at 12 V DC. Its maker gives 0.55 A at 125 V DC; we found no figure for 12 V.

### A brake that drags without anyone noticing

If the 24 V goes away while the cart drives (converter dead, F11 blown, a wire off), the springs clamp. The motors are strong enough to **drive on against them**: 2.0 N·m costs about 1.9 A more per motor, under the 6 A limit. At 0.55 m/s that is about 11 W of heat in each brake, inside a plastic cover, until its lining is gone.

- **K7, a relay across the 24 V.** Its contact sits in the chain K2, K3, K7, K5 that frees the RoboClaw's stop input S4. No 24 V, no driving. It is a 9 V relay (Omron G5V-2-DC9) behind a 15 V zener (Z1). A plain 24 V relay would be fooled: many of these converters pass the battery's 12 to 14 V straight through when they die, and such a relay may hold on down to 1.2 V. This one pulls in by 21.8 V and has let go at 15.5 V (Omron: 75 % and 5 % of 9 V), 22.5 and 14.7 V with a zener 5 % off.
- **The Pi compares current with speed,** for each motor. By hand: 0.6 A on the flat, 1.6 A up 1:12, 1.9 A more with a dragging brake. Proposal: more than 1.0 A above what the slope explains (the IMU knows the slope), for 1 s, or the two motors 1.0 A apart while driving straight: stop and say so. Written as a prototype (`DragWatch` in `cart_base/`), tried only in our own simple motor model: there it stopped 3 % of healthy trips for nothing and missed a third of light rubs. Set the numbers from the first real drives.

**One coil or its wire open:** the 24 V is there, K7 is happy, one brake drags. Since the fourth round an INA260 current sensor per coil shows it: under 0.30 A for 0.2 s, and the Pi stops the pulses to K8.

**What nothing here sees while driving:** a brake that no longer *clamps* (oil, wear). That is the daily push. A brake that rubs although its coil is fine shows only in the motor current.

### C1 and its resistor

Without a resistor the empty C1 is a short: about 80 A for some milliseconds through F11, S5 and the loop's contacts (hand estimate). So **R5, 22 ohm, sits in series with C1, and D7, a Schottky diode, across R5**: charging goes through R5, emptying goes round it.

| | Number |
| --- | --- |
| Charging | 1.1 A at most, 26 W for a moment, 6.3 J per start. R5: 5 W wire-wound, flameproof |
| Full after | 0.5 s to 63 %, 2 s to 98 %. **Wait 2 s after the green button before driving:** stopped 0.5 s after it, the delay is only 0.34 s |
| Delay until the brakes clamp | **0.58 s** if they let go at 8 V (A); 0.36 s at 12 V, 0.95 s at 4 V. C1 20 % off: 0.46 to 0.69 |
| D7 | carries 1.0 A, blocks 24 V: a 3 A 40 V part (1N5822) |
| C1 | 22 mF, 35 V |
| F11, F12 | 4 A. Steady 2.2 A (2.7 with a low battery), 4.5 to 5.5 A in the first moment, falling within 0.5 s |
| Stop down 1:12 from 0.60 m/s | about 0.20 m with 0.6 s, 0.24 m with 1.0 s |

If C1 itself shorts, R5 gets 26 W for as long as the cart is on, five times its rating, and no fuse blows. The brakes still work, only without delay. So mount R5 clear of plastic; the monthly timing test finds it. Measure the let-go voltage on the sample, then choose C1.

**Option, not in the first build: a peak-and-hold driver per brake** (TI DRV110, 14-pin, with a MOSFET and a sense resistor; wiring panel 5). Full voltage for about 1 s, then 0.24 A.

| | Without | With |
| --- | --- | --- |
| Driving, flat, day | 95 W, 2.4 h | 76 W, **3.0 h** |
| C1 | 22 mF: clamps after 0.58 s (0.36 to 0.94) | **15 mF: 0.63 s (0.48 to 0.88)**; with 22 it would be 0.92 s |
| Test each brake alone before a start | not possible: the motors only get power when both are open | possible (`StartTest` in `cart_base/`) |
| Coil current that counts as open | under 0.30 A | under 0.17 A |

- Its EN pin, left open, means **on**. So 10k from EN to 0 V, or a broken wire keeps that brake open until the loop opens.
- Its MOSFET shorted: that brake stays open until the loop opens. The start test finds it.
- In a stop from speed the Pi leaves EN on and opens the loop: EN off skips C1's delay.
- **First measure on the sample** that the brake stays open at 0.24 A, hot, cold and shaken. The maker does not publish it.

**Manual release:** S5, spring-return changeover, guarded. Held, it feeds the converter from the battery, never K1 to K3; let go, the brakes clamp. Held while driving it defeats them. It feeds K7 too, but K2 and K3 stay open, so the motors stay off. Dead battery: lift the front (about 14 kg) and roll on the casters.

**Bench test** (pass lines are my proposals)

| # | Do | Pass |
|---|---|---|
| 1 | Sample: length, hub, **angle between the set screws**, **are the three holes threaded or plain**; then 50 reversals at 2 N·m (test 0a) | 32 mm or less; hub grips |
| 2 | Unpowered, pull at the tread with a scale, 5 times, each side; repeat with the disc misted | no slip below **2.1 kg** |
| 3 | Battery side at 10.5 V | both release, wheels free; 0.48 A (+-10 %) each |
| 4 | Wait 2 s after green, open the loop, time the click | 0.4 to 0.8 s; under 0.1 s without C1 |
| 4b | Pull F11; then feed 14 V to the 24 V side | RoboClaw reports stop both times; K7 clicks off |
| 4c | Slow drive, unplug **one** coil | the Pi names the side and opens the loop within 1 s. K7 does not see it: that is expected |
| 4d | Slow drive, freeze the Pi's program | both brakes clamped within 1.7 s, and it stays stopped |
| 5 | 1:12, 5 kg, power off, both ways, 10 min; then pull downhill 2.1 kg | under 5 mm |
| 6 | 0.60 m/s down 1:12: stop button, then S1 off | stops in 0.35 m, casters stay down |
| 7 | One brake held off by a bench supply | no run-away; note the swing |
| Daily | Stop pressed | lamp out, cart cannot be pushed |

## 5. Verified and assumed

**Read on the maker's page or drawing, through a page summariser:** SWB-03 torque, voltage, 11.5 W, 56 mm, 8 mm round bore, three M4 on a 48 mm circle, 0.4 kg, price; BXW table; [FSB](https://hvhindustrial.com/pdfs/Spring-Applied-Brakes-Type-FSB.pdf) and FSBR data; converter price.
**Read for K7:** the G5V-2 data sheet (162 ohm, 56 mA, 75 % / 5 % / 120 %).
**Not found, so only a test settles:** SWB-03 length (32 mm taken from the BXW-03 it resembles), whether its holes are threaded, hub fixing on the REX shaft, pull-in and drop-out voltage, timing, torque when wet, wear; prices for B and C.
**Assumed:** rotor inertia 1e-5 kg·m², shaft steel 205 MPa, drop-out 8 V, small-part prices and weights; motor friction 0.33 N·m from round 1.
