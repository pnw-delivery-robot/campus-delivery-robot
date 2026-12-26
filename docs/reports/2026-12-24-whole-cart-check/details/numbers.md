# Hand-number review: torque, grip, lips, tipping, power, heat, E-stop

**Verdict.** On paper it drives: the motors have about 7 times the torque needed for a loaded 1:12 climb, and the front-drive layout has enough grip there when dry or wet. It is not safe on a ramp as wired: pressing the E-stop cuts power, nothing then brakes, and the cart rolls. Ice, 30 mm lips, a hot sealed electronics box and a battery trip can each stop it.

From `numbers/calc.py`; nothing measured. **(A)** = my assumption.

## Results

Loaded = 24.03 kg. The motor line comes from goBILDA's four figures: 1.30 ohm, 1.33 V per rad/s, 1.03 N·m/A, 0.33 N·m of friction at the shaft.

| Question | Number (empty / loaded) | Pass line | Margin | Basis |
|---|---|---|---|---|
| Flat, per motor | 0.22 / 0.28 N·m, 0.5 A, 0.88 m/s at 12.8 V | 1.5 N·m continuous (A) | 5x | hand; repo's rolling 0.025 |
| 1:12 up | 0.97 / 1.22 N·m, 1.4 A, 0.79 m/s | 1.5 | 1.25x | hand |
| Short grass, 0.05 to 0.10 | loaded 0.57 to 1.13 N·m, up to 1.35 A | 1.5 | 1.3x | ATV tyre tests, not this wheel |
| Soft grass 0.15 (A) / grass plus 1:12 | loaded 1.7 / 2.1 N·m | 1.5 | **over, short time only** | hand |
| Turn on spot, casters aligned, dry | 0.73 / 0.92 N·m | 4.6 | 5x | hand |
| Same, casters wrong way | 2.9 / 3.4 N·m, 3.6 A, brief | 4.6 | 1.35x | swivel friction 0.3 N·m (A) |
| Same, casters jammed | needs 80 N per wheel, grip 54 N | | **fails** | worst bound |
| Grip needed, 1:12 up, steady / restarting | loaded 0.18 / 0.25; cargo at rear 0.21 / 0.30 | dry 0.6, wet 0.45, ice 0.1 | wet 1.5x or more; **ice fails** | hand |
| Steepest climb on ice (0.10) | 4.5 % | 8.3 % | **fails** | hand |
| Stop at 2.5 m/s²: grip needed flat / down 1:12 | 0.33 / 0.41 | wet 0.45 | 1.1x downhill | hand |
| Battery worst case, repo's case redone at 13.2 to 14.4 V | 25.8 to 27.2 A | 30 A | 2.8 to 4.2 A, not 5.5 | hand |
| Both motors reversed at full speed, no current limit | 37 to 40 A + 5 to 6 A | 30 A, 40 A for 3 s | **fails** | hand |
| Run time | about 3.6 h; cold 2.7 h (A: 70 % capacity) | | | hand; repo's 3.9 h is fair |

**Lips, square on.** Grip needed when starting from rest; dry 0.6 to 0.85, wet 0.45 to 0.75.

| | 13 mm | 20 mm | 30 mm |
|---|---|---|---|
| Both drive wheels: grip needed | 0.58 | 0.77 | **1.06, fails** |
| Both casters: loaded torque | 3.3 N·m | 4.4 | **6.4, over the 4.59 limit** |
| Both casters: grip needed | 0.50 | 0.68 | **0.98, fails** |
| One caster: grip needed | 0.25 | 0.34 | 0.49, plus a 10 N·m twist |

Tyre softness helps and is ignored. With a run-up I get 0.3 to 0.6 m/s, optimistic: the repo's simulation needed 0.5 m/s at 20 mm and 0.85 m/s (top speed) at 30 mm for one caster.

**Tipping**

| | Empty | 5 kg, centred | 5 kg, badly placed |
|---|---|---|---|
| Forward, braking flat, m/s² | 5.96 | 5.59 | **4.24** (high, front) |
| Forward, braking down 1:12 | 5.12 | 4.76 | **3.41** (repo's own line: 3.75) |
| Side slope that tips it | 37° | 32° | 27° (23° with casters swung inward) |
| Sideways limit, m/s² (turning gives 0.7 to 1.3) | 7.4 | 6.2 | 5.0 |

Badly placed (A): cargo centre 0.60 m up, 0.10 m to one side, at x -0.08 or -0.40. Real braking of 2.5 m/s² still does not tip it.

## Findings, worst first

1. **E-stop on a 1:12 ramp: it rolls (unsafe).** Gravity gives 0.66 N·m per wheel loaded, 0.52 empty; motor friction is about 0.33. Loaded, from rest it passes 5 m after about 7 s at 1.4 m/s; pressed at 0.82 m/s going down, it reaches about 1.6 m/s after 5 m. It still rolls with 50 % more friction (A). The planned diode only caps it near 1.0 m/s. On the flat it coasts about 0.9 m.
   - Motor leads shorted: it creeps at 2 to 3 cm/s. But a bare short at full speed brakes at 7 to 8 m/s², above the tipping limit.
   - **Fix:** a relay per motor that, when released, moves the motor's leads off the RoboClaw and onto about 1.5 ohm. Then about 3.0 m/s² down the ramp (3.6 flat), then a 5 cm/s creep. Limit cargo height too: 3.0 is near the 3.41 limit. It does not hold a parked cart. Electrical must review it.
   - The RoboClaw's E-stop input brakes, but design-v2 cuts its power on the same signal.

2. **A battery trip leaves it dead, rolling, and possibly not restartable (unsafe / stops the cart).** The manual of a sister Bioenno pack says it shuts off after 2 s of overload and needs the load removed **and the charger attached** to reset. I could not read the BLF-1220A's own manual. Everything loses power at once. **Fix:** set the RoboClaw's current limit to 5 to 6 A per motor. That covers everything above except both casters on a 30 mm lip; worst case about 18 A. Carry the charger until tested.

3. **Heat under the lid (stops the cart in summer).** NVIDIA's stated range for the Jetson kit is 0 to 35 °C air. Sealed box, 0.19 m² of surface, 22 W inside: about +29 K in shade, +43 K with sun on a dark side (A: 4 W/m²K). The lid has no vents yet. **Fix:** a filtered fan and an outlet moving about 15 L/s (about 1 to 2 K rise), light colour, a temperature log.

4. **Ice (unsafe).** At grip 0.10 it cannot climb 1:12, and going down it cannot stop at all. **Fix:** a rule: no driving on ice, frost or wet leaves.

5. **30 mm lips; 20 mm in the wet (stops the cart).** From rest, 30 mm is beyond grip for both axles; 20 mm works only dry. **Fix:** survey the route; cross at 0.5 m/s or more, square on; route around anything over 20 mm.

6. **Stalled motor burns in tens of seconds (breaks later).** 110 W into about 60 g of copper (A) is about 5 K/s. 9.2 A never blows the 25 A fuse. The 2.29 N·m "continuous" figure is Pololu's rule; my estimate is about 1.5 N·m (A: 12 K/W, 80 K rise), and a similar Mabuchi motor is most efficient at 1.3 A, about 1.1 N·m here. **Fix:** stop after 2 s of commanded motion without encoder movement; a 10 A fuse per motor.

7. **RoboClaw settings and missing parts (breaks later).**
   - Serial timeout is **off by default**: without it, a dead Pi means the last command continues.
   - No pre-charge resistor in the repo; the manual requires one, to avoid arcing.
   - The contactor diode's cathode goes to the battery side. **Backwards or failed short, it bypasses the E-stop**: test the E-stop at every start-up.
   - Set maximum battery voltage near 15.5 V.

8. **Braking energy is a small problem.** At most about 50 W, about what the computers use. With the battery open, rolling at 1.6 m/s makes about 22 V: inside the RoboClaw's 34 V, above the Jetson's 19 V. Use converters rated to 36 V input.

9. **Wires, fuses, cold (nuisance).** 12 AWG main, 14 AWG RoboClaw feed, goBILDA's 18 AWG motor leads. Main fuse 30 A is right. At 24.5 A the voltage drops 1.6 V warm, 3.4 V cold (A: 0.12 ohm), to about 9.4 V; at normal current under 1 V. Never charge below 0 °C.

## Errors in the repo's own calculations

- `gen_model.py`, load share: checked **empty only** (62 %). Loaded is 58 %, on a 1:12 climb 52 %, cargo at the rear 44 %.
- `gen_model.py`, tipping: cargo always sits at the bucket's centre, 0.12 m up. Its own rule (3.75) fails at 3.41 with high, forward cargo. No sideways check.
- `power_budget.py`: "worst case 24.5 A" uses stall at 12 V. It misses reversal and cold. `stall_a_per_motor` does not exist in `components.yaml`, so a typed-in 9.2 is always used.
- `base_sizing.py`: lips are judged by torque only, never by grip; "wrong way" casters are missing.
- The tip formula, ramp torque and run time are right.

## Only a real test settles

1. Roll by hand with motor leads open, then joined; then the 1:12 ramp on a rope, nobody below. Pass: under 10 cm/s after the E-stop.
2. Overload the battery on the bench: when does it trip, what resets it?
3. One motor at 2 A for 10 minutes. Pass: case under 80 °C.
4. Closed box, 25 W heater, sun.
5. 13, 20, 30 mm boards: each axle, one caster, wet and dry, from rest and at 0.5 m/s.
6. Turning after reversing; pulling the Pi's USB, wheels off the ground.

## Assumptions and sources

Assumed: rotor inertia 1e-5 kg·m², battery 0.045 ohm warm (another maker's 20 Ah limit), wiring 0.02 ohm, caster rolling 0.04, thermal values above. Back-driving friction is taken from the no-load current; gearbox drag under load is unknown.

- Motor: https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder/
- Similar motor: https://www.jameco.com/z/RS-555PC-3550-Mabuchi-Motor-Company-12-Volt-DC-Motor-1300mA-4800-RPM-261-g-cm-Torque_2295535.html
- RoboClaw: https://www.superdroidrobots.com/docs/roboclaw_user_manual.pdf and https://www.superdroidrobots.com/docs/roboclaw_datasheet_2x30A.pdf (read through a summariser; diode size advice is inconsistent)
- Battery: https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a ; sister pack: https://cdn.shopify.com/s/files/1/0219/0154/files/BLF-1206A_User_Manual_rev_04_23_2019.pdf ; resistance: https://relionbattery.com/products/lithium/rb20-lt
- Grass: "Rolling resistance of ATV tyres in agriculture", Cambridge Core, S2633776220000758
- Grip: https://engineeringtoolbox.com/friction-coefficients-d_778.html ; ice: https://saemobilus.sae.org/papers/tire-ice-friction-values-960959 (abstract)
- Jetson: https://forums.developer.nvidia.com/t/jetson-orin-nano-super-dev-kit-survival-and-operating-temperature/370802
