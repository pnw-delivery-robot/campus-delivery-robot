# Driving the cart by hand

For moving the cart yourself: back to the lab, through doors, round tight corners. A person walks beside the cart
at all times, also when it drives itself, so the controller only has to work from right next to it.

**Nothing here has been tried with a real pad, a real radio or the real cart.** The rules are tested in code with a
faked pad (26 Dec 2026). The red E-stop on the mast cuts motor power and is the only real stop; a pad, a keyboard and a
laptop button are not.

## Before you drive

- **The [weather card](reports/2026-12-24-whole-cart-check/details/weather_card.md) says yes:** 0 to 26 °C, dry, no wet leaves or ice on ramps, daylight.
- **Wipe** both lidars and the two curb sensors behind the bumper with a soft dry cloth.
- **It can tip over.** Keep half a metre from any drop higher than 8 cm. Cross a kerb only at a ramp, straight on. **Never drive backwards near an edge:** in simulation it goes over
  off a 10 cm one. Nobody leans on it, sits or rides on it.
- **Where to walk:** one person, behind on the left, beside the mast with the red button, never ahead of the wheels. **Backwards: beside it, never behind,** it stops for nobody there. Everyone else stays 1.5 m away.
- **On a ramp somebody stays with it,** and the black button, "brakes off", is never pressed there: it lets the cart roll.
- Battery: 75 minutes switched on at worst, then [charge it](reports/2026-12-24-whole-cart-check/details/wiring.md#11-charging-and-the-hand-controller) (a sum).
- In a van: stand it on its wheels, brakes locked, two straps over the lower side rails, never over the bucket or the mast.

### Switch it on, and start again after a stop

**On level ground.** With one relay stuck the brakes may open for half a second when green is pressed, up to 2.5 if the motor board does not answer. On a ramp a second person holds the lower frame from uphill first.

1. Main switch on, on the panel at the right side.
2. Twist the **red** button on the mast until it springs out.
3. On the cart's computer: the two programs under [Drive](#drive), and `ros2 launch cart_base wheels.launch.py drive:=true sign:="[1, -1]"`. Without that last one the white lamp never comes.
4. Wait until the **white** lamp stays on. The cart tests its stop circuit first, 5 to 20 seconds, and after switching on its computer has to start before that. If it doesn't come, the start test has found a fault, and the program says which: don't drive. Once a person
   has looked and mended it: `ros2 service call /wheels/reset std_srvs/srv/Trigger`.
5. Press the **green** button. The amber lamp (brakes off) and the red one (motors live) come on. Wait 2 seconds, then drive. The first time on a new computer the brakes must pass one test before (`ros2 service call /wheels/test_brakes std_srvs/srv/Trigger`, hands off, 1 m free in front).

**To push it by hand,** two people, level ground, motors stopped: red button **in,** main switch on. One holds the black "brakes off" button, the other pushes **slowly at the lower frame,** not at the bucket: the motors drag, and a push of
40 N at the rim lifts the casters. Never hold black with the red button out: the start test takes it for a stuck button. With an empty battery that does not work; [how to move it then](reports/2026-12-24-cad-sensor-mounts/build.md).
Before hands go into the box: red button in, **amber lamp off,** main switch off.

## Before the remote stop is there

The remote stop is only a drawing. Until it is built and tried, **the cart does not drive itself** (Jih, 30 Dec 2026, [D-036](../log/DECISIONS.md)): it would go on when the gamepad is
lost. A person may drive it by hand before that, because then a lost gamepad stops it, in simulation within 0.3 m. Three conditions:

1. **First on blocks, all wheels 1 to 3 cm in the air** (higher, and the curb sensors never find the ground and nothing turns): hold the stick, then take the pad's radio away (pull its battery, or wrap it in foil). The real wheels have to stop. Not before that on the ground.
2. **On the ground only with the gamepad.** The keyboard's guard against late key presses was only tried with a pretend laptop ([below](#keys-that-come-late)).
3. **A marked bridge stands in for the remote stop's contact**, because without it the motors get no power. While it is in, nobody presses Start or R, and nobody starts the wheels
   with `remote_stop:=true`: without those words they obey only a person ([how](../cart_base/README.md#without-the-remote-stop-only-a-person-drives)), but they believe them. It comes out when the remote stop goes in.

## One controller only

The pad is Jih's Flydigi Vader 5 Pro. The cart listens to **one** pad, and a new pad moves nothing until a person has
checked it. Two things must be true (`cart_bringup/config/gamepad.yaml`; the tool below writes them):

- the pad's name, connection and mode are the ones that were checked (`pad_name`, `pad_id`), letter for letter;
- its buttons were checked by pressing them (`pad_checked: true`).

Otherwise the pad cannot move the cart and cannot stop autonomy either. The keyboard still works. `/drive/pad` (and the
program's own output) says why in a sentence, and which pads the cart sees.

### Check the pad: once per pad and per way of connecting, about two minutes

1. Put the cart on blocks, **all wheels off the ground**.
2. Connect the pad to the cart's computer the way you will drive: Bluetooth, dongle or cable.
3. On that computer, in the repo: `python3 tools/check_pad.py`
4. Do what it asks: press LB, RB, A, X, Start, push the left stick up, then left, press LB again. It writes the settings
   itself. If you stop halfway, nothing changes.
5. `colcon build --packages-select cart_bringup`, start the cart again and try every button, still on blocks.

It needs no ROS and also runs on a Linux laptop, but the last check must be on the cart's computer: another computer may give
the pad another name. `--list` only shows the pads.

**A friend has the same model?** With two of them connected no pad drives, and `/drive/pad` says so. But if **only the friend's** is
connected, the cart takes it for yours: same name, same numbers. Over Bluetooth run
`tools/check_pad.py --only-this-one`: it also remembers your pad's own address, and the friend's pad is then refused. If the
friend's was connected first, switch it off, then yours off and on. A dongle or cable usually has no such address.
The address is written into `gamepad.yaml`; leave it out of a commit.

Why not leave this to `joy_node`: it can pick a pad by name, takes the first one with that name (`handleJoyDeviceAdded` in
`joy.cpp`), and with no name takes the first pad of all. And `/joy` does not say which pad it came from. So `hand_drive` looks
in Linux itself at which pad `joy_node` has open.

### The Vader 5 Pro on Linux (read on the internet 26 Dec 2026; none of it checked on the real pad)

| Way | What is known | For the cart |
| --- | --- | --- |
| 2.4 GHz dongle | USB device `37d7:2401` [1][2]. Linux's `xpad` driver takes Flydigi pads from **6.17** on, not in 6.16 or 6.8 [3]. It has no line for this model, so the name is probably "Generic X-Box pad". Users say all sticks and buttons work [2] | Ubuntu 24.04 on the Pi came with 6.8 (`uname -r` tells): there the pad would not show up at all. Way out: tell `xpad` the number, below [4] |
| USB cable | sold as wired too [5]; its USB number and name over a cable: not found | probably the same as the dongle; the tool will tell |
| Bluetooth | switch on the back in the middle, hold logo + select + start for 5 s until the light blinks fast [6]; it shows up as "FLYDIGI Vader 5 Pro" [5]. Name, numbers and driver on Linux: not found | try it; the tool will tell |
| Modes | a reviewer lists "no DInput" [7]; there is a Switch mode [6]. What Linux sees in each: not found | use the PC mode (XInput). Another mode or connection needs a new check |
| Sleep | the sleep time can be set in the maker's program [7]; the default: not found. When the pad slept in its dock, the dongle vanished from USB [2] | a pad that vanishes stops the cart within 0.25 s. After waking: let go, press again |

A separate Linux driver for this pad was proposed in September 2026 [8]; not in Linux when last seen. It would change the name and the button numbers: then
the cart refuses the pad until it is checked again. The same for the community drivers that pretend to be an Xbox pad [1].

If the dongle shows in `lsusb` but `tools/check_pad.py --list` is empty, on the cart's computer (users' recipe [4], not tried by us):

```
sudo modprobe xpad
echo 37d7 2401 | sudo tee /sys/bus/usb/drivers/xpad/new_id     # gone after a restart; [4] has a rule that keeps it
```

A dongle is a radio, not a cable: leave `pad_link` alone, so the frozen-pad stop stays on.

[1] github.com/BANANASJIM/flydigi-vader5 · [2] github.com/AlexandreFournier/xpad-flydigi/issues/1 · [3] Linux source, `drivers/input/joystick/xpad.c`,
tags v6.8, v6.16, v6.17 · [4] github.com/paroj/xpad/issues/352 · [5] manuals.plus/asin/B0FXDT6QC4 · [6] ifixit.com/Wiki/Flydigi_Vader_5_Pro_bluetooth_not_connecting ·
[7] hlplanet.com/flydigi-vader-5-pro-review · [8] ratatoskr.run/linux-input/2026/09/17556741/t

## Can we use Bluetooth?

Yes. The Raspberry Pi 5 has Bluetooth 5.0 built in, and a game pad two metres away is well inside its range.
But a Bluetooth pad that dies with the stick held is the dangerous case, and the old set-up did not handle it:

- When the battery dies or the pad goes out of range, Linux keeps the last stick position. `joy_node` repeated
  it 20 times a second with a fresh time stamp, so the cart kept driving until the radio gave the link up:
  20 s by the Bluetooth default for older pads, about 0.4 to 2 s for Bluetooth LE pads. 20 s at walking pace is 8 m.
- When the pad then disappeared, the cart went back to autonomy half a second later, without anyone asking.
- When the link came back with the stick still held, the cart drove again by itself.

All three are fixed in code (`hand_drive`, below). The price over Bluetooth: Linux cannot tell a dead pad from a
thumb held perfectly still, so **if nothing on the pad changes for 0.3 s while the cart moves, it stops**. Whether
a normal thumb trips this is **not known**: we found no measurement of how much a held stick wobbles. A DualSense stick
has only 256 steps, and Linux hides the smallest wobbles of some other pads (its `fuzz` filter), so a steady hand may
well read constant for 0.3 s. A stick pushed hard against its end stop surely does, so full speed cannot be held. Keep the stick a little
short of the end, or use a USB cable, where this rule is off because pulling the cable removes the pad at once.

## Other pads and their cost (nothing to buy; prices are rough US list prices, not checked on the day)

| Way | Cost | Works on Ubuntu 24.04 | Stops how fast when it fails | Notes |
| --- | --- | --- | --- | --- |
| **Any pad on a 3 m USB-C cable** (recommended first) | cable about $10; a pad someone owns | yes, no set-up (`xpad`, `hid-playstation` are in the kernel) | pad gone at once; cart told to stop within 0.25 s | no battery, no pairing, no radio; the cable is a trip hazard |
| DualSense (PS5) over Bluetooth | about $75 | yes, driver in the kernel | 0.35 s by the frozen-pad rule | also has a motion sensor that could serve as a true heartbeat later |
| Xbox Wireless Controller over Bluetooth | about $65 | needs the `xpadneo` driver built on the Pi, again after kernel updates | 0.35 s by the frozen-pad rule | known pairing and reconnect trouble on some adapters |
| 8BitDo pad (Bluetooth or its own 2.4 GHz USB dongle) | about $30 to $50 | depends on the pad's mode | Bluetooth: as above; dongle: not known, must be tested | cheapest; the dongle may stay "present" when the pad is off |
| Laptop keyboard over the Pi's own Wi-Fi | $0 | yes (`tools/wasd_teleop.py` on the Pi, through `ssh`) | told to stop 0.45 s after the last key came in; no key older than 0.5 s counts, so at worst about 0.9 s after the press | lost Wi-Fi means silence, and silence stops the cart. The laptop's terminal has to answer in time ([below](#keys-that-come-late)); not inside tmux, screen or mosh; no feel for speed |

Campus Wi-Fi is not a good link between laptop and cart: such networks often keep devices from talking to each
other, and we have not asked. Use the Pi's own hotspot on 5 GHz (the Pi's one radio chip does Wi-Fi and Bluetooth,
and both crowd 2.4 GHz).

### Keys that come late

A key press carries no time. Over slow Wi-Fi one that was let go long ago still arrives, and until 31 Dec 2026 it drove the cart: 1.8 s longer in a test with a pretend link 1.5 s late. Now
`tools/wasd_teleop.py` asks the laptop's terminal "are you there?" ten times a second. The answer comes back in line behind the keys, so a key that follows it can't be older than the
question. No answer for 0.5 s: the cart is told to stop, and every key but Space and X is thrown away. It drives again by itself once the answers come in time and all keys were let go for 0.4 s.

A round trip of 0.25 s or more is too slow to drive with: it keeps stopping. **What it can't see:** a key that sticks; a keyboard paired with the Pi over Bluetooth, where Linux may go on repeating a held key
after the link is gone (read, not tried); a program between the laptop and the cart that answers for the laptop, other than tmux, screen and mosh. Tried with a pretend laptop only.

## Pair it (Bluetooth), once

```
bluetoothctl
  scan on                      # put the pad in pairing mode: its light blinks fast
  pair  AA:BB:CC:DD:EE:FF      # the pad's address from the scan
  trust AA:BB:CC:DD:EE:FF      # so it reconnects by itself when you press its button
  connect AA:BB:CC:DD:EE:FF    # the pad's light goes steady
```

Then run `tools/check_pad.py` (above). It finds the right numbers for any pad: on a DualSense, for example, Options is 9, and
the 7 of an Xbox pad's Start is its R2 trigger (Linux 6.8 driver source).

`pad_link:=usb` turns the frozen-pad rule off. Use it only for a cable, never for a wireless dongle, and first remove the pad
from Bluetooth (`bluetoothctl remove AA:BB:CC:DD:EE:FF`): a paired pad can reconnect by radio when the cable comes out.

## Drive

```
ros2 launch cart_perception perception.launch.py              # sensors and the safety monitor
ros2 launch cart_bringup control.launch.py gamepad:=true      # add pad_link:=usb for a pad on a cable
```

| Do this | The cart |
| --- | --- |
| let go of everything for 0.3 s, then hold **LB / L1** and push the left stick | drives at walking pace (0.4 m/s) |
| hold **LB + RB** (L1 + R1) | up to full speed (0.6 m/s) |
| hold **A / Cross** instead | inches: 0.3 m/s at most, and it stops closer to things (next section) |
| hold **X / Square** | creeps: 0.2 m/s at most, and **only while a LiDAR is silent**. You are the lookout ([below](#the-lidar-is-dead-creep-home)) |
| let go | stops and **stays stopped**. Autonomy does not take over |
| press **Start** (Menu / Options) with nothing held | go again: autonomy may drive (also: `R` in the keyboard tool, or `/drive/resume`). On the real cart only with the remote stop in; without it the wheels stay still and `/drive/mode` says `hold:asked`: let go of everything for 0.3 s before you drive on. With it, the first press tests the brakes for about 15 s, hands off, and the next one drives ([how](../cart_base/README.md#the-brake-test-before-a-trip)) |

Holding a dead-man button always takes the cart from autonomy (a pad that was not let go first only stops it). The cart also starts stopped, with autonomy locked out.

The speeds are in `params/cart.yaml` and nowhere else: full speed is `drivetrain.max_speed`, walking pace that divided by 1.5, inching
`drivetrain.inch_speed`, creeping `drivetrain.creep_speed`. On the keyboard W is walking pace and Shift + W full speed. By itself the cart is to drive 0.55 m/s (`service_speed`).

## When the cart stops by itself: does it need Start?

| Why it stopped | Goes on by itself? |
| --- | --- |
| something or someone in front, a drop-off, someone walking in | **yes**, about a second after the way is free, as before |
| a sensor it needs went silent and came back (or the safety monitor itself did) | **no**: autonomy waits until you press **Start** on the pad, or `R` once on the keyboard |

The press only ends the waiting:

- pressed before the sensor is back: does not count, press again;
- held down: does not count, let go and press again (for `R`: wait a second, then press once);
- the cart still does not move while a sensor is silent or something is in front. The safety monitor decides that, not the button.
  If you press while someone stands in front, the cart goes by itself about a second after they step aside;
- driving by hand needs no Start.

**While a needed sensor is silent you cannot drive by hand as usual either.** The safety monitor holds the cart still whoever drives.
There is one exception, for a dead LiDAR: the next section.

`/drive/mode` says `hold:sensor-silent` while it is silent and `hold:press-start` once it is back.

## The LiDAR is dead: creep home

Jih's choice (26 Dec 2026): with a silent LiDAR a person may bring the cart home slowly by hand, instead of pushing it with its brakes shut.

1. The cart has stopped. Let go of everything for 0.3 s.
2. Look around the cart, **behind it too**. Hold **X / Square** and push the left stick a little.
3. Let go to stop.

**You are the lookout.** With the LiDAR dead the cart may not stop for someone you did not notice. Walk where you see its whole way, and
keep the E-stop in reach.

| | While creeping |
| --- | --- |
| speed | 0.2 m/s at most, forward and back; turning 0.3 rad/s at most |
| still stops it | a drop-off; a thing or a person that the *other* LiDAR sees within 0.25 m ahead; whatever half a scan of the dying 2D LiDAR shows, until you let go of X; your letting go; a pad that dies |
| does not stop it any more | with the flat (2D) LiDAR dead: things beside the cart when it turns, and people walking in from the side. With the 3D one dead: things above or below the flat LiDAR's height. With both dead: **nothing but a drop-off** |
| not allowed at all | when a curb sensor, the wheel sensors (once they exist) or the clock is silent too; for the autopilot; from the keyboard |
| ends by itself | when the LiDAR is back, or the other one goes silent too. Then let go of X; drive as usual, or press X again |
| goes on by itself | about a second after a thing in front, or a drop-off, is gone, if you still hold X |

A LiDAR that comes and goes (a loose plug) ends it each time: let go of X and press again. A covered LiDAR (a bag, mud) sees nothing useful:
take the cover off instead of creeping. A cover close to the 2D LiDAR can also keep the cart from creeping forward, as if a thing stood there.
If the pad was checked before this button existed, run `tools/check_pad.py` again; until then X does nothing. Every use is in the log (`docs/cart-log.md`).

Tested in code only (`cart_perception/test/test_creep.py`) and with the real programs under ROS 2 on a cloud computer; never on the cart.

## What if

| What happens | What the cart does | What you do |
| --- | --- | --- |
| pad battery dies, pad out of range, pad falls asleep | stops; stays stopped; autonomy locked out | reconnect, let go of everything, press the dead-man again |
| the link comes back while you still hold the stick | nothing | let go, press again |
| you push the stick to its end stop (Bluetooth) | stops after 0.3 s | let go, press again, hold the stick a little short of the end |
| cable pulled out | stops | plug in, let go, press again |
| pad battery dies or the pad goes away **while the cart drives itself** | it drives on: the pad was not driving | connect it again, or press the **E-stop** |
| you steer towards something close | slows down, then stops: that turn is refused (`too-close-to-turn`) | stick straight or the other way |
| you back towards something the cart has passed, or that the sensors behind hear | slows down, then stops (`too-close-behind`) | drive forward. If nothing stands there: let go of everything, press the inch button (A / Cross) and hold it 3 s without the stick, then pull back again; it goes on at 0.15 m/s for half a metre |
| you drift towards a curb beside the cart | stops with a gap (`drop-off`) | steer away, or straight back |
| the hand-drive program crashes | a hand-driven cart is told to stop after 0.3 s; autonomy is shut out after 0.5 s. The keyboard still works in a simulator; on the real cart the wheels need `hand_drive`'s word, so nobody drives ([`cart_base`](../cart_base/README.md#without-the-remote-stop-only-a-person-drives)) | restart the launch file |
| after a crash and a restart nobody can drive, and `/drive/mode` says nothing | seen when programs were killed hard in the cloud: the new one hung at its start. The cart stays stopped | restart the computer |
| the safety monitor crashes | the wheel program (`cart_base/`) stops the wheels when it has heard no command for 0.3 s. Tried with a pretend motor board only | **press the E-stop** |
| you drive with the laptop's keys and the Wi-Fi is slow | it is told to stop when the laptop has not answered for 0.5 s, and late keys are thrown away ([how](#keys-that-come-late)) | let go of the keys; it drives again once the answers come in time. On the ground use the gamepad |
| another pad is switched on or plugged in | nothing: it is ignored | |
| the pad was put in another mode or connected another way | it cannot drive | `tools/check_pad.py` again |
| the launch file runs twice, so two programs read pads | no pad drives | stop one of them |
| someone holds a key on the keyboard tool while you let go of the pad | the cart follows the keyboard half a second later | one person drives at a time |
| a LiDAR dies | stops, whoever drives | hold **X / Square** to creep it home; you are the lookout |
| the cart will not move near a wall or a door | the safety monitor sees it in the way | hold A / Cross to inch |
| anything else goes wrong | | **press the E-stop** |

Lights: the pad's own light says whether it is connected (blinking: searching; steady: connected). The cart has no
lamp that says who is driving yet; `/drive/mode` says it in words (`hand:walk`, `hold:pad-lost`, `auto`).

## Time and distance to stop (simulation only)

Link lost with the stick held, the radio not noticing. Worst of 10 runs each, from the moment the link dies.
The braking is a number from `params/cart.yaml` that nobody has tested on the motors; the second row is the slower
braking the safety monitor assumes. No delay in the motor driver is counted: the driver is not connected yet.

| | 0.3 m/s (inch) | 0.4 m/s (walk) | 0.6 m/s (full) |
| --- | --- | --- | --- |
| cart told to stop after | 0.34 s | 0.34 s | 0.34 s |
| standing after, braking 2.2 m/s² | 0.47 s, 0.12 m | 0.52 s, 0.17 m | 0.61 s, 0.27 m |
| standing after, braking 0.8 m/s² | 0.71 s, 0.15 m | 0.83 s, 0.23 m | 1.08 s, 0.42 m |
| before this change (radio gives up after 20 s) | 20 s, 6 m | 20 s, 8 m | 20 s, 12 m |

By adding up the limits the worst case is 0.35 s (0.3 s rule + one 0.05 s step), plus the computer's own delays.

A pad that disappears (cable pulled, switched off, radio notices): told to stop within 0.25 s.

## Indoors: inching past walls and through doors

The cart is 0.55 m wide over the tyres and 0.76 m long. Outdoors the safety monitor keeps a corridor of the cart's
width plus 15 cm each side (0.85 m) clear, and stops 0.8 m before anything in it. So it cannot pass a door: a
0.80 m door's frame is inside the corridor, and a 0.90 m door only fits if the cart is within 2 cm of the middle.
It also cannot drive towards a wall that is closer than 0.8 m, which is most of a lab.

While you hold the inch button, and only then:

| | Outdoors | Inching |
| --- | --- | --- |
| top speed | 0.6 m/s | 0.3 m/s |
| corridor kept clear | cart + 15 cm each side | cart + 5 cm each side |
| stops this far before a thing in the corridor | 0.8 m or more | 0.25 to 0.30 m |
| slows down from | 2.6 m at a crawl, about 3 m at full speed | 1.6 m |
| 0.80 m door | stops | passes if within 7 cm of the middle |
| 0.90 m door | within 2 cm of the middle | within 12 cm of the middle |

What stays: it stops for anything and anyone in that narrower corridor, for a drop (stairs, a loading dock), for a
person walking in (once wheel odometry exists) and when a sensor goes silent. What you give up, honestly: it comes
within 0.25 m of a person ahead before it stops, and it passes someone standing 5 cm beside its path where outdoors
it wants 15 cm. Autonomy never gets the short distances.

**No lidar looks behind the cart, inching or not.** Backwards it goes at up to 0.3 m/s. It slows down and stops before what it has just passed and
remembers. It does **not** stop for somebody who steps in behind, or for what stood there when it was switched on: only the two ultrasonic sensors
behind can hear that, and they are not on the cart yet. You look.

**Turning.** Turning on the spot swings the tail 0.57 m round the axle, so the cart needs 1.15 m of free width to turn round. The safety
monitor refuses a turn that would bring the cart within 5 cm of something the 2D LiDAR has seen, inching too. What stands beside or behind the tail
it may never have seen: you watch the tail. In a door this means: **line up before the door, then go straight.** Halfway through,
the frame is so close that most corrections are refused. Let the stick go straight, or back out straight and try again.

Simulation only, a clumsy made-up driver who starts crooked in the opening and keeps correcting, 20 tries for each width:

| Smallest gap allowed when turning | 0.80 m door | 0.85 m door | 0.90 m door |
| --- | --- | --- | --- |
| 5 cm (as it is) | 17 through, 1 touched the frame | 16 through, 0 touched | 15 through, 1 touched |
| 3 cm | 20 through, 4 touched | 17 through, 1 touched | 18 through, 1 touched |
| 1 cm | 19 through, 2 touched | 18 through, 0 touched | 19 through, 1 touched |

The others were still waiting in the door after 25 s. Of 18 tries that began 0.9 m before a door (up to 15 cm off, or crooked), all went through without
one refused turn. So the gap stays at 5 cm: a smaller one is not clearly better, and it is the same number everywhere.

## Laptop view

Why did it stop, afterwards: the cart keeps a log, `docs/cart-log.md`. Live:

Recommended: **Foxglove** in a browser or its app, talking to `foxglove_bridge` on the Pi over the Pi's hotspot. It is
already in our environment, needs one network port, and needs no ROS on the laptop. ROS on a laptop hears nothing of the cart: its programs talk
only inside the Pi, because a laptop on weak Wi-Fi could stop the safety monitor from sending ([why](../cart_perception/cart_perception/messages.py)).

| Show | Topic | Exists today? |
| --- | --- | --- |
| who drives | `/drive/mode` | yes (new) |
| which pad may drive, or why not | `/drive/pad` | yes (new) |
| why it stopped, free distance | `/perception/safety`, `/perception/stop` | yes |
| speed asked and allowed | `/cmd_vel_in`, `/cmd_vel` | yes |
| what the LiDARs see | `/scan`, `/perception/markers`, `/perception/front_3d` | yes, with the sensors |
| camera | `/perception/image_annotated` | only with the Jetson's camera node running |
| real speed, position | `/odom`, a position on the map | **no**: needs the motor driver and localisation |
| battery, motor current, driver faults | | **no**: needs the motor driver node |
| pad battery | | **no**: the Pi's Bluetooth knows it, nothing publishes it |
| stop button | publishes `/drive/hold` | yes (new); resume: `/drive/resume` |

**The laptop's stop button is a convenience, not an E-stop.** It needs the laptop, the browser, Wi-Fi, the bridge,
the Pi and four programs to all be working. It also does not stop someone who keeps holding a key in the keyboard tool. The E-stop needs none of them.

## Must be tried on real hardware before anyone relies on this

1. `tools/check_pad.py` with the real pad, over every connection you want to use; that pairing survives a reboot; reconnect time.
2. Hold the stick, pull the pad's battery (or wrap it in foil): time until the wheels stop. Then set the radio's own
   give-up time short in `/etc/bluetooth/main.conf` (`LinkSupervisionTimeout`, `ConnectionSupervisionTimeout`) and repeat.
3. Does a normal thumb trip the 0.3 s frozen-pad rule on this pad? What does the pad do when its battery dies on the dongle?
4. Range with the Pi inside the frame, next to the motors and battery, and with Wi-Fi busy.
5. Real braking: the times above assume it.
6. Inching through a real door, and beside a real person, at 0.3 m/s.
7. Unplug the 2D LiDAR, then the 3D one, on blocks: the cart stops, X creeps, and a hand in front of the other LiDAR stops it.

Sources: `joy_node` (ros-drivers/joystick_drivers, branch `ros2`, `joy/src/joy.cpp`: repeats the last state while
the device is open; version 3.3.0 for Jazzy picks the first pad whose name matches); `teleop_twist_joy` (`joyCallback`); `twist_mux` (`topic_handle.hpp`: a silent lock counts as
locked); Linux 6.8 `net/bluetooth/hci_core.c` (LE supervision timeout 0x2a = 420 ms) and `drivers/hid/hid-playstation.c`;
BlueZ `src/main.conf`; Bluetooth Core Specification (link supervision timeout default 0x7D00 = 20 s); SDL2
`SDL_hidapi_ps5.c`; xpadneo documentation (atar-axis.github.io/xpadneo); Raspberry Pi 5 launch page (raspberrypi.com).
The rules: `cart_perception/cart_perception/hand.py`, `pads.py`. The tests: `cart_perception/test/test_hand.py`, `test_one_pad.py`,
`test_doors.py`, `test_creep.py`, `test_pads.py`, `tests/teleop_mux_check.py`.
