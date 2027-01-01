# cart_perception: perception MVP

Ran in the Gazebo simulator, finalized at the tag `gazebo-final` (D-022); the same nodes are meant for the
Jetson with the real sensors later. The simulator is Unity now, and Unity has no ROS 2 link or LiDAR/ToF sensors
yet, so today only the logic tests run these nodes.

```
/scan ──► lidar_obstacles ──► /perception/obstacles (vision_msgs/Detection3DArray, tracked, base_link)
             │  clusters → tracks (odom frame, alpha-beta)      /perception/markers (Foxglove / RViz)
             ▼
/camera/image ─► camera_fusion ──► /perception/image_annotated, /perception/detections_2d
                 (projects LiDAR tracks into the image; optional RF-DETR labels; LiDAR never dropped)
/tof/left,right ─► curb_detector ──► /perception/curb, drop_left, drop_right, drop_ahead
/lidar3d/points ─► front_clearance ──► /perception/clear_3d, /perception/near_3d (what stands round the cart)
/scan + clear_3d + near_3d + drop_left, drop_right + curb_speed_limit + /odom + /cmd_vel_in ─► safety_monitor ──► /cmd_vel, /perception/stop, /perception/safety
/joy ─► hand_drive ──► /cmd_vel_joy, /drive/auto_locked (the mux's lock on autonomy), /drive/inch, /drive/creep, /drive/mode, /drive/pad
```

| Node | Does | Key parameters |
| --- | --- | --- |
| `lidar_obstacles` | splits the scan where neighbouring points are > 0.35 m apart; clusters ≤ 1.8 m wide are obstacles, wider ones are structure (walls); nearest-neighbour tracking with velocity; "moving" above 0.4 m/s. A tilt (`/imu`) or `/odom` older than 0.3 s is not used: nothing is called ground by an old tilt, and without `/odom` speeds are measured from the cart | `cluster_gap`, `max_width`, `gate`, `imu_timeout`, `odom_timeout` |
| `curb_detector` | each VL53L1X is read as a near and a far zone: two ground points give the slope ahead. Up to a legal 1:12 ramp either way is `ok`; steeper falling is `drop` (so is no reading), steeper rising is `rise`. Ground at the near spot more than 8 cm under the wheels is a `drop` too ("Close to an edge"). Median of 3, slope offset zeroed at start-up. Also publishes a walking-pace speed limit while the ground ahead slopes at all |
| `camera_fusion` | draws every LiDAR track as a box on the camera image; with `detector:=rfdetr` labels tracks that overlap a camera detection (not run yet in this repo) | `detector`, `detector_every` |
| `safety_monitor` | corridor = cart width + 15 cm; stop inside the stopping distance (v²/2a + v·0.3 s + 0.6 m, min 0.8 m), slow down up to 2x that + 1 m, stop on a drop-off; also stops for people about to walk in from the side; resumes after 1 s clear; turning in place allowed, slowly, but not at a drop-off, while someone walks in, or towards something close ("Turning beside something"); slower, then a stop, before it touches something in a curve, on the spot or backwards ("Never onto something"); no movement at all while an input is silent (next section) | `decel`, `margin`, `buffer` |
| `hand_drive` | driving by hand with a gamepad, and who has the cart: a person on the pad or the keyboard, nobody, or autonomy (below). Started by `cart_bringup`'s `control.launch.py`, not by this package's launch file | `still_timeout`, `joy_timeout`, button numbers |

Mount poses come from `params/cart.yaml` (installed copy in `cart_description/share/.../params`).

## Silence means stop

The safety monitor sends `/cmd_vel` 20 times a second, whether or not anyone commands the cart. It sends zero:

| When | Limit (parameter) | First word of `/perception/safety` |
| --- | --- | --- |
| no command | 0.3 s (`cmd_timeout`) | `no-command` |
| no 2D scan, or a dead or covered 2D LiDAR (below) | 0.4 s (`scan_timeout`, `scan_min_points`, `scan_min_own`) | `no-data:2d-lidar` |
| no 3D clearance; `front_clearance` sends none for a cloud with under 100 points in the cart's path | 0.5 s (`clear3d_timeout`; `min_cloud` in `front_clearance`) | `no-data:3d-lidar` |
| the 3D LiDAR sends a picture that it has sent before, one of its last 20, whatever its time stamp says: a program that hangs. Not counted as a new one (`core.Repeats`) | the same 0.5 s | `no-data:3d-lidar` |
| a curb sensor is dead or never finished calibrating, each side by itself | 0.4 s (`curb_timeout`) | `no-data:curb-left`, `no-data:curb-right` |
| a scan or cloud that is too old when it arrives, by its time stamp (a curb reading: counts as a drop-off) | 0.5 s, curb 0.3 s (`max_age`): at once | `no-data:2d-lidar`, `no-data:3d-lidar`, `drop-off` |
| `/odom` was heard and went quiet, came too late, or is not a number | 0.3 s (`odom_timeout`) | `no-data:odom` |
| ROS time stands still (`use_sim_time:=true` without a simulator) | 0.5 s (`clock_timeout`) | `clock-stopped` |

**A silent LiDAR means stop.** The cart does not drive on with the camera instead.

`/odom` that was never heard since the start does not stop the cart, so without the wheel program ([`cart_base`](../cart_base/README.md)) it
drives on; the status says `odom=never-heard`. Set `require_odom` to true once that program is on the cart.

How long until the motors are told to stop, from the last message (the limit, plus at most one 0.05 s step; the logic tests
check this), and how far the cart gets from 0.55 m/s **if** it brakes at the 0.8 m/s² that we assume and nobody has measured:

| Goes quiet | Zero after | Distance |
| --- | --- | --- |
| commands, `/odom` | 0.30 to 0.35 s | 0.38 m |
| 2D LiDAR, a curb sensor | 0.40 to 0.45 s | 0.44 m |
| 3D LiDAR | 0.50 to 0.55 s | 0.49 m |

The curb detector's speed limit is not in the table: when it is old (0.4 s) or never came, the cart goes on at 0.5 m/s at most
(`curb_unknown_speed`). A limit that is not a number or is negative is ignored and ages like a missing one.

**Other programs must not hold the monitor up while it sends.** With ROS's own settings a program that started or crashed silenced all stop programs for up to 2 s, and a laptop listening
over a jammed radio did it until the radio was free. So every launch file of the cart begins with `*messages.on_this_computer()`: messages stay inside the Pi and out of shared memory
([why](cart_perception/messages.py)). `tests/stop_chain_check.py` checks it in real time. In a terminal on the Pi `ros2 topic echo` still works; on a laptop it hears nothing.
A driver with a launch file of its own has to be started from one of ours, which passes the setting on.

Once a silent sensor is back the safety monitor lets commands through again after 1 s. The autopilot still waits: `hand_drive` keeps it
locked out until a person presses Start or `R` (Jih, 26 Dec 2026; "Driving by hand" below). That lock is in the command mux, so it works
only when `control.launch.py` runs. A program that sends to `/cmd_vel_in` past the mux is not held back.

It starts stopped, and after missing data it waits for 1 s of good data. Missing data also stops reversing and
turning. `perception.launch.py lidar3d:=false` drives without the 3D LiDAR; the status then says
`clear3d_m=none(not-required)`. Reversing is limited to 0.3 m/s and turning to 0.4 rad/s (`reverse_limit`,
`yaw_limit`); forward speed drops with the yaw rate, so the curve stays the same.

**No sensor looks behind the cart** until the ultrasonic ones are fitted. It reverses at up to 0.3 m/s. Since 31 Dec 2026 it stops for what it has passed and still remembers
("Never onto something"), but **not for whoever steps in there, and not for what stood there when it was switched on**. Whoever drives has to look.

**All these numbers are provisional**: chosen by hand, tried only in the logic tests (`test/test_silence.py` injects
the faults), never on hardware. A 3D driver that sends partial turns needs a lower `min_cloud`.

**Open lawn or dead LiDAR?** Under 10 returns is fine only if nearly every ray of the open 230° arrives and says
"nothing there" (inf), with no hole wider than 5°, and at least 30 rays behind it hit the cart's own frame, and the 3D LiDAR is on. So the 2D
driver must send the full circle: with only the front 230° the cart stops on an empty lawn, as before. How many
returns the real frame gives is not measured. Not caught: a cover over the front only that swallows the light, so
nothing comes back; then only the 3D LiDAR looks ahead.

**Half a picture is no picture.** A scan with a hole of more than 5° in the open 230° (cut short, or rays marked NaN or 0) is no scan,
however many points the rest has. A return from ahead of the LiDAR but inside the cart's outline, or up to 3 cm in front
of it, is a leg at the bumper or a hand on the sensor: `obstacle`. Not caught: a LiDAR that keeps sending the same old picture with new time stamps.

**Time stamps.** The age of a message is taken from its stamp. A stamp that is not set, from the future, or over 1 s
old before the clocks ever agreed counts from arrival. Once they agreed, old means old. The same stamp
again is the same message again, and ages from its first arrival. So keep the clocks of the two
computers in step. What the cart drove since the scan was measured is taken off the free distance.

## Driving by hand (`hand_drive`, rules in `hand.py`)

How to use it, the options and what must be tried on hardware: `docs/drive-by-hand.md`. In short:

- One pad only: `pads.py` lets the pad named in `gamepad.yaml` drive, once `tools/check_pad.py` has checked its buttons, and compares it
  with the pad `joy_node` really has open. Any other pad's messages are thrown away; `/drive/pad` says why.
- A silent required sensor (`no-data:` in `/perception/safety`), or no word from the safety monitor for 0.5 s, ends `auto`. It takes a new
  press of Start, or `R`, made after the sensor is back. A stop for something in front does not.
- Three states: `hold` (nobody drives, autonomy locked out; the cart starts here), `hand` (a dead-man button is
  held), `auto`. Only an explicit resume leads to `auto` (`/drive/resume`, the pad's Start button, `R` in the
  keyboard tool). Letting go, a lost pad or a keyboard command end in `hold`.
- A pad drives only after it was seen with everything let go for 0.3 s (`let_go_for`), and then a dead-man button
  pressed. So a pad that comes back with the stick held moves nothing. A dead-man pressed too early still stops autonomy.
- With more than one sender on `/joy` no pad drives.
- A pad stops driving when `joy_node` goes silent for 0.2 s (`joy_timeout`), when its messages are over 0.2 s old
  (`max_age`), and when nothing on it changes for 0.3 s while it asks for motion (`still_timeout`): Linux keeps
  the last stick position of a dead Bluetooth pad and `joy_node` repeats it, so "nothing changes" is the only sign.
  That also stops a stick pressed against its end stop; `pad_link:=usb` turns the rule off for a pad on a cable.
- `/drive/auto_locked` is the command mux's lock on autonomy. If `hand_drive` dies the mux locks by itself.
- **Inching**: while the pad's inch button is held, `/drive/inch` tells the safety monitor to hold the cart to
  0.3 m/s (`inch_speed`), to keep only the cart's width plus 5 cm each side clear (`inch_margin`; outdoors 15 cm)
  and to stop 0.25 to 0.30 m before a thing (`inch_min`, `inch_buffer`; outdoors 0.8 m or more). Drop-offs, people
  walking in and silent sensors stop it as always. `front_clearance` sends a second, narrow reading for it
  (`/perception/clear_3d_near`); without one from the last 0.5 s the wide reading counts. All chosen, none tried on hardware.
- **Creeping**: the one exception to "a silent sensor means zero" (Jih, 26 Dec 2026). While the pad's creep button is held, `/drive/creep`
  lets the safety monitor pass 0.2 m/s and 0.3 rad/s at most (`creep_speed`, `creep_turn`), and only if a LiDAR is all that is silent
  (`core.may_creep`). It takes a press made after the LiDAR went silent, and ends when the set of silent LiDARs changes, either way. Drop-offs and whatever the
  other LiDAR or half a 2D scan sees still stop it; a 3D cloud with too few points counts as none. The status keeps its first word `no-data:...`; `creep=` says `on`, `off` or what stops it (`test/test_creep.py`).

Simulation only (`test/test_hand.py`: a faked pad, link and cart, the real mux settings): a dead link with the stick
held has the cart told to stop within 0.34 s; standing after 0.45 s and 0.11 m at 0.3 m/s, 0.49 s and 0.16 m at
0.4 m/s, 0.57 s and 0.27 m at 0.6 m/s, if the cart brakes at the 2.5 m/s² of `params/cart.yaml` (not tested).

## Close to an edge

With an edge less than about 0.5 m ahead of the axle both spots of a curb sensor lie on the lower ground. That looks
flat, so the slope alone says `ok`. The height of the near spot tells (`drop_height`, 8 cm). By geometry:

| Ground | Near spot under the wheels |
| --- | --- |
| legal 1:12 ramp, starting right at the wheels | 4.7 cm; with the nose 1° up 5.9 cm, 2° up 7.1 cm, 3° up 8.4 cm (stops for nothing) |
| curb of 15 cm (all curbs of the campus model) | 15 cm; with the nose 2° down 13 cm |
| step of 10 cm (the main walk's east edge by the 2018 lidar: 6 to 30 cm) | 10 cm; with the nose 2° down 8 cm: at the limit |

**Steps under 8 cm are not seen from closer than about 0.4 m**, only on the way there.

- The start-up zeroing takes only ground within 4 cm of the wheels' height (`start_height`). A cart switched on at a
  curb stays still and says `no-data:curb-...`: roll it back by hand.
- At a drop-off the only motion left is straight back, at most 0.3 m/s. Turning on the spot moves one driven wheel
  forward by up to 0.27 m, and the sensors cannot tell how close the edge is. Turning comes back after 1 s without a drop.
- The curb sensors see no edge **beside or behind** the cart. The 3D LiDAR does, beside it, and the cart remembers it ("Never onto something"). When it turns on the spot the casters swing
  0.57 m round the axle: beside a curb that it has not driven along, a person has to watch.

## Turning beside something

When the cart turns on the spot its rear corners swing 0.57 m round the axle. So the monitor refuses a turn that would
bring the cart's outline to within 5 cm (`turn_margin`) of a `/scan` point; the first word is then `too-close-to-turn`, and
`turn=left-blocked` or `turn=right-blocked` says which way. The other way and straight driving stay free. Two looks:

- the angle the cart turns while it reacts and brakes: 8.4° at 0.4 rad/s, plus the age of the scan;
- a point about to drop out of sight is followed 60° on. The LiDAR sees 230° and the rear corners arrive long after it has
  lost the point. The first look alone would let the rear corner hit most things.

A forward curve that would touch stops the cart; a backward one goes straight back. Something already inside the 5 cm blocks
only the direction that brings it closer. A refused turn comes back after 1 s without a reason.
Inching by hand keeps the same 5 cm (what that means in a door: `docs/drive-by-hand.md`).

Tried in a small simulation, **not on hardware**: 400 turns of a full circle at 0.4 rad/s, one or two thin poles within
0.8 m, 1 cm LiDAR noise, 0.25 s delay.

| | Turns that hit a pole |
| --- | --- |
| before | 163 |
| first look only | 129 |
| both looks | 11, all with a pole behind the LiDAR's view from the start |

It also refused 55 of the 237 turns that would have gone well, at places that come within a few centimetres or after more
than the driver may have wanted to turn.

**Not seen:** the 130° behind the LiDAR. Beside the cart its view ends 6 cm behind the axle at the tyres and 18 cm behind it
at 0.57 m to the side. A thing or person further back, or who steps in there later, stops no turn. Nor does anything within
3 cm of the outline (taken for the cart itself; ahead of the LiDAR it does stop driving forward), or lower or higher than the LiDAR's one plane at 30 cm.

How much this alone holds the cart up (computed, the cart parallel to the wall). The corridor ahead counts too: a wall that
goes on ahead less than 15 cm beside the cart stops it forward, and where it may not turn either, only straight back is left.

| Place | Turn on the spot | Forward |
| --- | --- | --- |
| wall beside, tyre up to 6 cm away | neither way | straight; next to no curve |
| wall beside, 7 to 35 cm | only towards the wall; away would swing the rear corner into it | gentle curves; at 10 cm and 0.55 m/s up to 0.2 rad/s away from the wall, 0.1 towards it |
| wall beside, 36 cm or more | both ways | free |
| 0.85 m doorway, 12 cm deep, centred, the axle from 9 cm before its middle to 15 cm past it | neither way | straight and curves up to 0.4 rad/s at 0.4 m/s |
| 0.85 m corridor, centred | neither way | straight and curves up to 0.2 rad/s at 0.2 to 0.55 m/s |

**A turn right after a doorway is not caught.** Once the axle is over 15 cm past the frame the LiDAR has lost it, but the rear
corners are still between the posts. After any narrow place drive 0.6 m straight on before turning. The monitor could remember
the posts once `/odom` exists.

In that corridor the cart really touches after turning 20°. Straight forward (if nothing is ahead) and straight back always
stay free, so it can drive out; a planner that only knows turning on the spot will stand still there.

## Never onto something

Jih, 30 Dec 2026: "do what DJI drones do where we cant drive the cart directly onto things", "and also the self driving too". Straight ahead that was so already: the cart
slows down from 2.6 m on and stops. `around.py` adds the rest, inside the safety monitor, for every driver alike. It only takes speed away.

- **What the 3D LiDAR sees counts in curves and on the spot too**: low boxes, table tops, bars, handlebars. Before, only the 2D LiDAR's one plane, 0.30 m up, did.
- **An edge beside the cart** that the 3D LiDAR sees, more than 7 cm under the walk, stops the drive towards it. The walk is followed outward from the wheels, so a legal ramp is
  no edge. The curb sensors look ahead only, and a cart that drifts to a curb at a flat angle puts a wheel over before they see it.
- **A memory.** What stood still for a second stays known when it drops out of view, for the next 12 m of driving: up to 6 m off if it crosses the 2D LiDAR's plane, low things and
  edges up to 2.6 m off. So the cart does not back or swing into what it has passed or driven up to. It needs `/odom`; when the wheels' count jumps or starts anew, what is remembered comes along.
  People who walk by leave none. A look at the empty place ends it, but the 3D LiDAR's look only within 1.2 m: farther off it misses edges and low things, and "not found" is not "gone".
- **The ultrasonic sensors behind**, once they are on the cart ([`near`](../cart_sensors/docs/near-sensors.md)): an echo that two of three sounds agree on stops the way back. No echo is no
  promise. If one says nothing, or the same number while the cart rolls, or has heard nothing since it was switched on, nobody looks behind: it backs at 0.2 m/s at most.
- **Slower first.** The cart gets only the speed from which it can still stop in the way that is left, with 60 % of the braking of a real stop; under 15 % of what was asked is a stop.
- **There is a way out.** A stop holds only for the way that was refused; every other way stays open. If what the cart remembers is gone in truth: turn a little, so that
  a LiDAR sees the place, or let go of everything, then press the pad's inch button and hold it for 3 s with the stick in the middle, right there. A thumb that never left the button says nothing. That empties the memory within 35 cm of what stopped it, never an edge, and the cart goes on at
  0.15 m/s for half a metre. **The keyboard has no such button**: drive forward and look again, or take the pad.

`round=` in `/perception/safety` is the share of the speed that is left and why (`thing`, `edge`, `echo`, with `-remembered`); `behind=` says `heard` or `nobody-looks`. The words are
`too-close-to-turn`, `too-close-behind` and `drop-off`. The parameter `watch_around` of the node, set to false, gives the old behaviour back.

**Not seen, whoever drives:** glass; anything under 8 cm; whatever stood behind the cart from the start and whoever steps in there, as long as the ultrasonic sensors are not fitted; low things of 15 cm or less
and edges that it saw from more than 1.5 to 2 m only; an edge behind that the cart has not passed. While a person creeps the cart home without a LiDAR the memory is off, and that person is the lookout. How well it
works, in simulation only: [the report](../docs/reports/2026-12-31-never-onto-things/README.md).

## People walking in from the side

The monitor follows what moves in `/scan` with the tracker of `lidar_obstacles` (`core.Tracker`; run here again,
because the obstacle message carries no speeds and may stop coming). If someone and the cart, both going on as they
do, would come within 12 cm in the next 1.8 s (`look_ahead`, `side_margin`), the cart stops: `walking-in`. It can only
add a stop. **It needs `/odom`, from the wheel program in [`cart_base`](../cart_base/README.md)**; without it the status says `predict=off odom=never-heard` and only the
corridor ahead counts. Not foreseen: someone who starts, turns or steps out from behind something within about half a
second, and things that stand still beside a curve.

Changed topics: `/perception/drop_left` and `/perception/drop_right` (Bool) are new and are what the monitor reads.
`/perception/drop_ahead` is now also true while a side is silent or calibrating. `/perception/curb` can say
`calibrating` and `silent`. `/perception/clear_3d` is no longer sent for an empty cloud. Do not run
`tools/wasd_teleop.py --raw` beside the monitor: both would write to `/cmd_vel`. On the real cart `--raw` moves nothing without `hand_drive` or `remote_stop:=true`.

**What the RoboClaw driver must do** (`cart_base` does it since 30 Dec 2026, tried with a pretend controller only). If the monitor, the Pi or the USB cable dies,
nobody is left to send zero, so the motors must stop by themselves:

1. Set the RoboClaw's own timeout at start (`SetTimeout`, command 14, steps of 0.1 s) to 0.2 to 0.3 s, read it back,
   and refuse to start if it differs. Test that polling the encoders does not keep the timeout from firing.
2. Run its own 20 Hz timer on the steady clock: no `/cmd_vel` for 0.3 s means zero to both motors.
3. Keep sending stop after read errors; never drop a stop command because the link is marked down.
4. Publish `/odom` from the encoders.

Not used: `core.WheelFault` (one per wheel) compares them with the
speed the motor driver is really asking of that wheel, and latches a stop after 0.2 s outside its band, until a person resets it. It is tested
but **not wired in**. `cart_base`'s own `WheelWatch` looks for dead motors and encoders instead.
Do not feed it the monitor's `/cmd_vel`: when a motor is at its limit the driver slows both wheels to keep the curve, and
in simulation that stopped 27 of 60 healthy trips; against the driver's own target, none. It cannot see a dead wheel
below 0.15 m/s, which is all of turning on the spot at 0.4 rad/s (about 0.10 m/s a wheel).

```bash
python -m pytest cart_perception/test                       # logic tests, no ROS needed
ros2 launch cart_perception perception.launch.py            # on the real cart, or with a sim launch at gazebo-final
```

At the tag `gazebo-final` (history): `ros2 launch cart_bringup campus.launch.py` (campus, people, route and
perception), `python tests/campus_perception_eval.py --lighting day` (score against ground truth, simulation
only) and `python tests/curb_eval.py` (ToF curb detection on the test track).

Known limits (MVP): the 3D LiDAR sees nothing small under 8 cm (`h_min`); 10 cm would mean fewer stops for nothing with
a noisy sensor but lose 8 to 9.5 cm high bricks, shoes and hands, so it stays at 8 until the real noise is measured;
2D LiDAR only sees what crosses its plane at 30 cm (low curbs, tables and
overhangs are invisible to it); no classification without a camera detector; tracks live in the drifting
wheel-odometry frame; no stereo depth yet; the RF-DETR path is untested.
