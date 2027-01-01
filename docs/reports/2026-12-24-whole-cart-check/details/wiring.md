# DRAFT wiring for the electrical team to review

> **Older than the cart of 30 Dec 2026 (3,500 USD).** The circuit's idea holds; these parts changed. Buy from [`docs/parts-list.csv`](../../../parts-list.csv), wire from [`wire_list.csv`](../sims/wiring/wire_list.csv).
> Battery BLF-1215A (not 1220A). One fuse block with its own minus bar, Blue Sea 5026 (not 5046 and 2304). RoboClaw 2x15A (not 2x30A). Converters: Pololu 5571 for the Pi, 2577 for the 3D LiDAR, 4984 for a borrowed Jetson.
> Brake resistors: four of 3 ohm (not two of 1.5). A fourth relay, K12, opens the motors' other side. A radio stop. No lights, no camera, no network adapter.
> **Three new circuit boards** (Electrical, 30 Dec): control 100 x 100 mm, brakes 100 x 94, radio stop 90 x 62. The two board files in this folder, `sims/wiring/control_board/` and `brake_board/`, are the older ones: **do not order them.** Electrical found their relays drawn as a mirror image.
> The fault check in this folder still runs the circuit before K12 and the radio stop. **The wiring goes to electrical for review.** Do not wire the motors before that.
> **Changed in the wire list on 30 Dec, evening:** the stop loop's two halves run in two separate cables (never in one: one squeeze could join them); the Pi commands the RoboClaw over a serial link with an isolator, USB only on the bench; the RoboClaw's minus has a screw of its own on the minus bar; the fan's wires end in lever splices, because it comes off with the lid. The boxes moved: see the three layouts.
> **Second round, same evening:** the list says which wires may share a cable or sleeve (Electrical's own groups; 66 rubbing on 84 let the cart start by itself in their simulation). The amber lamp's minus is grey and never goes on the 0 V bar. D3, D10 and D24 are SB160, not 1N4007: warm relays pull in with 0.5 V less at the battery. The isolator's RoboClaw side runs through two 1N4007, so that the RoboClaw's 3.3 V counts as high; its Pi side hangs on a five-port splitter. K1's coil has two leads, no tabs. Where a test below says "pull the Pi's USB", unplug the serial link instead. **Set up the RoboClaw first, over USB with its maker's program, save, switch off and on, read it back:** control mode packet serial, address 0x80 (128, what our program calls), one speed for both ends (115200 proposed; the program's port must say the same), and its own serial timeout 0.3 s: from the factory the timeout is off, and then a dead link keeps the last speed. This version has no buttons to set it.
> **Third round, same evening:** with the SB160 a battery fresh off the charger (14.6 V) puts 13.4 to 13.6 V on the relays' coils, over the 13.2 V they allow; at rest (13.6) it does not. In test S4 use a rested battery, or Electrical says otherwise. Wires 78 to 80 go to the five-port splitter, not to the Pi; the splitter comes without leads.
> **Fourth round:** the bought relays (782-2C) number their second pole 41, 42, 44 where this page and the lists say 21, 22, 24: 21 is 41 (pin 12), 22 is 42 (pin 4), 24 is 44 (pin 8); 11, 12, 14 are pins 9, 1, 5. Look at the maker's sheet and check one relay with a meter in its socket first. K1 has threaded holes, M5, at most 7 turns deep, and **comes without screws**: they are on the list; choose the length with the real rings stacked. The stop button is IDEC's, one block with two opening contacts that open when it comes off the head: where a test below says "unclip the middle block", take that block off the head. The encoder leads are 0.9 m: two extensions in a row.


**The electrical team decides.** Nothing here is built or tested. It is not certified, and nothing here says it is safe. The numbers are hand calculations unless a source is named; **(A)** marks my assumption. All parts are provisional picks (D-031).

| To see | Open |
|---|---|
| How it works: the schematic, five panels | [`wiring.png`](../wiring.png), [`wiring.svg`](../wiring.svg) |
| Where the boxes sit and the cables run, from above | [power](../sims/wiring/layout_1_power.svg), [stop loop and brakes](../sims/wiring/layout_2_stop_loop.svg), [signals](../sims/wiring/layout_3_signals.svg) |
| Every wire: both ends, gauge, colour, length, fuse | [`wire_list.csv`](../sims/wiring/wire_list.csv), 104 lines, 96 of them in the first build |
| The control board, routed, rule check clean | [picture](../sims/wiring/control_board/control_board.png), [folder](../sims/wiring/control_board/) |
| The brake board, new, routed, rule check clean | [picture](../sims/wiring/brake_board/brake_board.png), [folder](../sims/wiring/brake_board/) |
| What each single fault does | [`faults.txt`](../sims/wiring/faults.txt) |
| **One command that runs every wiring check** | `python3 docs/reports/2026-12-24-whole-cart-check/sims/wiring/check_all.py` (about 3 minutes; add `--full` for all pairs of faults, about 6 minutes). It ends with an error code if any check fails |

**Changed 26 Dec, tenth round, after a council of reviewers.** Two findings were blockers: each was one fault that left the cart without its brakes. The fault check now has such faults in it, and the ninth-round circuit fails it (`check_all.py`, check 2).

| # | What was wrong | What is drawn now | How it is checked |
|---|---|---|---|
| 1 | **Both E-stop contacts hang on one button head.** If the head comes off its contact blocks (a loose collar, a knock), both contacts stay closed and pressing does nothing | The middle contact block is a **monitoring block** (Schneider ZBE302, in the ready-made station XALK1786). It has a second contact inside, in series, that opens when the block is no longer seated on the head. It is contact 1, in the loop's feed. The side block (plain, ZBE102) is contact 2, in the return | fault "BUTTON HEAD OFF": the cart stops and clamps by itself. Monthly: unclip the middle block, the white lamp must go out |
| 2 | **K9 alone decided whether the brakes clamp.** Stuck closed, or its test lever locked: no stop clamped them | A second relay, **K11**, of another make (Omron G2R-2), on the brake board. It opens the brakes' **minus**, K9 opens their plus. Its coil is fed from point OK, K9's from RUN | faults "K9 stuck" and "K11 stuck": the button still holds the cart, and the test before the start refuses |
| 3 | A 12 V wire rubbing through onto a brake wire would have held the brakes open: K9 sits before that point | The same K11: with the minus open, plus from anywhere does nothing. Brake wires are pink and grey and run in their own bundle | seven "WIRES TOUCH" faults |
| 4 | The control board's B+ track, 1.0 mm, hung behind the 20 A fuse F2 | **F14, 1 A**, in-line, at most 100 mm from K1's stud. Thin wire and track after it are safe | every track and wire is compared with the fuse in front of it |
| 5 | A dead fan was noticed by nobody; the relays allow 55 °C | **TH1**, a small switch that opens at 50 °C, on the control board in K8's coil lead. Too hot: the cart stops, clamps, and will not start | faults "TH1 open", "TH1 stuck closed" |
| 6 | No charger, no charging rule | section 11 | read on the maker's page |
| 7 | Terminals, pin housings and cables were in no list | section 8, last table | - |
| 8 | The brake board was a picture and a sentence | a circuit board file like the control board's, 56 x 112 mm | KiCad's rule check: clean |
| 9 | The hand controller's link was drawn nowhere | Bluetooth to the Pi's own radio, or a 3 m USB cable; panel 5 and section 11 | - |

Also corrected: K6's contact rating (table in section 7), the flat side of Q1 and Q3 is marked on the board, plug labels read "0V" and never "O", diode count and spares, the fan sits at x = -270 as in the CAD, the minus bar and D1 are in the layout table (D1 at x = -282, clear of the longer brake board).

**What the two blockers cost:** 5 parts, 6 wires, about 75 g (section 7).

**Changed 25 Dec, ninth round.** The schematic was checked line by line against the parts list, the CAD and the makers' pages. What was wrong, worst first:

1. **The stop button had to break the brakes' 3 to 3.6 A.** Its maker prints 0.55 A at 125 V DC and tested it at 0.5 A, 24 V; no figure for our case. An arc could weld it. Now a relay, **K9**, carries the brakes and the button switches about 1.0 A of coils, split over two contacts.
2. **The drafted brake-test relay could have defeated every stop.** Fed from RUN without a diode, one insulation fault would have sent the 24 V back into RUN and held the brakes open. Diode **D17** is a must.
3. **K2 and K3 got too much voltage.** Their coils allow 13.2 V; a full battery has 14.4 to 14.6. Two diodes in each coil lead take off 1.4 V. They are also rated only to 55 °C: the **fan is required**, not optional.
4. K4 and K8 were a car relay that wants 1 A through its contact and takes 20 weeks. Now small relays, two poles in series, on one real circuit board.
5. The Pi's 5 V had to run 0.70 m at 5 A. Its converter now sits beside the Pi.
6. The bleed resistor was in series with the red lamp: a dead lamp meant no bleed.
7. The minus bar, D1, the light switch, the fan and the in-line fuse holders were in no drawing; D1's metal case would have been live battery plus.

## 1. In short

- Pressing the button opens the contactor K1 first. Then one relay per motor (K2, K3) takes the motor off the RoboClaw and joins its leads through 1.5 ohm. A broken loop wire does the same.
- On paper this slows the loaded cart (25.31 kg since 31 Dec) at 2.1 m/s² from 0.60 m/s on the flat. On a 1:12 ramp it then **creeps at 7 to 13 cm/s; the resistors do not hold it**. The spring brakes do, about 0.6 s after the stop.
- **The brakes' converter gets its plus through K9 and the brakes get their minus through K11. Both relays fall with the loop, each by its own wire.** Either one alone clamps the brakes. If the 24 V is missing, K7 keeps the RoboClaw stopped, so the motors never push against clamped brakes.
- **If the Pi hangs, the brakes clamp too**, about 0.8 to 1.7 s later (section 12).
- In the fault check, no single part that fails keeps the button from holding the cart any more. One thing still does: **the release button S5 jammed in with all three contacts**, which is the same as a person holding it. The motors still stop, and the test before each start refuses. Faults that stay hidden each have a test (section 12), so the tests are part of the design.

## 2. Problems found while drawing it

1. **Rolling motors can hold the relays in after the battery trips.** The motors feed back through the RoboClaw, then K1 or its diode, onto the main supply. Hand estimate on 1:12: enough to hold every coil in while the cart rolls at 0.8 m/s (1.7 with half the friction). K1 may hold down to 1.2 V. **Fix:** relay K6 opens the loop below 10.5 V. The motors make only 8.3 V at 0.60 m/s.
2. **A pre-charge resistor simply wired across K1 keeps RoboClaw power live after a stop.** Here it is fed from the loop after the button, so it dies with the loop.
3. **That resistor can feed the loop backwards.** Diode D6 blocks it. If D6 shorts, 220 ohm leaves about 0.9 V on the coils, below K1's 1.2 V release.
4. **A holding contact on K1 itself is a trap.** If K1 welds, that contact may stay closed and releasing the button restarts the cart. A separate relay, K4, does the holding.
5. **One shared coil diode slows K1 too.** D2 and D3 keep the coils apart, so K1 opens first.
6. **The RoboClaw's stop input fails the wrong way:** it is active low with a pull-up, so a broken wire means "run". K5 covers everything except the last wire, so the Pi must check it.
7. **A second way to 0 V.** If the control board's own minus wire (44) comes off, its coils' current goes home through the thin 0 V wire of the Pi's plug. The button still stops the cart, but the Pi may misbehave. Tug-test wires 44 and 65; meter them monthly.
8. **Below about 11.0 V the cart may not start** although it would still drive: K2, K3 and K9 need 9.6 V to pull in, plus 1.4 V in the diodes. That is a flat battery anyway.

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
- **All three relays carry a lockable test lever** (maker's data sheet). A locked lever is a relay that never lets go. Do not touch it; test 5 and the start test find it.
- **Gap:** a changeover contact leaves one side before touching the other. No gap figure found.
- **If an arc bridges it:** the resistor is still in the path, so at most 14.6 V / 1.5 ohm = 9.7 A flows, inside the 30 A rating.
- **Interlock:** S4 stays low until both K2 and K3 have moved **and K7 says the brakes have their 24 V**.
- **Opening under load** still happens if a K2 or K3 coil fails while driving: up to 6 A, or 9.2 A stalled. The contact is rated 15 A at 28 V DC (resistive), but the manual warns of damage. Inspect the RoboClaw afterwards.

**What limits the voltage?**
- Released: the motors are off the RoboClaw, so pushing the cart cannot overvolt it.
- Driving: the battery takes braking energy. If the battery refuses it, 6 J at 0.60 m/s could exceed 34 V in small capacitors. The 15.5 V setting and the computers' load limit that. The team should decide on a clamp (5KP18A, 29.2 V clamp).
- 34 V from rolling alone needs 2.45 m/s.

## 5. Resistor size

The table was made for 24.03 kg; motor 1.30 ohm. Creep: normal friction / half friction (A). **At today's 25.31 kg loaded the 1.5 ohm row reads 2.1 m/s² from 0.60, creep 7 / 13 cm/s** (`python tools/weight_checks.py`); the choice stays 1.5 ohm.

| Resistor | Slowing from 0.60, flat | From 1.0, flat | Creep, 1:12 | One side only | Peak | Energy per stop |
|---|---|---|---|---|---|---|
| 0 (bare short) | 4.3 m/s² | **6.9** | 3 / 6 cm/s | 12 | 6.4 A | 0 J |
| 1.0 ohm | 2.6 | 4.1 | 5 / 11 | 21 | 3.6 A | 1.4 J |
| **1.5 ohm** | **2.2** | **3.4** | **6 / 13** | **26** | **3.0 A, 13 W** | **1.6 J** |
| 2.0 ohm | 1.9 | 2.9 | 8 / 15 | 31 | 2.5 A | 1.8 J |

- Tipping limit with badly placed cargo: 4.24 flat, 3.41 downhill (round 1). At 1.5 ohm the downhill figures are 1.6 (from 0.60) and 2.8 (from 1.0).
- **Long creep: about 0.6 W a wheel, 0.3 in each of its two resistors.** Towing at 1.0 m/s: 37 W a wheel, about 19 each. Hence 50 W parts on metal.
- Relay NC contact: 7.5 A at 28 V DC (data sheet, read again on 25 Dec for the DC version). It carries 3.0 A, or 4.9 A from 1.0 m/s.

## 6. What happens when it breaks

### The stops, one by one

Times on paper: makers' relay times, section 12's heartbeat sums, C1's delay from [`brake.md`](brake.md). "Motors" = off the RoboClaw and on their resistors. "Clamped" = both brakes; from C1's delay of 0.58 s (0.36 to 0.95) plus the relays. In every case **only the green button starts it again**, after the start test.

| What happens | What opens | Motors | Clamped after | Still alive |
|---|---|---|---|---|
| **E-stop pressed** | contact 1 opens the feed, contact 2 the return; K1 in 10 ms at most, K2, K3, K9, K11 in 20 to 60 ms | under 0.1 s | **about 0.6 s** (0.4 to 1.0) | Pi, Jetson, RoboClaw logic, lights |
| **Pi dead or hanging** | no pulses: K8 lets go after 0.42 s (pin low) or 0.20 s (pin high), worst 0.74 s | 0.3 s, by the RoboClaw's own timeout | **about 1.0 s, worst 1.7** | the rest |
| **Motor fault** (runaway, dead encoder, shorted transistor) | the Pi sees it in about 0.15 s (late: 0.35), sets OFF, K8 lets go in 0.02 s; if OFF is broken, 0.20 s by the pulses | 0.2 to 0.6 s | **about 0.8 s** (1.0 without OFF, worst 1.7) | the rest |
| **Battery flat** | K6 opens at 10.5 V. Proposal: the Pi warns from 11.5 V. K6's own delay is **not published: test 9** | then as E-stop | then about 0.6 s | what the voltage allows |
| **Battery trips, F1 blown, S1 off** while driving | everything drops at once. If rolling motors feed back, K6 opens the loop | under 0.1 s, or K6's delay | **0.4 to 1.0 s** | nothing |
| F2 blown | the Pi sees no motor voltage and stops the pulses | no drive at once; resistors 0.4 to 0.8 s | about 1.0 s | Pi |
| F6 blown or any loop wire off | as E-stop | under 0.1 s | about 0.6 s | Pi |
| **F11 blown, 24 V converter dead** | K7 lets go after about 0.25 s and stops the RoboClaw; then the Pi opens the loop | about 0.3 s | about 0.6 s | Pi |
| F5 blown or the 5 V converter dead | as Pi dead | 0.3 s | about 1.0 s | Jetson |
| **Box hotter than 50 °C** (fan dead, hot day) | TH1 opens K8's coil: as Pi dead, but at once | 0.1 s | about 0.6 s | Pi, Jetson. Starts again only below about 30 °C |
| **E-stop head off its blocks** | the middle block's own contact opens the feed | under 0.1 s | about 0.6 s | Pi, Jetson |
| F14 blown | the Pi sees no motor voltage and stops the pulses | already stopped or as F2 | about 1.0 s | Pi |
| F8 blown | RoboClaw logic dead: motors roll free; no answer, so no pulses | 0.3 to 0.8 s | about 1.0 s, worst 1.7 | Pi |
| F9 or F10 blown | that wheel gets no drive, the cart swings; the wheel check stops the pulses | 0.4 to 0.8 s | about 1.0 s | Pi |
| **One brake coil or its wire open** | that brake clamps at once, the cart swings; under 0.30 A for 0.2 s, then the Pi opens the loop | 0.4 to 0.6 s | that one at once, the other **1.0 to 1.2 s** | Pi |
| F4, F7, F13 blown | camera, 3D LiDAR or lights and fan gone. No stop by wiring: the software must stop (safety monitor) | by software | after the next stop | the rest |

### Part by part

"Stops" means K1 opens and both motors go to their resistors.

| Part | Breaks open | Shorts, welds or sticks | Found by |
|---|---|---|---|
| Battery trip, F1, S1 | stops | F1/S1 stuck: no isolation | test 9 |
| F2 | see above | wire unprotected | at once, by the Pi |
| K1 | will not run | **RoboClaw stays live; motors still brake** | start test; red lamp |
| D1 | no return path for milliseconds | as K1 welded | start test; lamp; diode test monthly |
| R1 or D6 | large spark at K1, may weld it | R1 short: same. D6 short: see section 2 | open: start test; short: monthly |
| R2, R9, red lamp | B+ falls slower, or the lamp is falsely dark. Not both from one fault | R9 short: lamp dies | meter, not only lamp |
| F6 or any loop wire | stops | to minus: F6 blows, stops | at once |
| K6 | will not run | **hidden: section 2, item 1** | test 9 |
| Button contact 1 or 2 | will not run | **hidden**; the other still stops it | test each monthly |
| **Button head off its blocks** | n/a | stops by itself (middle block). If that block's own contact is also stuck: **the button does nothing** | monthly: unclip the middle block |
| F14 | no pre-charge, red lamp dark: will not start | thin wire unprotected | start test |
| **TH1** | will not run | a hot box is not noticed | monthly, hair dryer |
| Radio link | stops | with a radio relay: **radio stop dead**, button works | daily test |
| Green button or K4 | will not run or hold | **release restarts it for a moment, then the Pi opens the loop** | start test, also after every stop; test 4 daily |
| K8, Q2, R22 | stops | **a hanging Pi no longer opens the loop** | start test |
| Pin OFF, R23 to R25, Q3 | the stop is 0.2 s slower | cannot start | test 7e |
| Sense wires to the Pi | will not start | will not start | start test |
| MOV1 | nothing at first; sparks wear the button | F6 blows, stops | inspection |
| D2, D24, D3, D25, D10, D11 | will not run | that coil gets 0.7 V more | meter, test S4 |
| D4, D5, D12, D14 | spike wears contacts | F6 blows, stops | inspection |
| K2 or K3 coil | that motor brakes, S4 stops the other: **cart yaws** | F6 blows | at once |
| K2 or K3 stuck in drive, or its lever locked | n/a | that side has no resistor, only the spring brake | test 5 |
| R3, R4, motor lead | **no resistor braking that side, hidden** | R shorted: hard stop | test 5 |
| **K9** | brakes clamp, K7 stops the RoboClaw | one pole: the other opens. Both, or its lever locked: **K11 still clamps the brakes** | start test; amber lamp |
| **K11** | brakes clamp, K7 stops the RoboClaw | whole relay stuck: **K9 still clamps**; the start test sees it through the relay's second pole. Only pole 1 welded: hidden | start test; monthly meter from LEFT - to the 0 V bar |
| K11's second pole, R34 | a stuck K11 would stay hidden | will not start | monthly: 12 V on K11 BACK b; start test |
| D26, D27, D28 | D26: K11 never pulls, will not run. D27: no release by hand | D26 or D27: hidden, nothing lost alone. D28: F6 blows | diode test monthly |
| **S5** | cannot push by hand | one contact: hidden or the start test. **All three: brakes never clamp** (as if held) | start test; amber lamp |
| One brake coil, its wire or its sensor | see above | converter limits, K7 opens, stops | at once, by the Pi |
| K7, Z1 | RoboClaw stopped | contact stuck closed: **24 V no longer watched, hidden** | pull F11, monthly |
| K10, Q4 | open coil: the brake test cannot run | contact stuck open: that brake clamps, seen at once. Pulls in by mistake: both clamp, `CoilWatch` stops the cart | brake start test |
| **D17** | the brake test cannot run | **hidden: first half of mistake 2 above** | diode test monthly |
| C1 | **no delay: hard stop, hidden** | R5 runs hot (26 W), no delay | time the click, monthly |
| R5 | no delay after a start: as C1 open | about 80 A rush at start: F11 blows | time the click |
| D7 | brakes clamp early, at once | as R5 shorted | time the click |
| D8, D9 | spike wears K10 and hurts the sensor | F11 blows, stops | inspection |
| K5 or its wires | RoboClaw stopped | contact stuck open: interlock lost | status check |
| S4 wire | **interlock lost, hidden** | to 0 V: stopped | Pi reads "E-stop" at start |
| RoboClaw minus (wire 7) | **motor current may return through USB or logic minus** | n/a | tug test, bolted joint |
| Control board minus (wire 44) | coils return through the Pi's plug; still stops | n/a | tug test, meter monthly |
| RoboClaw transistor | dead side | one motor at full | button; wheel check, which stops the pulses |
| Encoder wire | speed loop may run away | same | wheel check |
| Pi USB | runs on **unless the timeout is set** | n/a | test 7 |
| Fan | box about 33 K above the air outside: **TH1 stops the cart at 50 °C** | n/a | look and listen, daily |

Pairs that defeat the button although the cart starts, eight in all: both button contacts stuck (or the two cores of each shorted in the mast cable, in any mix); contact 1 stuck plus S5's second contact stuck; the middle block's own contact stuck plus the head off. The monthly test of each contact alone finds each half. Fifty more pairs do it too, but the start test refuses them. The radio stop, when it comes, needs two poles.

**The mast cable** carries both button contacts. Use a cable with a screen or lay contact 1 and contact 2 in two separate cables, so that one crushed cable cannot short both.

The check covers opens, shorts, stuck relays, one cause that takes two contacts at once (a head, a whole relay, a jammed button), and twelve places where two wires could touch. It does not cover water, loose strands or wrong assembly.

## 7. Fuses, wire, room and heat

The full list is [`wire_list.csv`](../sims/wiring/wire_list.csv): 3.4 m of 12 AWG, 6.5 m of 16, 8.2 m of 18, 27.9 m of 20, 6.8 m of 22 and 21.2 m of 24, about 0.86 kg with the ready-made cables (typical weights). The hand controller's 3 m cable is not counted: it is not on the cart. Lengths are the square path between CAD places x 1.25 + 100 mm. **Measure with string first**, buy a third more.

| Fuse | A | Where | Protects | Load on paper |
|---|---|---|---|---|
| F1 | 30 | in-line, at most 180 mm from the battery plug | 12 AWG | 8 A driving, 28 A worst |
| F2 | 20 | fuse block | 12 AWG to K1 and the RoboClaw; 100 mm of 16 AWG from K1 to F14 | two motors, limited to 12 A |
| **F14** | **1** | in-line, at most 100 mm from K1's stud 2 | 20 AWG to the control board's B+ terminal and its 0.5 mm tracks (they may carry 3.2 A) | 0.07 A (pre-charge 0.06 for a moment, lamp, bleed) |
| F4, F5 | 5, 5 | fuse block | 18 AWG, Jetson's and Pi's converters | 2.5 A, 2.5 A |
| F6 | **3** (was 5) | fuse block | 20 AWG, stop loop | 1.0 A |
| F7 | 3 | fuse block | 18 AWG, 3D LiDAR | 1.1 A |
| F8 | 1 | fuse block | 20 AWG, RoboClaw logic | under 0.1 A, encoders included |
| F9, F10 | 10 | in-line, at the RoboClaw | 16 AWG motor leads, **not** a stalled motor (9.2 A) | 6 A limit |
| F11 | **5** (was 4) | fuse block | 18 AWG, K9 and the brakes' converter | 2.2 A; 2.7 low battery; 4.5 to 5.5 for a moment |
| F13 | 2 | fuse block | 20 AWG, lights and fan | 0.7 A |

F12 is gone: S5 now carries only a coil's current. Fuses are ATOF blade fuses: they can break 1,000 A at 32 V DC. A short at the battery, limited by its own protection and 12 AWG, stays below that by hand estimate (12.8 V over about 20 milliohm: 640 A).

**What can break DC, and what must.** The rating that counts is for direct current: an AC figure says nothing.

| Contact | Must break | Maker says |
|---|---|---|
| S1 | up to 28 A, 14.6 V | 7,500 A at 65 V DC |
| K1 | up to 20 A | 50 A contactor, DC, both directions (-BN) |
| K2, K3 | 0 A in order; 6 to 9.2 A if a coil fails | 15 A at 28 V DC (NO), 7.5 A (NC) |
| K9 | 2.2 to 3.6 A | 15 A at 28 V DC, two poles in series |
| **K11** | the same current, on the 24 V side: about 1.0 A, falling as C1 empties; K9 opens beside it | 5 A at 30 V DC (resistive), one pole |
| K6 | 1.05 A (it opens the loop on low voltage) | 8 A, one changeover contact (seller's page). **No DC figure found: not confirmed.** Second contact in line is the E-stop |
| TH1 | 0.05 A, K8's coil | 0.5 A at 48 V DC (seller's page) |
| **E-stop contacts** | about 1.05 A, two contacts in series, and MOV1 and the diodes eat the coils' spark | side block ZBE102, DC-13: 0.55 A at 125 V, 0.27 A at 250 V; 1 million operations at 0.5 A, 24 V. **Middle block ZBE302 is weaker:** DC-13 \"R300\", 0.22 A at 125 V, 0.11 A at 250 V, 6 A carried, 300,000 operations (maker's page, 26 Dec). R300 means 28 VA of coil load: about 2.3 A at 12 V **by that rule only. No 12 V figure is printed: not confirmed. Ask Schneider or test 1,000 presses** |
| K4, K8 | 1.0 A | 2 A at 30 V DC, two poles in series |
| K10 | 0.48 A per pole, only in the test | 2 A at 30 V DC |
| S2 | 0.6 A | **only an AC figure found**: provisional |

**Room.** In the CAD places of the ninth round:

- Bend radius: at least 4 x the cable's outside diameter (A): 16 mm for 12 AWG, 12 mm for 16 AWG, 25 mm for the USB 3 cable.
- The brake board grew from 56 x 100 to 56 x 112 mm and moves 6 mm (asked of the CAD team). Its 16 screw terminals are on the long edge that faces the rear: keep 15 mm free there for a screwdriver.
- F14 hangs in the wire at most 100 mm from K1's stud 2, tied to the wire bundle.
- K2, K3 and K9 stand 2 mm apart and are wired from their short ends. The 12 mm between the relays and the Jetson's converter is **the tightest place**: seven wires pass. Wire the relays on the bench, on their rail, before they go in.
- The fuse block's screws face up; the lid must come off to change a fuse. K1's studs face up: put rubber boots on them.
- The lid needs two notches, 40 x 15 mm each, with an edge strip: left for the Pi's cables, right for the panel's.
- 16 AWG motor leads and encoders use the two floor holes at x = -158: motor leads in one bundle per side, encoder on the other side of the hole.

**Brake wires apart.** The 24 V wires (pink) and the brakes' minus (grey) run in their own bundle from the brake board to the floor holes, tied every 100 mm, **not in the same ties as any red 12 V wire**, and in a sleeve where they cross one. Then a rubbed-through 12 V wire has nothing to touch; K11 covers the rest.

**Strain relief.** One clamp within 80 mm of every plug. The E-stop cable every 150 mm down the mast. Motor leads 30 mm from the motor. No bare solder joint may take the pull: the three small converters get glued clamps.

**Heat under the lid (hand estimate).** About 33 W in the box: Jetson 15 to 20, relays 8, converters 4, small parts 2. With the 60 mm fan the air is about 6 K warmer than outside, without it about 33 K. On a 30 °C day that is 63 °C: over the 55 °C that K2, K3 and K9 allow. **No fan, no driving: TH1 enforces it.** It sits on the control board, opens at 50 °C (45 to 55) and closes again at about 30 °C, so after a hot stop the cart waits until it has cooled. It measures the air at the board, not the relays' coils: 5 K of margin to their 55 °C is thin, so keep the daily look at the fan. R3 and R4 sit outside on the drive plates: 13 W for a moment, 0.6 W creeping. R5 is 26 W for a moment only; keep 10 mm of air round it and round the two small converters, which can burn a finger.

**Tools.** A ratchet crimper with the right dies, not pliers: Klein [3000CRKIT](https://www.kleintools.com/product/3000CRKIT) (insulated terminals 10 to 22 AWG, and ferrules; price not read). For the 2.54 mm sockets buy ready-crimped leads. Tug every crimp: 20 AWG 5 kg, 16 AWG 13 kg, 12 AWG 30 kg (A, by hand, against a fixed hook). Torque: K1 studs 3.4 to 4.5 N·m, fuse block screws 2.0, its stud 2.7, relay sockets under 1.0.

**Mass added in the tenth round** (makers' weights where read, else typical):

| Added | g |
|---|---|
| K11 relay (maker: 17 g) with three diodes and two resistors | 20 |
| Brake board: real circuit board with 16 screw terminals instead of perfboard (estimate) | 10 |
| E-stop: side block ZBE102 added to the station (maker: 11 g); station itself 144 g, as before by its drawing | 11 |
| S5's third contact block ZBE101 | 11 |
| TH1, R34, plug J4 | 3 |
| F14 with its holder | 12 |
| Six wires, 3.1 m of 20 and 24 AWG | 10 |
| **Sum** | **about 75** |

All of it is in the cart's 20.32 kg (31 Dec, with two near sensors at the back: wires 105 to 108 in the wire list; the right curb sensor's reset moved from the Pi's pin 32 to pin 12 for them); the limit is 23.0 since 26 Dec (D-032). Charger, hand controller and its cable stay off the cart.

## 8. Every symbol, its part, and whether it fits

"Listed / drawn" is what [`parts.csv`](../../2026-12-24-cad-sensor-mounts/make/parts.csv) and the CAD had **before** this round; the changes are asked for. Prices were read on 24 and 25 December, mostly through a page summariser, before tax and shipping. Open each page again before ordering. **(A)** = guessed. Nothing is ordered. Each terminal, gauge, colour and length is in the wire list.

| Symbol | Part (provisional) | Listed / drawn | Rating against need | Price read |
|---|---|---|---|---|
| BT1 battery | Bioenno [BLF-1220A](https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a) | yes / yes | 30 A, 40 A for 3 s; needs 28.2 worst | $193 |
| **Charger** (stays off the cart) | Bioenno [BPC-1504DC](https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a): 14.6 V, 4 A, with the battery's barrel plug. The maker names it for this battery | **no** / not on the cart | maker allows 2 to 5 A chargers made for 14.6 V LiFePO4 only; about 5 hours from empty | $24.99 |
| **F14 + holder** | Littelfuse [FHAC0001ZXJ](https://www.digikey.com/en/products/detail/littelfuse-inc/FHAC0001ZXJ/1045996), a sealed in-line holder for blade fuses, with a 1 A ATOF fuse | **no / no** | holder 20 A, 32 V. Lead gauge **not confirmed** (taken as 16 AWG): if thinner, cut it to 60 mm | $7.37 |
| F1, F9, F10 + holders | Blue Sea [5064](https://defender.com/en_us/blue-sea-systems-ato-atc-in-line-fuse-holder-5064), ATOF fuses | 4 -> 3 / **no** | 30 A, 12 AWG leads; fuse 32 V DC | not read |
| S1 | Blue Sea [7220](https://bluesea.com/products/7220), a breaker with a toggle, 0.08 kg | yes / yes | 30 A, 32 V DC, breaks 7,500 A. **May trip at our 28.2 A worst case: then the cart stops and clamps** | not read |
| Fuse block, F2 to F13 | Blue Sea [5046](https://bluesea.com/products/5046) | yes / yes | 30 A a way, 100 A in all. No minus side | not read |
| 0 V bar | Blue Sea [2304](https://boatid.com/blue-sea-systems/common-100a-mini-bus-bar-mpn-2304.html): 5 screws, 2 studs | unchosen / **no** | 100 A; ten wires on five screws, two each | $22.86 |
| K1 | Altran [ALEV50-**BN**](https://www.digikey.jp/en/products/detail/altran-magnetics-llc/ALEV50-BN/14119818), 26 ohm coil. The plain -B has plus and minus on its contacts, and braking current flows backwards through ours. Second choice, page not read: TE LEV100A4ANH | yes / yes | 50 A; coil 16 V at most; -40 to 85 °C | JPY 5,167, 3 in stock, then 14 weeks |
| D1 | Comchip [GBPC3510-G](https://www.digikey.com/en/products/detail/comchip-technology/GBPC3510-G/2074845), a bridge used as one diode: both ~ tabs = anode, + tab = cathode | **was** 1N1184 with a live case / **no** | 35 A, 400 A for one surge, 1000 V; case insulated | $6.69 |
| R1, R2, R9 | 220 ohm 3 W; 2.2k 0.5 W; 3.3k 0.5 W, on the control board | R1 at 5 W, R2 yes; R9 **no** / on the board | R1 0.6 W for a moment, 0.8 W if K1 sticks open | about $1 (A) |
| RoboClaw 2x30A | [Pololu 3684](https://www.pololu.com/product/3684) | yes / yes | 6 to 34 V; 85 °C warning | $135 |
| **K11** | Omron [G2R-2 DC12](https://uk.rs-online.com/web/p/power-relays/3692539), soldered on the brake board. Another make and another build than K9, on purpose | **no** / on the brake board | 5 A at 30 V DC; coil 275 ohm, 43.6 mA, pulls in by 8.4 V, lets go by 1.8 V, allows 20.4 V at 23 °C; -40 to 70 °C; 17 g (maker's data sheet) | GBP 4.81 |
| K2, K3, **K9** | Schneider [RPM22JD](https://www.mouser.com/ProductDetail/996-RPM22JD) in socket RPZF2 | 2 -> **3** / 2 of 3 | 15 A at 28 V DC; coil 160 ohm, 9.6 to 13.2 V: hence the two diodes; -40 to **55 °C** | $8.30 to $10.77 each, socket not read |
| R3, R4 | Arcol/Ohmite [HS50 1R5](https://www.digikey.be/en/products/detail/ohmite/HS50-1R5-F/5307826) | yes / yes | 50 W on metal; 13 W for a moment, 37 W towed at 1 m/s | EUR 7.02 each |
| K6 | Broyce [LBVR/A 12-24VDC](https://uk.rs-online.com/web/p/monitoring-relays/8505411) | yes / yes | **delay and behaviour below 8 V not published.** M1BVR waits at least 1 s: too slow | GBP 63.79 |
| E-stop, 2 NC, the middle one monitored | Schneider [XALK1786](https://www.se.com/ww/en/product/XALK1786/) (yellow station, red 40 mm turn-to-release head, monitoring block [ZBE302](https://www.se.com/ww/en/product/ZBE302/) in the middle) **+ one [ZBE102](https://www.se.com/ww/en/product/ZBE102/)** clipped beside it. The station is sold as "1 NC + 1 NC with monitoring": that is **one** circuit, so the second block is ours to add. ZBE302 fits only the middle place, so a head can have one monitored circuit, not two | **was** XALK178F / same box | see the DC table in section 7. 0.144 kg, IP66/67/69K (maker's page). Ask the seller for the plain XALK1786, not the H7 variant, unless its difference is clear | EUR 76.86 for XALK1786H7 at one seller, back-ordered; ZBE102 not read |
| Radio stop | **none in the first build:** a 5-way lever splice (Wago 221-415) holds its place. A walker with the E-stop in reach replaces it | listed as optional / no | any later one: two poles, opens on lost signal | not priced |
| K4, K5, K8, K10 | Omron [G5V-2-DC12](https://www.digikey.ca/en/products/detail/omron-electronics-inc-emc-div/G5V-2-DC12/87821) | 1 -> **4** / on the boards | 2 A at 30 V DC, 10 uA at least; coil 288 ohm, 14.4 V at most: K4, K5, K10 have one diode in front (13.9 V at 14.6), K8 too; -25 to 70 °C | CAD 5.87 each |
| K7, Z1 | Omron [G5V-2](https://www.tel.uva.es/personales/tri/G5V-2.pdf)-DC9, zener 15 V 3 W (1N5929B) | yes / on the board | 24 V minus 15: 9 V | not read |
| S3 green | Schneider [XB5AA31](https://www.se.com/us/en/product/XB5AA31/push-button-harmony-xb5-plastic-flush-green-22mm-spring-return-unmarked-1no) | yes / yes | 0.9 A for the moment K4 needs | not read |
| S5 brake release | Schneider [XB5AA21](https://www.zoro.com/schneider-electric-non-illuminated-push-button-22-mm-1no-black-xb5aa21/i/G1223433/) + **two** more closing contact blocks ZBE101 (three contacts in all: the third feeds K11), in a guard ring | unchosen / yes | 0.07 A + 0.04 A | $25.85 + blocks not read |
| MOV1 | Littelfuse [V22ZA3P](https://www.digikey.ca/en/products/detail/littelfuse-inc/V22ZA3P/1009362) | unchosen / on the board | 18 V DC at most | CAD 1.12 |
| D2 to D6, D8 to D18, D22 to D28 | 1N4007: **25 on the cart, buy 35** (D20, D21: 1N4148, buy 5) | too few / on the boards | 1 A; the most any carries is 0.5 A | about $4 for all (A) |
| **TH1** | Sensata Airpax [67L050](https://www.digikey.com/en/products/detail/sensata-technologies/67L050/1832027), a TO-220 sized switch, closed when cool | **no** / on the control board | opens at 50 °C +-5, closes at 30 °C; 0.5 A at 48 V DC (seller's page) | price for one **not read** (the page showed a 500-piece price) |
| Q1 to Q4 | 2N3904 x 3, IRLZ44N | 2 -> 4 / on the boards | IRLZ44N conducts at 2 V, gate gets 5 to 10 | about $2 (A) |
| R20 to R26, R30 to R34, R40, R41, C20 to C22, Z2 to Z4 | values in the drawing; C20, C21 2.2 uF and C22 1 uF **film**, not electrolytic | partly / on the board | R21 0.5 W | about $5 (A) |
| **Control board** | our own, [KiCad file](../sims/wiring/control_board/), 100 x 62 mm, two layers, 103 of 103 connections routed, KiCad rule check clean (66 notes about lettering and the footprint library) | unchosen / **no** | tracks 1.0 mm for the loop, 0.5 mm behind F14 | not quoted: two-layer boards of this size are cheap (A) |
| **Brake board**: C1, R5, D7, K7, **K11**, K10, D8, D9, D17, D18, D26 to D28, Q4, R40, R41, Z1, two INA260 | our own, [KiCad file](../sims/wiring/brake_board/), **56 x 112 mm**, two layers, 53 of 53 connections routed, rule check clean (41 notes). One column of 16 screw terminals, each with its name printed beside it; C1 lies on the board under two cable ties | unchosen / box 56 x 100 | 24 V tracks 1.2 mm (may carry 6 A; the converter gives 3) | not quoted (A: cheap) |
| C1 | Nichicon [LGU1V223MELC](https://www.digikey.co.uk/en/products/detail/nichicon/LGU1V223MELC/2540702), 35 x 52 mm | unchosen / box too low | 22 mF, 35 V, 105 °C, 4.9 A ripple | not read |
| R5, D7 | 22 ohm 5 W wire-wound; 1N5822 | yes / on the board | 6.3 J a start | about $2 (A) |
| INA260 x 2 | [Adafruit 4226](https://www.adafruit.com/product/4226), second at 0x41 | yes / on the board | 36 V, 15 A | $9.95 each |
| 24 V converter | elexp [78DCCON12V24V](https://www.elexp.com/products/78dccon12v24v-72w-converter-regulator) | yes / yes | 8 to 18 V in, 3 A; needs 1.0 to 1.5 | $16.95 |
| Brakes | StepperOnline [SWB-03](https://www.omc-stepperonline.com/dc-electromagnetic-brake-24v-2-0nm-283oz-in-for-nema-23-24-stepper-motor-swb-03) | yes / yes | 24 V, 0.48 A | $32.67 each |
| **Jetson's converter** | **Pololu [U3V70F15](https://www.pololu.com/product/2896)**, 15 V, on a 5.5 x 2.5 mm plug, middle plus | unchosen / wrong size | 2.9 to 15 V in; Jetson takes 9 to 20 V, its jack 3.5 A. About 1.7 A at 15 V. Above 15 V in, the input passes through: harmless here | $25.95 |
| **Pi's converter** | **Pololu [D24V50F5](https://www.pololu.com/product/2851)**, 5 V 5 A | unchosen / wrong size and place | 6 to 38 V in. Set `usb_max_current_enable=1`: the Pi cannot ask this converter what it can give | $32.95 |
| 3D LiDAR's converter | Pololu [S18V20F12](https://www.pololu.com/product/2577) | yes / yes | about 2 A; needs 1.1 | $29.95 |
| S2 light switch | E-Switch [ST141D00](https://www.digikey.ca/en/products/detail/e-switch/ST141D00/2116289), 12 mm hole | unchosen / **no hole** | only an AC rating found; 0.6 A of 12 V LEDs | CAD 9.81 |
| Lamps red, white 12 V; amber 24 V | APEM [QS83XXR12](https://uk.rs-online.com/web/p/panel-mount-indicators/7863713), QS83XXW12, QS83XXY24, 8 mm hole | unchosen / yes | 20 mA | GBP 4.39, 5.24, 4.01 |
| Rear light | Optronics [MCL10RKB](https://www.etrailer.com/TPLITE/Optronics/mcl10rkb.html), 19 mm hole | unchosen / **no** | 0.05 A | $12.54 |
| **Fan** | Sunon [MF60251V1-1000U-A99](https://www.digikey.ca/en/products/detail/sunon-fans/MF60251V1-1000U-A99/6198741), through two 1N4007 | listed / drawn at x = -270: the wire list follows the CAD now | 4.5 to 13.8 V: hence the diodes; -10 to 70 °C | $8.83 |

**Small parts that were in no list.** Counts are from the wire list, plus spares. Prices marked (A) are guessed, the others were read on 26 Dec.

| Part | For | Count on the cart | Buy | Price |
|---|---|---|---|---|
| Ferrules, insulated: 0.25 mm² (24 AWG), 0.34 (22), 0.5 (20), 1.0 (18), 1.5 (16), and twin 2 x 0.5 | every wire end that goes under a screw: boards, relay sockets, buttons | about 120 | an assortment of 400, e.g. with the crimper kit | about $15 (A) |
| Ring terminals: M5 for 12 AWG (yellow) x 10, M5 for 16 AWG (blue) x 4, #8 for 16 to 18 AWG x 12, #8 for 20 AWG (red) x 12 | K1, fuse block, 0 V bar, RoboClaw | 30 | 40 | about $10 (A) |
| Push-on tabs 6.3 mm, fully insulated: blue x 10, red x 10 | D1, S1, lamps | 14 | 20 | about $5 (A) |
| Butt splices, heat-shrink, red x 10 and blue x 10 | F14, F9, F10, fan, rear light | 9 | 20 | about $6 (A) |
| Pin housings 2.54 mm, 1 x 5: Pololu [1904](https://www.pololu.com/product/1904), pack of 10 | the Pi plugs on both boards | 2 | 1 pack | $2.24 |
| Pin housings 1 x 2, 1 x 3, 1 x 4 (Pololu 1901, 1902, 1903) | plug K11 back; RoboClaw S4; encoders | 4 | 1 pack each | about $1 each (A) |
| Wires with the sockets already crimped on, 300 mm: Pololu [1800](https://www.pololu.com/product/1800) family, 10 a pack | all of the above: no crimper for these exists in the tool list | 22 ends | 3 packs | about $4 a pack (A) |
| Screw terminals 5.08 mm for boards: 2-way x 15, 3-way x 6 (they slide together) | control board (two rows of 13), brake board (16) | 42 ways | 48 ways | about $12 (A) |
| Pin strips 2.54 mm, 1 x 40, straight | the plugs on the boards, INA260 | 2 | 3 | about $2 (A) |
| USB A to micro-B, 1.0 m (the run is 0.75 m) | Pi to RoboClaw | 1 | 1 | about $5 (A) |
| USB A to C, 2.0 m (the run is 1.7 m, up the mast) | Pi to GPS | 1 | 1 | about $8 (A) |
| Ethernet, Cat 5e or better, 1.0 m, soft (the run is 0.6 m) | Pi to Jetson. The 3D LiDAR and the 2D LiDAR come with their own cables | 1 | 1 | about $4 (A) |
| USB-C to A, 3 m | hand controller, option | 0 | 1 | about $10 (A) |
| Screened cable, 4 cores, 0.5 mm², 2 m (or two 2-core cables) | E-stop, down the mast | 1 | 1 | about $8 (A) |
| Heat-shrink assortment, cable ties 100 mm x 100, stick-on tie bases x 20, braided sleeve 6 mm x 2 m, rubber boots M5 x 2 | everywhere | - | - | about $20 (A) |
| Label tape or numbered wire markers 0 to 9 | **every wire gets its number from the wire list at both ends** | 88 wires | - | about $10 (A) |

**Plug labels.** Zero volts is written "0V" everywhere, never "O" or "0" alone. Under each terminal block the board prints the wire's name; write the wire number beside it with a pen when it is in.

Cables and extensions: encoder, ServoCity [300 mm JST XH](https://www.robotshop.com/products/servocity-encoder-cable-extension-4-pos-jst-xh-300mm-length), $2.99 (two per side, the run is 0.85 m); motor, goBILDA [3.5 mm bullet, 300 mm](https://core-electronics.com.au/35mm-bullet-extension-mh-fc-to-fh-mc-300mm-length.html); camera, L-com [USB 3, right-angle C, 1.0 m](https://www.l-com.com/usb-30-right-angle-cable-assembly-90-degree-left-right-type-c-male-plug-to-straight-type-a-male-plug-32-26awg-pvc-black-10m). Battery plug: Anderson Powerpole PP45.

**Before soldering a G5V-2:** its pins (1 and 16 coil, 4 and 13 common, 6 and 11 closed at rest, 8 and 9 open at rest) are drawn from memory. Check one relay with the meter. The board file must not be ordered before that.

**The same for K11, the INA260 boards and TH1.** The G2R-2's hole pattern on the brake board (coil at one end, then per pole: common, closed at rest, open at rest) is **drawn from memory, not confirmed**; so are the pin order of the INA260 board and the pin spacing of TH1. Lay each part on a print of the board at full size and check it with the meter before any board is ordered. Q1 and Q3: the thick line printed on the board is the transistor's flat side.

**Left out, on purpose:** the DRV110 brake drivers (only after the sample brake holds at 0.24 A), a bought watchdog timer (section 12), a voltage clamp at the RoboClaw (section 4).

## 9. Bench order: first a small supply, the battery last

Two people, one with a hand on the switch. Glasses on, no rings. **Stop at the first fail.** Pass lines are my proposals.

You need: a bench supply 0 to 15 V with a current limit you can set (5 A), a multimeter, a kitchen or hanging scale, the finished wires with their numbers.

**How to use the current limit:** set the voltage with nothing connected, short the leads, set the limit, then connect. If the supply jumps to its limit, something is wrong: switch off, do not turn the limit up.

### Stages S0 to S8: current-limited supply, no battery

Black meter lead on the 0 V bar unless said otherwise. All at 12.8 V.

| Stage | Connect | Limit | Meter should say (hand sums) |
|---|---|---|---|
| **S0** Cold, nothing connected | Meter on ohms and diode test, all fuses out, computers unplugged | - | S1 load side to 0 V: no beep. RoboClaw B+ to 0 V: rises, not under 1k after 10 s. D1: about 0.5 V from ~ to +, open the other way. Each E-stop contact opens alone; **unclip the middle block from the head: its two screws must read open**, clip it back: closed. Brake board: "LEFT -" to "0V bar": open (K11 at rest); "K11 BACK a" to "b": closed. TH1's two pins: closed. K2 11 to 12: closed; 11 to 14: open. Across each motor: about 0.7 ohm (motor 1.3 beside its resistor 1.5); with the motor's plug off 1.5 ohm |
| **S1** Control board alone | "12V in" and "0V" | 0.1 A | under 5 mA. "12V in" 12.8 V. No click |
| **S2** Heartbeat | + link "12V in" to "from RADIO"; pin PULSE from the Pi, or from a 3.3 V square wave, 10 Hz | 0.2 A | K8 clicks; warm TH1 with a hair dryer: K8 lets go within a minute and comes back when TH1 is hand-warm; about 50 mA, 70 with the white lamp. Pi pin "before" 2.7 V, "after" 2.7 V, **never over 3.4 V, also at 14.6 V**: check before the Pi is connected. Q2's gate 5 to 10 V. Pulses off: click within 0.8 s. OFF to 3.3 V: clicks at once |
| **S3** Holding | + link "E2 a" to "E2 b"; green button | 0.3 A | press and let go: K4 holds, RUN 12.7 V, about 110 mA. Lift the E2 link: K4 drops, RUN 0 V, and stays off when the link is back |
| **S4** Loop complete | F6 in, K6, E-stop, K1, K2, K3, K9, the brake board with K11 (F2, F4, F5, F7, F8, F11, F13 **out**), feed at the fuse block's stud | 1.5 A | stopped 0.14 to 0.21 A (K6, K8, K11, lamp): **K11 clicks as soon as K8 does, before green; that is right.** Then "K11 BACK b" has 12 V and "LEFT -" to "0V bar" reads closed. Running 0.85 to 1.05 A. A1 to A2 of K2, K3, K9: 11.2 to 11.6 V; at 14.6 V no more than 13.2. K1 coil 12.7 V. Press stop: all drop. Turn the supply down: loop opens at 10.5 V (+-0.3) |
| **S5** Converters, **computers unplugged** | one fuse at a time: F4, F5, F7 | 0.5 A | 15.0 V on the Jetson plug, **plus in the middle**; 5.0 to 5.1 V at the Pi's pins; 12.0 V at the LiDAR plug. Each under 0.05 A. Only then plug in the computers, limit 5 A |
| **S6** Brakes | F11; both brake coils | 5 A; the first half second may touch it | after green 24.0 V (+-0.5), amber lamp on, two clicks at the wheels, 0.48 A in each coil, supply 2.8 to 3.2 A in all. K7 closed. Press stop: click after 0.4 to 0.8 s. Hold S5, stop button in: brakes free, K1 stays open. Let go: clamped. **Pull K9 from its socket and bridge its poles with two wires: press stop, the brakes must still clamp (K11). Put K9 back, bridge "LEFT -" to "0V bar" instead: they must still clamp (K9)** |
| **S7** RoboClaw, motors unplugged at F9, F10 | F8, then F2, F14 | 2 A | F8 only: LB+ 12.8 V, under 0.1 A, B+ under 1 V. White lamp on: B+ 10 to 11 V through the pre-charge. Green: B+ 12.7 V, red lamp. RoboClaw no longer reports "E-stop" |
| **S8** Wheels in the air, F9, F10 in | motors, slow only, small current limit in the RoboClaw | 5 A | 0.5 to 1 A more per motor. **A supply cannot take back what a braking motor returns: no fast stops here** |

### Stage S9 and tests: battery

Set F1 last. Battery plug in, S1 off: the load side of S1 0 V. S1 on: 13.0 to 13.4 V at the bar and stud, no spark louder than a tick. Wheels off the ground and cart blocked for tests 0 to 10. The brakes' own tests are in [`brake.md`](brake.md), section 4.

| # | Do | Pass |
|---|---|---|
| 0 | Repeat S0 with the battery unplugged | as S0 |
| 1 | Press green, press stop | all relays pull in, then all drop |
| 2 | Motors unplugged: K2, K3 motor terminals to RoboClaw terminals, relays at rest | open to M1A/M2A; 1.5 ohm (+-0.2) across the motor side |
| 3 | RoboClaw connected. Press stop, **meter on B+ and B-** (LB+ stays at 12 V on purpose) | under 1 V within 30 s, lamp out |
| 4 | Keep a slow drive command active. Release the button | **no motion, no click, B+ under 12 V**; drives only after green |
| 5 | Stopped, **S5 held so that the brakes let go, stop button pulled out again**: turn each wheel by hand, compare with a motor lead unplugged | clearly heavier, both sides |
| 6 | Slow drive, press stop; repeat 10 times, then at 0.60 m/s. Record K1 and K2 with a logic analyser through dividers | wheels stop within 0.5 s; K1 opens first; all done in 0.15 s |
| 7 | Slow drive: pull the Pi's USB. Repeat with the driver still polling but no new command | stops within 0.5 s both times |
| 7b | Slow drive: freeze the Pi's program (`kill -STOP`), then pull the pulse wire, then hold it at 3.3 V, then at 0 V | motors stop within 0.5 s, K8 lets go within 0.8 s, brakes clamp within 1.7 s; **stays stopped** when the program runs again |
| 7c | Slow drive: unplug **one** brake coil | the Pi names the side and the loop opens within 1 s |
| 7d | At rest, one after the other: bridge both poles of K8; of K4; of K9; then hold K11's armature down with a plastic stick through its vent (or bridge "K11 BACK a" to "b" and "LEFT -" to "0V bar") | the start test refuses each time. Its words: for K8 and for K11 "K8 or K11 is closed without pulses", with the way to tell them apart; for K4 "the loop closed without the green button"; for K9 "a brake coil has current before the green button: K9 stuck or bridged" |
| 7f | Cart ready, white lamp on: open the E-stop box and unclip the **middle** block from the head | the white lamp goes out; it comes back only when the block is clipped in |
| 7g | Cart running on blocks: hair dryer on TH1 | stops and clamps within a minute; the green button does nothing until it has cooled |
| 7e | Pulses running: pin OFF high, by itself | K8 lets go within 0.1 s |
| 8 | S1 off. Open **one** loop wire, S1 on, try to start. Repeat for F6, each button wire, each coil wire, K5 and S4 wires | will not drive, except S4: there the Pi must refuse to start |
| 9 | Supply in place of battery, wheels at rest: lower the voltage slowly. Then at slow drive switch S1 off | loop opens at 10.5 V (+-0.3); relays drop within 0.2 s. **Write down K6's delay** |
| 10 | Radio stop, when there is one: press it, take out its battery, walk out of range | stops within 0.5 s each time |
| 11 | On the floor, roped, nobody below: flat stop, then ramp stop, then S1 off on the ramp | no tipping; it stands still on 1:12 (resistors alone: under 15 cm/s) |

**Every day:** tests 3, 4 and 5, USB pull, the fan turns, **the E-stop head sits firm and its ring is tight**; after a stop the amber lamp is out and the cart cannot be pushed. **Monthly:** tests 0, 7e, 7f, 7g and 9; each E-stop contact and each S5 contact alone; cart off: "LEFT -" to "0V bar" open and each pole of K9 open; white lamp on: 12 V on "K11 BACK b"; diode test on D26 and D27; diode test on D1, D6, D17; R1 with the meter; each pole of K9 open at rest; pull K2, then K3 out of its socket, then pull F11: each time the RoboClaw must report the stop; wires 7, 44 and 65 with the meter; time the brakes' click.

## 10. The team decides

Every line has a provisional answer in the drawing. Say no where you see it differently.

1. The brakes fed through K9 and K11: yes? And **may the E-stop's middle block break about 1.05 A at 12 V DC?** Its maker prints 0.22 A at 125 V and no 12 V figure. If the answer is no: a small relay takes the coils and the button switches only that relay (not drawn).
2. K6 (about $83): its delay is not published. Accept it after test 9, or another relay?
3. No radio stop in the first build, a person walks beside the cart instead. The $25 line will not buy a two-pole one that opens on lost signal.
4. RoboClaw logic always on (as drawn), so it can report faults after a stop?
5. S1 is a 30 A breaker and the worst sum is 28.2 A. Accept that it may trip?
6. Order the control board, or wire it on perfboard first? My proposal: perfboard for the bench, the board after the bench tests.
8. **Done 26 Dec, for the software owner to look at:** the start test's messages in `cart_base/cart_base/heartbeat.py` name K11 and K9 too. Still open: a step that tells K8 and K11 apart by itself, without a hand on the plug?
9. TH1 at 50 °C leaves 5 K to the relays' limit and stops the cart on a hot day with a dead fan. Accept, or a 45 °C part (67L045, not looked up)?
7. DRV110 drivers for the brakes, for 3.0 instead of 2.4 hours? Only after the sample holds at 0.24 A ([`brake.md`](brake.md)).

## 11. Charging, and the hand controller

**Charging.** From the battery maker's page and manual (read 26 Dec; the manual through a copy on a manuals site, so check the sheet in the box).

| | |
|---|---|
| Charger | Bioenno BPC-1504DC, 14.6 V, 4 A, $24.99. It plugs into the battery's own small round charging socket, not into the cart |
| Allowed | only chargers made for 14.6 V LiFePO4, 2 to 5 A. **Never a car or lead-acid charger**, never one with a "repair" or "desulfate" mode |
| Temperature | **never charge below 0 °C.** In winter bring the battery indoors and let it warm for some hours first. It may be used from -10 to 60 °C |
| Storage | charge full, use down to about half, store; not longer than 6 months untouched |
| If the battery has switched itself off (overcurrent, empty) | take the load off, connect the charger for a few seconds: it wakes up |

**How to charge, step by step**

1. Park on the flat. Press the E-stop. **S1 off.**
2. Pull the battery's grey and red Powerpole plug from the cart. Now nothing on the cart is live.
3. Is the battery warmer than 0 °C? If the cart stood in frost: indoors first.
4. Plug the charger into the battery's round socket first, then into the wall. Battery on a table or a tile, not on a bed or in the closed box: the lid stays open.
5. The charger's lamp turns green after about 5 hours from empty. Wall plug out first, then the round plug.
6. Powerpole plug back in, S1 on. The cart does its start test.

Somebody is in the building while it charges. Do not charge a battery that is swollen, dented, wet inside its sleeve, or hot to the hand.

**Hand controller.** A gamepad talks to the Raspberry Pi 5 by **Bluetooth, on the Pi's own radio**: no part, no wire. Three things follow.

- **Metal blocks radio.** The Pi sits on the open sensor shelf, not under the aluminium lid, and must stay there. Its rain cover must be **plastic**, with no metal sheet, screw or foil tape within 20 mm of the board's corner that carries the antenna (the shiny square can and the corner beside it; exact place **not confirmed**: look at the board). Asked of the CAD team.
- **Bluetooth is not a stop.** If the link drops, the program must stop the cart: no fresh command for 0.3 s means speed zero (software; the RoboClaw's own timeout does the same). The red button on the mast is the stop.
- **A wire for indoor tests,** where many phones share the band: a 3 m USB-C cable from the gamepad to the Pi. All four USB sockets of the Pi are taken (RoboClaw, 2D LiDAR, GPS, the Ethernet adapter of the 3D LiDAR), so the cable takes the GPS's socket; indoors the GPS sees nothing anyway. Clip the cable at the rear rail so that a pull does not reach the Pi. Walk beside the cart, never in front of it.

## 12. The heartbeat, the off pin, the coil sensors, the fault table

**Why.** If the Pi hung, the RoboClaw's own timeout stopped the motors, but the loop stayed closed and the **brakes stayed open**.

**How.** K8 sits in the loop before point OK. Its circuit holds it in only while the Pi's pin keeps **changing**, 10 pulses a second. Stuck high, stuck low, unplugged or restarting: no pulses, K8 lets go, K4 lets go, brakes clamp. When the Pi comes back K8 may close again, but **K4 has let go: only the green button restarts it**.

| On paper ([`heartbeat.txt`](../sims/wiring/heartbeat.txt), simple diode model) | |
|---|---|
| Lets go after the last pulse | 0.42 s (pin low), 0.20 s (pin high); worst parts and battery 0.19 to 0.74 s. The program leaves the pin **high** when it stops on purpose: 0.20 s, worst 0.35 |
| Still holds with | pulses up to 0.08 s late, battery 10.5 V |
| Brakes clamp after the Pi hangs | 0.42 + 0.58 s; worst 0.74 + 0.95 = **1.7 s**. The motors stop at 0.3 s by the RoboClaw's timeout |

**Two rules for the program:** change the pin in the same loop that sends the motor commands; never with hardware PWM or a thread, which pulse on when the program hangs. Also stop the pulses for: no answer from the RoboClaw, a wheel that does not follow, no motor voltage, RoboClaw stopped by itself, a coil without current. So F2, F11, the 24 V converter or a motor relay failing now also ends with clamped brakes.

**The off pin: in, on the board.** A second Pi pin, OFF, pulls K8's gate low at once (0.02 s instead of 0.20). For a motor at full voltage that is 0.31 to 0.50 m of the faulty wheel instead of 0.48 to 0.80 (simulation and hand sums, [`cart_base/README.md`](../../../../cart_base/README.md)). It can only stop. Two resistors matter: **4.7k**, not 100k, from Q3's base to 0 V, else a broken emitter wire holds K8 in; and a new 4.7k (R26) at Q1's base, so that a loose pulse wire cannot pick up noise that looks like pulses. The program does not use the pin yet: leave it low until test 7e passes.

**The brake-test relay K10: in, on the brake board.** One closed-at-rest pole per brake coil. Its coil hangs on RUN behind **D17**, never on the battery side and never without the diode: see mistake 2 at the top. The program's [`BrakeTest`](../../../../cart_base/README.md#the-brake-test-before-a-trip) uses it.

**How the start test finds K9 and K11.** K11 pulls in as soon as K8 does, before the green button; K9 only after it. So for a moment K11 is on and K9 off: if a brake coil has current then, K9 is bridged. And K11's second pole reports to the Pi: it joins the "before K8" line through R34 to the Pi's "after K8" pin. With the pulses off K11 must have let go, so that pin must be low; if it is not, K8 **or K11** is stuck. This needed no new Pi pin. Since 26 Dec the program's words name every part one reading can mean:

| The Pi says | What it can be, and how to tell |
|---|---|
| "K8 or K11 is closed without pulses ..." | K8's contact or its transistor stuck, **K11 stuck**, S5's third contact stuck, or 12 V touching K11's coil wire. Pull the plug "K11 back" from the control board: if the message goes away, it is K11's side |
| "a brake coil has current before the green button: K9 stuck or bridged ..." | also S5's first contact stuck, or a 12 V wire on a brake wire; **with the red motor lamp lit: the green button or K4 stuck** |
| "the loop closed without the green button ..." | the green button stuck or pressed too early, or K4 stuck |
| "no pre-charge: F14 blown, or R1 or D6 open" | as it says; look at F14 first |
| "a brake coil has current while stopped: S5 stuck, or both K9 and K11" | also K11's pole 1 bridged together with a second fault |
| "K8 or K11 is closed without pulses ... Or the board lets go too slowly ..." | since 31 Dec the pulses alone are tested with the pin low: C20 and C21 both shorted, perhaps R22 or R42 open (0.9 s on paper, just at the limit) |
| "the brakes had current and the motor board stayed stopped ..." | S5 was held to push by hand: nothing is wrong. After green: K5, K7, their wires, or their supply (F8, D16, Z1) |
| "the brakes opened, but the motors have no power ..." | F2 blown, K1 or its coil's wire |
| "stop circuit open, but a brake coil still has current ..." | S5 held or jammed: **then the brakes stay open**. Or both K9 and K11, or a silent sensor |
| "a brake coil's current sensor gave no answer ..." | the sensors' two wires to the Pi |

**The test before every start and after every stop** (about 5 to 20 s, brakes clamped): pulses off, on, off, on. It names K8, K1, D1, K4 or the green button stuck, R1 or D6 open, and a brake coil that has current while stopped. Then the white lamp stays on: press green. If K4 or the green button is stuck, the brakes open for about half a second before the Pi opens the loop: **start on level ground**.

**Bought instead of our board:** a [Macromatic TR-51326-05](https://manualmachine.com/macromatic/tr5series/16898610-catalog-page) "watchdog" timer: 12 V DC, 0.1 to 10 s, 10 A. A [sister type costs $40.29](https://zoro.com/macromatic-time-delay-relay-12vdc-10a-dpdt-06-sec-tr-51626-08/i/G8590346). Good for the bench. Not drawn: about 110 x 60 x 45 mm with its socket (no room under the lid), and its supply may not exceed 13.2 V.

**Coil sensors.** An INA260 in each brake's 24 V lead, with D8 or D9 across sensor and coil. Under 0.30 A for 0.2 s while driving: stop. It does **not** see a brake that rubs or no longer clamps: the daily push still counts.

**Converters: one each** for the Jetson, the Pi and the 3D LiDAR, so that one failure does not blind the camera and the 3D LiDAR together.

**Fault check** ([`faults.txt`](../sims/wiring/faults.txt), by [`faults.py`](../sims/wiring/faults.py); it runs the real `heartbeat.py` and coil watch): 138 single faults as drawn, 142 with DRV110, and all pairs. New in the tenth round: the button head off its blocks, K9 and K11 each stuck as a whole relay, S5 jammed with all contacts, twelve wire-to-wire touches, TH1, F14, K11's poles and diodes; and every board track and wire against its fuse. The ninth round had every relay pole by itself, coil-to-contact insulation of each relay, K10, the S5 contacts, the off pin. In each, the cart ends stopped and held, or the fault stands here:

| Hidden while driving | What it takes away | Found by |
|---|---|---|
| **S5 jammed in, all three contacts** (or held) | **no stop but a dead battery clamps the brakes** (motors still stop) | start test, amber lamp |
| K9 stuck closed or its lever locked; S5 contact 1 stuck; coil touching contact in K9; a 12 V wire on a brake wire | the second line: K11 still clamps | start test |
| K11 stuck; S5 contact 3 stuck; 12 V on K11's coil wire | the second line: K9 still clamps | start test |
| K11's pole 1 welded alone; brakes' minus touching 0 V | the second line: K9 still clamps | **monthly:** meter, LEFT - to the 0 V bar |
| K11's second pole never closes | the watch on K11 | monthly: 12 V on K11 BACK b |
| The middle block's own contact stuck closed | the watch on the button head | monthly: test 7f |
| TH1 stuck closed | the watch on heat | monthly: test 7g |
| 12 V touching the green button's wires (GREEN a or b) | radio, a hanging Pi and a tripped battery no longer hold the cart, and S5 can start the motors; the button holds | start test |
| K9's and K11's coil wires touching | S5 can start the motors | start test |
| Coil touching contact in K1 | radio and a hanging Pi no longer hold the cart; the button does | start test |
| K8 or Q2 stuck, R22 open | a hanging Pi no longer clamps the brakes | start test |
| K4 or green button stuck, coil touching contact in K4 | moves again for a moment after a stop | start test |
| K1 stuck, D1 shorted; D6 or R1 open | second line; spark at K1 | start test |
| K10, Q4 or D17 not working | the brake test | the brake test itself |
| Radio relay stuck | the radio stop | **daily:** press it |
| K2 or K3 stuck or lever locked | that side's resistor | **daily:** test 5 |
| S5 contact open | pushing by hand | daily |
| One button contact or S5 contact 2 stuck | second line | monthly, each alone |
| One pole of K2 or K3 (the interlock) | the watch on the relays | monthly: pull the relay, RoboClaw must stop |
| One pole of K9 | second line | monthly, meter |
| K7 stuck | the watch on the 24 V | monthly: pull F11 |
| Pin OFF dead | 0.2 s | monthly, test 7e |
| K6 stuck; D1 open; D6 or R1 shorted | second line | monthly |
| One pole of K4 or K8; a fuse, diode or wire bridged | its protection | inspection |

By logic only: no arcs, times, water or wrong assembly. A brake that no longer holds (oil, wear) is not electrical: daily push and the brake test.

## 13. Sources

- RoboClaw: [manual](https://www.superdroidrobots.com/docs/roboclaw_user_manual.pdf), [older copy](https://www.generationrobots.com/media/roboclaw_user_manual.pdf), [2x30A datasheet](https://www.superdroidrobots.com/docs/roboclaw_datasheet_2x30A.pdf), [forum on S3/S4](https://forum.pololu.com/t/roboclaw-e-stop/24164)
- E-stop contact block: [Schneider catalogue pages](https://docs.rs-online.com/4ce6/A700000015880041.pdf), DC-13 table. Monitoring block: Schneider's product pages for ZBE302 and XALK1786 and its overview of monitoring blocks, read 26 Dec. K11: Omron's G2R data sheet. Battery and charger: Bioenno's product page and the battery's manual. TH1 and F14's holder: the seller's pages only. K1: [data sheet](https://www.altranmagnetics.com/media/2024/07/ALEV50_DataSheet_28-Nov-2023.pdf). K4, K5, K7, K8, K10: [G5V-2](https://www.tel.uva.es/personales/tri/G5V-2.pdf). [Broyce range](https://docs.rs-online.com/bcb8/0900766b817041f7.pdf); [M1BVR](https://www.farnell.com/datasheets/16711.pdf)
- RPM22JD: data sheet of the DC version, read 25 Dec (coil limits, 55 °C, test lever); [AC version](https://www.farnell.com/datasheets/2548394.pdf)
- Jetson's jack: carrier board specification (9 to 20 V, 3.5 A). Pi's 5 V through the header: Raspberry Pi white paper RP-009856-WP
- Motor figures and tipping limits: `../numbers.md`. Failure list: `../failures.md`. Space: `../build.md`.
- Assumed: rotor inertia 1e-5 kg·m², RoboClaw capacitors 1 to 4 mF, back-driving friction from the no-load current.
