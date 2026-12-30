# cart_base: motor driver, wheel watch, brake watch, heartbeat. NEVER ON HARDWARE

**Never on hardware, not wired in.** No ROS node uses this, there is no `package.xml`, so `colcon` skips it. It never talked to a real RoboClaw, brake or relay. Electrical and Computer Science decide whether it is used.

| File | Does |
| --- | --- |
| `cart_base/roboclaw_core.py` | talks to the RoboClaw (the 2x15A since 30 Dec 2026; the code has met neither, so check its current limits against the smaller board): refuses to start unless its timeout and current limits read back as set; the top speed has no default, `Config.from_params(cart)` takes it from `params/cart.yaml`; sends the speed first, then reads; no fresh command for 0.3 s means stop; faults stay until a person resets them |
| `cart_base/wheel_watch.py` | `WheelWatch`, one per wheel: runaway, reversed or dead encoder, shorted transistor. The driver runs it; its alarm ends the pulses |
| `cart_base/heartbeat.py` | the pulses that hold relay K8 in, and the test of the stop circuit before every start. Its messages name every part one reading can mean, K9 and K11 too (not K12 and the second resistors, which the drawing got on 30 Dec 2026) |
| `cart_base/brake_watch.py` | `CoilWatch`: does each brake coil have current. `RollWatch`: does the cart roll in the 60 s after a stop. `DragWatch`: does a brake rub. `StartTest`: do the brakes hold; needs the relay K10, now in the drawing, see below |

The circuit: [`wiring.md`](../docs/reports/2026-12-24-whole-cart-check/details/wiring.md), section 12. Pins: PULSE and OFF to the control board, "before" and "after" back from it, TEST to the brake board.

**Rules for whoever connects it:** change the pulse pin in the same loop that sends the motor commands, never by hardware PWM or a thread. Give `Heartbeat.update()` an `ok` made of `State.beat_ok`, `CoilWatch` and `RollWatch`, so that a fault opens the stop loop. An alarm of `RollWatch` must also sound a horn: by then there is nothing left to cut. Take all times from `time.monotonic()`. If `tick()` raises, do not pulse: never reuse the last answer. `reset()` only when a person asks, never in a loop: it clears a wheel fault, `start()` does not.

## A motor runs away: is it stopped in time?

**By logic yes, in time only on a clear path.** Simulation and hand sums.

`WheelWatch` compares the current with what duty, battery and wheel speed explain (3 A apart, three times at 20 Hz), and keeps the older speed rule (0.15 m/s off for 0.2 s), excused for up to 2 s when a push or a gust explains it. Its limits were set on 722 recorded runs, then checked once on these new ones (simulator 1, nothing acting on the alarm):

| Fault, new recordings | Caught within 0.35 s | Slowest | Wheel rolls until then, middle / most |
| --- | --- | --- | --- |
| Encoder reversed | 40 of 40 | 0.32 s | 0.09 / 0.16 m |
| Encoder frozen | 40 of 40 | 0.27 s | 0.09 / 0.14 m |
| Shorted transistor, at rest | 30 of 30 | 0.17 s | 0.04 / 0.09 m |
| Shorted transistor, driving | 54 of 60 | 2.1 s, one not in 6 s | 0.10 / 3.1 m |
| The same four, current sensor also stuck at 0 or at its last value | 324 of 340, 15 of the late ones shorted while driving | 1.4 s | up to 0.9 m |
| **False alarms**, 390 trips with pushes, gusts, climbs, lips | 5, all in trips that failed anyway (older rule 26, 13 of them in good trips) | | |

The late ones: the driver asked for full voltage anyway, so the short changed nothing until it wanted less.

Then the cart still rolls until K8, the relays and the brakes have acted (`test/sim_runaway.py`, loaded, 25.57 kg, one motor at full voltage, top 0.55 to 0.95 m/s; run again on 30 Dec 2026 for the lighter cart, which changed no figure by more than 2 cm). Metres of the faulty wheel from the fault to standstill, and how far the cart swings round; second figure: slow catch (0.35 s) and the slowest parts.

| | From 0.55 m/s, flat | From rest, flat | From 0.55, down 1:12 |
| --- | --- | --- | --- |
| Pin left low after the last pulse (before) | 0.68 to 1.19 m, 65 to 113° | 0.59 to 1.10 m | 0.83 to 1.44 m |
| **Pin left high (now, costs nothing)** | **0.48 to 0.80 m, 42 to 67°** | **0.39 to 0.72 m** | **0.60 to 1.01 m** |
| Extra pin OFF, drawn, not in the code | 0.31 to 0.50 m, 17 to 27° | 0.21 to 0.41 m | 0.41 to 0.68 m |
| Pin high, C1 10 mF instead of 22 | 0.44 to 0.78 m | 0.35 to 0.69 m | 0.54 to 0.92 m |

- **Not good enough beside people:** half a metre and a 40° swing. Proposal: everyone 1.5 m away until test 15 says better.
- **In the drawing since 25 Dec (pin OFF, Q3 on the control board), not yet used by this code:** a second Pi pin through 10k to a 2N3904 (**4.7k** from its base to 0 V, not 100k) that pulls K8's gate low through 100 ohm. High = K8 lets go in about 0.02 s. Broken, the pulses still open the loop, so the start test must try it before the program relies on it. Until then keep the pin low. With 100k a broken emitter wire would lift the gate to 2.3 V and **hold K8 in** just when it should let go; with 4.7k it is 0.5 V, under the 1 to 2 V it needs. Hand sum, for the bench.
- **Leave C1 at 22 mF:** the resistors already brake during its delay, so a smaller one saves 2 to 9 cm and lets brakes and resistors add up, which tips on paper ([`brake.md`](../docs/reports/2026-12-24-whole-cart-check/details/brake.md)).
- With a lying encoder the driver also sends **duty** zero at once: speed zero would drive on. A shorted transistor does not listen to that. If duty zero brakes, it does so like a bare short: 3 to 4 m/s² for a twentieth of a second, 5 if both encoders lie. Badly placed cargo down 1:12 lifts the casters at 3.5 (2.5 before the cart was redrawn).
- **Not seen:** an encoder that counts half, below about 0.28 m/s asked (the wheel then turns twice as fast as asked, up to 0.56 m/s). A reversed or dead encoder while standing still: seen 0.2 to 0.3 s after it starts to move. Own rough model.

## A brake that does not hold

- **While driving nobody sees it.** One dead brake: on the flat the resistors still stop the cart; on 1:12 one brake alone does not hold the loaded cart. On paper it is just equal to the pull (1.0 times), and in `sim_runaway.py` the cart keeps creeping at about 7 cm/s and swings round the braked wheel. With one brake dead, do not drive.
- **After a stop:** `RollWatch` shouts when a wheel moves 10 mm (the gears' play is up to 7, so the road may be 17) from 2 to 60 s after the loop opened. A frozen encoder hides it.
- **Before a trip:** by hand, 1.7 A gives 1.75 N·m, 1.4 after motor friction: under a healthy brake's 2.0, so nothing slips. But casters standing askew hold up to 3.4 N·m: **a standing push finds only 25 % of single dead brakes.** So `StartTest` also rolls at 0.15 m/s and clamps: a good brake costs 1.9 A more, a dead one nothing. About 3.5 A in all, 3 W a brake for half a second, up to 0.4 m of path. Found: 100 % dead, 99.8 % weak, no false alarm in 2,000 (our own simple motor model).
- **It needs a part: relay K10, in the drawing since 25 Dec**, on the brake board (Omron G5V-2-DC12, CAD 5.87). One closed-at-rest pole in each coil's 24 V lead, after K7 and C1, pulled only by this test (`StartTest.ONE_SWITCH`, pin TEST). **Its coil hangs on point RUN, behind a diode of its own (D17).** On the battery side, or on RUN without the diode, one insulation fault between its coil and contact would feed the brakes after the button is pressed. If it pulls by mistake, the brakes clamp and `CoilWatch` stops the cart.

## Tests

`cd cart_base && python -m pytest -q test` (104, in CI). They use a pretend RoboClaw (`fake_roboclaw.py`) written by us from the same reading, so a wrong reading passes too, and `recorded_wheels.json.gz`, 135 pieces from simulator 1.
`test_wheel_watch.py` holds `WheelWatch` against the older rule, `core.WheelFault` in `cart_perception`.

`PYTHONPATH=. python test/sim_brake_watch.py`, a simple motor model with guessed spreads, simulation only:

| Fault, with one switch per brake | Found |
| --- | --- |
| open coil; brake that does not hold, at the start test | 100 % |
| weak brake, at the start test | 99.4 % |
| rubbing brake, at the start test | 81.5 % |
| light rub (0.8 to 1.2 N·m) beginning while driving | 65 % within a minute |
| healthy trips stopped for nothing by `DragWatch` | 12 of 400 |

## Checked against the maker

| | |
| --- | --- |
| Matches basicmicro's own libraries (code read) | command numbers (34 duty and 48 PWM too), byte order, checksum, 32-bit status |
| Matches an older manual (read through a summariser) | current in steps of 10 mA, 16-bit status, timeout in steps of 0.1 s |
| **They disagree** | the libraries' comments say mA for currents: a wrong guess gives 0.6 A instead of 6, the safe side. The older manual sends current limits in 2 bytes, not 4: such a RoboClaw refuses, and `start()` refuses to run |
| **Not readable for us** | the command pages of the newer manual. From memory: status bits 0x40 and 0x80 are driver faults |

## On the bench, in this order (wheels in the air, motors at low speed)

1. Tune speed control in the maker's program, save it. Without it speed commands do nothing useful.
2. Which motor is mirrored (`Config.sign`); does each encoder count up when its wheel goes forward.
3. Read the firmware version, then compare every command and status bit used here with the manual **for that version**.
4. Current: compare a reading with a meter, then read the limits back in the maker's program.
5. **The sign of the current:** negative when the motor brakes (hold the wheel back, then turn it on faster by hand)? `WheelWatch` needs that. Without it: false alarms.
6. **Duty (command 48):** 32767 at full? What does it say at the current limit? How often does the same current reading repeat (20 times in a row counts as a dead sensor)?
7. Motor resistance and speed per volt, warm and cold. `WheelWatch` assumes 1.3 ohm. Set to 1.6 it did as well in simulation; set to 1.1 it gave 4 false alarms in 100 strong pushes instead of none.
8. What the second value of command 133 does. We send 0. Does duty 0 brake or roll free?
9. Timeout: pull the serial link (the USB cable on the bench), then stop only the speed commands while status reads go on. The motors must stop both times: **we do not know whether reads keep it awake.** Do they brake or roll free?
10. Save, switch off and on: are timeout and limits still there?
11. Heartbeat and coils: tests 7b to 7e in `wiring.md`, section 9. Time K8 with the pin left low and left high (0.42 and 0.20 s on paper).
12. Swap one encoder's A and B, then unplug it: duty zero at once, loop open within 0.7 s of the fault. Current limit 2 A for this.
13. Shorted transistor: do **not** make one. Let a bench supply turn one motor (its leads off the RoboClaw) while the driver asks for zero: the pulses must stop. The current reading is then 0, like a stuck sensor.
14. Brakes: click time after the loop opens; `RollWatch` on a ramp with one brake held open, somebody holding the cart; the start test with K10.
15. On the floor, roped, nobody within 1.5 m: test 12 again from 0.55 m/s. Measure the path and compare with the table above.
