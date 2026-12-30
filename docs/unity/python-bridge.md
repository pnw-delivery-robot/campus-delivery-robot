# The Python bridge: see through the Unity cart's camera and drive it

_Written 10 Dec 2026, before Unity was run: the table "verified against source" versus "never run in Unity" below
says exactly what was checked and how. Since the first run on 10 Dec (`docs/reports/2026-12-10-unity-first-run/`)
the C# compiles in Unity 6000.3.30f1 with ML-Agents 4.2.0; Python and Unity have still never been connected.
Unity is the project's simulator (D-022). Every result from it is **simulation only**._

Python talks to Unity through Unity ML-Agents, the same way the professor's IndustryNav benchmark does: Python
gets a camera picture, sends back how to drive, and Unity moves the cart. You can treat Unity as a black box that
answers `reset()` and `step(forward, turn)`.

```python
from unity_bridge.env import CampusEnv, Spawn

with CampusEnv() as env:            # waits for the Unity Editor: press Play after this line
    r = env.reset()                 # the cart at the scene's CartSpawn (start of the route)
    for _ in range(100):
        r = env.step(forward=0.5, turn=0.0)   # m/s, rad/s (turn: left positive, as in ROS)
        r.rgb      # (360, 640, 3) uint8: the cart's forward camera
        r.vector   # east m, north m, heading rad, speed m/s (the simulator's ground truth)
```

Files:

| Side | Where | What |
| --- | --- | --- |
| Unity | `unity/com.pnw.campus-sim/Runtime/Bridge/CartAgent.cs` | the ML-Agents Agent: actions in, observations out, spawn |
| Unity | `.../Runtime/Bridge/CartCameraRig.cs` | the forward camera and its "ego" sensor |
| Unity | `.../Runtime/Bridge/CampusSideChannel.cs` | our side channel (status lines, spawn acknowledgement, reset request) |
| Unity | `.../Runtime/Bridge/CartConfig.cs`, `CartFrame.cs`, `DiffDrive.cs` | cart.json, the cart-to-Unity frame change, the wheel-speed limits |
| Unity | `.../Editor/CartBuilder.cs` | menu **PNW > Add Cart To Scene** |
| Python | `unity_bridge/env.py` | `CampusEnv`, `Spawn`, `StepResult` |
| Python | `unity_bridge/run_vision.py` | `python -m unity_bridge.run_vision --model module:function` |
| Python | `unity_bridge/contract.py` | every name and number both sides must agree on |
| Python | `unity_bridge/tests/` | 63 tests that need no Unity; `unity_bridge/tests/csharp/` runs the C# side channel under Mono |

## Versions, and why these

| Piece | Version | How it was matched |
| --- | --- | --- |
| Unity | 6000.3 (`package.json` of the package) | C# API read in UnityCsReference 6000.3.30f1 (`1f5017e`) and, for the Editor, 6000.0.86f1 (`df94b56`) |
| `com.unity.ml-agents` | **4.2.0** (release/4.2.0, `82ce499`, 30 Oct 2026) | newest release; its changelog fixes CameraSensorComponent's sensor handling (#6320, #6324), which `CartCameraRig` relies on. 4.1.0 (`4cd1bad`) and develop (`4649106`) were compared file by file: every file named in the C# comments is the same, except `CameraSensorComponent.cs` (4.2.0 keeps a list of sensors) |
| `mlagents-envs` (Python) | **1.1.0** from PyPI, Python 3.10.1 to 3.10.12 | both ends speak communicator API **1.5.0** (C# `Academy.cs` `k_ApiVersion`, Python `environment.py` `API_VERSION`); the 4.2.0 package's `Installation.md` lists `mlagents-envs` 1.1.0 for Unity package 4.0.x to 4.2.x; the modules the bridge uses (`environment.py`, `base_env.py`, `rpc_utils.py`, `side_channel/*`, the protobuf messages) are byte-identical in 1.1.0 and in the release/4.2.0 source (1.2.0.dev0, not on PyPI). The tests pass against both |

IndustryNav installs `mlagents-envs` from a source checkout instead; either works with the same 4.x package.

## How it works

### The transport and the port

- gRPC over TCP. **Python is the server, Unity is the client**: `mlagents_envs` opens the port
  (`rpc_communicator.py`, `add_insecure_port("[::]:" + port)`, all network interfaces, no password), and Unity's
  Academy connects to `localhost:port` (`RpcCommunicator.cs`).
- **Editor: port 5004** (`UnityEnvironment.DEFAULT_EDITOR_PORT`; on the Unity side Project Settings > ML-Agents,
  "Connect Trainer" on and "Editor Port" 5004, the defaults). Start Python first, then press Play within
  `timeout_wait` seconds: Unity tries to connect once, when the first Agent starts, and if nobody answers it
  logs "Couldn't connect to trainer on port 5004 ... Will perform inference instead" and the cart is driven by
  the keyboard for the rest of that Play.
- **Built player: port 5005 + worker_id**, passed on its command line as `--mlagents-port` by `mlagents_envs`,
  which also launches the player. Run several players with different `worker_id`s.
- Closing the Python side (`env.close()`) makes Unity quit: the Editor leaves Play mode (`Academy.cs`,
  `OnQuitCommandReceived`).
- Only use it on a network you trust: the port is open to anyone who can reach the machine.

### Behavior name and behavior spec

- A **behavior name** groups agents that share one policy. Ours is `CampusCart`; ML-Agents adds the team id, so
  Python sees **`CampusCart?team=0`** (`BehaviorParameters.FullyQualifiedBehaviorName`). IndustryNav's is
  `WarehouseAgent?team=0`.
- A **behavior spec** is what Unity tells Python about that behaviour when it connects: the list of observations
  (name and shape of each) and the actions (how many continuous numbers, which discrete branches). Ours:

| | Name | Shape | Contents |
| --- | --- | --- | --- |
| observation 0 | `ego` | (3, 360, 640) | the forward camera, channels first, float32 0 to 1 |
| observation 1 | `VectorSensor_size4` | (4,) | east m (Unity +X), north m (Unity +Z), heading rad (0 = east, left positive), forward speed m/s |
| actions | | 3 continuous | `[move, strafe, look]`, IndustryNav's layout: move m/s forward, strafe ignored, look deg/s **to the right** |

  ML-Agents sorts observations by name (`SensorUtils.SortSensors`), so `ego` comes first; `unity_bridge` finds
  both by name. `CampusEnv.step(forward, turn)` takes turn in rad/s, left positive, and sends `look = -degrees(turn)`.
  The four numbers of observation 1 are the simulator's truth; the real cart cannot measure them like that.
  No reward is defined: it is always 0.

### The life of one step

1. Python: `env.step(0.5, 0.1)` builds the action row `[0.5, 0, -5.73]`, calls `set_actions("CampusCart?team=0",
   ActionTuple(continuous=...))` and `step()`. `mlagents_envs` sends one message: the actions, any queued
   side-channel bytes (environment parameters, our channel), and the command STEP.
2. Unity has been waiting inside a physics step (`FixedUpdate` > `Academy.EnvironmentStep` > `DecideAction` >
   `RpcCommunicator.Exchange`). It hands the side-channel bytes to their channels first, then any RESET command,
   then stores the action for the cart (`RpcCommunicator.cs`, `UpdateEnvironmentWithInput`).
3. Still in that physics step, `CartAgent.OnActionReceived` turns move and look into two wheel speeds limited by
   cart.json (`max_speed` 0.60 m/s a wheel, `max_accel` 1.0, `max_decel` 2.2 m/s²: `DiffDrive.cs`, as Gazebo's
   diff-drive plugin did) and hands them to the running gear (`CartRunningGear.cs`, since 18 Dec): each driven
   wheel's hinge motor aims at its speed with at most the torque the motor has at that speed (`WheelMotor.cs`,
   below), and Unity's physics moves the cart on its tyres. Without every number the running gear needs in
   cart.json, the first model runs instead (the body's speed set every step, frictionless wheels), with a warning.
4. The Decision Requester asks for a new decision every 5 physics steps and, in between, repeats the last action
   ("Take Actions Between Decisions"). With Unity's default fixed step of 0.02 s, **one Python step is 0.1 s**.
5. On the 5th step the agent collects observations: the camera renders into a 640 × 360 texture, it is
   PNG-encoded, the four numbers are added (`CollectObservations`), and Unity sends them and waits again.
6. Python decodes the PNG (`rpc_utils.process_pixels`: Pillow, divided by 255, channels first) and
   `CampusEnv` returns `StepResult(rgb=(360, 640, 3) uint8, vector, reward=0, done, ...)`.

The simulation advances in fixed 0.02 s steps whatever the wall clock does: while Python thinks, Unity waits.

`reset(spawn=...)` is the same exchange with the command RESET: Unity reads the spawn parameters, calls
`OnEpisodeBegin` (teleport, wheel speeds to zero), replies with a SpawnAck on our side channel, and sends the
first picture of the episode one physics step later.

### Where the images come from

ML-Agents' `CameraSensor` (on the cart: a `CameraSensorComponent` named `ego`, set up by `CartCameraRig`) renders
the child camera `EgoCamera` by hand into a temporary RenderTexture of the observation's size, reads it into an
8-bit RGB texture and PNG-encodes it (`Sensors/CameraSensor.cs`). The camera sits at `sensors.camera.pose` from
cart.json (just ahead of the drive axle, looking straight ahead) and covers `hfov_deg` 69° across the
picture; Unity cameras take the vertical angle, so `CartCameraRig` sets 42.3° for 640 × 360. The size comes from
cart.json (640 × 360) unless the Cart Camera Rig's Width and Height are set, or a built player gets IndustryNav's
`--ego-width W --ego-height H` (`CampusEnv(ego_size=(W, H))`).

`unity_bridge.observations.visual_to_rgb` turns the (3, H, W) float picture back into the (H, W, 3) bytes Unity
encoded; a test checks every byte value 0 to 255 through the real `rpc_utils`.

Not checked: in a linear-colour project the bytes are the sRGB-encoded picture (what you see on screen).
IndustryNav says so for theirs (`decode_depth_observation_meters`), we have not looked at a frame.

### Side channels and environment parameters

Both ride along with every exchange, outside the observations and actions.

- **Environment parameters** (ML-Agents' own channel, `EnvironmentParametersChannel`): Python sets named floats,
  Unity reads them with `Academy.Instance.EnvironmentParameters.GetWithDefault(name, default)`. Unity keeps the
  last value of each name for the rest of the run. `CartAgent` reads them at the start of every episode:

| Name | Meaning (IndustryNav's names where they exist) |
| --- | --- |
| `spawn_x`, `spawn_y`, `spawn_z` | Unity world position of the cart's origin (on the ground under the drive axle). NaN: keep the scene's CartSpawn value. `spawn_x`/`spawn_z` without `spawn_y`: Unity puts the cart 2 cm above the lowest collider below that point |
| `spawn_rot` | yaw in degrees, Unity's sense: 0 = north (+Z), 90 = east (+X). `Spawn.from_campus(east, north, heading)` converts a ROS heading |
| `use_ai_control` | 1 (default): Python drives. 0: the keyboard drives and Python only watches |
| `move_scale`, `look_scale` | ours: multiply the incoming move and look (CampusEnv sends 1) |

  `CampusEnv.reset()` always sends all four spawn values, NaN for the ones you leave out, because a value once
  sent would otherwise stay.
- **Our side channel** `CampusSideChannel` (id `6a53b62b-31f3-46bd-8463-32dea0e24cf0`), every message an int32
  number and then its fields:

| No. | Direction | Fields | Used for |
| --- | --- | --- | --- |
| 1 Status | Unity to Python | string | log lines, e.g. `episode_begin x=... yaw_deg=... ai=1`; in `StepResult.statuses` |
| 2 ResetRequest | Python to Unity | none | `env.request_episode_end()`: the cart ends its episode at the next step (`done=True`) and respawns |
| 3 SpawnAck | Unity to Python | float32 x, y, z, yaw_deg, bool ai_control | `env.spawn_ack`: where Unity really put the cart (after the ground search) |
| 4 Text | Python to Unity | string | `env.channel.send_text("...")`: a line in the Unity console |

  Strings are ASCII; any other character arrives as `?` (C# `Encoding.ASCII`).

## How to run ours

### Unity side (once)

1. Unity 6 (6000.3). Add the package from disk: Window > Package Manager > + > Add package from disk >
   `unity/com.pnw.campus-sim/package.json`. It pulls in `com.unity.ml-agents` 4.2.0, glTFast and AI Navigation.
2. In the repo: `python tools/unity_export.py`. It writes `campus.glb`, `campus_manifest.json` and `cart.json`
   into `unity/com.pnw.campus-sim/Campus/`.
3. **PNW > Build Campus Scene** (the campus and the `CartSpawn` object at the start of the route:
   `docs/unity/campus-import.md`), then **PNW > Add Cart To Scene**, then save the scene. Without a CartSpawn the
   cart is put at the world origin.
4. What the menu builds, in case you check or rebuild by hand (object `CampusCart`):
   - Rigidbody: mass and centre of mass from `cart.json`, Automatic Center Of Mass off, Interpolate **None** (interpolation would make the camera lag the physics), not kinematic.
   - Behavior Parameters: Behavior Name `CampusCart`, Team Id 0, Behavior Type **Default** (Python when one is
     listening, else the keyboard), Space Size 4, Stacked Vectors 1, Continuous Actions 3, Discrete Branches 0.
   - Decision Requester: Decision Period 5, Take Actions Between Decisions on.
   - Cart Agent: Cart Json = `cart.json`, Wheel Colliders = the four wheel spheres. Cart Camera Rig: Width and
     Height 0 (= cart.json). Camera Sensor: name `ego`, Observation Stacks 1, Compression PNG, Grayscale off.
   - Children: `Body` (four box colliders: frame, bucket, mast, front post), `WheelLeft`, `WheelRight`, `CasterLeft`, `CasterRight`
     (sphere colliders), `EgoCamera`.
5. Defaults that matter, all left as Unity ships them: Project Settings > Time > Fixed Timestep 0.02;
   Project Settings > ML-Agents > Connect Trainer on, Editor Port 5004.
6. Keyboard (only when no Python is connected, or `use_ai_control` 0): W forward at `service_speed`, S back at half,
   A and D turn at 1 rad/s. With "Active Input Handling" set to the Input System package, the package's
   `.asmdef` defines `PNW_CAMPUS_SIM_INPUT_SYSTEM`; with the old Input Manager, `Input.GetKey` is used.

### Python side

```bash
# Python 3.10.1 to 3.10.12 (mlagents-envs 1.1.0's own limits)
uv venv --python 3.10.12 .venv-unity
uv pip install --python .venv-unity/bin/python "./unity_bridge[test]"
source .venv-unity/bin/activate

python -m pytest unity_bridge/tests           # 63 tests, no Unity needed

# Drive with the demo model; start this, then press Play in the Editor within 120 s
python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower \
    --steps 300 --save-frames runs/first-try
# frames: runs/first-try/frame_000000.png ...; one row per step: runs/first-try/steps.csv

# A built player instead of the Editor (File > Build Profiles); it is launched for you
python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower \
    --file-name builds/campus.x86_64 --ego-size 640x360

# Your own model: any function frame -> (forward m/s, turn rad/s) or {"forward": ..., "turn": ...}
python -m unity_bridge.run_vision --model mypackage.mymodel:act
# The team's detector, if the `perception` package is installed (interface assumed, see the module)
python -m unity_bridge.run_vision --model unity_bridge.perception_adapter:drive
```

A first check that Unity and Python see each other, without any of our code:

```python
from mlagents_envs.environment import UnityEnvironment
env = UnityEnvironment(file_name=None)   # then press Play
env.reset(); print(list(env.behavior_specs))   # expect ['CampusCart?team=0']
env.close()
```

`walkway_follower` steers to the middle of the light-grey ground in the bottom 40 % of the picture. It shows the
plumbing; its thresholds are chosen by eye and it has never seen a Unity frame. `--save-frames` writes the frames
and the true pose of every step, which is what a report needs as evidence (labelled simulation only).

To run the C# checks again (needs Mono: `csc` and `mono`):
`bash unity_bridge/tests/csharp/run.sh /path/to/ml-agents` rewrites `unity_bridge/tests/data/csharp_golden.json`.

## Verified against source versus never run in Unity

| What | Status | How |
| --- | --- | --- |
| Side-channel bytes, both directions | **run outside Unity** | `CampusSideChannel.cs` compiled with ML-Agents 4.2.0's own `SideChannel.cs`, `SideChannelManager.cs`, `OutgoingMessage.cs`, `IncomingMessage.cs` under Mono 6.12; the bytes it wrote and read are the golden file the Python tests compare byte for byte with the real `mlagents_envs` classes (33 C# checks, 11 Python tests) |
| Environment parameters, NaN meaning "scene value", last value wins | **run outside Unity** | ML-Agents' C# `EnvironmentParametersChannel.cs` and `EnvironmentParameters.cs` fed Python's exact bytes under Mono |
| `DiffDrive` arithmetic | **run outside Unity** | compiled under Mono with `Mathf.Abs/Max/Sign/MoveTowards` copied from UnityCsReference |
| `CartConfig` field names against the real cart.json | **run outside Unity**, with a stand-in for JsonUtility | `/tmp/ue_try/cart.json` (schema 1, commit `279700c`) parsed into `CartConfig` by a reflection stand-in; mass and centre of mass equal `tools/gen_model.py mass_and_com` (16.88 kg, x −0.1636, z 0.2554) |
| Picture decoding and layout (3, H, W), 0 to 1, back to bytes exactly | **run** | real `rpc_utils.process_pixels` / `steps_from_proto` on protobuf messages built as `GrpcExtensions.GetObservationProto` builds them |
| Action layout, ActionTuple shape, behaviour name, observation names | **run** (Python) / read (C#) | real `ActionSpec._validate_action`; the C# constants are parsed from the .cs files by a test |
| `CampusEnv` reset / step / episode end / errors | **run against a fake Unity** | `unity_bridge/tests/fake_unity.py`: real protobuf, real side-channel manager, crude cart |
| Every other Unity and ML-Agents call in the C# (Agent overrides, BehaviorParameters, DecisionRequester, CameraSensorComponent, Rigidbody, PhysicsMaterial, Physics.RaycastAll, Camera, JsonUtility, Undo, AssetDatabase, MenuItem, Input) | **read in source only** | the file is named in a comment above each call |
| `ENABLE_INPUT_SYSTEM` / `ENABLE_LEGACY_INPUT_MANAGER` | read in the Input System manual (web, 1.11) | not in the sources on this machine |
| The C# compiling in Unity 6000.3 with ML-Agents 4.2.0 | **run in Unity** (10 Dec) | [first run](../reports/2026-12-10-unity-first-run/README.md) |
| The camera rendering in the project's render pipeline (`Camera.Render()` from `CameraSensor`), the picture's colours, frame rate | **never run** | |
| The cart's physics: motored wheels on the torque line, tyre friction, swivel casters; ramps, curbs, slopes, stability | **run in Play mode** (18 Dec) | compared with the Gazebo tests in [The cart in Play mode tests](#the-cart-in-play-mode-tests): ramps, curbs, braking, the lawn and the route as Gazebo; slow lips and tipping not; never compared with the real cart |
| Ground search at spawn and `CartSpawn` placement | **run in Play mode** (18 Dec) | the cart tests start from them |
| Adding the cart to the scene | **run in Unity** (10 Dec) | through `CampusBatch.BuildAll`; its Undo was not tried |
| A connection between Python and Unity, in the Editor or a player; `--ego-width` on a player; keyboard driving | **never run** | |

## The cart in Play mode tests

`Tests/PlayMode/CartDriveTests.cs` and `CartCampusTests.cs` (helpers in `CartTestKit.cs`) rebuild the Gazebo tests
that `CLAUDE.md` section 6 named as the last evidence, with their pass criteria. They load the scene `BuildAll`
saved, take its cart, remove its `DecisionRequester` and drive it through `CartAgent.OnActionReceived` (Python's
entry point) every physics step; walking people, cars, riders and the car park are switched off, as Gazebo had
none; time runs 40 times faster, the physics step stays 0.02 s. Each logs one `[CartTest]` line.
`unity test unity/CampusSim --mode PlayMode --filter Pnw.CampusSim.Tests.Cart` (about 40 s after the load).
First run, 18 Dec, scratch copy of the project, SIMULATION ONLY:

| Test | Unity | Gazebo at `gazebo-final` | Result |
| --- | --- | --- | --- |
| `Lip_20mmAt06_CrossesBumpStepAndRamp` (lips 13, 20, 25, 30 mm x 0.3, 0.5, 0.6, 0.85 m/s on `gen_world.py`'s track) | 20 mm at 0.6 m/s crossed, 0.17 m off line on the step; nothing tipped over (worst pitch 6.4, roll 4.5 deg on the bump) | CI: 20 mm at 0.6 m/s | pass |
| `Lip_SlowCasterStall_ReproducesGazebo` | crosses all 16 cells | stopped by 20 mm at 0.3, 25 mm up to 0.5, 30 mm up to 0.6 m/s (`2026-12-04-lip-margin` sweep) | **fails**, 6 of 13 cells differ |
| `BrakeTip_FromTopSpeed_StopsWithoutLiftingCasters` (flat and down 1:12; empty, 5 kg, 5 kg at the rim) | stops in 0.14 to 0.17 m, nose 0.00 deg extra | stops in 0.18 to 0.25 m, no lift | pass |
| `BrakeTip_TipsBeyondHandLimit` (flat, 5 kg at the rim, braking twice the 5.4 m/s2 hand limit, cap at stall) | 6.8 m/s2 reached, nose 0.00 deg | (not run there) | **fails** |
| `Curb_StopsTheCartAndRampsLetItUp` (four straight curbs found by rays near (-70, -150), two route ramps, 0.6 m/s) | ramps climbed (5.83 m, base 0.15 m); at all four curbs the cart stands on its nose (pitch 90 deg, base 0.30 m) | 6 of 6 | **fails**, 2 of 6 |
| `Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk` (0.6 m/s, cap 2.29 N.m) | walk 5.88 m, lawn 3.68 m (0.63), off the walk 4.51 m, back onto the walk, one side pulled 3.39 m | 5.91, 2.92 (0.49), 3.57, back, 2.83 m (2.26 N.m, 9 Dec) | pass |
| `Route_SulbToCalumet_StaysOnThePaths` (pure pursuit, lookahead 1.5 m, 0.9 m/s asked) | reached in 383 s, 0.0 m on lawn, 0.40 m furthest from the line, largest pitch 18 deg | 9 Dec: 0 m, 0.32 m, pitch 4.8 deg; failed later with over 2 m on lawn | pass |

Why three failed, all from the first model's `CartAgent.Drive`: the body's forward speed was set every step and the
wheels were frictionless, so (1) nothing limited the push that lifts a caster over a lip; (2) braking changed the
speed at the centre of mass and made no nose-down moment; (3) against a 0.15 m curb the drive kept pushing without
limit and turned the cart onto its nose.

### The drive since 18 Dec: running gear

`CartRunningGear.cs` builds, from cart.json, what `tools/gen_model.py` built for Gazebo (tag `gazebo-final`):

| Part | Numbers | Source |
| --- | --- | --- |
| Body | `body.mass` at `body.com`, from `cart.json`; Gazebo's box inertia; collision boxes frame, bucket, mast, front post | params (cart.json `body`, copied whole since 18 Dec); boxes as `gen_model.py` |
| Driven wheels | 0.83 kg, r 0.096 m, solid-cylinder inertia, hinge to the body, axle damping 0.01 N.m.s/rad | params; damping chosen, from the Gazebo model |
| Motors | hinge motor aiming at the ramped wheel speed; torque at most `min(limit, stall x (1 - w/w0))` helping, `min(limit, stall x (1 + w/w0))` braking: stall 9.18 N.m, no load 84 rpm, limit `sim_torque_limit` 4.59 N.m (`WheelTorqueLimitNm` changes it) | params; the DC line is ours: Gazebo had a flat 4.59 N.m cap |
| Casters | fork 0.5 kg on a swivel pin (`pin_x`, `pin_y`, 0.05 m above the axle; inertia 3e-4, 3e-4, 2e-4; damping 0.005), wheel 0.5 kg, r 0.075, `trail` 0.04 behind, axle damping 0.002 | params; fork height, inertia and dampings chosen, from the Gazebo model |
| Tyres | friction 0.9 static and dynamic, combined with the ground by Maximum (the tyre's number is the contact's, as in Gazebo's DART build); sphere colliders of the wheel's radius | params; combine ours |
| Solver | 0.02 s step, 100 position and 100 velocity iterations, contact offset 0.02 m, spin limit 200 rad/s | ours (fewer iterations let a stopped cart creep down a 1:12 ramp: 0.039 m/s at 30/10) |

At 0.85 m/s, the limit until 26 Dec, the wheel turned at 81 of the motor's 84 rpm and each motor had only 0.31 N.m left. At
today's limit of 0.60 m/s on the 192 mm wheel it turns at 60 rpm and has about 2.6 N.m left (by the torque line; the drive tests have not run since). The lawn's drag is applied as forces at the wheels and the
motors answer it (`LawnDrag.cs`). `CartAgent.SetPayload(kg, at)` adds a load at a point on the cart;
`CartAgent.PlaceAt(position, rotation)` moves the cart and its running gear together. The ML-Agents actions and
observations are unchanged.

Tried and dropped: convex-mesh cylinder tyres, Gazebo's shape (48 and 16 flats). They made 10 of 13 lip cells agree,
but coasting from 0.6 m/s with the motors off they slowed the cart at 0.6 m/s² or more on the walk and the lawn
(spheres: 0.085 m/s², the joints' damping), so on the lawn at 2.29 N.m the cart crawled at 0.05 m/s: PhysX's
convex-on-mesh rolling, not a tyre. A 0.005 s step instead of 0.02 s did not bring the lips closer (6 of 13).

Second run, 18 Dec, the running gear, same scratch project and campus, SIMULATION ONLY:

| Test | Unity | Result (first model) |
| --- | --- | --- |
| `Lip_20mmAt06_CrossesBumpStepAndRamp` | crossed, 0.04 m off line on the step, nothing tipped (worst pitch 3.9, roll 3.6 deg) | pass (pass) |
| `Lip_SlowCasterStall_ReproducesGazebo` | 7 of 13 agree: crossed 20 mm at 0.3, 25 mm at 0.3 and 0.5, 30 mm at 0.5 and 0.6 (Gazebo stalled); stopped by 30 mm at 0.85 (Gazebo crossed). The slow caster meets the lip alone, swivels up to about 57 degrees and climbs within a second | **fails** (fails, 7 of 13) |
| `BrakeTip_FromTopSpeed_StopsWithoutLiftingCasters` | 2.5 m/s² reached in all six cases, stops in 0.155 to 0.168 m, nose 0.05 to 0.07 deg extra, no lift | pass (pass) |
| `BrakeTip_TipsBeyondHandLimit` (cap at stall) | 10.8 asked, 7.2 m/s² reached (briefly; stop 0.056 m in 0.26 s), nose down 1.37 deg, casters stay down | **fails** (fails: 6.8 reached, nose 0.00) |
| `Curb_StopsTheCartAndRampsLetItUp` | all four 0.15 m curbs stop the cart level (base 0.000 m, pitch 0.0 to -0.1 deg); both ramps climbed to 0.150 m | pass (failed, 2 of 6) |
| `Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk` (2.29 N.m) | walk 5.88 m, lawn 3.26 m (0.55), back onto the walk, one side pulled 2.99 m | pass (pass) |
| `Route_SulbToCalumet_StaysOnThePaths` | reached in 385.6 s, 0.0 m on lawn, 0.36 m furthest, largest pitch 15.6 deg | pass (pass) |
| `Campus_PlaysWithPeopleCarsBellAndFlags` | | pass (pass) |

EditMode 103 passed, 4 skipped; `unity_bridge` 63 passed. The lips and tipping stay with the Gazebo tests at
`gazebo-final`. Since the cart got heavier (27 Dec) the lawn test passes only with a short motor burst, 4.59 N.m, on the way back onto the walk.
With the 2.29 N.m a motor may give all day it stays on the lawn, whose drag is chosen, not measured (`log/BLOCKERS.md`).

## Differences from IndustryNav's contract

| | IndustryNav | Ours |
| --- | --- | --- |
| Behaviour | `WarehouseAgent?team=0` | `CampusCart?team=0` |
| Scenes | one build with 24 scenes, `scene_id` parameter | one scene, no `scene_id` |
| Actions | `[move, strafe, look]`, a distance and an angle per step for a walking character (`forward` 15, `turn right` 22.5) | same layout and signs; move is m/s, look is deg/s, limited and ramped by the cart's drivetrain. Their numbers would just drive the cart at full speed |
| Observations | `ego` RGB, `depth`, `minimap`, picked by position (`MODALITY_TO_IDX`) | `ego` RGB and a 4-number pose vector, picked by name |
| Spawn | `spawn_x/y/z/rot` (y usually 0.5), or minimap pixels `spawn_px/py` | `spawn_x/y/z/rot`; NaN = scene value; no y = on the ground |
| Target | `target_px/py` in minimap pixels, acknowledged on `TargetSideChannel` | none yet |
| Side channels | `BoundsSideChannel`, `TargetSideChannel` (opcodes 1001, 1002) | `CampusSideChannel` (1 to 4) |
| Other parameters | `dynamic_objects_enabled`, human/vehicle/robot speeds, lighting | `move_scale`, `look_scale` |
| Engine settings | always sets quality level 3, screen size, time scale 1 | time scale only when asked |
| Decoder | patches `rpc_utils` for a CHW/HWC mismatch in their build | not needed |
| Camera size | `--ego-width/--ego-height`, 512 × 512 default | same arguments; default from cart.json, 640 × 360 |

### What their depth camera would need here

ML-Agents' camera sensors only send 8-bit colour or grey (`CameraSensor` and `RenderTextureSensor` read into an
RGB24 texture). IndustryNav draws linear depth divided by 20 m with its own HDRP shader into a colour target and
decodes it in Python (`decode_depth_observation_meters`), which gives 8-bit steps. For ours:
1. a second camera at the ego pose (or the same one) that writes depth: a replacement shader or a render-pipeline
   pass for our pipeline;
2. a sensor named `depth`: either a `CameraSensorComponent` with Grayscale on (8 bits, like theirs), or better a
   small custom `ISensor` that reads a float RenderTexture and writes metres uncompressed (1 × H × W float32,
   0.9 MB a frame at 640 × 360), so Python gets metres without decoding;
3. a decoder in `unity_bridge/observations.py` and a test like the picture's;
4. the real camera's depth spec in `params/cart.yaml` (the OAK-D Lite's), so the simulated one is not invented.

### What their minimap would need here

1. an orthographic camera looking down on the campus, its size and position chosen so that a pixel maps to
   east/north metres (our frame is already east = +X, north = +Z at 1:1, so the mapping is a scale and a shift);
2. a `CameraSensorComponent` named `minimap` with its own size;
3. the pixel/world mapping on both sides (their `MinimapWorldMapper` and `find_exact_map_bounds`) and a test;
4. if the benchmark gives targets in minimap pixels: `target_px/target_py` parameters, a target marker, and an
   acknowledgement message on our side channel (their `TargetSideChannel` does this), plus a reach test.
