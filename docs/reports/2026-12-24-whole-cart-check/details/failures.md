# Failure analysis of the whole cart (reviewer: failures)

## 1. Verdict

The cart will probably move, but as documented it must not run near people or on any ramp: one failure is enough to lose the stop. Cutting motor power does not hold it on a 1:12 slope (hand calculation: it speeds up to about 1 m/s), and several software failures leave the motors on their last command. Most fixes look cheap: resistor braking when power is off, a separate restart button, stop timers, and "no data means stop" for every sensor.

## 2. Results

| Question | Number | Pass line | Margin | Basis |
|---|---|---|---|---|
| E-stop, flat, 0.82 m/s, 24 kg | 0.7 m, 1.8 s (0.5 to 1.3 m) | 0.38 m (repo's 2.5 m/s² braking + 0.3 s) | fails | hand; friction assumed |
| E-stop, down 1:12 | speeds up at 0.35 m/s² (0.14 to 0.56) | stops | **fails** | hand |
| Slope where it holds with power off | about 1:21 (1:14 to 1:38) | 1:12 | **fails** | hand |
| Speed cap from the diode across the contactor | about 1.0 to 1.1 m/s, not zero | 0 | fails | hand; diode and battery must accept charge |
| Creep on 1:12, motor leads joined through 2 Ω each | 0.09 to 0.22 m/s | under 0.25 (my line) | passes | hand; maker's motor data |
| 2D scan 60 s old, or never received | full 0.82 m/s allowed | stop | **fails** | repo code, faults injected |
| Commands stop arriving | monitor sends 0 new messages, last was 0.82 | send zero | **fails** | same |
| Obstacle 0.3 m ahead | forward 0; **reverse -0.4 m/s and turn 1.2 rad/s pass** | blocked or limited | fails | same |
| One wheel jams at 0.82 m/s | turns 97°/s | detected in 0.2 s | no detector | hand |

Scripts: `failures/monitor_faults.py` (the repo's real monitor and curb code with fake ROS classes) and `failures/roll.py`.

## 3. FMEA

S = harm, L = likelihood, D = hard to detect, 1 (good) to 5 (bad). **All scores are my judgement**; the product only sorts. "None" = nothing in the repo detects it.

| Part: cause | At the wheels | Detected by | First 2 s | S/L/D | Smallest mitigation |
|---|---|---|---|---|---|
| Motor: open lead, burnt winding | one side dead | none | cart swerves | 4/2/4 | stop if wheel speed ≠ command for 0.2 s |
| Encoder: loose plug, dead channel | speed loop sees 0, may drive that wheel to full | none | 64°/s swerve if 0.3 m/s was asked | 5/3/4 | same check; strain relief; tune low duty limit |
| Gearbox: stripped | wheel free, no motor holding | none; encoder looks right | swerve; rolls on slope | 4/2/5 | compare yaw rate with wheel speeds |
| Shaft: bends or breaks in a skid | wheel leans or comes off | eye | corner drops | 4/3/3 | the team's test 11; check each day |
| Hub clamp: slips | wheel lags | none; encoder on motor | weak drive **and weak braking** | 4/3/5 | paint line; yaw check |
| Tyre: wet leaves, ice | skids | none | longer stop | 4/3/4 | dry only |
| Caster: jams or stops at lip | stops or yaws | wheel stall only | stopped, motors pushing | 2/4/3 | stall timer; lip survey |
| Brackets: loosen | sensor aim shifts | eye | nothing visible | 3/3/4 | paint lines; aim check at start |
| Battery/BMS: low, cold, over-current | **everything** off | voltage only as a warning | coasts; rolls on ramp | 5/3/3 | stop on flat at a set voltage; power-off braking |
| Main fuse: blows | same as BMS | none | same | 5/2/3 | same |
| Contactor: welds shut | **E-stop does nothing** | none | keeps driving | 5/2/5 | second, separate disconnect; test daily |
| Diode: backwards or shorted | bypasses contactor | none | same | 5/2/5 | after wiring: press, measure 0 V |
| Coil/button wire: breaks | motor power off | cart stops | coasts | 3/3/1 | power-off braking |
| Button: contact stuck or box loose | no stop | none | keeps driving | 5/1/4 | two normally closed contacts, in both paths |
| RoboClaw: transistor shorts | one motor at full | none | swerve, full speed | 5/2/3 | E-stop; wheel-speed check opens contactor |
| USB cable to RoboClaw: falls out | **holds last speed** if timeout is unset | node logs errors | keeps driving | 5/4/3 | SetTimeout 0.2 to 0.3 s, saved, read back at start |
| Pi: hangs, overheats, 5 V dips | same | none | same | 5/3/4 | same, plus hardware watchdog |
| Jetson: off | none by design | lost topic | carries on | 1/3/2 | keep it so |
| 5 V converter: fails | Pi dead | none | as Pi | 5/2/3 | as Pi |
| 12 V supply to L2: fails | stop within 1 s | **yes**, freshness test | up to 0.8 m blind | 3/2/2 | cut 1.0 s to 0.4 s |
| 2D LiDAR: unplugged, frozen | none | **none** | drives on old "clear" | 5/3/5 | same freshness test |
| L2: dirty or blocked, few returns | none | **none: empty cloud = "clear"** | drives | 5/3/5 | too few ground points = stop |
| Curb sensors: dead, sun, wet | none | **none** | drives off a curb | 5/3/5 | freshness test on each; finish calibration or do not drive |
| Camera, GPS, IMU | later: off path | none | drift | 3/3/3 | stop if position lost |
| Water: open frame, lid has holes to come | any of the above, several at once | none | unpredictable | 5/3/4 | no wet running |
| Gamepad: out of range | see 4b | mux timeout, but it sends no zero | keeps driving | 5/3/4 | hold-to-run radio stop that opens the E-stop loop |
| Monitor, mux or teleop crashes | last speed held | none | keeps driving | 5/3/4 | timeout in driver |
| Cargo: shifts, or something hangs out | tip margin falls, blind spot | none | - | 3/3/3 | strap, 5 kg limit, nothing above rim |

## 4. Findings, worst first

**a. E-stop on a ramp makes a rolling cart (unsafe).** The repo says it "may roll"; my numbers say it does. On 1:12, gravity is about 20 N against about 11 N of assumed friction. From 0.5 m/s it passes 1 m/s in about 1.5 s. The recommended diode then lets the motors brake into the battery, holding about 1.0 to 1.1 m/s. *Fix:* one changeover relay per motor, in the motor leads, energised by the same E-stop loop. Released, it disconnects the RoboClaw **first**, then joins the leads through about 2 Ω (first braking about 3.5 m/s²; a plain short gives about 8, above the repo's 5 m/s² tip estimate). This also removes a welded contactor as a single point. It still creeps: chock it when parked on a slope.

**b. Silence means "carry on" (unsafe).** `twist_mux` forwards only on an incoming message. `safety_monitor` publishes only inside `_cmd`. So when a teleop process dies mid-drive, no zero is ever sent.
- The maker's `basicmicro_node`, the node its simple launch starts and the one that takes our `Twist` type, has **no command timeout**.
- `diff_drive_controller` stops after 0.5 s by default, but takes `TwistStamped`; our monitor sends `Twist`. The maker's launch file calls its ros2_control route not "complete".
- The driver never sets the RoboClaw's timeout. Setting it may not be enough: the node polls encoders 50 times a second, and polls may count as "valid commands" (not verified).
- After 100 errors the node marks itself disconnected and then ignores **stop** commands too.
- `joy_node` repeats its last state 20 times a second while the receiver stays plugged in. A pad that loses radio may leave "forward" repeating (depends on the pad; test).
*Fix:* a 20 Hz timer in the monitor that sends zero if the command is over 0.3 s old; the same in the driver; then SetTimeout.

**c. "No data" is read as "clear" (unsafe).** The monitor starts with 2D clearance = infinity and never checks its age. Only the 3D LiDAR has an age check, and an empty cloud passes it. Curb sensors blind from switch-on never finish calibrating and publish nothing (500 readings, 0 messages). If the right sensor dies, the left one's drop is never published, because only "right" publishes. A dead left sensor reports "ok".

**d. Releasing the E-stop can restart the cart (unsafe).** The button closes the contactor again; if software is still commanding, it drives. *Fix:* self-holding contactor with a separate green button (about $10, assumed).

**e. The repo's launch files default to simulated time (unsafe if forgotten).** With no simulator the clock stays at 0: a dead 3D LiDAR never becomes "old", and after one stop the cart never resumes. *Fix:* default false; refuse to start if the clock does not advance.

**f. Reverse and turning are never checked (unsafe).** At 1.2 rad/s (gamepad) a rear corner sweeps at about 0.69 m/s, with nothing looking behind. *Fix:* 0.3 m/s reverse, 0.4 rad/s turn, a walker behind.

**g. No wheel-fault check (unsafe).** One faulty motor or encoder swerves the cart off a path within a second.

### Single points of failure

**Cart hits a person** = person in path AND (not seen OR stop not sent OR stop not obeyed).
- Not seen: 2D LiDAR (freezes silently); L2, for anything not at 0.30 m; Pi; no rear sensor.
- Not sent: monitor; mux or teleop going silent; clock setting; `--raw` teleop (bypasses the monitor).
- Not obeyed: USB cable, RoboClaw, encoder, motor, hub, contactor, wet ground.

**Cart rolls away or does not stop** = on a slope AND no braking torque. Each alone is enough: E-stop pressed, coil, main fuse, BMS cut-off, battery plug, RoboClaw off. One side lost: hub, gearbox, motor lead. E-stop needed but dead: welded contactor or reversed diode.

### Likely pairs

| Pair | Result |
|---|---|
| Low battery + ramp | climbing sags the pack, BMS cuts all, cart rolls **backwards**, blind end first. Do not start under a voltage found by test |
| Wet ground + one dead motor | one tyre does all braking, and yaws the cart. Dry only; stop on wheel fault |
| Pi hang + active command | drives until someone hits the button. SetTimeout |
| Welded contactor + Pi hang | nothing stops it. Daily press test |
| Dirty L2 + bench seat | 2D LiDAR sees under it |

## 5. Is the E-stop fail-safe?

**Partly, and only on paper; no wiring diagram exists.**
- Broken coil wire = power off: **yes**, if the button is a normally closed contact in series with the coil. The picked XALK178 has 1 NC.
- Remote kill relay: **unknown**. It must need power and signal to allow motion.
- RoboClaw E-stop input: **no**. It is active low with a pull-up, so a broken wire means "run". Count it as extra only. One NC contact cannot serve both circuits; buy two.
- Regeneration: at 0.82 m/s the motors make about 11 V, below the battery, so an open contactor is not a voltage problem. Without the diode, 2 m/s would give about 28 V (RoboClaw limit 34 V). Rolling motors may also wake the RoboClaw; test it.
- ISO 13850 allows cutting power at once (category 0) or braking first (category 1), and says stopping must not create new hazards and reset must not restart. Findings a and d break both.

## 6. The "Disney" method

I found **no published Disney method called "multiple failure points"**, and no Disney Research paper setting one out. I could read only the contents list of Disney's own safety report. What exists:
- **Disney patent US5473990** (filed 1993, a source for ideas, not a safety standard): two on-board computers compare and flag disagreement; track power is cut by zone; a "go" signal is removed when a vehicle is too close; brakes are spring-applied, so lost power means **brakes on**; restart needs a key.
- **Design News, 2016**: Disney's ride-controls head describes a separate, "redundant, testable" way to remove power, graded by severity.
- **ASTM F2291** (section 11: safety-related control systems) and **EN 13814** are paid; I read only public summaries, so I quote no clause.

The closest real method is FMEA, fault tree, and the single-fault rule behind ISO 13849's higher categories (from general knowledge): one fault must not lose the stop, and must be found before a second. Applied here:

| Ride idea | This cart |
|---|---|
| Lost power = brakes on | resistor braking relay |
| "Go" must be renewed | commands and every sensor expire in 0.3 to 0.4 s |
| Two different channels | Pi stops by command; button and radio stop without the Pi |
| Block zones | treat each ramp and crossing as a block: enter only if it and its run-out are empty, one spotter below |
| Daily test before opening | six faults, two minutes: button, radio stop, USB pull, cover each LiDAR, lift one wheel |

ISO 12100's order is design the hazard out, then guard, then warn. So slow down first: 0.5 m/s cuts impact energy from 8.1 to 3.0 J.

**Law.** Indiana Code 9-21-11.5 (2021 text) for delivery devices: controlled stop, at most 10 mph on sidewalks, ID number and operator contact, **front and rear lights at night visible from 500 ft** (the cart has no rear light), and $100,000 liability cover. Ask the university whether it applies on campus paths. ISO/TR 4448-1 (sidewalk robots) is information, not requirements.

## 7. Ranked actions

**Change the design**
1. Braking relay with about 2 Ω per motor.
2. Self-holding contactor, green restart button, two-NC E-stop.
3. Hold-to-run radio stop in the same loop.
4. Rear light.

**Add a check that stops the cart**
1. Command age: monitor, driver, RoboClaw.
2. Age and "enough points" for 2D, 3D and each curb sensor.
3. Wheel speed against command, and against yaw rate.
4. Clock check; `use_sim_time` false.
5. Low voltage: stop on flat ground.

**Limit when it may run**
1. Until design items 1 to 3 and check items 1 and 2 pass on blocks: wheels off the ground, or a fenced flat area.
2. After: 0.5 m/s, dry, daylight, two people, no ramp until the roll test passes.

**Team decisions**
1. Relay and resistors, or a spring brake (cost, shaft space)?
2. Which RoboClaw driver, and which radio stop?
3. May it reverse without a rear sensor?

## 8. Only a real test can settle

- Power off on a measured slope, tethered, nobody below. Pass: under 0.25 m/s.
- Holding forward: pull the USB, kill mux, monitor and driver one at a time, freeze the Pi, switch off the gamepad, unplug an encoder. Wheels up. Pass: both wheels stop within 0.5 s.
- Release the E-stop with a command active. Pass: no motion.

## 9. Assumptions and sources

**Assumed:** rolling friction 0.015 to 0.035; motor friction 0.13 to 0.39 N·m per wheel (0.26 from the 0.25 A no-load current); motor rotor inertia ignored; diode drop 0.7 V. The 5 m/s² tip limit is the repo's.
**Not checked:** RoboClaw behaviour at timeout (brake or coast), its default timeout and encoder-fault behaviour, contactor and radio parts (not chosen). The web fetch limit ran out before I could read pages on ISO 12100, ISO 13849, block zones and UL 3300.

- RoboClaw manual: https://www.generationrobots.com/media/roboclaw_user_manual.pdf
- Driver code read (commit dc75870): https://github.com/basicmicro/basicmicro_ros2 ; library: https://github.com/basicmicro/basicmicro_python
- Mux, gamepad code read: https://github.com/ros-teleop/twist_mux , https://github.com/ros-drivers/joystick_drivers , https://github.com/ros2/teleop_twist_joy
- Controller timeout: https://control.ros.org/kilted/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html
- Disney: https://patents.google.com/patent/US5473990 , https://www.designnews.com/automation/disney-39-s-integrated-safety-makeover , https://thewaltdisneycompany.com/app/uploads/Safety_Report.pdf
- Rides: https://store.astm.org/f2291-26b.html , https://webstore.ansi.org/preview-pages/BSI/preview_30466156.pdf
- E-stop: https://cdn.standards.iteh.ai/samples/22579/21de142f92f34a559b5c916bcdc1e335/ISO-13850-1996.pdf (1996 edition; newer exists) , https://uk.rs-online.com/web/p/emergency-stop-push-buttons/7951295 (search listing only)
- Law: https://law.justia.com/codes/indiana/2021/title-9/article-21/chapter-11-5/section-9-21-11-5-5/ , https://legiscan.com/IN/text/HB1072/id/2265691/Indiana-2021-HB1072-Amended.pdf (committee version: check the enacted text)
- Robots: https://standards.iteh.ai/catalog/standards/iso/886ce668-3a3b-46de-b94f-e28c57985497/iso-tr-4448-1-2024
