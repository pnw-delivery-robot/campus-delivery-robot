# cart_base: motor driver, /odom, wheel watch, stop loop. NEVER ON HARDWARE

**Never on hardware.** The program `wheels` uses the motor driver, the wheel watch, the relay's pulses and the brake coils' currents: it sends `/odom` and, only if asked, drives.
**NOT CONNECTED: the roll watch.** A brake that stops holding on the way is not seen before the next test. Wheels in the air or a person at the red button.
Nothing here ever talked to a real RoboClaw, brake or relay. Electrical and Computer Science decide whether it is used.

| File | Does |
| --- | --- |
| `cart_base/roboclaw_core.py` | talks to the RoboClaw 2x15A (Pololu 3683): refuses to start unless its timeout and current limits read back as set; the top speed has no default, `Config.from_params(cart)` takes it from `params/cart.yaml`; sends the speed first, then reads; no fresh command for 0.3 s means stop; faults stay until a person resets them |
| `cart_base/wheel_watch.py` | `WheelWatch`, one per wheel: runaway, reversed or dead encoder, shorted transistor. The driver runs it; its alarm ends the pulses |
| `cart_base/heartbeat.py` | the pulses that hold relay K8 in, and the test of the stop circuit before every start. Its messages name every part one reading can mean, K9 and K11 too (not K12 and the second resistors, which the drawing got on 30 Dec 2026) |
| `cart_base/stop_loop.py` | the four pins and two current sensors of the stop circuit, and when the pulses may go on: next chapter but one |
| `cart_base/brake_test.py` | `BrakeTest`: do both brakes hold, each by itself, before the cart drives by itself: [below](#a-brake-that-does-not-hold) |
| `cart_base/brake_watch.py` | `CoilWatch`: does each brake coil have current. Not connected: `RollWatch`: does the cart roll in the 60 s after a stop. `DragWatch`: does a brake rub |
| `cart_base/odometry.py` | puts wheel counts and the tilt sensor's yaw together, and says nothing when in doubt |
| `cart_base/by_hand.py` | without `remote_stop:=true` the wheels obey only while a person has the cart: chapter "Without the remote stop" |
| `cart_base/wheels.py`, `wheels_node.py` | the one program that holds the board's port: opens it, runs the driver at 20 Hz, start, reset; the second file is its ROS side |

## `wheels`: /odom from wheels and gyro

```
ros2 launch cart_base wheels.launch.py                                              # tells where the cart is, obeys no /cmd_vel
ros2 launch cart_base wheels.launch.py drive:=true sign:="[1, -1]"                   # only a person drives
ros2 launch cart_base wheels.launch.py drive:=true remote_stop:=true sign:="[1, -1]" # the remote stop is in and was tried today: it may drive itself
ros2 topic echo /wheels/state                                                       # what it does, or why it says nothing
ros2 service call /wheels/reset std_srvs/srv/Trigger                                # a person has looked at the fault, the cart stands
```

`port` (without it `/dev/ttyAMA0`, the Pi's pins 8 and 10 through the isolator, as the wiring drawing of 30 December has it; that needs `dtoverlay=uart0-pi5` in the Pi's `config.txt` and
no text console on it. Over USB, on the bench: its name under `/dev/serial/by-id/`, because `ttyACM0` may be the GPS tomorrow), `baud` (what is saved in the board: 115200), `sign` (left, right; -1 for the mirrored motor), `drive`, `cart_file`
(empty: the installed `params/cart.yaml`, where sizes and speeds come from).

**`drive` false is not "motors off".** The board is told to hold speed zero, and it uses current for that. With an encoder wired the wrong way round, holding zero drives the wheel away: in
the pretend board up to 0.66 m/s and 0.6 s (2.5 s in the case that looks like a push) until the wheel watch sends duty zero. Only the red button takes the power away.

Distance comes from the wheels, heading only from the gyro, as the difference of the chip's yaw between two wheel readings, both taken at the time of the reading. A lost
message on either side loses nothing. `/odom` and `odom -> base_link` go out 20 times a second, stamped with the time of the counts. The spreads in it are guesses.

**In doubt it sends nothing**, and the safety monitor stops the cart 0.3 s after the last `/odom`. **If none ever came, it does not**, unless it was started with `require_odom:=true`:
without a tilt sensor from the start the cart would drive with no `/odom` at all.

| What happens | How it is seen | Silent until |
| --- | --- | --- |
| board or tilt sensor silent, late, or sends no numbers | 0.15 s without a good one: half the monitor's 0.3 s, so the reason stands in the state before the cart is stopped | both are back |
| tilt sensor silent for 0.25 s, board for 0.3 s | either may have started again | gap |
| the tilt sensor's chip starts again | yaw steps by more than 1.1 degrees that its yaw rate does not explain | gap |
| the same tilt reading again and again | 0.3 s while the wheels turn the cart, 1 s and 0.3 m on a straight way. **A guess**: how often a healthy one repeats itself, only the bench tells | it changes, then gap |
| wheels claim a turn that the gyro denies: gyro dead or upside down, encoder that counts half, wheels that spin on the spot | more than 36 degrees in 3 s: one wheel spinning for 0.5 s at top speed. In curves with a fifth of slip it reaches 14 | 2 s without it, then gap |
| wheel counts jump, or a fault of a wheel or encoder in the driver | over 2 m/s, the driver's own rule; its faults: next chapter | gap; a person's reset |
| the computer's clock jumps, our own start | ROS time moves 0.05 s against the steady clock | gap |

**Gap:** 0.3 s of good readings and at least 0.6 s between two stamps. `position_node` calls more than 0.5 s a gap, throws the piece away and widens its doubt, so a turn nobody
measured is never passed on as none. A battery or E-stop fault does not silence `/odom`: the counts are still true.

**Driving** (`drive:=true`): the driver starts by itself once the board agrees to everything in `start()`. After a start or a reset nothing moves until `/cmd_vel` has said zero
once. That does not replace the lock in `hand_drive`: when `/odom` was silent, the safety monitor itself says zero and passes commands on 1 s after it is back. A fault stays until
`/wheels/reset`, which refuses while the wheels roll or nobody can read the counts. A pulled cable is tried again every second; the driver then still needs the reset. The launch file does not start the program
again when it dies, because a new one would have forgotten the fault. Give nothing but the safety monitor the topic `/cmd_vel`.

**Not seen:** two dead encoders while somebody pushes the cart (with the motors driving, the driver sees them); a gyro that is a few percent off (position on the map corrects that);
both wheels spinning alike on ice; a restart of the chip while its yaw happens to be within 1 to 5 degrees of zero.

**Tested, without hardware:** `test/test_wheels.py` (pretend board, pretend tilt sensor, every row above, and 25 runs of random trouble in which no two stamps under 0.5 s apart
carried a wrong turn or way), and `python tests/wheels_node_check.py`, the real program behind a pretend serial port with the real safety monitor, on a cloud computer:

| Killed while driving at 0.3 m/s | `/cmd_vel` is zero after | Pretend wheels stand after |
| --- | --- | --- |
| /imu | 0.28 to 0.30 s | 0.45 to 0.49 s |
| the board's answers | 0.29 to 0.32 s | 0.43 to 0.45 s |
| the cable | 0.33 to 0.34 s | 0.50 s |
| the program (kill -9) | 0.24 to 0.28 s | 0.43 to 0.44 s |

The pretend board brakes at 2.1 m/s². The real one: nobody knows. The program used a tenth of one core there; the Pi 5 is not measured. Shoved carts from the exam's body model (one run,
246 carts still upright): 0 alarms on lips and in curves, 4 of 147 after 50 to 100 N, 47 of 99 after 100 to 200 N, most of them wheels that the model spins faster than 2 m/s, which these gears hardly allow.

**First hour with the real board** (wheels in the air, red button in reach; start with `drive` false)
1. Over USB, in the maker's program: tune speed control, set packet serial, address 0x80, 115200, save. Then the wire to the Pi's pins.
2. On the Pi's pins the bytes of one round alone take 5 of its 50 ms, and the maker allows 10 ms for each of six answers: read how often `/odom` comes (`ros2 topic hz`), it should be 20.
   Start `wheels`. The state names what is missing; with board and tilt sensor there it says `/odom ok`.
3. **Press the red button before a hand turns a wheel or pushes the cart.** The driver then knows that the motors are off (the board's E-stop input). Without it the board holds the
   wheels, and a push faster than 0.15 m/s is a fault that silences `/odom` until a reset.
4. Turn both wheels forward together: the forward speed in `/odom` is positive. If not, flip a `sign`. One wheel alone counts as "wheels and gyro disagree" after 0.30 m.
5. On the floor, red button pressed: push it 6.03 m straight, which is ten turns of a wheel, and once round to the left. `x` within 2 %, heading back within 2 degrees, a left turn is positive.
6. Let it stand for 10 minutes: note how far the heading drifts, and how long the tilt sensor repeats the very same reading.
7. Pull the serial cable, then the tilt sensor's plug, then the board's supply, each while `/perception/safety` is watched: `no-data:odom` within 0.35 s.
8. Wheels in the air again, `drive:=true`, 0.1 m/s from the gamepad: each wheel turns the way it is asked. Then the list "On the bench" below.
9. Watch the CPU share of `wheels` (`top`) with everything else running.

**A person decides:** who calls `/wheels/reset` on a walk (no gamepad button does it yet), and that nobody drives on the ground before the bench list is done.

### Without the remote stop only a person drives

A cart that drives itself goes on when the gamepad is lost; the remote stop is there for that, and it is a drawing. So `wheels` obeys `/cmd_vel` only while `hand_drive` says that the
autopilot is locked out (`/drive/auto_locked`). Somebody presses Start or `R`: the wheels stay still, `hand_drive` is asked to lock it again (`/drive/mode` says `hold:asked`), and
`/wheels/state` says why. Nothing is remembered: `remote_stop:=true` has to be given at every start. The simulators don't run this program, so nothing changes there.

- No word from `hand_drive` for 0.3 s stops the wheels, for the keyboard too, until it speaks again. So with `drive:=true` `control.launch.py` has to run.
- After a refused Start let go of everything for 0.3 s, then drive on. With a route loaded, `/route/state` goes on asking for Start: `send_route:=true` needs `remote_stop:=true`.
- `ros2 param set` can't change it: stop the program and start it again. With `remote_stop:=true` the state says IT MAY DRIVE ITSELF.
- **Not seen:** a program that sends to `/cmd_vel_in` past the mux or straight to `/cmd_vel`, and `remote_stop:=true` with the bridge still in. A wire that tells the Pi of the bridge is planned; it goes into `may_drive_itself`.
- Tried with pretend parts only: `test/test_by_hand.py`, and `python tests/by_hand_only_check.py`, the real programs together: 12 presses of Start, 0 m; `hand_drive` killed while a person drives, standing after 0.4 s.
  It drives itself with `remote_stop:=true` once the brakes are tested: `tests/brake_test_check.py`.

## Broken wires: the brakes have to close, and no wheel may run away

While relay K8 is in, the motors have power and the brakes are open. The Pi holds it in with a pulse 40 times a second, and `stop_loop.py` gives that pulse from the same loop that talks to
the motor board, right after its answers. A program that hangs, dies, or no longer knows what the wheels do therefore ends the motors and closes the brakes, without anybody deciding it.

| What breaks | How it is seen | Pulses end after, middle / worst | Most the cart moves, turns until it stands |
| --- | --- | --- | --- |
| a wire of the command line to the board, or of its answers | three rounds without a good answer | 0.18 / 0.26 s | 0.34 m, 12 degrees |
| the board dies and goes on pushing | the same | 0.17 / 0.25 s | 0.35 m, 11 degrees |
| one encoder's wire, at 0.3 m/s and more | the wheel watch: the current does not fit the speed | 0.25 / 0.42 s | 0.38 m, 30 degrees |
| the same at 0.1 to 0.2 m/s | the same | 0.37 / 0.6 s | 0.28 m, 42 degrees |
| both encoders at once, 0.1 m/s and more | the same | 0.3 / 0.7 s | 0.43 m |
| one or both at a crawl, 0.02 to 0.05 m/s | the same, or the wheel seems to stand | about 1 / 4.7 s | 0.42 m, 46 degrees |
| battery voltage straight on one motor | the same | 0.28 / 0.45 s | 0.43 m, 49 degrees |
| an encoder that skips half its counts, at 0.3 m/s and more | over 2 s the motor takes 1.2 A less than its speed explains | 0.3 / 1.5 s | 0.66 m, 22 degrees |
| the same with a third of its counts | the same | 1.8 / 5.5 s, 1 of 20 not in 14 s | 5 m, 100 degrees, nobody steering |
| the program hangs or is killed | no pulse comes | none comes; the motors have no power after 0.23 / 0.35 s | 0.39 m, 13 degrees |

After the last pulse the pin OFF drops K8 in about 0.02 s instead of 0.2. A program that hangs or is killed can't switch that pin, so then K8 takes its own time (0.09 to 0.35 s here; the
drawing allows 0.72 s with the slowest parts, which would be about 0.2 m more). **All on a pretend cart written by us** (`test/wired_cart.py`, 20 to 24 runs a row, slopes to 1:12, relays, brakes and
speed loops drawn anew; `tests/broken_wires_check.py`: the real program in real time). The table is for 27.5 kg.
With the cart as drawn on 30 Dec, 25.56 kg loaded and 20.56 empty, the wire, board, encoder, 12 V and hanging rows were run again: none gets longer. 60 healthy carts, 90 s each, with slopes, curves and pushes up to 60 N: two stops for nothing (one at 27.5 kg), both in a hard shove that turned it.

- **Not seen:** an encoder that skips a fifth of its counts or less, or a third below 0.3 m/s. The cart then drives faster than asked and pulls to one side. Self-driving, the tilt sensor sees
  the turn: `/odom` goes silent and the monitor stops the cart, unless both wheels skip the same share. By hand, the person sees it. Nor a board that keeps 0.55 m/s when asked for 0.4.
- **After such a stop a person looks, calls `/wheels/reset` and presses green.** The program never closes the loop itself. An old command does not count: `/cmd_vel` has to say zero first.
- **Green opens no brake while the board reports a fault.** If it does not take its settings within 2.5 s after green, the brakes close again and stay so.
- **A line that spoils about one message in 30** (one round in five) is a fault too.
- **Start it with its launch file, or with `messages.environment()`** (`cart_perception`, pull request 124). Without, another program that starts to listen to `/odom` holds this one up for
  0.35 to 2 s, K8 lets go, and the cart stops for nothing: 2 of 7 pretend carts within 4 such programs each. With it none of 8 carts did, 64 such programs.
- **The computer must keep up.** K8 lets go 0.074 s after the last pulse in the worst case on paper, and one is due every 0.025 s: a tick may be 0.049 s late. So `wheels` asks for real-time
  priority. Without it, it says so, and another program can stop the cart for nothing. While it asks the board, pulses go on, for answers that take up to 7 ms each.
- **Before the first drive, measure two things on the bench:** a motor's resistance (1.30 ohm from the maker; at 2.0 the watch stops healthy carts) and how late the board's current reading is
  (at 0.1 s late, too). Tune the speed loop first: a lazy one leaves a wheel standing on a ramp.
- **Pushing the standing cart by hand is a fault after about 1 s.** Red button first.
- `stop_loop:=false` is for the bench without the stop circuit. The motors then have no second way off.

## The stop circuit and the driver

The circuit: [`wiring.md`](../docs/reports/2026-12-24-whole-cart-check/details/wiring.md), section 12. Pins: PULSE and OFF to the control board, "before" and "after" back from it, TEST to the brake board.

**Rules for whoever changes it:** the pulse comes from the loop that sends the motor commands, never from hardware PWM or a thread. An alarm of `RollWatch`, once it is connected, must also sound a horn: by then there is nothing left to cut. Take all times from `time.monotonic()`. If `tick()` raises, do not pulse: never reuse the last answer. `reset()` only when a person asks, never in a loop: it clears a wheel fault, `start()` does not.

**Green opens the brakes, and nothing drives.** A dead K5 or K7, or a blown F2, does that: on a ramp the cart rolls until somebody presses stop. Since 31 December the pulses end when
the brake coils have current for 0.5 s and the RoboClaw still says "stopped", and when the motors' supply lies more than 1.5 V under the battery, or under 10 V, for 0.2 s. The brakes clamp, the
circuit tests itself again, and the screen keeps the reason until a green works. Loaded, down 1:12, in the pretend cart: 0.13 m at most in 40 trials, before the change it did not stop in 30 s. Pushing by hand with S5
looks the same to the Pi: it waits until S5 is let go and asks for no reset, unless S5 is pressed more than three times while the circuit tests itself. A RoboClaw that does not tell its own supply voltage does not start. **Not covered here:** both motors hanging loose (K12): only the driver's own rule for a rolling wheel sees that, after about 0.3 m.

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

Then the cart still rolls until K8, the relays and the brakes have acted (`test/sim_runaway.py`, loaded, 25.56 kg, one motor at full voltage, top 0.55 to 0.95 m/s). Metres of the faulty wheel from the fault to standstill, and how far the cart swings round; second figure: slow catch (0.35 s) and the slowest parts.

| | From 0.55 m/s, flat | From rest, flat | From 0.55, down 1:12 |
| --- | --- | --- | --- |
| Pin left low after the last pulse | 0.68 to 1.19 m, 65 to 113° | 0.59 to 1.10 m | 0.83 to 1.44 m |
| Pin left high (before) | **0.48 to 0.80 m, 42 to 67°** | **0.39 to 0.72 m** | **0.60 to 1.01 m** |
| **Extra pin OFF (now)** | 0.31 to 0.50 m, 17 to 27° | 0.21 to 0.41 m | 0.41 to 0.68 m |
| Pin high, C1 10 mF instead of 22 | 0.44 to 0.78 m | 0.35 to 0.69 m | 0.54 to 0.92 m |

- **Not good enough beside people:** half a metre and a 40° swing. Proposal: everyone 1.5 m away until test 15 says better.
- **In the drawing since 25 Dec (pin OFF, Q3 on the control board), used since 30 Dec:** a second Pi pin through 10k to a 2N3904 (**4.7k** from its base to 0 V, not 100k) that pulls K8's gate low through 100 ohm. High = K8 lets go in about 0.02 s. Broken, the pulses still open the loop; the start test tries it before every start. With 100k a broken emitter wire would lift the gate to 2.3 V and **hold K8 in** just when it should let go; with 4.7k it is 0.5 V, under the 1 to 2 V it needs. Hand sum, for the bench.
- **Leave C1 at 22 mF:** the resistors already brake during its delay, so a smaller one saves 2 to 9 cm and lets brakes and resistors add up, which tips on paper ([`brake.md`](../docs/reports/2026-12-24-whole-cart-check/details/brake.md)).
- With a lying encoder the driver also sends **duty** zero at once: speed zero would drive on. A shorted transistor does not listen to that. If duty zero brakes, it does so like a bare short: 3 to 4 m/s² for a twentieth of a second, 5 if both encoders lie. Badly placed cargo down 1:12 lifts the casters at 3.5 (2.5 before the cart was redrawn).
- **Not seen:** an encoder that counts half, below about 0.28 m/s asked (the wheel then turns twice as fast as asked, up to 0.56 m/s). A reversed or dead encoder while standing still: seen 0.2 to 0.3 s after it starts to move. Own rough model.

## A brake that does not hold

- **While driving nobody sees it.** One dead brake: on the flat the resistors still stop the cart; on 1:12 one brake alone does not hold the loaded cart. On paper it is just equal to the pull (1.0 times), and in `sim_runaway.py` the cart keeps creeping at about 7 cm/s and swings round the braked wheel. With one brake dead, do not drive.
- **After a stop:** `RollWatch` shouts when a wheel moves 10 mm (the gears' play is up to 7, so the road may be 17) from 2 to 60 s after the loop opened. A frozen encoder hides it.
- **Before it drives by itself, both are tested, standing, each by itself.** Next chapter.
- **It needs a part: relay K10, in the drawing since 25 Dec**, on the brake board (Omron G5V-2-DC12, CAD 5.87). One closed-at-rest pole in each coil's 24 V lead, after K7 and C1, pulled only by this test (pin TEST, the Pi's pin 15). **Its coil hangs on point RUN, behind a diode of its own (D17).** On the battery side, or on RUN without the diode, one insulation fault between its coil and contact would feed the brakes after the button is pressed. If it pulls by mistake, the brakes clamp and `CoilWatch` stops the cart.

## The brake test before a trip

**With the remote stop in ([below](#without-the-remote-stop)), press Start: the cart tests its brakes for about 15 s, hands off, and stays locked. Press Start again: it drives.** `/wheels/state` says what it does and why not. The next presses need
no new test for 10 minutes (a guess), unless the stop circuit was open since: the red button, a fault, the battery.

A push against a clamped brake alone says nothing: casters that stand askew hold the cart too. So first the left wheel, then the right one:

1. **Brakes open.** The motor pushes this wheel forward, slowly harder, while the other motor holds its own, until it has turned 12 mm. That current is what slope, load and casters need.
2. **Both brakes clamped** by relay K10, motors on. The same push and 1.36 A more, for 1 s: by the motor's sheet 1.4 N·m that only this wheel's brake can hold. A loaded cart on 1:12 needs 1.0 of each.
3. **Brakes open again.** The wheel must turn as easily as before. A wheel sensor that died, or something that blocks the wheel, shows here.

| What comes out | Start | By hand |
| --- | --- | --- |
| both hold | the next press drives | yes |
| a brake does not hold | refused, the side is named | **no**, nothing drives until a test passes, also after a restart. Push it with S5 held |
| there is no result yet: a new computer, a new card, a file that is broken or can't be written | refused, and the test begins | **no**, until one test passes |
| it can't tell: wheel sensor dead, casters askew, something in front, K10, a person who drove meanwhile | refused, with the reason | yes |
| no test, too old, the stop circuit was open since, no stop circuit | refused, and the test begins | yes |

- **It moves the cart up to 8 cm forward, never back,** and pushes with up to 40 N while the brakes are open. It begins only while the safety monitor says that nothing is in front, and any other
  word ends it. The gamepad's button, the keyboard and the red button end it at once. `/drive/hold` does not.
- **"Does not turn although its brake is open"** mostly means casters that stand askew: set them straight, by lifting that end or a metre straight ahead by hand.
- Who drives is `hand_drive`'s word (`/drive/mode`), and a command while it is locked counts only from the keyboard (`/cmd_vel_key`). Without that word nothing drives.
- Without the remote stop Start is refused and tests nothing. The test alone, on the bench too: `ros2 service call /wheels/test_brakes std_srvs/srv/Trigger`.

**Simulation only**, `cart_base/test/braked_cart.py`, 100 pretend carts a row, slopes to 1:12, empty to loaded, motors, gears, readings and speed loops drawn anew. Every spread is a guess:

| | Passed, casters nearly straight | Passed, casters any way |
| --- | --- | --- |
| both brakes hold | 99 | 37; the others "can't tell", none called dead |
| one or both hold 0 to 1.0 N·m, nine kinds of it: also with a dead wheel sensor, K10 or motor, or a blocked wheel | 0 of 900 | 0 of 900 |
| one holds 1.0 to 1.4 N·m: enough for the ramp, under a healthy one | 5 | 1 |

A separate agent attacked it: seven kinds of faults, mended with tests (`test_brake_attacks.py`). The worst let a brake of 0.84 N·m pass. 160 random orders of Start, gamepad, keyboard, red
and green button, with words up to 0.3 s late: no untested command of the autopilot got through. `tests/brake_test_check.py`: the real programs `wheels` and `hand_drive` in real time, 7 of 7.

**What it can't show before the real brakes exist**
- How strong the SWB-03 is, cold, warm, wet or worn, and whether it holds the push: nobody has loaded one. A good brake under 1.8 N·m may be called dead.
- What the board does with one motor on duty and the other on speed (commands 32, 33, 38, 39), and whether its speed loop jumps when the brakes open again.
- How much the real casters resist, and how far off the current reading is. Then set `load`.

**Not seen:** a brake that holds forwards and not backwards. Somebody who holds the cart back with some 20 N only while the brakes are clamped. A brake that fails on the way: the next test finds it.

**A restart forgets nothing.** The last result is kept in `~/.cart/brakes.json` (`brake_file:=` names another), and only a passed test makes a bad brake good again. So **the first time on a
new computer the cart needs one passed test** before anybody drives it, by hand too: green button, then the service call above. Casters set straight; a test that can't tell doesn't count.
If the card takes nothing, `/wheels/state` says NOT KEPT. **Left open:** a card that fails between a good test and a bad one keeps the old "hold" if not even deleting works. And with
`stop_loop:=false`, on the bench, no test can pass: there only a brake that was found bad stops it, not a missing file.

## Tests

`cd cart_base && python -m pytest -q test` (420, in CI). They use a pretend RoboClaw (`fake_roboclaw.py`) written by us from the same reading, so a wrong reading passes too, and `recorded_wheels.json.gz`, 135 pieces from simulator 1.
`test_wheel_watch.py` holds `WheelWatch` against the older rule, `core.WheelFault` in `cart_perception`.

`PYTHONPATH=. python test/sim_brake_watch.py`, a simple motor model with guessed spreads, simulation only: `DragWatch` sees 67 % of light rubs (0.8 to 1.2 N·m) within a minute, and stops
0 of 400 healthy trips for nothing, if the usual difference between the motors is known exactly. Nothing measures that yet.

## Checked against the maker

| | |
| --- | --- |
| Matches basicmicro's own libraries (code read) | command numbers (34 duty and 48 PWM too; 32, 33, 38 and 39, one motor alone, from the Python library only), byte order, checksum, 32-bit status |
| Matches the maker's manual, revision 5.7, "firmware 4.1.34 and newer", one text for Solo to 2x60A, **2x15A included** (page by page through a summariser, 2026-12-30: [page 73](https://www.manualslib.com/manual/2874135/Basicmicro-Roboclaw-Series.html?page=73), also 58, 59, 67, 69, 74, 79, 88, 94) | 14/15 timeout in 0.1 s; 24 in 0.1 V; 40 two signed speeds and one acceleration; 48 PWM, 32767 full; 49 and 133 to 136 in 10 mA, limits as 4 + 4 bytes; 78 two counters of 4 bytes; every status bit, 0x40 and 0x80 are the driver faults, E-stop 0x1; address 0x80 works on any USB port; checksum; an answer comes within 10 ms |
| **They disagree** | bits 0x1000 and 0x2000: "Current Error" in the manual (page 44, over current: motors freewheel, damage detected), "Current Limited" in the library. The driver only notes them as "current limit working", and drives on. The library's comments say mA for currents, the manual 10 mA: a wrong guess gives 0.6 A instead of 6, the safe side. Command 94 has no key in the manual, but one in the library; a firmware from before 4.1.34 may answer the status in 2 bytes |
| **Not readable for us** | the maker's data sheet of the 2x15A itself (Pololu: 15 A steady, 30 A peak per motor, up to 34 V); what firmware the board comes with; page 67 on what the motors do when the timeout strikes is garbled ("will stop automatically") |

## On the bench, in this order (wheels in the air, motors at low speed)

1. Tune speed control in the maker's program, save it. Without it speed commands do nothing useful.
2. Which motor is mirrored (`Config.sign`); does each encoder count up when its wheel goes forward.
3. Read the firmware version (it should be 4.1.34 or newer), then compare every command and status bit used here with the manual **for that version**.
4. Current: compare a reading with a meter, then read the limits back in the maker's program.
5. **The sign of the current:** negative when the motor brakes (hold the wheel back, then turn it on faster by hand)? `WheelWatch` needs that. Without it: false alarms.
6. **Duty (command 48):** 32767 at full? What does it say at the current limit? How often does the same current reading repeat (20 times in a row counts as a dead sensor)?
7. Motor resistance and speed per volt, warm and cold. `WheelWatch` assumes 1.3 ohm. Set to 1.6 it did as well in simulation; set to 1.1 it gave 4 false alarms in 100 strong pushes instead of none.
8. What the second value of command 133 does. We send 0. Does duty 0 brake or roll free?
9. Timeout: pull the serial cable, then stop only the speed commands while status reads go on. The motors must stop both times: **we do not know whether reads keep it awake.** Do they brake or roll free?
10. Save, switch off and on: are timeout and limits still there?
11. Heartbeat and coils: tests 7b to 7e in `wiring.md`, section 9. Time K8 with the pin left low and left high (0.42 and 0.20 s on paper).
12. Swap one encoder's A and B, then unplug it: duty zero at once, loop open within 0.7 s of the fault. Current limit 2 A for this.
13. Shorted transistor: do **not** make one. Let a bench supply turn one motor (its leads off the RoboClaw) while the driver asks for zero: the pulses must stop. The current reading is then 0, like a stuck sensor.
14. Brakes: click time after the loop opens; `RollWatch` on a ramp with one brake held open, somebody holding the cart.
    The brake test: in the air, then on the floor, then on a ramp; each time also with one brake's lever or coil held open by a bench supply, left and right: it has to name that one.
15. On the floor, roped, nobody within 1.5 m: test 12 again from 0.55 m/s. Measure the path and compare with the table above.
