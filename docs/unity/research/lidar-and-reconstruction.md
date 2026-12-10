> Research note written by Claude agents on 9 to 10 Dec 2026 for the move to Unity (D-018). Paths under `/home/claude/` are the cloud session's working copies of the cited repositories, not files in this repo. Every claim is marked with its source in the text; nothing here was run in Unity. Simulation only.

# LiDAR simulation in Unity 6, and rebuilding the campus from the cart's sensors

Research report, 2026-12-09, for the PNW Hammond campus delivery robot team.
Desk research only: nothing was run in Unity or on hardware, nothing was installed, and no file under
`/home/claude/campus-delivery-robot` was changed (so no `log/` entry exists for this work: add one when the
report is filed). Repositories were cloned read-only under `/home/claude/dl/` to read licences and code; none of
their scripts were run.

## How claims are marked

- **[V]** verified today: I read the page, file or repository named by the source key next to it.
- **[V*]** seen today only as a search-result excerpt of the named page, not the full page. Weaker.
- **[U]** unverified: my estimate, my inference, arithmetic on verified numbers, or knowledge not re-checked today.

Source keys (F = file in our repo, R = repository clone, W = web page) are listed in section 3 with URL or path.

## Short answers

**Part 1.** Write our own LiDAR on `RaycastCommand` and the job system, casting against the mesh colliders, and
send it to Python through a custom ML-Agents `ISensor` (2D LiDAR) and a fixed-size point buffer or raw-bytes side
channel (3D LiDAR). It needs no licence beyond the editor, no GPU feature, and is the only option here that is
certain to run on the Mac. Use UnitySensors (Apache-2.0) as the reference to borrow from, not as a dependency.
Unity Simulation Pro does need Unity Industry (confirmed), and its best LiDAR does not run on macOS. The whole
ray budget for both sensors is about 69,000 rays a second, which is small.

**Part 2.** Build geometry first, pictures second. A LiDAR-inertial map of the route turned into a mesh gives the
simulator better curbs and furniture and is something a simulated LiDAR and the physics can use. Gaussian splats
give the photorealistic camera view but have no surface: every team that simulates robots in splats pairs them
with a separate collision mesh. With one forward 69 degree camera and an unsynchronised LiDAR the cart alone will
give a narrow, forward-only splat; the plan below says what to add.

**One thing to settle before either part:** whether this project may use Unity Personal at all (section 1.7).

---

# Part 1. Simulating the cart's LiDARs in Unity 6

## 1.1 What our files say against the makers' documents

### Slamtec RPLIDAR C1 (`sensors.lidar`)

| Item | Maker | `params/cart.yaml` | Comment |
| --- | --- | --- | --- |
| Range | 0.05 to 12 m on a white target (70 % reflectivity), 0.05 to 6 m on a black one (10 %) [V: W3, W4] | `range_min 0.05`, `range_max 12.0` [V: F1] | The yaml carries only the white-target figure. Dark asphalt, dark clothing and tyres are nearer the 6 m case. `docs/sensors.md` also lists only 12 m [V: F2] |
| Sample rate, scan rate | 5 kHz; 8 to 12 Hz, 10 Hz typical [V: W3, W4] | `rate 10` [V: F1] | Matches. 500 samples a turn at 10 Hz [U: arithmetic] |
| Angular resolution | 0.72 deg typical [V: W4] | 319 samples over 230 deg [V: F1] | Matches (230 / 0.72 = 319) |
| Accuracy, resolution | +/-30 mm (25 C, 10 to 90 % targets), 15 mm [V: W4] | `noise_std 0.01`, marked placeholder [V: F1] | No resolution step in the model |
| Scan direction, frame | clockwise, left-handed frame, angles grow clockwise [V: W4] | not stated | Matters when the Unity model has to produce the same angle order as the real driver |
| Scan plane flatness | 0 to 1.5 deg [V: W4] (the spec page calls it pitch angle [V: W3]) | not modelled | At 12 m, 1.5 deg is 0.31 m up or down [U: arithmetic]. The sensor sits 0.30 m above the ground [V: F1], so a unit tilted down by the full tolerance sees the ground at about 11.5 m [U] |
| Ambient light | 40,000 lux [V: W3, W4] | not modelled | Direct sun is well above this [U]; `docs/sensors.md` already asks for an outdoor test [V: F2] |
| Per-sample output | distance (mm), angle (deg), start flag, checksum; the introduction also mentions reflectivity data [V: W4] | ranges only | Whether a usable per-point intensity comes out of the ROS driver: [U] |
| Wavelength, class | 905 nm typical, Class 1 [V: W4] | n/a | |

### Unitree 4D LiDAR L2 (`sensors.lidar3d`, approved, not bought)

| Item | Maker | `params/cart.yaml` | Comment |
| --- | --- | --- | --- |
| Field of view | 360 x 90 deg standard; 360 x 96 deg only in "negative angle" mode [V: W1, W2]. The SDK's work-mode bit 0 switches between a 180 deg and a 192 deg sweep, and the factory default is 0, the standard one [V: R12] | `elevation_min_deg -6`, described as 360 x 96 [V: F1] | **Differs.** The yaml assumes the wide mode, which has to be switched on. The extra 6 deg also has a shorter maximum range [V: W2] |
| Scanning | fast motor turns a mirror through the vertical sweep, slow motor turns the measuring core through 360 deg [V: W2]; 216 Hz vertical, 5.55 Hz around (adjustable) [V: W1, W2] | `spokes_per_s 216`, `rev_per_s 5.55` [V: F1] | Numbers match; the meaning of a "spoke" does not (section 1.3) |
| Point rate | sampling 128,000 points/s, effective 64,000 points/s [V: W1, W2] | `points_per_s 64000` [V: F1] | Matches |
| Angular resolution | 0.64 deg [V: W2] | not stated | |
| Range | 30 m at 90 %, 15 m at 10 %; blind zone 0.05 m [V: W1, W2] | 0.05 to 15.0, the dark-surface figure on purpose [V: F1] | Fine as a conservative choice |
| Accuracy, resolution | accuracy <= 2.0 cm, range resolution 4.5 mm [V: W1, W2] | `noise_std 0.02`, comment says no accuracy figure was found [V: F1] | The figure exists. If +/-2 cm is a bound, a 2 cm standard deviation is pessimistic [U] |
| Intensity | 8-bit value per point in the packet (0 to 255) [V: R12]; the maker calls it grayscale and it can be switched off [V: W2] | not modelled | |
| IMU | 3-axis accelerometer and gyroscope, sampled at 1 kHz, reported at 500 Hz [V: W2]; packets also carry a quaternion; IMU origin is offset (-7.7, -14.7, 6.7) mm from the point-cloud origin [V: R12] | not modelled | Needed by every LiDAR-inertial method in Part 2 |
| Blind spot, density | points are denser towards the centre of the view; a very small hole straight along the axis [V: W2] | uniform spokes | |
| Timing | each point has a time offset inside its packet; the SDK can push the host clock to the LiDAR (`syncLidarTimeStamp`) or stamp with host time [V: R12] | one cloud per 0.18 s | No hardware trigger or PPS appears in the SDK headers [V: R12]; none found in the manual [V: W2] |
| Size, mass | 75 x 75 x 65 mm, 230 g [V: W1] | same, size marked as assumed [V: F1] | Confirmed, the "assumed" note can go |
| Power | 12 V DC, 10 W at 25 C, up to 13 W with self-heating [V: W2] | `power_w [10, 13]`; `components.yaml` says supply voltage not found [V: F1, F3] | Voltage is 12 V |
| Temperature | -10 to 50 C; self-heating runs in the cold and points only flow once warm [V: W1, W2] | n/a | Hammond winters [U] |
| Driver | maker's ROS 2 package verified by the maker on Ubuntu 20.04 with Foxy only [V: R12]; default cloud is 18 sweeps (about 5,200 points) [V: R12] | n/a | 18 sweeps at 216 Hz is a cloud every 83 ms, 12 Hz [U: arithmetic] |

### Luxonis OAK-D Lite (`sensors.camera`)

Colour camera IMX214, 13 MP (4208 x 3120), rolling shutter, 81 / 69 / 54 deg diagonal / horizontal / vertical
field of view, fixed focus from 50 cm or autofocus depending on the variant bought; stereo pair OV7251, 640 x 480,
global shutter, 86 / 73 / 58 deg [V*: W17]. The yaml's 69 deg horizontal field of view agrees [V: F1]. Units sold
through the Kickstarter have no IMU [V*: W17]: check ours.

## 1.2 Options for the LiDAR in Unity

| Option | Licence | Last activity | Unity 6 | Render pipeline | macOS with Metal |
| --- | --- | --- | --- | --- | --- |
| **Unity Simulation Pro sensors** (`com.unity.simulationpro` 1.0.0-pre.3): physics LiDAR (`Physics.Raycast`), raster LiDAR (GPU depth), ray-traced LiDAR (Vulkan) [V: W6b] | **Needs Unity Industry, confirmed**, plus a Simulation Pro subscription per named seat [V: W6a, W5] | Early access opened 22 Sep 2026 [V: W5] | 6000.3 or later [V: W6a] | Raster LiDAR needs URP or HDRP [V: W6b]; the other two do not depend on it [U] | Ray-traced LiDAR: Windows and Linux only, macOS not supported [V: W6c]. Physics and raster LiDAR: the docs do not say [V: W6b]; their discontinued predecessor listed both for macOS [V*: W9], so probably yes [U] |
| **UnitySensors** (Field Robotics Japan): raycast LiDAR and depth-buffer LiDAR, Velodyne and Livox patterns [V: R1] | Apache-2.0 [V: R1] | Last commit 2026-05-05, package 3.0.0 [V: R1] | Manifest says 2022.3 and the repo project is 2022.3.59f1; the code has a Unity 6 branch for render textures [V: R1]. Not tried on Unity 6 by us [U] | Raycast LiDAR: none. Depth-buffer LiDAR uses a custom shader, and the migration guide covers only the depth and RGBD cameras for URP and HDRP [V: R1] | Raycast LiDAR is PhysX on the CPU, no graphics API involved, so it should run [U]. README says nothing about macOS [V: R1] |
| **AWSIM** (now `autowarefoundation/AWSIM`) | Code Apache-2.0, assets CC BY-NC [V: R5] | Last commit 2026-12-08; moved from TIER IV to the Autoware Foundation on 2026-05-07 [V: R5]. AWSIM Labs carries a "no longer maintained" notice since Jan 2026 [V: R6] | 6000.3.29f1 [V: R5] | HDRP and URP, switchable [V: R5] | **No.** LiDAR is RobotecGPULidar; docs require Ubuntu 22.04 and an NVIDIA RTX card [V: R5] |
| **RobotecGPULidar** (RGL) | Apache-2.0; a UDP raw-packet extension is closed-source [V: R4] | v0.21.0 on 16 Mar 2026, last commit 2026-12-06 [V: R4] | Engine-agnostic C/C++ library; its Unity plugin ships inside AWSIM (`Assets/RGLUnityPlugin`) [V: R5] | Independent of it [U] | **No.** Windows and Linux, CUDA, NVIDIA Turing (RTX 2000) or newer; OptiX 7.2 to build [V: R4] |
| **Unity Robotics Hub era** (ROS-TCP-Connector, URDF-Importer, Nav2 SLAM example, Perception) | Apache-2.0 [V: R7 to R11] | ROS-TCP-Connector 0.7.0 and URDF-Importer 0.5.2 both 2022-02-02; Nav2 SLAM example 2021-10-01; Perception 2024-11-08 [V: R8 to R11]. The Hub README was rewritten on 2026-09-22 around Simulation Pro and calls the old packages unsupported [V: R7] | Not claimed by the old packages [U] | n/a | The connectors are plain C# [U]. The only LiDAR in this family is the laser-scan script of the Nav2 example [U] |
| **Newer, 2025 to 2026** | | | | | |
| Unity `UnifiedRayTracing` API (GPU ray queries with a compute-shader fallback) | Part of `com.unity.render-pipelines.core` [V: W7] | Announced 25 Aug 2025 [V: W7] | 6000.3 and later [V: W7] | SRP Core, so URP or HDRP [U] | Yes, through the compute path: Unity staff wrote "RayTracing on Metal is currently supported with the API, but only through the slower compute-based implementation" [V: W7] |
| gsplat LiDAR rasterisation (Python, not Unity): renders spinning-LiDAR returns from Gaussian splats [V: R23] | Apache-2.0 [V: R23] | Added Mar 2026 [V: R23] | n/a | n/a | CUDA library [V: R23], so no [U] |
| Outsight SHIFT Simulator: a closed product, but evidence that raycast LiDAR on Unity 6 physics with the job system is used in production [V: W14] | closed | 30 Nov 2026 post [V: W14] | Unity 6 [V: W14] | not stated [V: W14] | desktop and browser [V: W14] |
| **Our own, `RaycastCommand` + jobs** | ours; the API is in the engine's physics module [V*: W15] | n/a | yes [V*: W15, docs for 6000.3 to 6000.7] | none | yes [U: CPU physics] |
| **Our own, depth buffer** | ours | n/a | yes [U] | a custom pass per pipeline [U] | yes [U] |

What each is worth to us:

- **Simulation Pro.** If the lab has Unity Industry with Simulation Pro seats, use its physics LiDAR on the Mac and
  its ray-traced LiDAR on the RTX machines, and skip most of stage 1 below. The ray-traced one has motion
  correction, beam divergence and custom beam layouts [V: W6b]. It is a pre-release package [V: W6a]. Its ROS-style
  messages would still need a bridge into ML-Agents observations [U].
- **UnitySensors.** Its raycast LiDAR is 128 lines around exactly the calls we would write:
  build `RaycastCommand`s in a Burst job, `RaycastCommand.ScheduleBatch`, convert hits to points in a second job,
  add Gaussian range noise [V: R1]. Three things do not fit us as they are: it updates from a coroutine on rendered
  frames (`Time.deltaTime`), not on physics steps; all rays of one update leave from one pose; and intensity is
  only `maxIntensity * minRange^2 / d^2`, with no surface term [V: R1]. Its scan pattern is a stored list of
  directions that is walked cyclically, with Livox and Velodyne patterns shipped and none for Unitree [V: R1]. Its
  depth-buffer LiDAR places cameras around the vertical axis and sizes their vertical field of view from the
  pattern's largest elevation [V: R1], which cannot represent a hemisphere that reaches the pole [U].
- **RGL and AWSIM.** The strongest open GPU LiDAR (custom ray patterns, Gaussian noise, intensity from textures,
  distortion from sensor velocity [V: R4]), but NVIDIA only. Relevant later, on the RTX PCs, if we ever need
  millions of rays a second.
- **Robotics Hub packages.** Nothing to use for LiDAR. ML-Agents replaces the ROS connector in our setup.

## 1.3 What a faithful model of each sensor needs

### Scan pattern

**C1.** One ray every 0.72 deg, clockwise, 500 per turn at 10 Hz, 200 microseconds apart [U: arithmetic on W4].
Keep the 230 deg mask from `cart.yaml` by casting all 500 and letting the cart's own colliders block the rear
ones, or by masking: the first is more honest because it also reproduces partial occlusion [U]. Add the scan-plane
tilt (0 to 1.5 deg) as a per-unit constant drawn once per episode [U].

**L2.** The maker's SDK shows exactly how a packet becomes points [V: R12, `unitree_lidar_utilities.h`]:

```
one packet = one sweep of the fast mirror, up to 300 samples (range uint16 in mm, intensity uint8)
r      = range_scale * (raw_mm + range_bias)
alpha  = angle_min + alpha_bias + j * angle_increment              (mirror angle, sample j)
theta  = com_horizontal_angle_start + theta_bias + j * com_horizontal_angle_step   (slow rotation)
A = (-cos(beta)*sin(xi) + sin(beta)*cos(xi)*sin(alpha)) * r + b_axis_dist
B =  cos(alpha)*cos(xi) * r
C = ( sin(beta)*sin(xi) + cos(beta)*cos(xi)*sin(alpha)) * r
x = cos(theta)*A - sin(theta)*B ;  y = sin(theta)*A + cos(theta)*B ;  z = C + a_axis_dist
t = j * time_increment
```

`beta`, `xi`, the two axis distances and the biases are calibration values sent in every packet [V: R12]; their
size is unknown until we own a unit [U]. What follows from this and the manual:

- A sweep runs from one horizon, through the unit's axis, to the opposite horizon: 180 deg, or 192 deg in wide
  mode [V: W2, R12]. The SDK's sample output has z starting at 0 and rising by about 0.6 deg per sample, 289
  points per sweep, 7.7 microseconds apart [V: R12 README; the reading is mine].
- At 0.64 deg per sample that is 281 samples per sweep in standard mode and 300 in wide mode, which is the packet's
  capacity [U: arithmetic on W2, R12]. Times 216 sweeps a second: 60,750 and 64,800 points a second, either side
  of the maker's 64,000 [U].
- 216 / 5.55 = 38.9 sweeps per turn. Each sweep covers two opposite azimuths, so the hemisphere is covered once
  every half turn (0.09 s) by about 39 spokes 9.25 deg apart, and the next half turn lands between them [U]. The
  ratio is not a whole number and the motors are not described as locked, so the pattern creeps: that is the
  "non-repetitive" in the maker's text [U]. The driver's default cloud of 18 sweeps is close to one half turn [U].
- All spokes meet at the axis, so density is highest there and falls towards the rim, as the manual says [V: W2].
  Our mount points the axis forward and 15 deg down [V: F1], which puts the dense region where the cart is going.

**Our Gazebo model (finalized at `gazebo-final`; built from `spokes_per_s`, `rev_per_s` and `points_per_s` in
`params/cart.yaml`, which still hold these numbers) differs from this.** It has 38 spokes a turn, each with 296 points from the axis to the rim,
identical every turn [V: F4]. The real unit has about 78 half-sweeps a turn with about 145 points each [U: from
the above]. Points per turn are the same; azimuth gaps are half as wide and points along a spoke half as dense.
The mount study counted returns on test shapes with the 38-spoke pattern [V: F4], so its counts will change. This
is a reading of the SDK, not a measurement: confirm it with the first recording from a real unit.

In Unity, generate the pattern from the two angles advancing in time (not from a stored list), so it never
repeats and the per-point time comes for free [U].

### Range noise and resolution

- C1: quantise to 15 mm; Gaussian noise with a standard deviation near 10 mm if +/-30 mm is read as three sigma
  [U]; keep `noise_std` a parameter and replace it from a wall test.
- L2: quantise to 4.5 mm (the packet is in whole millimetres [V: R12]); standard deviation between 7 and 20 mm
  until measured [U].
- Both: a per-unit range bias drawn per episode, since accuracy figures include bias [U].

### Dropouts

No return when: the range exceeds a limit that depends on surface reflectivity (C1: 6 m at 10 %, 12 m at 70 %;
L2: 15 m at 10 %, 30 m at 90 % [V: W3, W1]); the surface is glass or polished metal away from normal incidence
[U]; the incidence angle is very shallow [U]; strong sunlight raises the noise floor, the C1 first (40 klux
against the L2's 100 klux [V: W3, W1]) [U]. A workable model: per-collider reflectivity from a small table keyed
by material, range limit interpolated between the maker's two points, a random dropout probability that rises
near the limit and with incidence angle, and a "sun" multiplier per lighting preset [U]. ML-Agents rejects NaN
and infinite observations [V: R2, `rpc_utils.py`], so encode "no return" as range 0 with intensity 0, which is
also what the L2 packet does (the SDK skips samples with range below 1) [V: R12].

### Rolling scan while the cart moves

At 0.85 m/s (the speed used in our earlier report [V: F4]) the cart travels 8.5 cm during one C1 turn and 7.5 cm
during one L2 half turn; at a yaw rate of 1 rad/s a C1 scan is skewed by 5.7 deg from first ray to last [U:
arithmetic]. A real driver hands over that skewed scan, and LiDAR-inertial software expects per-point times to
undo it. So: give every ray an emission time inside the physics step, interpolate the sensor pose between the
previous and current step for that time, and cast from there [U]. Unity's discontinued Simulation package
described the same pose interpolation for its LiDAR [V*: W9]; RGL offers a simpler velocity-only distortion
[V: R4]; UnitySensors does not do it [V: R1]. At a 50 Hz physics step this means 100 C1 rays and about 1,280 L2
rays (4.3 sweeps) per step [U: arithmetic]. Moving people are sampled at the end-of-step pose; at walking speed
that error is under 3 cm per step [U].

### Intensity

Return strength proportional to reflectivity times the cosine of the incidence angle, divided by range squared,
scaled to 0 to 255 and clipped [U: standard model]. `RaycastHit` gives the normal and the collider, which is
enough for the table lookup [U]. Whether the real units apply their own range compensation is unknown until we
have one [U]. Until then treat simulated intensity as a placeholder and do not train anything on it.

## 1.4 Cost

Rays needed in real time: C1 5,000/s, L2 64,000/s (only the half of each mirror turn that looks outward needs
casting), the two ToF sensors 950/s (2 x 19 rays x 25 Hz [V: F1]): about **70,000 rays a second** [U: arithmetic].
Training faster than real time multiplies it: 20 x real time is 1.4 million rays a second [U].

Published numbers:

- I found **no published rays-per-second figure for Unity's `RaycastCommand`, on any Mac or otherwise** [V: searched
  today, nothing found]. Unity's manual only says batching raycasts through the job system is much faster than
  single calls [V*: W15].
- `UnifiedRayTracing` compute path: Unity staff put it at roughly 2 to 10 times slower than hardware ray tracing,
  with no absolute numbers [V: W7].
- RGL: its repository gives no rays-per-second figure [V: R4, searched the docs]; its Gazebo plugin claims about
  4 times the speed of Gazebo's `gpu_lidar` [V*: W29].
- Our own Gazebo run: the simulator ran at 0.60 of real time with the L2 model against 0.64 without [V: F4].
  That is a different engine and says nothing about Unity.
- Splat rendering on Apple silicon, for scale only: 6.1 million splats at 78 frames a second on an M4 Max [V: R3].

Estimate, to be replaced by a measurement: a PhysX raycast against a static triangle mesh costs on the order of
a microsecond on one core [U], so 70,000 rays a second should take a few percent of one performance core on the
M5 Pro, and a few million rays a second should be reachable across cores [U]. The first thing to build is
therefore a 30-line benchmark: 100,000 `RaycastCommand`s against the campus colliders, timed over 100 batches,
in a player build (not the editor) [U].

A depth-buffer LiDAR costs rendered pixels instead of rays. The L2's hemisphere needs five cube faces per update;
at 512 x 512 that is 1.3 million pixels rendered to deliver a few thousand points, plus a GPU read-back, which is
either late by a few frames or stalls the frame [U]. It only pays when the LiDAR must see what the camera sees
(leaf cut-outs, splats) rather than the colliders [U].

## 1.5 Getting point clouds to Python through ML-Agents

Facts from the ML-Agents source (package 4.1.0 of 2026-07-27, needs Unity 6000.0 or later, Apache-2.0; Python
3.10.1 to 3.10.12 only) [V: R2]:

- An uncompressed observation travels as a protobuf list of 32-bit floats; the alternative is PNG bytes [V: R2,
  `observation.proto`]. On the Unity side every float is appended to the message one at a time; on the Python
  side the list is copied into a NumPy array [V: R2, `GrpcExtensions.cs`, `rpc_utils.py`].
- There is no observation-size limit in ML-Agents itself [V: R2, none found in the code]. All agents' observations
  and all side-channel bytes of a step travel in one gRPC message [V: R2, `unity_rl_output.proto`], and neither
  side sets a gRPC message-size option [V: R2, `rpc_communicator.py`, `RpcCommunicator.cs`]. gRPC's default
  receive limit is 4 MB (4,194,304 bytes) [V*: W16]. So the practical ceiling is about 4 MB per step for
  everything, unless we patch ML-Agents [U: inferred from the two facts, not tested].
- A custom `ISensor` supplies a spec (`Vector(length)`, `VariableLength(obsSize, maxNumObs)` or
  `Visual(channels, height, width)`) and writes its floats [V: R2, `ISensor.cs`, `ObservationSpec.cs`].
  `BufferSensor` is the built-in variable-length one [V: R2].
- A `RawBytesChannel` exists on both sides; a message is framed with a 16-byte channel id and a 4-byte length, and
  goes out with the step [V: R2, `SideChannelManager.cs`, `RawBytesChannel.cs`]. Side-channel data is per
  environment, not per agent, and trainers do not see it [U].
- The professor's IndustryNav benchmark uses camera sensors for RGB and depth plus two custom side channels for
  metadata [V: R39], so both mechanisms are already familiar there.
- The Python packages pin old versions: Python 3.10 only, `grpcio` at most 1.53.2, `protobuf` below 3.21, NumPy
  below 2 [V: R2, `setup.py`]. On Apple silicon these may need conda builds rather than pip wheels [U].

Sizes per step for our sensors, taking one Python step as 0.1 s (one C1 turn) [U: arithmetic throughout]:

| Sensor and payload | Count per 0.1 s step | As float observation | As raw bytes on a side channel |
| --- | --- | --- | --- |
| C1, ranges, 230 deg arc as in `cart.yaml` | 319 | 1,276 bytes | 638 bytes (uint16 mm) |
| C1, ranges and intensity, 230 deg | 319 x 2 | 2,552 bytes | 957 bytes |
| C1, full turn, ranges and intensity | 500 x 2 | 4,000 bytes | 1,500 bytes |
| L2, x y z intensity | 6,400 points | 102,400 bytes | 83,200 bytes (3 x float32 + uint8) |
| L2, x y z intensity time | 6,400 points | 128,000 bytes | 96,000 bytes (3 x float32 + uint8 + uint16) |
| L2, as the real packet: range and intensity per sample, angles per sweep | 6,400 points in 21.6 sweeps | n/a | about 20,000 bytes (3 bytes a sample plus a small header per sweep) |
| L2, one full turn, x y z intensity | 11,532 points | 184,512 bytes | 149,916 bytes |
| L2, the driver's default cloud (18 sweeps), x y z intensity | about 5,200 points | 83,200 bytes | 67,600 bytes |

One cart is nowhere near 4 MB. With several carts in one Unity instance the float cloud hits it at about 40
carts (0.1 s slices) or 22 carts (full turns) [U: arithmetic].

Which to use:

- **C1: a custom `ISensor` with `Vector(638)`** (ranges then intensities, fixed order, 0 for no return). It is
  small, it shows up in the behaviour spec, it works with trainers and recorded demonstrations [U].
- **L2: a custom `ISensor` with `VariableLength(4, 6400)`**, zero-padded, for anything that must behave like an
  observation; **plus a raw-bytes side channel carrying the packet-like form** when Python needs exact per-point
  times or wants to replay the cloud into the real perception code [U]. Do not push 25,600 floats into a default
  ML-Agents network [U]; Python-side code should reduce the cloud first, as `cart_perception/sweep3d.py` already
  reduces it to one clearance number [V: F4].
- Plain vector observations added in `CollectObservations` are the same wire format as a `Vector` sensor [U]; the
  custom sensor is cleaner because the LiDAR owns its own buffer and name.

## 1.6 Which render pipeline and Unity version

Unity 6.3 LTS (6000.3) or later: it is what Simulation Pro and `UnifiedRayTracing` require [V: W6a, W7] and
ML-Agents 4.1 accepts it [V: R2]. URP rather than HDRP: both splat renderers in Part 2 support URP on Unity 6
[V: R3, R25], Simulation Pro's raster LiDAR accepts either [V: W6b], and one splat renderer needs a gamma colour
space that HDRP does not offer [V: R25]. HDRP's ray-traced effects on Metal were still a roadmap item [V*: W28].

## 1.7 Licence: check before building

Not legal advice; these are the terms as I read them today.

- Unity's editor terms set the Unity Personal limit at 200,000 USD of "Total Finances" over twelve months, and
  for an educational or academic institution Total Finances means the budget of the whole institution [V: W11].
- The same terms define an Industry Customer as someone developing projects "for industrial use, or for any use
  that is not solely for games or entertainment purposes" and say that above 1,000,000 USD such a customer may
  only use Unity Industry [V: W11].
- The free Education Grant License is for teaching only: its criteria say it "may not be used for any commercial
  or research purposes", and send affiliated research labs to the paid plans [V: W12].
- The free Student plan lets students work together on projects for educational and non-commercial purposes
  [V: W11].

My reading [U]: if the licensee is the university or a funded lab, Unity Personal is not available, and a robot
simulator is not a game. If each student uses their own Student or Personal licence for coursework, it is
plausibly fine; a funded research project that publishes is the grey area. The professor already runs
IndustryNav on Unity, so he has faced this. Ask him which licence his lab uses (question 2 in section 2.5).

## 1.8 Recommendation for Part 1, in stages

**Stage 0, before code (an hour).** Settle the licence question. Fix Unity 6.3 LTS and URP. Decide that the
LiDAR casts against colliders, and that every visible static mesh the LiDAR must see has a mesh collider (the
Gazebo LiDARs saw visual meshes [V: F5], so this is a change of rule).

**Stage 1, build first (days, on the Mac).**
1. The ray benchmark of section 1.4. If it shows well over a million rays a second, the CPU path is settled.
2. `CartLidar2D` and `CartLidar3D`: pattern generators from section 1.3 (parameters read from `params/cart.yaml`),
   `RaycastCommand.ScheduleBatch` driven from the physics step, per-ray pose interpolation, quantisation,
   Gaussian noise, range-and-reflectivity dropout, placeholder intensity. Read UnitySensors' three job structs
   first [V: R1].
3. `ISensor` wrappers and the raw-bytes channel of section 1.5, with a Python reader that returns NumPy arrays in
   the same layout as the ROS drivers' messages.
4. Checks that need no hardware: a wall at a known distance returns that distance within the noise; flat ground
   returns the analytic ring radii; points per second equal the configured rate; a cart spinning in place
   produces the expected skew; the L2 pattern's azimuth histogram fills in over two seconds.
5. Correct `params/cart.yaml` and `docs/sensors.md` from section 1.1 through the add-sensor skill: the C1's 6 m
   dark-target range, the L2's standard 90 deg field of view and wide-mode switch, its 0.64 deg resolution,
   accuracy, 12 V supply, IMU, and the two-spokes-per-sweep pattern.

**Stage 2, only if a need appears.** If the LiDAR must see render-only geometry (foliage cards, splats), add a
depth-buffer or `UnifiedRayTracing` variant for that case. If training needs tens of carts at many times real
time, move training to the RTX PCs; the same C# runs there, and RGL becomes an option [V: R4].

**Stage 3, when the L2 arrives.** Record a static scene and a slow push with the real unit. Fit sweeps per turn,
points per sweep, calibration angles, noise, bias, intensity against range, and dropout on asphalt, glass and
grass. Replace every [U] number in section 1.3. Until then every Unity LiDAR result is "simulation only, sensor
model unvalidated", as the repo already requires for the L2 [V: F5].

**If the lab has Unity Industry with Simulation Pro:** still do stage 1 items 1, 3 and 4, but try Simulation Pro's
physics LiDAR on the Mac and its ray-traced LiDAR with a custom laser configuration on an RTX PC before writing
item 2 [V: W6b for the features; U for the fit].

---

# Part 2. Rebuilding photorealistic environments in Unity from the robot's 3D LiDAR and cameras

## 2.1 The practical pipelines as of December 2026

### A. LiDAR-inertial SLAM, then a coloured point cloud, then a mesh

| | |
| --- | --- |
| Inputs | LiDAR points with per-point times and an IMU; the L2 supplies both (IMU reported at 500 Hz) [V: W2, R12]. For colour: images with intrinsics, the LiDAR-to-camera transform and the time offset between the two [U] |
| Compute | CPU, in real time. The FAST-LIO2 paper reports up to 100 Hz odometry and mapping in large outdoor scenes [V*: W31]. Meshing afterwards is minutes on a CPU for a route-sized cloud [U] |
| Output | A trajectory and a registered point cloud (a `.pcd` file in the maker's Point-LIO package [V: R13]); a triangle mesh after a second step |
| Quality on a campus | Geometry is metric and complete where the beam reached. With the L2's 2 cm accuracy and 64,000 points a second, expect walls a few centimetres thick in the cloud and a mesh that shows curbs, steps, benches and poles but not fine detail [U]. Drift over a 356 m route without loop closure: decimetres, to be pinned with RTK fixes or loop closure [U]. No one has run this on our hardware |

| Implementation | Licence | Last commit | Notes |
| --- | --- | --- | --- |
| `unitreerobotics/point_lio_unilidar` | GPL-2.0 [V: R13] | 2025-06-05 | The maker's adaptation of Point-LIO for the L1 and L2; tested by them on Ubuntu 20.04 with ROS Noetic; asks for a few seconds standing still at start for the IMU [V: R13]. The maker's page shows maps made with the L2 and its own IMU alone [V*: W1] |
| `hku-mars/Point-LIO` | BSD-style text in its licence file [V: R15] | 2026-06-13 | Processes point by point, which suits a sensor with per-point times [U]. Community ROS 2 ports exist, one with Unitree L1/L2 support [V*: W25]; Intel documents ROS 2 Jazzy ports of Point-LIO and FAST-LIO2 [V*: W24] |
| `hku-mars/FAST_LIO` (FAST-LIO2) | GPL-2.0 [V: R14] | 2024-07-23 | The usual baseline [U] |
| `hku-mars/FAST-LIVO2` | GPL-2.0 [V: R16] | 2026-03-08 | LiDAR, IMU and camera fused; ROS 1 on Ubuntu 18.04 to 20.04; the authors use a hardware-synchronised LiDAR and camera and point to FAST-Calib for the extrinsics [V: R16]. Gives a coloured cloud directly [U] |
| `koide3/glim` | MIT [V: R17] | 2026-10-08 | Lists non-repetitive LiDARs among its supported kinds; ROS 2; GPU optional; tested on Ubuntu 22.04 and 24.04 [V: R17]. Global optimisation, so better loop consistency than a pure odometry [U] |
| `PRBonn/rko_lio` | MIT [V: R19] | 2026-11-21 | Built to need no sensor-specific model; released for ROS 2 Humble, Jazzy, Kilted and Lyrical; also a `pip` package that reads rosbags [V: R19]. The least effort on our Jazzy stack [U] |
| `PRBonn/kiss-icp` | MIT [V: R18] | 2026-05-04 | LiDAR only, no IMU [U]; a sanity baseline |
| Mesh: `PRBonn/vdbfusion` | MIT [V: R22] | 2025-01-22 | TSDF fusion of LiDAR scans with poses into a mesh [U] |
| Mesh: `nvidia-isaac/nvblox` | Apache-2.0 [V: R26] | 2026-10-23 | GPU TSDF [U] |
| Mesh: `PRBonn/PIN_SLAM` | MIT [V: R21] | 2025-09-26 | LiDAR SLAM on a neural point map, exports a mesh [U] |
| Mesh: `hku-mars/ImMesh` | GPLv2, free for personal and academic use only [V: R20] | 2024-01-25 | Real-time meshing from LiDAR |
| Mesh: Poisson or ball pivoting in Open3D, CloudCompare or MeshLab | permissive or GPL tools [U] | n/a | The boring route; fine for a collision mesh [U] |

### B. 3D Gaussian splatting with LiDAR depth priors

| | |
| --- | --- |
| Inputs | Images with poses (from COLMAP, or from the LiDAR-inertial trajectory plus extrinsics), and LiDAR points used to place the first Gaussians and to supervise depth [U]. Calibration and time alignment as in A |
| Compute | An NVIDIA GPU. The reference implementation asks for 24 GB of VRAM to reach its paper quality and documents smaller settings [V: R33]; PINGS recommends more than 8 GB [V: R32]; GS-SDF was tested on Ubuntu 20.04 with CUDA 11.8 [V: R27]. Training a walkway segment: tens of minutes to a few hours on an RTX card [U]. Brush trains splats on macOS without CUDA [V: R44], so the Mac can do small tests [U] |
| Output | A splat file (`.ply`, or compressed `.spz`); some methods also give a mesh |
| Quality on a campus | Photorealistic from viewpoints near the capture path, wrong or empty away from it [U]. LiDAR depth helps most where images are weak: pavement, lawns, blank walls. The reference implementation's own notes say depth priors work best on untextured parts such as roads and remove floaters [V: R33]. Lighting, shadows, parked cars and season are frozen at capture time [U] |

| Implementation | Licence | Last commit | Notes |
| --- | --- | --- | --- |
| `graphdeco-inria/gaussian-splatting` | Inria and MPII non-commercial research licence [V: R33] | 2024-10-30 | Depth regularisation from depth maps since Oct 2024 [V: R33] |
| `nerfstudio-project/gsplat` | Apache-2.0 [V: R23] | 2026-09-19 | The permissive core most projects now build on [U]. In 2026 it gained LiDAR rasterisation and LiDAR sensor models [V: R23] |
| `nerfstudio-project/nerfstudio` | Apache-2.0 [V: R24] | 2025-07-28 | Training front end; depth-supervised splat variants exist [U] |
| `maturk/dn-splatter` (with AGS-Mesh) | Apache-2.0 [V: R34] | 2025-07-05 | Depth and normal supervision, mesh extraction by TSDF or Poisson; written around phone RGB-D captures [V: R34] |
| `hku-mars/GS-SDF` | GPL-2.0 [V: R27] | 2026-07-16 | Splats tied to a neural distance field trained on LiDAR; reads FAST-LIVO2 output (images, depths, poses); aims at both rendering and surface reconstruction [V: R27], so splats and a mesh [U] |
| `hku-mars/M2Mapping` | GPL-2.0 [V: R28] | 2026-07-16 | Same group, neural surface and rendering for LiDAR-camera rigs [U] |
| `APRIL-ZJU/Gaussian-LIC` | GPL-3 per its README [V: R29] | 2026-08-08 | LiDAR-inertial-camera SLAM that builds splats online [U] |
| `PRBonn/PINGS` | MIT [V: R32] | 2026-07-18 | LiDAR-visual SLAM holding splats and a distance field together; needs calibrated, undistorted RGB plus LiDAR or depth [V: R32] |
| `HKUST-Aerial-Robotics/GS-LIVO`, `sheng00125/LIV-GaussMap` | no licence file in either; the second's README says MIT [V: R30, R31] | 2026-04-27, 2024-09-17 | Without a licence file, treat as not licensed for reuse [U] |
| `nv-tlabs/3dgrut` | Apache-2.0 [V: R43] | 2026-11-06 | Ray-traced Gaussians; exports USD for Omniverse and Isaac Sim [V: R43]. Not a Unity path |
| `ArthurBrussee/brush`, `pierotofy/OpenSplat` | Apache-2.0; AGPL-3.0 [V: R44, R45] | 2026-11-22, 2026-11-23 | Trainers that do not need CUDA; Brush lists macOS [V: R44] |
| `colmap/colmap` | BSD [V: R46] | 2026-12-08 | Camera poses when no LiDAR trajectory is used |

### C. Neural surface methods that output meshes

| Implementation | Licence | Last commit | Notes |
| --- | --- | --- | --- |
| `NVlabs/neuralangelo` | NVIDIA Source Code License for Neuralangelo [V: R40]; non-commercial [U] | 2023-10-02 | Images and COLMAP poses in, detailed mesh out; many GPU-hours [U] |
| `autonomousvision/sdfstudio` | Apache-2.0 [V: R41] | 2023-09-11 | Stale |
| `hbb1/2d-gaussian-splatting`, `Anttwo/SuGaR`, `Anttwo/MILo` | Inria non-commercial licence, all three [V: R35, R36, R37] | 2026-08-25, 2024-09-24, 2026-04-03 | Meshes extracted from splat-like representations [U] |
| `zju3dv/PGSR` | Zhejiang University, all rights reserved with its own terms [V: R38] | 2024-12-25 | |
| `ori-drs/silvr` | Oxford academic-use licence [V: R42] | 2025-12-10 | LiDAR and vision in one radiance field, built for large outdoor sites [V: R42 title; U for the rest] |
| `hku-mars/GS-SDF`, `PRBonn/PIN_SLAM` | GPL-2.0; MIT [V: R27, R21] | see above | The LiDAR-supervised ones |

Inputs are images with poses, plus LiDAR for the last two rows; compute is a 24 GB class NVIDIA GPU for hours
[U]; output is a mesh, textured or vertex-coloured. On an open campus, image-only neural surfaces struggle with
sky, trees and lawns and are slow; the LiDAR-supervised ones are the ones built for it [U]. For collision and
LiDAR simulation a plain TSDF mesh from pipeline A is as useful and far cheaper [U].

## 2.2 Bringing the results into Unity

### Gaussian splat renderers

| Package | Licence | Last activity | Unity 6 | URP / HDRP | Platforms |
| --- | --- | --- | --- | --- | --- |
| `aras-p/UnityGaussianSplatting` 2.0.0 | MIT [V: R3] | 2026-11-02; the author states he plans no significant further development [V: R3] | Example projects for 6000.0; said to work in 6000.3, 6000.6 and 7000.0 [V: R3] | Both, and both need Unity 6; built-in pipeline too [V: R3] | D3D12, Metal, Vulkan; not D3D11, not OpenGL; mobile and web untested [V: R3] |
| `wuyize25/gsplat-unity` 1.4.0 | MIT [V: R25] | 2026-12-06 [V: R25] | Unity 2021 and later [V: R25] | Both, and built-in [V: R25] | D3D12, Metal, Vulkan; tested on Windows, Mac, Android [V: R25] |
| Cesium for Unity 1.27.0 | Apache-2.0 [V: R52] | 2026-12-01 [V: R52] | [U] | Both, set up automatically [V: R52] | D3D12, Metal, Vulkan [V: R52] |
| `ninjamode/Unity-VR-Gaussian-Splatting` | MIT [V: R47] | 2026-11-17 | [U] | [U] | VR fork of the first [V: R3] |
| `keijiro/SplatVFX` | Unlicense [V: R48] | 2025-01-11 | project settings updated for Unity 6 [V: R48] | VFX Graph based [U] | experimental [U] |
| SplatBridge (Asset Store, paid) | Asset Store extension licence [V*: W21] | Sep 2026 [V*: W21] | Unity 6 [V*: W21] | [U] | [U] |
| ArcGIS Maps SDK for Unity 2.4 | Esri's [U] | 2026 [V*: W22] | [U] | [U] | Gaussian splat layers [V*: W22] |

- I found no first-party Gaussian splat renderer from Unity itself [V: searched today; a negative result].
- The first package reads `.ply` and `.spz` directly, draws splats after opaque geometry and tests them against
  the depth buffer, so the cart and pedestrians are hidden correctly behind and in front of splats. Splats ignore
  scene lights and shadows. MSAA does not work with it. It has a stochastic mode that writes depth [V: R3]. It
  reports 6.1 million splats at 158 frames a second on an RTX 3080 Ti and 78 on an M4 Max [V: R3].
- The second treats splats like transparent meshes, works with MSAA, and needs the project in gamma colour space
  for correct blending; HDRP has no gamma mode, and its linear-space workaround lowers quality [V: R25]. Cesium's
  splat support is built on a fork of it [V*: W21] and adds georeferenced 3D Tiles streaming [V: R52].

### Point clouds

`keijiro/Pcx` (Unlicense, last commit 2021 [V: R50]) imports and draws `.ply` clouds [U]. `SFraissTU/BA_PointCloud`
(BSD-2, last commit 2023 [V: R51]) streams Potree-format clouds [U]. Cesium for Unity streams point-cloud 3D
Tiles [U]. A point cloud in Unity is something to look at and to check alignment with. It is not a surface.

### Meshes

FBX and OBJ import natively [U]; glTF and GLB through glTFast (Apache-2.0, last commit 2026-09-18, now maintained
by Unity [V: R53]). A reconstructed mesh behaves like our generated campus: add a `MeshCollider` and both physics
and the raycast LiDAR of Part 1 use it [U]. Practical rules [U]: decimate hard, cut into tiles, keep the collision
mesh separate from and simpler than the visual one, export at 1:1 in the campus generator's local frame.

### What each gives a robot simulator

| Representation | Simulated camera | Simulated LiDAR | Physics collider | Day, dusk, night presets |
| --- | --- | --- | --- | --- |
| Mesh, textured from the photos | Plausible, not photoreal [U] | Yes, by raycast [U] | Yes [U] | Yes, it is lit by the scene [U] |
| Gaussian splats | Photoreal near the captured path [U] | Not by physics raycast: there is no collider [U]. A depth-buffer LiDAR could read the depth a splat renderer writes (the first package's stochastic mode writes depth [V: R3]); how accurate that depth is, nobody has shown for LiDAR [U]. Outside Unity, gsplat can render LiDAR returns from splats in Python [V: R23] | None | No: lighting is baked in [V: R3] |
| Point cloud | Dots [U] | No [U] | No [U] | n/a |

### Splats have no collision geometry: what teams do

They pair the splat with a mesh that is never shown.

- **Vid2Sim** (CVPR 2025) builds a hybrid scene: splats for what the agent sees, a mesh underneath for physical
  interaction, and trains urban navigation agents in it [V*: W18]. Its repository links ready-made Unity
  environments [V: R54].
- **NVIDIA Isaac Sim with World Labs Marble**: the tutorial ends with one USDZ file for the splat world and one
  GLB collider mesh, aligned to each other, with physics colliders added to the mesh [V*: W19].
- **Isaac Sim's NuRec navigation example** has an option to create an invisible collision ground plane under the
  neural scene [V*: W20].
- **SplatBridge** for Unity advertises baking splats into a `MeshCollider` [V*: W21, a news site's description].
- The mesh can come from the same capture (pipeline A, or a mesh extracted by GS-SDF, 2DGS or MILo) [U].

We are ahead here: we already have a measured collision mesh of the campus, built from OpenStreetMap, the state
aerial photo and public LiDAR elevation [V: F5]. A splat only has to be aligned to it, and the simulated LiDAR
keeps hitting colliders exactly as in Part 1 [U].

## 2.3 What our cart could capture, and what is missing

What it has (as specified, most of it not yet bought or mounted):

- **Unitree L2**, 0.80 m up, axis forward and 15 deg down [V: F1]: a hemisphere ahead of the cart. Straight ahead
  it reaches from the ground at the bumper up to 75 deg above the horizon; to the sides it ends at the cart's own
  plane; behind, nothing [U: geometry]. Driving a walkway once maps what is ahead and beside; mapping both faces of
  things needs a pass in each direction [U]. About 75,000 points per metre travelled at 0.85 m/s [U: arithmetic].
- **Its IMU**, which is what the LiDAR-inertial methods use [V: W2, R13].
- **OAK-D Lite colour camera**: 69 deg horizontal field of view, rolling shutter, 0.445 m above the ground, facing
  forward [V: F1; V*: W17]. One forward view. A splat trained on it is good for the view the cart's own camera
  will have when it drives the same line in the simulator, and poor for anything else: looking back, sideways, or
  from a metre off the path [U].
- **OAK-D Lite stereo**: 640 x 480, 75 mm baseline, under 2 % depth error to 3 m and under 4 % to 6 m [V: F2].
  Useful near the cart, not for facades [U].
- **ZED-F9P RTK GNSS** (planned) for georeferencing [V: F1]; `cart.yaml` already notes that its simulated fix
  ignores multipath beside buildings [V: F1].

What is missing:

1. **The L2 itself.** Approved, not ordered [V: F3].
2. **LiDAR-to-camera extrinsics.** Needs a target and a tool. FAST-Calib is target-based, handles any scan
   pattern, and was validated on Ouster, Avia and Mid-360 units, not on a Unitree [V*: W23].
3. **Time alignment.** The L2 offers a software clock sync and per-point times [V: R12]; nothing in its SDK or
   manual shows a trigger input [V: R12, W2]. Whether the OAK-D Lite can be triggered externally: [U].
   FAST-LIVO2, and GS-SDF which consumes its output, come from a hardware-synchronised rig [V: R16, R27]. At 0.85 m/s a 20 ms offset
   is 1.7 cm of travel [U: arithmetic]: tolerable for colouring while driving straight and slowly, not while
   turning [U].
4. **Camera coverage.** One narrow forward camera. For a splat that survives looking around: a 360 degree camera
   or two side cameras on the mast, or a separate hand-held pass with a phone or a mirrorless camera [U].
5. **Exposure and white balance** held fixed during a capture [U].
6. **A capture and processing machine**: Linux with an NVIDIA card, Docker for the ROS 1 Noetic tools, and
   12 to 24 GB of VRAM for larger splats [V: R13, R16, R33 for the requirements; U for sizing].
7. **Privacy step.** Our repo forbids footage of real people and requires faces and plates blurred under IRB
   [V: F5]. That has to happen before images go anywhere, and splats trained on unblurred images contain the
   people [U].
8. **A check on accuracy.** The existing campus model is the coarse reference; a tape measure on a few curbs and
   door widths is the fine one [U].
9. **A static scene.** People, cars and moving shadows become ghosts in both clouds and splats; capture early on
   a weekend under overcast sky [U].

## 2.4 Recommendation for Part 2, in stages

**Stage A, this month, no new hardware (two days).** Show the professor what "photorealistic in Unity" means in
practice. Film one empty campus spot for two minutes with a phone, walking slowly. Poses with COLMAP, splat
training with gsplat or nerfstudio on an RTX PC (or Brush on the Mac), load it in the Unity URP project with one
of the two MIT renderers, and place it over our existing campus mesh. Drive the simulated cart through it. This
shows the baked lighting, the holes away from the path and the missing collisions before anyone commits to a
pipeline. Blur faces and plates first.

**Stage B, when the L2 arrives (a week).** Geometry only. Record a rosbag of the L2 and its IMU on a slow push
along 50 to 100 m of the route. Run the maker's Point-LIO package in a Noetic container, and `rko_lio` or GLIM on
ROS 2, and compare the clouds. Mesh with VDBFusion or Poisson, decimate, import, add colliders. Compare curb
lines and furniture against the generated campus. This improves the simulator the cart actually needs, and it is
the collision layer for everything after. It is also the same recording that stage 3 of Part 1 needs.

**Stage C (two weeks).** Colour and splats on that same segment. Calibrate L2 to camera, measure the time
offset, colour the cloud, then train a splat initialised and depth-supervised by the LiDAR: first the simple way
(LiDAR trajectory and points into gsplat), then one integrated method (PINGS, MIT; or GS-SDF, GPL-2.0) if the
simple way is not good enough.

**Stage D.** The hybrid scene in Unity: splat for the camera sensor, the LiDAR mesh (or the generated campus) as
invisible collider and LiDAR target, our own cart and pedestrians as ordinary meshes in front. Measure whether
the camera perception behaves more like the real recording in the splat than in the hand-built campus. That
comparison is the research result; without it the splat is decoration.

**Stage E, only if D shows a gain.** The whole 356 m route [V: F5], with more cameras and a proper sync, and
Cesium-style tiling if the splat gets large.

Do not start with FAST-LIVO2 or any other tightly fused LiDAR-camera method. They assume a synchronised,
calibrated rig we do not have, on a LiDAR none of them lists [V: R16, W23].

## 2.5 Five questions for the professor

1. **What is the photorealistic world for?** Training camera policies that must transfer, evaluating perception
   against real recordings, or demonstrations and figures? Does it have to serve the LiDAR too, or only the
   cameras? The answer decides between a mesh, splats, or both.
2. **What does the lab already have?** Unity Industry seats with Simulation Pro; which Unity licence IndustryNav
   is developed under and whether our project falls under it; GPUs with 24 GB; an existing capture rig (360
   camera, a Livox or Ouster, a survey scanner); reconstructions already made for IndustryNav.
3. **How much, and how exact?** The 356 m route or the whole campus; is one frozen moment (one season, one
   lighting) acceptable; what geometric accuracy matters (our curbs are 15 cm and our lips 2 to 3 cm).
4. **Must the reconstruction come from the robot's own sensors?** If that is the research claim, the single
   forward camera limits the result and we should say so early. If not, a hand-held or multi-camera capture gives
   a much better splat for little money.
5. **Data rules.** Is filming campus with people in view covered by an existing IRB protocol; may reconstructed
   assets go into our public repositories; and are GPL and non-commercial research licences acceptable for the
   pipeline, given where he wants to publish or hand the work on?

---

# 3. Sources

All read on 2026-12-09. Where the fetch tool served a stored copy, its date is given. Repositories are shallow
read-only clones under `/home/claude/dl/<folder>`; the short hash and date are the newest commit on the default
branch.

## Files in our repository (`/home/claude/campus-delivery-robot`)

| Key | Path |
| --- | --- |
| F1 | `params/cart.yaml` (`sensors.lidar`, `sensors.lidar3d`, `sensors.camera`, `sensors.tof`, `sensors.gnss`) |
| F2 | `docs/sensors.md` |
| F3 | `params/components.yaml` |
| F4 | `docs/reports/2026-12-04-front-3d-lidar/README.md` |
| F5 | `CLAUDE.md`, `log/STATUS.md`, `log/DECISIONS.md` (D-018) |

## Repositories

| Key | Repository (github.com/...) | Clone folder | Commit, date | What was read |
| --- | --- | --- | --- | --- |
| R1 | Field-Robotics-Japan/UnitySensors | `Field-Robotics-Japan_UnitySensors` | 91698e3, 2026-05-05 | LICENSE, README, package manifests, `Runtime/Scripts/Sensors/LiDAR/*`, `UnitySensor.cs`, URP/HDRP migration note |
| R2 | Unity-Technologies/ml-agents | `Unity-Technologies_ml-agents` | 4649106, 2026-10-29 | LICENSE, package manifest, changelog, `observation.proto`, `unity_rl_output.proto`, `rpc_communicator.py`, `rpc_utils.py`, `RpcCommunicator.cs`, `GrpcExtensions.cs`, `ISensor.cs`, `ObservationSpec.cs`, side-channel sources, `setup.py` files |
| R3 | aras-p/UnityGaussianSplatting | `aras-p_UnityGaussianSplatting` | 0cc0bf8, 2026-11-02 | LICENSE, README, `docs/render-pipeline-integration.md`, package manifest |
| R4 | RobotecAI/RobotecGPULidar | `RobotecAI_RobotecGPULidar` | e03496b, 2026-12-06 | LICENSE, README, CHANGELOG, `docs/` |
| R5 | autowarefoundation/AWSIM (cloned by its old name tier4/AWSIM) | `tier4_AWSIM` | b81faa9, 2026-12-08 | README, LICENSE, quick-start and Unity-setup docs, LiDAR doc, file list |
| R6 | autowarefoundation/AWSIM-Labs | `autowarefoundation_AWSIM-Labs` | 3c7647c, 2026-01-11 | README |
| R7 | Unity-Technologies/Unity-Robotics-Hub | `Unity-Technologies_Unity-Robotics-Hub` | b8d1e1d, 2026-09-22 | README, LICENSE |
| R8 | Unity-Technologies/ROS-TCP-Connector | `Unity-Technologies_ROS-TCP-Connector` | c27f00c, 2022-02-02 | LICENSE, log |
| R9 | Unity-Technologies/URDF-Importer | `Unity-Technologies_URDF-Importer` | 90f353e, 2022-02-02 | LICENSE, log |
| R10 | Unity-Technologies/Robotics-Nav2-SLAM-Example | `Unity-Technologies_Robotics-Nav2-SLAM-Example` | a0c9846, 2021-10-01 | LICENSE, log |
| R11 | Unity-Technologies/com.unity.perception | `Unity-Technologies_com.unity.perception` | 7e3d4c9, 2024-11-08 | LICENSE, log |
| R12 | unitreerobotics/unilidar_sdk2 (BSD-3-Clause) | `unitreerobotics_unilidar_sdk2` | 0e3c51f, 2025-03-10 | LICENSE, README, `unitree_lidar_protocol.h`, `unitree_lidar_utilities.h`, `unitree_lidar_sdk.h`, ROS 2 node header and launch file |
| R13 | unitreerobotics/point_lio_unilidar | `unitreerobotics_point_lio_unilidar` | 18ed597, 2025-06-05 | LICENSE, README |
| R14 | hku-mars/FAST_LIO | `hku-mars_FAST_LIO` | 7cc4175, 2024-07-23 | LICENSE |
| R15 | hku-mars/Point-LIO | `hku-mars_Point-LIO` | 4b86a46, 2026-06-13 | LICENSE |
| R16 | hku-mars/FAST-LIVO2 | `hku-mars_FAST-LIVO2` | 0d2c034, 2026-03-08 | LICENSE, README |
| R17 | koide3/glim | `koide3_glim` | 1a197c9, 2026-10-08 | LICENSE, README |
| R18 | PRBonn/kiss-icp | `PRBonn_kiss-icp` | 1ffa7d7, 2026-05-04 | LICENSE |
| R19 | PRBonn/rko_lio | `PRBonn_rko_lio` | 500d616, 2026-11-21 | LICENSE, README |
| R20 | hku-mars/ImMesh | `hku-mars_ImMesh` | 3bbc89e, 2024-01-25 | README (no licence file) |
| R21 | PRBonn/PIN_SLAM | `PRBonn_PIN_SLAM` | e2b7fbf, 2025-09-26 | LICENSE |
| R22 | PRBonn/vdbfusion | `PRBonn_vdbfusion` | 1b22ae8, 2025-01-22 | LICENSE |
| R23 | nerfstudio-project/gsplat | `nerfstudio-project_gsplat` | 512d366, 2026-09-19 | LICENSE, README |
| R24 | nerfstudio-project/nerfstudio | `nerfstudio-project_nerfstudio` | 50e0e3c, 2025-07-28 | LICENSE |
| R25 | wuyize25/gsplat-unity | `wuyize25_gsplat-unity` | b5845f0, 2026-12-06 | LICENSE, README |
| R26 | nvidia-isaac/nvblox | `nvidia-isaac_nvblox` | 5bd2d73, 2026-10-23 | LICENSE |
| R27 | hku-mars/GS-SDF | `hku-mars_GS-SDF` | a7372eb, 2026-07-16 | LICENSE, README |
| R28 | hku-mars/M2Mapping | `hku-mars_M2Mapping` | 52ed706, 2026-07-16 | LICENSE |
| R29 | APRIL-ZJU/Gaussian-LIC | `APRIL-ZJU_Gaussian-LIC` | 793b9bc, 2026-08-08 | README (no licence file) |
| R30 | HKUST-Aerial-Robotics/GS-LIVO | `HKUST-Aerial-Robotics_GS-LIVO` | cc65db2, 2026-04-27 | file list, README (no licence file, no licence statement found) |
| R31 | sheng00125/LIV-GaussMap | `sheng00125_LIV-GaussMap` | 02fce3d, 2024-09-17 | README (no licence file) |
| R32 | PRBonn/PINGS | `PRBonn_PINGS` | 65f4653, 2026-07-18 | LICENSE, README |
| R33 | graphdeco-inria/gaussian-splatting | `graphdeco-inria_gaussian-splatting` | 54c035f, 2024-10-30 | LICENSE, README |
| R34 | maturk/dn-splatter | `maturk_dn-splatter` | 97588b4, 2025-07-05 | LICENSE, README |
| R35 | hbb1/2d-gaussian-splatting | `hbb1_2d-gaussian-splatting` | f3e3b9f, 2026-08-25 | LICENSE |
| R36 | Anttwo/SuGaR | `Anttwo_SuGaR` | 7c10c4a, 2024-09-24 | LICENSE |
| R37 | Anttwo/MILo | `Anttwo_MILo` | 0c38aa6, 2026-04-03 | LICENSE |
| R38 | zju3dv/PGSR | `zju3dv_PGSR` | de24f1a, 2024-12-25 | LICENSE |
| R39 | JackYFL/IndustryNav | `industrynav/repo` (cloned in an earlier session) | bebe2af, 2026-09-28 | `nav/harness/side_channels.py`, `docs/scene_files_and_interfaces.md` |
| R40 | NVlabs/neuralangelo | `NVlabs_neuralangelo` | 94390b6, 2023-10-02 | LICENSE (title), README |
| R41 | autonomousvision/sdfstudio | `autonomousvision_sdfstudio` | 370902a, 2023-09-11 | LICENSE |
| R42 | ori-drs/silvr | `ori-drs_silvr` | 072ebe0, 2025-12-10 | LICENSE, README title |
| R43 | nv-tlabs/3dgrut | `nv-tlabs_3dgrut` | dfd3d54, 2026-11-06 | LICENSE, README |
| R44 | ArthurBrussee/brush | `ArthurBrussee_brush` | d43bd1e, 2026-11-22 | LICENSE, README |
| R45 | pierotofy/OpenSplat | `pierotofy_OpenSplat` | 2b90bb4, 2026-11-23 | LICENSE |
| R46 | colmap/colmap | `colmap_colmap` | c2e4c0a, 2026-12-08 | LICENSE |
| R47 | ninjamode/Unity-VR-Gaussian-Splatting | `ninjamode_Unity-VR-Gaussian-Splatting` | b5d6a35, 2026-11-17 | LICENSE |
| R48 | keijiro/SplatVFX | `keijiro_SplatVFX` | b1fd698, 2025-01-11 | LICENSE, log |
| R49 | clarte53/GaussianSplattingVRViewerUnity (own licence; not used in this report beyond this line) | `clarte53_GaussianSplattingVRViewerUnity` | f22dd40, 2024-04-22 | licence file |
| R50 | keijiro/Pcx | `keijiro_Pcx` | ffc3447, 2021-02-19 | LICENSE |
| R51 | SFraissTU/BA_PointCloud | `SFraissTU_BA_PointCloud` | 7e020de, 2023-07-09 | LICENSE |
| R52 | CesiumGS/cesium-unity | `CesiumGS_cesium-unity` | 911ea91, 2026-12-01 | LICENSE, `CHANGES.md` |
| R53 | atteneder/glTFast | `atteneder_glTFast` | 7e77818, 2026-09-18 | LICENSE |
| R54 | Vid2Sim/Vid2Sim (no licence file) | `Vid2Sim_Vid2Sim` | 310e6bd, 2025-09-17 | README |

`RobotecAI/RGLUnityPlugin` could not be cloned (the request asked for credentials), so it is not public under
that name; the plugin was read inside AWSIM instead.

## Web pages

| Key | Page | How read |
| --- | --- | --- |
| W1 | Unitree L2 product page, https://www.unitree.com/L2 | fetched |
| W2 | Unitree 4D LiDAR L2 User Manual (PDF), https://oss-global-cdn.unitree.com/static/Unitree%204D%20LiDAR%20L2%20User%20Manual.pdf | fetched (stored copy of 2026-12-09) |
| W3 | Slamtec RPLIDAR C1 specification, https://www.slamtec.com/en/C1/Spec | search excerpt, complete spec table |
| W4 | Slamtec RPLIDAR C1 datasheet v1.1 (PDF), https://cdn.shopify.com/s/files/1/0058/3145/8904/files/SLAMTEC_rplidar_datasheet_C1_v1.1_en.pdf | fetched (stored copy of 2026-12-08) |
| W5 | Unity blog, "From simulation to real-world deployment: Unity Simulation Pro early access", 22 Sep 2026, https://unity.com/blog/unity-simulation-pro-early-access | fetched |
| W6a | Simulation Pro manual, install page, https://docs.unity3d.com/Packages/com.unity.simulationpro@1.0/manual/install.html (and `manual/index.html`) | fetched |
| W6b | Simulation Pro manual, sensor types reference, https://docs.unity3d.com/Packages/com.unity.simulationpro@1.0/manual/generate-sensor-data/sensor-types-reference.html | fetched |
| W6c | Simulation Pro manual, known issues, https://docs.unity3d.com/Packages/com.unity.simulationpro@1.0/manual/known-issues.html | fetched |
| W7 | Unity Discussions, "Introducing the UnifiedRayTracing API", 25 Aug 2025, https://discussions.unity.com/t/introducing-the-unifiedraytracing-api/1680597 | fetched (stored copy of 2026-10-27) |
| W8 | SRP Core manual, UnifiedRayTracing get-started, https://docs.unity3d.com/Packages/com.unity.render-pipelines.core@17.3/manual/UnifiedRayTracing/get-started.html | fetched |
| W9 | Discontinued Unity Simulation manual, LiDAR page, https://docs.unity3d.com/Simulation/manual/author/set-up-sensors/configure-a-lidar.html | search excerpt |
| W11 | Unity Editor Software Terms, https://unity.com/legal/editor-terms-of-service/software | fetched; the page text gave 16 Nov 2026 as last update, a search excerpt of a translated copy gave 30 Jun 2026 |
| W12 | Unity Educational Grant License Eligibility Criteria (last updated 12 Nov 2024), https://unity.com/legal/egl-eligibility-criteria | fetched (stored copy of 2026-12-07) |
| W14 | Unity blog, Outsight SHIFT Simulator, 30 Nov 2026, https://unity.com/blog/outsight-unity-lidar-simulation | fetched |
| W15 | Unity scripting reference, `RaycastCommand`, https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/raycastcommand and the manual page on optimising physics queries, https://docs.unity3d.com/Manual/physics-optimization-raycasts-queries.html | search excerpts |
| W16 | gRPC 4 MB default receive limit: Microsoft Learn, gRPC for .NET configuration, https://learn.microsoft.com/aspnet/core/grpc/configuration ; grpc-io mailing list threads showing "larger than max (... vs. 4194304)" | search excerpts |
| W17 | Luxonis OAK-D Lite hardware pages, https://docs.luxonis.com/projects/hardware/en/latest/pages/DM9095 and https://docs.luxonis.com/hardware/products/OAK-D%20Lite | search excerpts |
| W18 | Vid2Sim, CVPR 2025, https://arxiv.org/abs/2501.06693 | search excerpts of the abstract and paper |
| W19 | NVIDIA developer blog, Isaac Sim with World Labs Marble, https://developer.nvidia.com/blog/simulate-robotic-environments-faster-with-nvidia-isaac-sim-and-world-labs-marble | search excerpt |
| W20 | Isaac Sim documentation, Neural Volume Rendering (NuRec), https://docs.isaacsim.omniverse.nvidia.com/6.0.1/assets/usd_assets_nurec.html | search excerpt |
| W21 | radiancefields.com news items on Cesium for Unity 1.27.0 and on SplatBridge, https://radiancefields.com/cesium-for-unity-v1-27-0-adds-gaussian-splat-tilesets , https://radiancefields.com/splatbridge-brings-streamed-gaussian-splats-and-splat-colliders-to-unity-6 | search excerpts; a news site, not the vendors |
| W22 | Esri, ArcGIS Maps SDK 2.4 for Unity announcement, https://www.esri.com/arcgis-blog/products/unity/announcements/announcing-arcgis-maps-sdk-2-4-for-unity | search excerpt |
| W23 | FAST-Calib, https://arxiv.org/abs/2507.17210 | search excerpts |
| W24 | Intel Robotics AI Suite, FAST-LIO2 and Point-LIO ROS 2 pages, https://docs.openedgeplatform.intel.com/dev/edge-ai-suites/robotics-ai-suite/software_references/humanoid/sample_pipelines/point_lio_demo.html | search excerpts |
| W25 | Community Point-LIO ROS 2 port with Unitree support, https://gitee.com/csc105/point_lio_ros2 | search excerpt |
| W26 | Unity Discussions, "Unity Robotics: Closing the Sim2Real Gap with Simulation Pro", 16 Sep 2026, https://discussions.unity.com/t/unity-robotics-closing-the-sim2real-gap-with-simulation-pro/1736757 | fetched |
| W28 | Unity roadmap item, HDRP ray-tracing effects on Metal, https://activation.unity3d.com/roadmap/2220-hdrp-raytracing-effects-on-metal | search excerpt, undated |
| W29 | RobotecAI/RGLGazeboPlugin README, https://github.com/RobotecAI/RGLGazeboPlugin | search excerpt |
| W31 | FAST-LIO2 paper, https://arxiv.org/abs/2107.06829 | search excerpt |

# 4. What this report does not establish

- **Nothing was run.** No Unity project, no ray benchmark, no SLAM, no splat training. Every performance number
  for our machines is an estimate until section 1.4's benchmark exists.
- **No rays-per-second figure for Unity on Apple silicon was found.** The M5 Pro itself appears in no source.
- **The L2 scan geometry in section 1.3 is read from the SDK source and its sample output**, not from a unit. The
  two-spokes-per-sweep reading contradicts our Gazebo model; it is consistent with the manual, the packet size and
  the driver default, but it needs one real recording.
- **Simulation Pro's physics and raster LiDAR on macOS**: its documentation neither includes nor excludes it.
- **The 4 MB ML-Agents ceiling** is inferred from the absence of a size option in its code plus gRPC's default;
  it was not provoked.
- **Licence statements are readings of licence files, not legal advice.** The Unity eligibility question in 1.7
  needs an answer from the professor or Unity's education contact.
- **Quality judgements on outdoor reconstruction are mine** ([U] throughout section 2.1). No source compares these
  methods on a Unitree L2, and I found no published LiDAR-camera reconstruction made with one.
- Pages marked [V*] were seen as search excerpts only, because the fetch tool was unavailable for part of the
  session. The ones that carry weight and deserve a full read before acting: W9, W16, W17, W19, W21.
- The project documents `claude/unity-pivot-2026-12-09.md` and `claude/handoff-2026-12-09-campus-sim.md` could not
  be opened from this session, so this report may repeat or contradict them.
