# DRAFT wiring for the electrical team to review

**The electrical team decides.** Nothing here is built or tested. It is not certified, and nothing here says it is safe. The numbers are hand calculations unless a source is named; **(A)** marks my assumption.

Drawing: [`wiring.png`](../wiring.png), [`wiring.svg`](../wiring.svg).

**Changed 24 Dec, third review:** the brakes are in the drawing (panel 4), with K7, R5 and D7. F6 is 5 A. F3 is gone: an eight-way fuse block gives each branch its own way behind F1. The lights' fuse is F13, because F11 is the brakes'. Reasons and sums: [`brake.md`](brake.md).

## 1. In short

- Pressing the button opens the contactor K1 first. Then one relay per motor (K2, K3) takes the motor off the RoboClaw and joins its leads through 1.5 ohm. A broken loop wire does the same.
- On paper this slows the cart at 2.2 m/s² from 0.60 m/s on the flat. On a 1:12 ramp it then **creeps at 6 to 13 cm/s; the resistors do not hold it**. The spring brakes do, about 0.6 s after the stop.
- **The brakes get their 24 V from the same loop** (point RUN). If the 24 V is missing, K7 keeps the RoboClaw stopped, so the motors never push against clamped brakes.
- In the drawn button circuit, no single open or shorted part in my fault check kept the motors on a powered RoboClaw. Several faults stay **hidden** until tested, so the start-up test is part of the design.

## 2. Problems found while drawing it

1. **Rolling motors can hold the relays in after the battery trips.** The motors feed back through the RoboClaw, then K1 or its diode, onto the main supply. Hand estimate on 1:12: enough to hold every coil in while the cart rolls at 0.8 m/s (1.7 with half the friction). K1 may hold down to 1.2 V. **Fix:** relay K6 opens the loop below 10.5 V. The motors make only 8.3 V at 0.60 m/s.
2. **A pre-charge resistor simply wired across K1 keeps RoboClaw power live after a stop.** Here it is fed from the loop after the button, so it dies with the loop.
3. **That resistor can feed the loop backwards.** Diode D6 blocks it. If D6 shorts, 220 ohm leaves about 0.9 V on the coils, below K1's 1.2 V release.
4. **A holding contact on K1 itself is a trap.** If K1 welds, that contact may stay closed and releasing the button restarts the cart. A separate relay, K4, does the holding.
5. **One shared coil diode slows K1 too.** D2 and D3 keep the coils apart, so K1 opens first.
6. **The RoboClaw's stop input fails the wrong way:** it is active low with a pull-up, so a broken wire means "run". K5 covers everything except the last wire, so the Pi must check it.

## 3. RoboClaw manual

Read through a page summariser, not page by page. **Look at the wiring figures yourselves before wiring D1.**

| Item | What the manual says | Used here |
|---|---|---|
| Voltage | 6 to 34 V, main and logic | maximum battery setting 15.5 V; above it the motors brake |
| Timeout | **off by default (0.0 s)**; command 14, steps of 0.1 s | 0.3 s, saved. The text does not say whether status polls reset it: test |
| Stop input | S3 to S5, active low, internal pull-up; stops by braking; add a pull-up for wires over 150 mm | S4, non-latching. One forum user also had to set S3 |
| Pre-charge | required; about 1k 1/2 W for a 60 V unit; lower is allowed at lower voltage | 220 ohm |
| Diode across the contactor | required as a return path. Size advice disagrees: "maximum current the battery will deliver", "1/10th", or 2 to 10 A | 35 A part |
| Diode direction | not in the text I got | **Cathode (stripe) to the battery.** This follows from its job |
| Warnings | never open the motor leads under power; never disconnect minus first | K1 before K2, K3; no switch in minus |

**Diode danger:** backwards or shorted, D1 feeds the RoboClaw with K1 open. K2 and K3 still take the motors off, so nothing looks wrong. The red "motor power" lamp staying on is the only sign.

## 4. How the brake relays avoid shorting a live RoboClaw

- **Sequence:** K1 releases in 10 ms at most (maker). K2 and K3 take about 20 ms (from the AC version's datasheet), longer with their diode. This order is **expected, not proven**: measure it.
- **Gap:** a changeover contact leaves one side before touching the other. No gap figure found.
- **If an arc bridges it:** the resistor is still in the path, so at most 14.6 V / 1.5 ohm = 9.7 A flows, inside the 30 A rating.
- **Interlock:** S4 stays low until both K2 and K3 have moved **and K7 says the brakes have their 24 V**.
- **Opening under load** still happens if a K2 or K3 coil fails while driving: up to 6 A, or 9.2 A stalled. The contact is rated 15 A at 28 V DC (resistive), but the manual warns of damage. Inspect the RoboClaw afterwards.

**What limits the voltage?**
- Released: the motors are off the RoboClaw, so pushing the cart cannot overvolt it.
- Driving: the battery takes braking energy. If the battery refuses it, 6 J at 0.60 m/s could exceed 34 V in small capacitors. The 15.5 V setting and the computers' load limit that. The team should decide on a clamp (5KP18A, 29.2 V clamp).
- 34 V from rolling alone needs 2.45 m/s.

## 5. Resistor size

24.03 kg, motor 1.30 ohm. Creep: normal friction / half friction (A).

| Resistor | Slowing from 0.60, flat | From 1.0, flat | Creep, 1:12 | One side only | Peak | Energy per stop |
|---|---|---|---|---|---|---|
| 0 (bare short) | 4.3 m/s² | **6.9** | 3 / 6 cm/s | 12 | 6.4 A | 0 J |
| 1.0 ohm | 2.6 | 4.1 | 5 / 11 | 21 | 3.6 A | 1.4 J |
| **1.5 ohm** | **2.2** | **3.4** | **6 / 13** | **26** | **3.0 A, 13 W** | **1.6 J** |
| 2.0 ohm | 1.9 | 2.9 | 8 / 15 | 31 | 2.5 A | 1.8 J |

- Tipping limit with badly placed cargo: 4.24 flat, 3.41 downhill (round 1). At 1.5 ohm the downhill figures are 1.6 (from 0.60) and 2.8 (from 1.0).
- **Long creep: about 0.6 W per resistor.** Towing at 1.0 m/s: 37 W. Hence 50 W parts on metal.
- Relay NC contact: 7.5 A at 28 V DC (datasheet of the AC version). It carries 3.0 A, or 4.9 A from 1.0 m/s.

## 6. What happens when it breaks

"Stops" means K1 opens and both motors go to their resistors.

| Part | Breaks open | Shorts, welds or sticks | Found by |
|---|---|---|---|
| Battery trip, F1, S1 | stops (needs K6) | F1/S1 stuck: no isolation | test 9 |
| F2 | motors unpowered, relays still in: **may roll** | wire unprotected | wheel-speed check; Pi opens loop (not drawn) |
| K1 | will not run | **RoboClaw stays live; motors still brake** | red lamp |
| D1 | no return path for milliseconds | as K1 welded | lamp; diode test monthly |
| R1 or D6 | large spark at K1, may weld it | R1 short: same. D6 short: see section 2 | bleed test; monthly |
| R2 / lamp | **lamp falsely dark** | R2 short: R1 heats, F2 blows | meter, not only lamp |
| F6 or any loop wire | stops | to minus: F6 blows, stops | at once |
| K6 | will not run | **hidden: section 2, item 1** | test 9 |
| Button contact 1 or 2 | will not run | **hidden**; the other still stops it | test each monthly |
| Radio relay | stops | **radio stop dead**, button works | daily test |
| Green button or K4 | will not run or hold | **hidden: release restarts it** | test 4, daily |
| K1 varistor (K4 has a resistor inside) | nothing at first | F6 blows, stops | inspection |
| D2, D3 | will not run | K1 may open late | timing test |
| D4, D5 | spike wears contacts | F6 blows, stops | inspection |
| K2 or K3 coil | that motor brakes, S4 stops the other: **cart yaws** | F6 blows | at once |
| K2 or K3 stuck in drive | n/a | **that side has no brake** (creep 26 cm/s, yaw) | test 5 |
| R3, R4, motor lead | **no brake that side, hidden** | R shorted: hard stop | test 5 |
| F9, F10 | one side has no drive, brake still works | wire unprotected | wheel-speed check |
| F11, 24 V converter, or the 24 V wire before K7 | both brakes clamp, K7 opens, **RoboClaw stops** | converter output short: same, F11 blows | at once; status check |
| One brake coil or its wire | **that brake drags, K7 does not see it** | converter limits, K7 opens, stops | Pi: current against speed, only while driving; push test does not show it |
| K7, Z1 | RoboClaw stopped | contact stuck closed: **24 V no longer watched, hidden** | pull F11, monthly |
| C1 | **no delay: hard stop, hidden** | R5 runs hot (26 W), no delay | time the click, monthly |
| R5 | no delay after a start: as C1 open | about 80 A rush at start: F11 blows or contacts wear | time the click |
| D7 | brakes clamp early, at once | as R5 shorted | time the click |
| D8, D9 | spike wears the loop contacts | F11 blows, stops | inspection |
| S5 stuck in "held" | n/a | **brakes never clamp** | amber lamp stays on after a stop, daily |
| K5 or its wires | RoboClaw stopped | contact stuck open: interlock lost | status check |
| S4 wire | **interlock lost, hidden** | to 0 V: stopped | Pi reads "E-stop" at start |
| RoboClaw minus | **motor current may return through USB or logic minus** | n/a | tug test, bolted joint |
| RoboClaw transistor | dead side | one motor at full | button; wheel-speed check |
| Encoder wire | speed loop may run away | same | wheel-speed check |
| Pi USB | runs on **unless the timeout is set** | n/a | test 7 |

Pairs that defeat the button: K1 or D1 shorted **plus** K2 or K3 stuck; both button contacts shorted; D6 shorted plus contact 2 (by logic only; the 220 ohm should prevent it). The radio stop has one contact, so one weld defeats it. Use a two-pole relay. Run again with the brakes and K7 in: the same faults and pairs, no new one; F11, converter or K7 open: it will not drive; one coil open: it drives with one brake clamped.

The check covers opens and shorts only, not water, loose strands or wrong assembly.

## 7. Fuses and wire

Lengths: square path between CAD centres x 1.25 + 100 mm. Measure with string first.

| Run | Fuse | Wire | Cut length |
|---|---|---|---|
| Battery to S1, bus, minus | F1 30 A | 12 AWG | 0.65 m each; 0.2 V lost at 25 A |
| Bus to K1 / K1 to RoboClaw | F2 20 A (repo 25; 20 separates better from F1, two motors are limited to 12 A) | 12 AWG | 0.25 / 0.35 m |
| RoboClaw to motors | F9, F10 10 A: protect wire, **not** a stalled motor (9.2 A) | 16 AWG + motor's 18 AWG | left 0.85, right 0.70 m |
| Fuse block feed (all branches) | F1 | 12 AWG | short |
| Jetson, Pi converters | 5 A each | 18 AWG | 0.35, 0.40 m |
| Pi 5 V side | converter | 14 AWG | 0.70 m |
| L2 / lights / RoboClaw logic | F7 3 / F13 2 / F8 1 A | 18, 18, 20 AWG | lights 0.80 m |
| Loop, now with the brakes in it (2.9 A, 3.5 A with a low battery) | F6 5 A | 18 AWG | |
| Brakes / brake release | F11 4 A / F12 4 A | 18 AWG | measure |
| Button on mast | in loop | 2 x 18 AWG (contact 1), 2 x 20 AWG | 0.80 m (button height A) |
| Pi to RoboClaw USB | n/a | clipped both ends | 0.75 m |

Relays, resistors, fuse block, K6 and the board with C1 and K7 are in the CAD now, at partly guessed sizes; the lid is 75 mm high. **Not in the CAD:** the second 12 V converter (3D LiDAR), the four in-line fuse holders, the bus bar, the lamps' bodies.

## 8. Parts

Prices were read on stored or live pages on 2026-12-24, before tax and shipping. Check again before ordering.

| Part | Maker, number | Price read | Still unverified |
|---|---|---|---|
| Stop button box, 2 NC | Schneider [XALK178F](https://octopart.com/part/schneider-electric/XALK178F) | $45 to $187 by seller (September copy); [$195.64](https://www.standardelectricsupply.com/Schneider-Electric-XALK178F-Harmony-Control-Station) | DC rating at 12 V (loop is 0.7 A) |
| Green button, 1 NO | Schneider [XB5AA31](https://www.se.com/us/en/product/XB5AA31/push-button-harmony-xb5-plastic-flush-green-22mm-spring-return-unmarked-1no), plastic, 37 g (the metal XB4BA31 is 80 g) | not read | on the switch panel |
| K1, 50 A, 12 V coil, no polarity | Altran [ALEV50-BN](https://www.digikey.jp/en/products/detail/altran-magnetics-llc/ALEV50-BN/14119818) | JPY 5,167, 3 in stock (seen on a sister part's page) | US price, size. [Datasheet](https://www.altranmagnetics.com/media/2024/07/ALEV50_DataSheet_28-Nov-2023.pdf) |
| K2, K3 (two contacts each: the second is the interlock) | Schneider [RPM22JD](https://www.mouser.com/ProductDetail/996-RPM22JD) | $10.77 each | release time and NC rating of the DC version; coil at 14.6 V |
| K5 | Omron [G5V-2-DC12](https://www.digikey.ca/en/products/detail/omron-electronics-inc-emc-div/G5V-2-DC12/87821) | CAD 5.87 | contact minimum load |
| K4, one contact, 30 A at 85 °C, 20 g | TE [V23074-A1001-A502](https://www.mouser.lt/datasheet/3/80/33/ENG_DS_V23074X0000A002_2101.pdf) | not read | socket, size |
| K7 | Omron [G5V-2](https://www.tel.uva.es/personales/tri/G5V-2.pdf)-DC9, with a 15 V 3 W zener | not read | timing on the bench |
| K6 | Broyce [LBVR/A 12-24VDC](https://uk.rs-online.com/web/p/monitoring-relays/8505411) | GBP 63.79 | **delay and behaviour below 8 V**. M1BVR waits at least 1 s: too slow |
| R3, R4 | Ohmite/Arcol [HS50 1R5 J](https://www.digikey.be/en/products/detail/ohmite/HS50-1R5-F/5307826) | EUR 7.02 each | rating without a metal plate |
| D1 | Vishay [VS-1N1184](https://www.digikey.com.au/en/products/detail/vishay-general-semiconductor-diodes-division/VS-1N1184/81666), 35 A 100 V | not read | **case is the cathode** (so battery plus: insulate it); never the "R" version |
| Fuse block | Blue Sea [5046](https://bluesea.com/products/5046), eight ways: F2, F4 to F8, F12, F13. 0.18 kg | not read | its screw holes |
| Main fuse holder | Blue Sea [5064](https://defender.com/en_us/blue-sea-systems-ato-atc-in-line-fuse-holder-5064) in-line | not read | wire size, 30 A continuous |
| Main disconnect S1 | Blue Sea [7220](https://bluesea.com/products/7220), a 30 A breaker with a toggle, 32 V DC, 0.08 kg (the 6006 is a 300 A switch, 0.29 kg). F1 stays | not read | size; **does it hold at our worst case, 27.9 A for a moment?** If it trips, the cart stops and clamps |
| Encoder extension | ServoCity [300 mm JST XH](https://www.robotshop.com/products/servocity-encoder-cable-extension-4-pos-jst-xh-300mm-length) | $2.99 | |
| Motor extension | goBILDA [3.5 mm bullet, 300 mm](https://core-electronics.com.au/35mm-bullet-extension-mh-fc-to-fh-mc-300mm-length.html) | not read | gauge |
| Camera cable | L-com [USB 3, right-angle C, 1.0 m](https://www.l-com.com/usb-30-right-angle-cable-assembly-90-degree-left-right-type-c-male-plug-to-straight-type-a-male-plug-32-26awg-pvc-black-10m) | not read | plug depth under 30 mm, direction |

**No part chosen:** radio stop, 12 V and 5 V converters, varistor, R1, R2, R5, C1, lamps, S2, S5, rear light, terminals, wire. All are in [`parts.csv`](../../2026-12-24-cad-sensor-mounts/make/parts.csv), marked "Electrical decides". The battery has a [Powerpole PP45 plug](https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a), so a stud-mounted battery fuse does not fit it.

**Budget:** the button, contactor, relays, resistors and K6 come to roughly $260 (mid prices, rough exchange rates). The plan has $45 for button and contactor.

## 9. Bench test order

Wheels off the ground and cart blocked. Two people, one with a hand on S1. Glasses on, no rings. **Stop at the first fail.** Pass lines are my proposals.

The brakes' own tests (K7, C1, one coil off) are in [`brake.md`](brake.md), section 4.

| # | Do | Pass |
|---|---|---|
| 0 | Battery unplugged. Meter: plus to minus after S1; D1 with diode test; each button contact alone | no short; D1 conducts only from RoboClaw to battery; each contact opens |
| 1 | Bench supply, 12.8 V limited to 2 A, loop only, RoboClaw and motors unplugged. Press green, press stop | all relays pull in, then all drop |
| 2 | Motors still unplugged: K2, K3 motor terminals to RoboClaw terminals, relays at rest | open to M1A/M2A; 1.5 ohm (+-0.2) across the motor side |
| 3 | Battery on, RoboClaw connected. Press stop, **meter on B+ and B-** (LB+ stays at 12 V on purpose) | under 1 V within 30 s, lamp out |
| 4 | Keep a slow drive command active. Release the button | **no motion, no click, B+ under 12 V**; drives only after green. B+ rises to about 11.6 V by pre-charge |
| 5 | Stopped: turn each wheel by hand, compare with a motor lead unplugged | clearly heavier, both sides |
| 6 | Slow drive, press stop; repeat 10 times, then at 0.60 m/s. Record K1 and K2 with a logic analyser through dividers | wheels stop within 0.5 s; K1 opens first; all done in 0.15 s |
| 7 | Slow drive: pull the Pi's USB. Repeat with the driver still polling but no new command | stops within 0.5 s both times |
| 8 | S1 off. Open **one** loop wire, S1 on, try to start. Repeat for F6, each button wire, each coil wire, K5 and S4 wires | will not drive, except S4: there the Pi must refuse to start |
| 9 | Supply in place of battery, wheels at rest: lower the voltage slowly. Then at slow drive switch S1 off | loop opens at 10.5 V (+-0.3); relays drop within 0.2 s |
| 10 | Radio stop: press it, then take out its battery, then walk out of range | stops within 0.5 s each time |
| 11 | On the floor, roped, nobody below: flat stop, then ramp stop, then S1 off on the ramp | no tipping; it stands still on 1:12 (resistors alone: under 15 cm/s) |

**Every day:** tests 3, 4 and 5, USB pull, radio; after a stop the amber lamp is out and the cart cannot be pushed. **Monthly:** test 0, pull F11 (it must refuse to drive), time the brakes' click.

## 10. The team decides

1. The spring brakes: this one, fed this way? May the E-stop contact carry their 3 A?
2. K6 (about $80): which relay, and how fast?
3. Radio stop: two poles, opens on lost signal. The $25 line may not buy one.
4. RoboClaw logic always on (as drawn), so it can report faults after a stop?
5. F2 20 or 25 A? Loop and brakes 5 and 4 A?
6. A Pi-controlled contact in the loop for wheel faults?
7. Is the layout under the lid right (`cad/`, `params/components.yaml`)?

## 11. Sources

- RoboClaw: [manual](https://www.superdroidrobots.com/docs/roboclaw_user_manual.pdf), [older copy](https://www.generationrobots.com/media/roboclaw_user_manual.pdf), [2x30A datasheet](https://www.superdroidrobots.com/docs/roboclaw_datasheet_2x30A.pdf), [forum on S3/S4](https://forum.pololu.com/t/roboclaw-e-stop/24164)
- [RPM relay datasheet, AC version](https://www.farnell.com/datasheets/2548394.pdf); [1N1184 datasheet](https://www.vishay.com/docs/93492/vs-1n1183series.pdf); [Broyce range](https://docs.rs-online.com/bcb8/0900766b817041f7.pdf); [M1BVR](https://www.farnell.com/datasheets/16711.pdf)
- Motor figures and tipping limits: `../numbers.md`. Failure list: `../failures.md`. Space: `../build.md`.
- Assumed: rotor inertia 1e-5 kg·m², RoboClaw capacitors 1 to 4 mF, back-driving friction from the no-load current.
