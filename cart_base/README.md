# cart_base: motor driver, brake watch, heartbeat. UNVERIFIED ON HARDWARE

**Not wired in.** No ROS node uses this, there is no `package.xml`, so `colcon` skips it. It never talked to a real RoboClaw, brake or relay. Electrical and Computer Science decide whether it is used.

| File | Does |
| --- | --- |
| `cart_base/roboclaw_core.py` | talks to the RoboClaw 2x30A: refuses to start unless its timeout and current limits read back as set; sends the speed first, then reads; no fresh command for 0.3 s means stop; faults stay until a person resets them |
| `cart_base/heartbeat.py` | the pulses that hold relay K8 in, and the test of the stop circuit before every start |
| `cart_base/brake_watch.py` | `CoilWatch`: does each brake coil have current. `DragWatch`: does a brake rub. `StartTest`: tests each brake alone, **only possible with the DRV110 option** |

The circuit: [`wiring.md`](../docs/reports/2026-12-24-whole-cart-check/details/wiring.md), section 12.

**Two rules for whoever connects it:** change the pulse pin in the same loop that sends the motor commands, never by hardware PWM or a thread. And give `State.beat_ok` and `CoilWatch` to `Heartbeat.update()`, so that a fault opens the stop loop.

## Tests

`cd cart_base && python -m pytest -q test` (63, in CI). They use a pretend RoboClaw (`fake_roboclaw.py`) written by us from the same reading, so a wrong reading passes too.
`test/wheel_fault_copy.py` is a copy of `WheelFault` from the pull request that stops the cart on silence: delete it when that is merged.

`PYTHONPATH=. python test/sim_brake_watch.py`, a simple motor model with guessed spreads, simulation only:

| Fault | Found |
| --- | --- |
| open coil; brake that does not hold, at the start test | 100 % |
| weak brake, at the start test | 99.4 % |
| rubbing brake, at the start test | 81.5 % |
| light rub (0.8 to 1.2 N·m) beginning while driving | 65 % within a minute |
| healthy trips stopped for nothing | 12 of 400 |

## Checked against the maker

| | |
| --- | --- |
| Matches basicmicro's own libraries (code read) | command numbers, byte order, checksum, 32-bit status |
| Matches an older manual (read through a summariser) | current in steps of 10 mA, 16-bit status, timeout in steps of 0.1 s |
| **They disagree** | the libraries' comments say mA for currents: a wrong guess gives 0.6 A instead of 6, the safe side. The older manual sends current limits in 2 bytes, not 4: such a RoboClaw refuses, and `start()` refuses to run |
| **Not readable for us** | the command pages of the newer manual. From memory: status bits 0x40 and 0x80 are driver faults |

## On the bench first (wheels in the air, motors at low speed)

1. Tune speed control in the maker's program, save it. Without it speed commands do nothing useful.
2. Which motor is mirrored (`Config.sign`); does each encoder count up when its wheel goes forward.
3. Read the firmware version, then compare every command and status bit used here with the manual **for that version**.
4. Current: compare a reading with a meter, then read the limits back in the maker's program.
5. What the second value of command 133 does. We send 0.
6. Timeout: pull the USB cable, then stop only the speed commands while status reads go on. The motors must stop both times: **we do not know whether reads keep it awake.** Do they brake or roll free?
7. Save, switch off and on: are timeout and limits still there?
8. Heartbeat and coils: tests 7b to 7d in `wiring.md`, section 9.
