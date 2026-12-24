# Life on the Unity campus: layers, doors, people, lawn drag, a walk-around camera, URP

**Simulation only.** Nothing here is measured on PNW's campus. It was written on 10 Dec 2026 on a machine
without a Unity Editor; what was checked then, and how, is in
[Verified against source, and never run](#verified-against-source-and-never-run). Later that day it was built
inside Unity on Jih's Mac (`docs/reports/2026-12-10-unity-first-run/`): it compiles, the layers load, 76 doors
have controllers, both NavMeshes bake and the EditMode tests pass. **Not run yet: Play mode**, so no door has
opened, no person has walked and no lawn drag has acted on the cart in Unity (README, First run, step 7).

**17 Dec 2026:** the landmarks layer, the clock and bell, flags, traffic, people on the walkway graph, the sky and
the backdrop were added and run in Unity 6000.3.30f1 on a scratch copy of the project: BuildAll and Report with no
errors, 74 of 74 EditMode tests, and **Play mode once, headless** (`unity test <project> --mode PlayMode`,
`Tests/PlayMode/CampusPlayModeTests.cs`): 12 s of simulation with no exception, 12 people walked, 10 cars drove,
the bell swung 9 deg when rung, 2 flags waved. Lawn drag and doors opening were still not watched in Play mode.
Lawn drag since 18 Dec: `CartCampusTests.Grass_*` in Play mode ([python-bridge.md](python-bridge.md#the-cart-in-play-mode-tests)).

**17 Dec 2026, later:** the campus's day: the sun, sky and haze follow the clock, 58 lamp lights come on at dusk,
people sit on the benches and tables and stand in groups at doors, some walk in pairs or threes, six cyclists ride,
and cars park in and leave the 33 empty stalls of the east car park; the tree crowns' under sides and the haze were
fixed. Run the same way (scratch project, Unity 6000.3.30f1): BuildAll and Report with no errors; 90 of 92 EditMode
tests pass (one skipped as before, one failure in a landmark collider that is not part of this work: see the
LOG); Play mode once, headless, no exception: 25 sitting, 5 standing at doors, 6 riders all rode, 14 cars parked,
lamps 0 of 17 groups lit by day and 17 of 17 at 21:30. Frame time on Jih's Mac (Metal): 0.4 ms of scripts and
physics per frame in Play mode (batch mode renders nothing), 5.5 to 6 ms to render one 1280 x 720 view at the
cart's height, noon or night. Pictures: [Daylight and lamps](#daylight-and-lamps).

**18 Dec 2026:** the day's rhythm (class changes on the hour and half hour, quiet in class, busy at lunch, nearly
nobody at night: [The day's rhythm](#the-days-rhythm)), people through the buildings' doors
([Through the doors](#through-the-doors)) and, only with the private interiors layer, people and lights inside
([Inside](#inside-private-interiors-layer-only)). Run on a scratch copy (Unity 6000.3.30f1), with and without the
interiors layer: BuildAll and Report with no errors; EditMode 117 passed and 4 skipped without it, 120 and 1 with
it (14 new tests in `CampusRhythmTests.cs`, the room in them synthetic); Play mode `CampusPlayModeTests` and the new
`CampusRhythmPlayTests` pass both ways: at 10:52, 34 of the 60 of the 10:50 change were out of doors with up to 20
doors open at once; at 21:32, 10 people about and, with the interiors, 40 of 388 light groups lit (388 by day).
Scripts 0.13 ms a frame in the change (`BehaviourUpdate`, mean; 0.7 ms a whole frame in the Editor, batch mode);
the people were the cost of the slower view at cart height (17 Dec: 5.5 to 6 ms): at 10:52, 130 people of about 20
parts each nearly doubled its batches (1736 without them, 5160 with) and added 1950 shadow casters, 7.7 ms against
5.2 ms with them hidden. With levels of detail and no shadows from their smallest parts: 3391 batches, 4411 casters,
6.3 to 7.1 ms (best of 5 x 20 renders, same run; Editor timings vary by about 1 ms between runs). Simulation only.

Jih (9 Dec): "dont use gazebo as reference, that one sucks. build grass, paths, buildings, doors, etc add
animations, collisions". Jih (9 Dec, on grass): "the cart stay on path, if it deviates then yes, it should
struggle." This page covers the Unity side of that: how the look layers of [layers.md](layers.md) get into the
scene, and what moves in it.

## Menus

| Menu | What it does | Code |
| --- | --- | --- |
| **PNW > Build Campus Scene** | the campus scene, now with the look layers, physic materials, doors, two NavMeshes and walking people (11 steps, below) | `Editor/CampusSceneBuilder.cs` |
| **PNW > Campus Report** | what the open scene holds; now also which layers are in it, the door count and the cart's NavMesh | same |
| **PNW > Add Cart To Scene** | the cart, now with `LawnDrag` and a `NavMeshObstacle` | `Editor/CartBuilder.cs` |
| **PNW > Add Walk-Around Camera** | a person-height camera to walk the campus in Play mode | `Editor/WalkAroundCameraMenu.cs` |
| **PNW > Set Up URP** | switches the project to URP in one go | `Editor/CampusUrpSetup.cs` |
| (no menu) | the same, run by an agent from the Unity CLI, plus screenshots and a JSON report: [Driving it from the CLI](#driving-it-from-the-cli) | `Editor/CampusBatch.cs` |

## PNW > Build Campus Scene, step by step

Steps 1 to 5 are as before ([campus-import.md](campus-import.md) section 4), with a physic material on every
truth-layer collider. New:

**6. Layers** (`Editor/CampusLayerLoader.cs`). For ground, buildings, props and landmarks, in that order, when both
`Campus/campus_<layer>.glb` and `campus_<layer>_manifest.json` are there: instantiate the GLB beside the truth
layer at the same pose; check its `anchor_origin` is on the truth layer's within 1 mm; turn off any Animator or
Animation glTFast added; for every manifest node put a `CampusSurface` (with the layer and `building_id`), the
renderer on or off, the collider the manifest asks for, the physic material of its surface, and static flags
when `"static": true`; then turn off the truth layer's renderers in `hides_render_groups` and remove its
colliders in `replaces_collider_groups`. The landmarks layer then switches off every node of the earlier layers in
its `replaces_nodes` (renderers off, colliders removed), puts a `LandmarkMotion` on every node of its `motions` and
a `FlagWave` on every flag ([layers.md](layers.md), "Landmarks").

| `collider` | What the node gets |
| --- | --- |
| `mesh` | a `MeshCollider` on each of its mesh objects, not convex |
| `convex` | a convex `MeshCollider` on each mesh object (cars) |
| `box` | one `BoxCollider` on the node, fitted to all its meshes in the node's own frame (benches, posts, door leaves) |
| `none` | no collider (looks only: the ground layer, trim, paving) |

A missing layer (neither file) changes nothing: the truth layer stands for it. A half-present or broken layer is
skipped with a red line in the Console, and the truth layer stands for it too. glTFast imports a GLB that has
animations (the buildings layer has one per door) with the glTF scene as the main object and the root node
under it, plus an Animator (`GltfImporter.cs`, `GameObjectInstantiator.AddAnimation`), so the root is found by
name.

**7. Doors** (`Editor/CampusDoorBuilder.cs`, `Runtime/Life/DoorController.cs`): below.

**8. Light**, and a global `PostProcessVolume` with the campus tonemapping profile once PNW > Set Up URP has been
run.

**9. CartSpawn** as before.

**10. NavMeshes and people.** Two `NavMeshSurface`s and a `CampusPeople` object with `Pedestrians`:

| Surface | Agent type | Walkable | Cut out |
| --- | --- | --- | --- |
| `CampusNavMesh` | Humanoid (id 0, Unity's default: radius 0.5 m, height 2 m) | walks | lawns, buildings, structures, furniture, trees, parked cars |
| `CampusNavMeshCart` | **PNW Cart** (made by the builder) | walks **and roads** | the same, and curb faces |

How the cart's agent type is made (`Editor/CampusNavMeshAgents.cs`): exactly as the AI Navigation package's own
Navigation window does it (`Editor/NavigationWindow.cs` of 2.0.17, `AddAgentType`): `NavMesh.CreateSettings()`,
then the project's `NavMeshProjectSettings` (from `Unsupported.GetSerializedAssetInterfaceSingleton`) edited as
a SerializedObject: name "PNW Cart" in `m_SettingNames`, and in `m_Settings`: radius = half the envelope width +
0.02 m (0.30 m), height = envelope height (0.875 m), step 0.05 m (a third of a curb: curbs stay walls, the 1:12
ramps are followed), max slope 10 deg (a 1:12 ramp is 4.8 deg). An existing "PNW Cart" is reused and rewritten.
It lives in `ProjectSettings/NavMeshAreas.asset`: **commit that file** after the first build.
How roads reach only the cart's mesh: each road and curb object gets a `NavMeshModifier` whose affected-agents
list (`m_AffectedAgents`, no public setter in 2.0.17, written through SerializedObject) holds only the cart's id;
both surfaces collect only marked objects, so the people's bake never sees roads (it stops at every curb, as
before) and the cart's does. Step 10's Console line says how many route waypoints lie within 0.5 m of each mesh:
the route's stretch on the service drive should be on the cart's and off the people's. The cart is not a
NavMeshAgent; this mesh is for planning and for checking the route. Simulation only.

**11. Life** (`Editor/CampusLifeBuilder.cs`): the `CampusLife` object with the clock and, when
`Campus/campus_life.json` is there, its streets, crossings and walkway graph (`CampusLifeData`); the sky, haze and
ambient light; rounded, lighter tree crowns; the backdrop beyond the model's edge; and `CampusTraffic`, a pool of 16
cars copied from the parked cars of the props layer. Then (`Editor/CampusLifeExtrasBuilder.cs`) `CampusDaylight`
and the seats (`CampusLifeSpots`) on `CampusLife`, `CampusLamps`, `CampusParking` and `CampusCyclists`. Below.

**12. Save.**

## Physic materials

One `PhysicsMaterial` per surface kind, in `Assets/Settings/CampusPhysics/Campus_<Name>.asset`, rewritten from the
table in `Runtime/Campus/CampusPhysicsMaterials.cs` on every build (so that table is the only place the numbers
live), and put on every collider of that kind in every layer. **Every number is chosen, not measured.** Combine
mode Average, bounciness 0.

| Surface | Dynamic | Static | What |
| --- | --- | --- | --- |
| walk | 0.70 | 0.80 | concrete walkway, dry |
| lawn | 0.35 | 0.45 | mown grass, dry |
| road | 0.70 | 0.80 | asphalt, dry |
| curb | 0.70 | 0.80 | concrete curb face and top |
| building (and structure) | 0.50 | 0.60 | brick, concrete and glass walls, roofs, floors |
| door | 0.30 | 0.40 | glass and aluminium door leaf |
| vehicle | 0.30 | 0.40 | painted steel and glass of a parked car |
| furniture | 0.45 | 0.55 | painted metal, wood and concrete benches, bins, posts |
| tree | 0.60 | 0.70 | tree bark |

What they do **not** touch: the cart's drive. Its wheel colliders carry a frictionless material with Combine =
Minimum (`CartAgent.ConfigureBody`), its speed comes from its drive model, and the lawn's hold on it is
`LawnDrag` below, not the lawn's friction. People are kinematic and the walk-around camera is a
CharacterController: neither uses friction. What they do touch: the cart's body box scraping a wall, a bench or a
car, and anything dynamic added later.

## Doors

`DoorController`, one per door of `campus_buildings_manifest.json` (76 doors, 109 leaves in the file of 10 Dec,
67 swinging, 9 overhead). Built in step 7:

- leaves: the manifest's `leaf_nodes`; each leaf's hinge is `hinge_l` or `hinge_r` (by the `_l` / `_r` at the end
  of its name, else by place); a leaf whose origin is more than 1 cm from its hinge is reported (the contract
  makes the origin the hinge: it turns about it);
- outside: the door's `normal_e` / `normal_n` when the manifest gives them (the buildings generator does), else
  the building's footprint in `campus_manifest.json`, else the nearest door the truth layer cut;
- which way each leaf turns: the sign that moves its free edge to the outside for `swing` "out" or "up"
  (overhead doors tilt up and out about their head), to the inside for "in";
- a trigger `BoxCollider` across the opening, 0.3 m wider on each side, 1 m taller, reaching 1.5 m out of the
  wall and 1.5 m in;
- each leaf: a kinematic Rigidbody and no static flags, so its box collider moves with it.

In Play mode a door opens when a non-kinematic Rigidbody (the cart), a `PedestrianFigure` or a
`WalkAroundCamera` is in its zone, over `open_deg` (90) in the length of the layer's own animation (1.2 s
default), eased at both ends, and closes 2 s after the last one has left. The leaves turn with
`Rigidbody.MoveRotation`, so a leaf pushes the cart instead of jumping through it. The glTF animation is never
played (the builder turns the Animator off). Door positions are estimates (`approximate: true` with the words
they came from); the cart never goes indoors (D-018).

## People

`Pedestrians` on `CampusPeople`, `PedestrianFigure` per person (`Runtime/Life/`).

- **How many, how fast.** ML-Agents environment parameters when the Academy is running (CartAgent starts it):
  `people_count`, `people_speed` (m/s, everyone). The professor's IndustryNav sends `human_speed_mps` (one speed
  for all its people) and `dynamic_objects_enabled` (0 freezes moving things): both are read too, so its harness
  works unchanged; `people_speed` wins. Otherwise the inspector: 12 people (as the Gazebo campus had), each
  drawing a speed between 1.0 and 1.5 m/s. Every Academy reset (Python's `env.reset()`, and the first step)
  puts everyone back on new random points with the values of that moment. The spawner never starts the Academy.
- **On the walkway graph** (17 Dec, when `campus_life.json` is there): everyone walks the route graph's lines,
  keeping right, from node or door to node or door 40 to 500 m away, crosses the three streets only where a walkway
  line does and waits at the kerb while a car is too close to stop. Since 18 Dec they come out of and go into the
  buildings' doors ([Through the doors](#through-the-doors)) and their number follows the clock
  ([The day's rhythm](#the-days-rhythm)): class changes on the hour and half hour, quiet in class, busy at lunch,
  nearly nobody at night. Without the file, as below.
- **Where.** Uniform over the walk NavMesh's area (its triangles weighted by area, kept when they belong to the
  Humanoid mesh); each trip goes 15 to 150 m to a random walk point with a complete path, stands up to 4 s, and
  goes on. A person stuck for 6 s picks a new trip.
- **Avoiding.** NavMeshAgent avoidance between people (high quality, random priority 30 to 70); the cart has a
  `NavMeshObstacle` (box of the envelope, not carving, its velocity copied from the cart's body every physics
  step). People also **step aside**: when the cart moves towards someone less than 5 m ahead and within 1.2 m of
  its line, they walk 1.6 m sideways to the side of the lane they are on, wait until it has passed, and go on.
- **Body** (17 Dec, `Runtime/Life/PedestrianBody.cs`): smooth lofted parts made in code (torso, pelvis, head with a
  nose and two dark eyes and no mouth, a few hair cuts, tapered limbs, hands, shoes, sometimes a backpack), so nobody
  is recognisable; the stride is ten keys per joint (hip, knee, ankle, shoulder, elbow) joined by a closed curve,
  written from memory and tuned by eye. The text below is the first version's.
- **Body (10 Dec).** Built from Unity primitives at the Drillis and Contini proportions (Winter, *Biomechanics and Motor
  Control of Human Movement*, figure 4.1; quoted from memory, not checked against the book here): hip 0.530 H,
  knee 0.285 H, shoulder 0.818 H, chin 0.870 H, shoulder width 0.259 H, upper arm 0.186 H, forearm 0.146 H; H from
  1.58 to 1.85 m. Plain colours (12 shirts, 6 trousers, 7 skin tones, 6 hair colours, 4 shoes), short or long
  sleeves. One material per colour, made from the pipeline's default material (URP's Lit under URP). No
  third-party assets.
- **Walk cycle.** Phase advances with distance walked (one cycle per 0.8 H), so feet do not slide; hips up to
  25 deg, knees up to 45 deg in the swing phase, arms 18 deg opposite, all scaled by speed / 1.4 m/s.
- **Levels of detail** (18 Dec): each person is about 20 parts, each its own draw. A `LODGroup` drops the eyes,
  nose, neck, hands and shoes below a tenth of the view's height (about 15 m away in a 60 deg view), the arms below
  0.04 (about 40 m), and the person below 0.008 (about 180 m); those small parts never cast a shadow (**chosen**;
  each dropped part is under two pixels there at 720 lines). Colliders are not touched.
- **Sensors.** One capsule collider per person (height H, radius 0.22 m) on a kinematic Rigidbody: the cart's
  camera, LiDARs (when built) and rays see it, and door triggers notice it. A seated person's capsule is shortened
  to the sitting height and moved forward over the knees; a standing one keeps it.

## People who stop

`CampusActivities` (`Runtime/Life/CampusActivities.cs`) and `Pedestrians`, only on the walkway graph.

- **Seats.** Step 11 reads the props manifest's benches, slab benches, round tables and picnic tables (the ones the
  props layer shows) and writes their seats on `CampusLifeSpots`: 78 seats on 24 pieces in the build of 17 Dec
  (a bench 3, a slab bench 3 staggered, a round table 4 facing it, a picnic table 4). Where each sits is from the
  props generator's own layout ("typical, not measured").
- **The schedule** is a function of the clock alone: the day is cut into 8-minute slots; in a slot a seat is taken
  with chance 0.30 x how busy the campus is at that hour x the crowd, and a door (each of the 64 doors of
  `campus_life.json`) has a group of 2 or 3 standing about 3 m out from it with chance 0.10 x the same. How busy:
  nobody from 22:30 to 07:00, rising to all from 10:00 to 14:00, falling through the evening (**chosen**). The same
  slot always has the same seats taken.
- **Coming and going.** At the start everyone the schedule wants is put down sitting or standing; after that, when a
  seat or a door is wanted, someone comes out of the nearest building door and walks the graph to it, sits down
  (hips 0.45 m up, shanks to the ground, hands on the thighs, a slow turn of the chest) or stands in the ring
  (weight shifting from leg to leg); when it is not wanted any more, they get up and walk to a door of another
  building and go in, a group together.
- **Walking together.** While the crowd is on, about 3 in 10 walkers (and class-change walkers) have one or two
  others beside them at 0.62 m, a step behind; when the leader stops or goes in, so do they.
- **How many:** `campus_crowd` (0 nobody stops or walks in a group, 1 as here, up to 3) when Python sends it;
  otherwise 1 while decoration is on, 0 when it is off. The class changes: [The day's rhythm](#the-days-rhythm). At most 400 people are out at once (`Pedestrians.MaxPeopleOut`): a clock run many times
  faster than walking would otherwise send them out faster than they arrive.

## The day's rhythm

`CampusRhythm` (`Runtime/Life/CampusRhythm.cs`), a function of `CampusClock`'s time alone, and `Pedestrians`. Every
number here is **chosen** to look like a weekday on a commuter campus; none is PNW's timetable or a count of anyone.

- **Classes** start on the hour and on the half hour from 08:00 to 20:30 and last 50 minutes. How many start at an
  hour, against the busiest (10:00 to 13:00 on the hour): 0.55 at 08:00, 0.8 at 09:00, 1 from 10:00 to 13:00, 0.55
  by 16:00, 0.3 by 18:00, 0.12 at 20:30; a half-hour start has half as many. No classes at a weekend.
- **A class change** is the ten minutes after classes end (10:50 to 11:00 before the 11:00 start; 10:20 to 10:30
  before 10:30). The people of the classes that end come out of building doors, most in the first minutes and all by
  six minutes (`Due`); as many as start the next classes walk to another building's door and go in; the rest leave
  by a far end of the walkway graph (degree-one nodes 40 m or more from every door), and if more start than end, the
  extra arrive from those ends and go in. A change uses a few doors, one for about every four of its people
  (`PeoplePerWaveDoor`), so a door lets out a handful rather than one at every door. Size of the busiest change:
  `class_change_people` when Python sends it, else 60 (inspector) while decoration is on, else none. One person is
  sent a frame at most.
- **People about between changes** follow the hour against the inspector's 12 (`people_count`): 0.08 at night
  (before 06:00 and after 23:00), rising to 0.8 by 08:00, 1.2 over lunch (11:30 to 13:30), 0.8 in the afternoon, 0.45
  at 18:00, 0.25 at 21:00; during class hours, outside a change, 0.55 of that ("quiet during class"); at a weekend
  0.35 of it. Too few: one more comes out of a door every 1.5 s or more. Too many: the next to finish a walk goes in
  at one of the three nearest doors instead of starting another. At least one person is about whenever any is.
- **Which:** `campus_rhythm` (0 a fixed number, as before 18 Dec; 1 follow the day); without it, the day is followed
  while decoration is on and Python sent no `people_count` (a training run keeps the number it asked for).
  `campus_weekend` (1 a Saturday or Sunday; the inspector's `weekend` on `CampusClock` otherwise; weekday by default).
- **People who stop** keep their own schedule ([People who stop](#people-who-stop)); they come out of a door to sit and
  go in at one when they get up.

## Through the doors

Since 18 Dec people start and end their walks at building doors (`Pedestrians`, `PedestrianFigure`):

- **Which doors:** the portals of `campus_life.json` ([campus_life.json](#campus_lifejson)): every swinging door of the
  landmarks layer joined to the walkway graph, 88 in the build of 18 Dec, each with its outward normal. At Play each
  is matched to its `DoorController` by door id.
- **Inside point:** 3 m in through the door (`insideMetres`), less where a wall stands closer (a ray at 1 m height,
  0.35 m in from the door; glass and leaves are not walls); at least 1 m. Without the private interiors layer the
  buildings are hollow shells: nobody walks deeper than this.
- **Coming out:** a person appears at the inside point, walks out through the door (the door's controller is held open
  while they are within 4.5 m of it along their route, so it is open before they reach it), to the door's node on
  the graph and on. **Going in** is the same backwards: from the door's node, in through the open door to the inside
  point, where they vanish into the pool (nobody is made or destroyed once the pool is warm).
- **The cart's route** is never blocked: the door link is the only piece off the walkway graph, people pass through it
  in a few seconds, and the groups that stand at doors stand 2 to 3 m out and at least 1.9 m from every walkway line
  (`GroupClearOfRoute`, a spot is skipped if none fits). The cart never goes indoors (D-018).

## Inside (private interiors layer only)

When the optional private interiors layer is loaded ([layers.md](layers.md), "Interiors"), step 11 also builds
`CampusInteriorLife` (`Runtime/Life/CampusInteriorLife.cs`, built by `CampusInteriorsBuilder.BuildLife`). Without
the layer there is no such object and nothing below happens (every public build). The layer, its manifest and
anything read from them stay out of this repository (D-026, D-027): the builder reads the room kinds **in code**
from the layer's manifest at build time and writes only counts to the log.

- **Seats** are found in the layer's furniture: level tops 0.36 to 0.56 m over the floor slab below them, a chair's
  size (a sofa or bench is cut into 0.6 m places), facing away from a chair back behind them, else towards a desk or
  table beside them; a top with neither is no seat.
- **Rooms:** seats of one building within 1.6 m of each other with no interior wall, glass or door between them. A
  room's **use** comes from the kinds of room the manifest lists for its building (words such as class, lecture,
  library, dining, office, lounge) and its seats: eight or more in rows facing one way, teaching (someone stands at
  the front); near books, library; tables in a building with dining, dining; one to three, an office; else a lounge.
  A building that lists none of these has nobody inside.
- **People:** a classroom is in use for a class with chance 0.6 x how many classes start at that time (one draw per
  room per class); then 0.7 of its seats are taken and one person stands at the front. The library fills through
  its hours (07:30 to 22:00, fullest in the afternoon), dining at breakfast, fully at noon (11:30 to 13:15) and a
  little at supper, offices in office hours (07:30 to 18:30, fewer at noon, none at a weekend), lounges with how busy
  the campus is. At most 40 people inside and 10 in a room, ground floors first; pooled figures (the same bodies as
  outside), seated or standing still, casting no shadow; at most 6 put down or taken away a second, all at once when
  the clock is put to another time. **Chosen**, and nothing about how PNW's rooms are used.
- **Lights:** every storey's ceiling lights are split into groups: within 2 m of a stair flight, and a chosen quarter
  of the rest (by a hash) as corridor lights, **always on**, kept on the node's own renderer (so `CampusBatch.Report`'s
  glow check still sees a lit fixture; at least one per storey); over each classroom, and over each storey's other
  rooms, **on in the working day and while in use**; the rest **on in the working day** (06:30 to 18:30 on a weekday,
  08:00 to 17:00 at a weekend). A group switches by swapping its material between the glowing light and an unlit
  panel. The split meshes are saved under `Assets/Settings/CampusInteriors/LightMeshes/` (git-ignored, with the
  layer's other materials), one asset a fixture node with its groups inside, each keeping only its own vertices.
- **Drawn near the camera only** (`CampusInteriorCulling` on the layer's root): see [Performance](#performance).
  People inside are hidden with their storey.
- **Decoration:** off in training: then nobody is inside and every light stays as saved (on).

## campus_life.json

`python tools/unity_life.py --truth unity/com.pnw.campus-sim/Campus --from build/campus --out
unity/com.pnw.campus-sim/Campus`; `build_all.py` runs it after the layers. No mesh, nothing that
changes a collider or a height: the centre lines of Woodmar Avenue, 173rd Street and 169th Street (169th is not
in the OpenStreetMap extract: a straight line, marked approximate) carried 420 m past the extract, their speed
limits (25 and 30 mph, **chosen**, not read off a sign), the 7 places where a walkway line crosses them, the 2
all-way stops where two of them meet, the committed route graph without its indoor links (424 lines), and the
building doors joined to it. Without the file the scene has no traffic and people walk the NavMesh at random.

Since 18 Dec the doors (`portals`) are the landmarks layer's doors (`campus_landmarks_manifest.json` `doors`), with
the buildings layer's doors only where no landmark stands in for their building (none in the build of 18 Dec: all
75 are replaced), and the truth layer's door cuts only without either; overhead doors and doors more than 30 m from
a walkway line are left out (the notes say how many). Each portal has the door's outward `normal_e`, `normal_n`, its
`kind` and the `layer` it came from. Build of 18 Dec: 415 nodes, 458 lines (9.91 km), 88 portals.

## Clock, bell and flags

`CampusClock` on `CampusLife`: the time of day, starting at 09:49:00 when Play begins and running with simulation
time (Python: `clock_start_hour`), on a weekday unless `campus_weekend` is 1 (or its inspector's `weekend` is
ticked); `SetNow(hour, scale)` puts it at an hour from now on. The bell of the bell tower (`LandmarkMotion`, `Runtime/Life/LandmarkMotion.cs`)
rings for 20 s from every full hour of that clock (eleven minutes after Play starts), and whenever **B** is pressed
in the walk-around camera (`LandmarkMotion.RingAll`): it swings 9 deg either side with a 2.2 s period, building up
over 2 s and dying away over the last 5 s, and sounds a tone synthesised in code when the scene has an
AudioListener. Its pose is a function of simulation time alone (`Apply(t)`; the same step, the same pose) and an
update allocates nothing (test `Apply_AllocatesNothing`). Flags (`FlagWave`): a travelling wave through the sheet,
none at the hoist, its full swing at the fly, from simulation time; the mesh is copied once. The saved scene's sun
stands where it would at 10:00 on 16 September in Hammond (`CampusSun`: bearing 125 deg, 35 deg up); in Play mode,
while decoration is on, it follows the clock ([Daylight and lamps](#daylight-and-lamps)). Amplitudes, periods and
the tone are chosen.

## Daylight and lamps

`CampusDaylight` on `CampusLife` (`Runtime/Life/CampusDaylight.cs`): every half second of Play the sun is put where
`CampusSun` says for the clock's hour, and its strength (1.2 by day, nothing below the horizon), its colour (warm
below 20 deg), the ambient light, the haze colour and the sky's exposure follow it through dusk to a dark night with
a little sky glow (Hammond is next to Chicago). At 10:00 it is exactly the saved scene. A function of the hour alone.

`CampusLamps` on `CampusLamps` (`Runtime/Life/CampusLamps.cs`, a `CampusDecor`): step 11 finds the lamp glass of the
look layers (landmarks `lamp_glass`, props `lens` on a lamp post or light pole; car lenses are left alone), gives
that material slot a copy that can glow (`Assets/Settings/CampusLife/Lamps/`), and puts a light under every lamp
head it finds by clustering the glass's vertices: a downward spot 13 m long on the walk lamps, 24 m on the car
park's 8 m poles, a small point light in the column lights; 58 lights in 17 groups (one group per glass mesh), no
shadows, saved switched off. In Play each group lights when the sun goes below a height between -0.5 and -2.5 deg
(different for each group, from a hash) and goes off when it comes back up; the glass glows warm at the same time.
The lamps need many lights per object, so `PNW > Set Up URP` now makes the renderer **Forward+** (the plain Forward
path lights an object with 4 lights at most, and the big ground meshes got the wrong four).

Pictures of 17 Dec (scratch project, not committed): `CampusBatch.Screenshot -hour 12.5` and `-hour 19.55` (the
pictures of every view at that hour: sun, sky, haze, lamps, the car park), and Play-mode pictures of people sitting,
groups at doors, pairs, riders and the car park at noon, dusk and night.

## Cyclists

`Cyclists` on `CampusCyclists` (`Runtime/Life/Cyclists.cs`): six riders, half on the walkway graph (keeping right at
0.55 m, slowing for bends, waiting at the kerb like a walker where the line crosses a street, trips of 150 to 700 m)
and half on the three streets at the kerb, 3.3 m right of the centre line, round and round. 3.8 to 5.2 m/s on the
walks and 5 to 6 m/s on the streets (**chosen**). Each looks ahead ten times a second (a 0.35 m sphere) and stops
short of a person, the cart, a car, another rider or furniture; on a walk, held up for over a second, it passes on
the other side for a few seconds. The bicycle (frame, wheels that turn with the distance ridden, cranks and pedals)
and its rider (the people's body, seated, feet on the pedals by two-link leg IK, leaning forward) are made in code.
One box collider (0.62 x 1.72 x 1.80 m) on a kinematic body, so the cart's camera and rays see it; the cars treat
a rider on a walk like a person at a crossing. `cyclist_count` from Python, else 6 while decoration is on and none
when it is off; `dynamic_objects_enabled = 0` makes them stand.

## Parking

`ParkingLots` on `CampusParking` (`Runtime/Life/ParkingLots.cs`): the 33 stalls of the east car park that the 2023
aerial photo shows empty (`campus_props_manifest.json` `stalls`, status `empty`) fill and empty with the clock; the
59 the photo shows filled keep their parked cars all day. For every stall and day: a morning visit with chance 0.8
(arrives 07:12 to 11:30, stays 1.2 to 7.2 h) and an evening one with chance 0.3 (from 17:18, 2 to 3.2 h), from a
hash (**chosen**; nothing about PNW's real parking). A car comes along the aisle from the lot's end nearer a street
(7.2 m aisle assumed), turns in on a 4.5 m circle and stops nose first; to leave it backs out on the same circle and
drives off the way it came, and is put away past the row's end. It holds its place while a person, a rider, the
cart, a moving car or another car of the lot with right of way is within 2.5 m ahead of the way it moves. A pool
of 20 cars copied from the props layer's parked cars, like the traffic: one box collider, a kinematic body, marked
`vehicle`. `parking_cars = 0` keeps the stalls empty; otherwise on while decoration is on, off when it is off.


## Traffic

`Traffic` on `CampusTraffic` (`Runtime/Life/Traffic.cs`): 10 cars of the pool (Python: `vehicle_count`) keep to
their lane, 1.7 m right of the centre line, at up to the street's limit, and stop behind the car ahead, at the
all-way stops (a full stop, 1.5 s, one at a time), at a walkway crossing while a person or the cart is on it or
within 2 m of the kerb, for the cart anywhere on the roadway ahead and for a person in the lane. They never steer
round anything or reverse; at the end of a street, out of sight, a car starts again at the other end. Each car is a
kinematic body with one box collider, marked `vehicle` like the parked cars, so the cart's camera and rays meet it.
`dynamic_objects_enabled = 0` makes them stand. In the Editor they stand where they will start. Deterministic from a
seed. Chosen numbers: acceleration 1.6 m/s2, braking 2.4 (6.5 at most).

## Sky, haze, trees and the edge of the world

A procedural clear-day sky (`Assets/Settings/CampusLife/PnwCampus_Sky.mat`), exponential-squared haze (density
0.00045 since 17 Dec: at 0.0008 the overview from 800 m was half haze; the haze's colour below the horizon too, so
no dark band where the ground ends), brighter three-colour ambient light. Every tree crown of the look layers gets a
copy of its mesh with rounded normals and one of three leaf materials, a little lighter than the texture (1.0 to 1.2;
1.3 to 1.4 before read lime green), that do not take shadows from their own leaves (the near-black cores were
leaves shadowing leaves); the leaf faces that look down (1779 in the build of 17 Dec) go to a submesh of their own
with a flat top-down texture mapping and a darker leaf material, so a crown seen from under it is shaded leaves,
not the top's texture smeared round the lobes. The colliders keep the original meshes. `CampusBackdrop`: grass out to 3.2 km, the streets carried on, and
about 1300 stand-in houses and 7900 trees round the model, **not surveyed**, no colliders.

## Performance

Measured 18 Dec 2026 on scratch copies (Unity 6000.3.30f1, Apple M-series, Metal): a 1280 x 720 camera in Play
mode, best of 5 x 20 renders, each waiting for the GPU. Views: the class change at 10:52 at the cart's height
(-17, 1, 6 towards -22, 1, 18), the car park of the screenshots, an overview from 250 m, inside the Student Union
at 1.75 m, the main walk at 21:30 with every lamp lit. Before: static batching; after: the GPU Resident Drawer and
smaller ground and landmarks GLBs. Simulation only; Editor timings vary by about 0.5 ms between runs.

| View | Before ms (draw calls, shadow casters) | After ms (draw calls, shadow casters) |
| --- | --- | --- |
| class change | 6.64 (9619, 4477) | 5.57 (2978, 2065) |
| car park | 10.80 (15785, 2387) | 7.07 (3093, 1701) |
| overview | 9.05 | 5.53 |
| main walk, 21:30 | 5.15 | 3.17 |
| *with the private interiors layer (976k triangles)* | | |
| class change | 8.38 (11809, 5674) | 6.56 (3909, 2471) |
| car park | 13.41 (18376, 3367) | 9.66 (4790, 2185) |
| overview | 11.10 (13081, 334) | 6.82 (2289, 334) |
| inside the Student Union | 5.39 (5254, 2591) | 5.01 (2328, 1525) |
| main walk, 21:30 | 6.12 (6137, 0) | 4.14 (1194, 0) |

What did it:

- **GPU Resident Drawer** (PNW > Set Up URP): renderers of one mesh and material are one instanced draw (the
  ground's 1742 trunks, 1742 crowns and 2000 tufts, the parked cars, the people's parts), and the SRP Batcher
  keeps the rest cheap. `BatchingStatic` is no longer set (`CampusSceneBuilder.CampusStaticFlags`): the drawer skips
  statically batched renderers. Same pictures (mean pixel difference 0.04 to 0.3 of 255, the people walking).
- **Interiors drawn near the camera only** (`Runtime/Life/CampusInteriorCulling.cs`): one group per building and
  storey; a group's walls, stairs, columns, furniture, interior doors and glass (90 % of the triangles) are drawn
  when an enabled camera is within 80 m of the building, its eye within 4.5 m of the storey's height band (from the
  walk the ground floor and the one above; inside, the floor the camera is on and the ones next to it) and the
  storey in its view; checked ten times a second, renderers only (colliders, doors and NavMeshes untouched). Slabs,
  ceilings and the glowing ceiling lights are always drawn, so a window from afar shows a lit floor, never the
  ground under the building (since 18 Dec a concrete slab, hidden under a furnished building: [layers.md](layers.md)). Furniture, interior doors and ceiling lights cast no shadow; the walls and slabs still do.
  Interior lights are emissive panels, never `Light`s. The distances are **chosen**.
- **Smaller GLBs** ([layers.md](layers.md), "Rules every layer keeps"): normals as bytes.

Tried and left: the drawer's GPU occlusion culling (up to 1 ms slower here: its depth passes cost more than they
cull on an open campus); 2 shadow cascades or a 100 m shadow distance (up to 1 ms less, but the far shadows
visibly change); fewer lamp lights (the 125 point lights cost about 0.15 ms at night with Forward+). What is left:
at the class change with the sun's shadows 2.0 ms, the tree crowns 1.4 ms, the parked cars 0.7 ms, the people 0.5 ms.

**Budget test** (`Tests/PlayMode/CampusRenderBudgetTests.cs`): in the built scene, three fixed views (the class
change, the car park, the main walk at 21:30) count batches and shadow casters a render and fail over their budgets,
about 20 % above what was reached, with and without the interiors layer:

| View | Reached (with interiors) | Budget (with interiors) |
| --- | --- | --- |
| class change | 3110 batches, 2159 casters (4479, 2822) | 3700, 2600 (5400, 3400) |
| car park | 3102, 1669 (4937, 2314) | 3700, 2000 (5900, 2800) |
| main walk, 21:30 | 973, 0 (1335, 0) | 1200, 100 (1600, 100) |

It logs the milliseconds without asserting them (they depend on the machine).

**BuildAll** (CampusBatch, timed in its log): 8 s without the interiors (layers 0.6 s, people's NavMesh 1.4 s,
life 3.0 s, save 0.4 s), fresh GLB imports 0.2 to 0.4 s each; with the interiors 38.7 s before, 10 s after: saving
the 388 split light meshes one file each took 25 s, now one asset a fixture node.

## What is off in training

`CampusLife.DecorOn` is false when there is no graphics device (`-nographics`) or a Python trainer is connected
(`Academy.IsCommunicatorOn`), unless it sent `campus_decor = 1`; `campus_decor = 0` turns it off without one. Off:
the backdrop (`CampusDecor`), the bell and every `LandmarkMotion`, the flags, the class-change crowd and the day's
rhythm (unless `class_change_people` or `campus_rhythm`), the people and light switching inside, the cars
unless `vehicle_count` is sent, the moving sun (the scene's 10:00 light stays), the lamps, people who stop and walk
in groups (unless `campus_crowd`), the cyclists (unless `cyclist_count`) and the car park's comings and goings
(unless `parking_cars`). People are not decoration: `people_count` as before. Nothing decorative has a
collider (test `Life_NothingDecorativeHasACollider`); looks never change a collider or a height.

## Lawn drag

`LawnDrag` on the cart (`Runtime/Life/LawnDrag.cs`; added by PNW > Add Cart To Scene). The law of the Gazebo
simulator finalized at `gazebo-final` (`cart_gazebo/plugins/terrain_drag.py`, `docs/reports/2026-12-09-grass/`),
now kept here: every wheel whose contact is on lawn is
pushed back with **(0.2 + 0.2 per m/s x speed) x the weight that wheel carries**, against its motion, fading to zero
below 0.05 m/s. **0.2 and 0.2 are chosen, not measured** (`worlds_src/pnw_hammond_extra.yaml` ground.turf). The
weight per wheel is its standing share, the minimum-norm least-squares loads that balance about the centre of mass.
Lawn is what a ray down from each wheel's centre meets first marked "lawn" (the truth layer's `collision_turf`,
1.5 cm above the walks).

**All four wheels, not only the driven ones**, as in Gazebo. With the driven wheels alone each side would carry
51 N of drag, which the 22.9 N a motor sustains (2.29 N.m on a 0.1 m wheel) holds up to 1.23 m/s, above the
cart's top speed: the lawn would cost nothing. (`includeCasters` off shows that.)

**How it slows the cart.** `CartAgent` sets the body's speed and turn rate every physics step from two wheel
speeds, so a force on the Rigidbody would be undone a step later. Instead each side (driven wheel and caster)
goes through a motor with a torque cap: the side's speed changes by (motor force + lawn force) / (the side's mass)
x dt, the motor force at most torque / wheel radius. The cap is `drivetrain.motor.continuous_torque` from
cart.json (2.29 N.m; `cart.json` gained `drivetrain.motor` in `CartConfig`). On a walk nothing changes (the drive's
own limits ask at most 2.5 m/s2 x 8.4 kg = 21 N of a side). One side on grass pulls the cart towards the lawn.
Without a CartAgent the law is applied as forces at the wheels, exactly as the Gazebo plugin did.

The numbers, from cart.json of 10 Dec (16.88 kg, 165.6 N), checked by `LawnDragLawTests` and by a harness run
outside Unity (below):

| | value |
| --- | --- |
| standing load, each driven wheel | 51.29 N (Gazebo printed 51 N) |
| standing load, each caster | 31.50 N (Gazebo: 31 N) |
| force on a driven wheel at 0 / 0.025 / 0.05 / 0.3 / 0.6 / 0.8 m/s | 0 / 5.26 / 10.77 / 13.34 / 16.41 / 18.47 N |
| force on a caster at 0.6 / 0.8 m/s | 10.08 / 11.34 N |
| where a side with both wheels on lawn settles, cap 2.29 N.m | 0.383 m/s |
| the same at 2.26 N.m (the Gazebo route drive's setting) | 0.365 m/s |
| the same at 4.59 N.m (Gazebo's default flat cap) | 1.77 m/s: no slowing, as Gazebo's report says |
| 10 s at 0.6 m/s commanded, 2.26 N.m: on a walk / on lawn | 5.83 m / 3.48 m (Gazebo: 5.91 m / 2.92 m) |

The last row is the drive model's arithmetic, not a Unity run; Gazebo's 2.92 m came out of a physics engine with
the turf's 1.5 cm lip and wheel slip, which this model does not have. The motor cap is flat; the real gearmotor's
torque falls with speed (issue #39 in `log/BLOCKERS.md`).

## Walk-around camera

PNW > Add Walk-Around Camera puts a `WalkAroundCamera` 3 m behind `CartSpawn`, facing along the route, feet on the
ground, eyes 1.7 m up. Press Play, click in the Game view to capture the mouse (Esc frees it):

| Key | Walking | Flying |
| --- | --- | --- |
| W A S D | walk 1.4 m/s | fly where you look, 10 m/s |
| Shift | run 4 m/s | 30 m/s |
| mouse | look | look |
| F | take off | land on the ground below |
| Space / E, Q / Left Ctrl | | up, down |
| B | ring the bell now (20 s) | same |
| C | give W A S D to the cart (it drives from the keyboard when Python is not connected) and back | same |

Walking uses a CharacterController (0.3 m radius, 1.8 m, steps up to 0.35 m: a curb is 0.15 m) and gravity; off a
curb a short ray puts the feet on the ground below. Flying has no collisions. Doors open for you. While the walker
has the keys the cart reads no W A S D (`WalkAroundCamera.OwnsKeyboard`, checked in `CartAgent.ReadKeyboard`).
Input: the Input System when the project uses it (`ENABLE_INPUT_SYSTEM` and `PNW_CAMPUS_SIM_INPUT_SYSTEM`, set by
the package's asmdef when `com.unity.inputsystem` is installed), the old Input Manager otherwise
(`ENABLE_LEGACY_INPUT_MANAGER`), as in CartAgent. The camera is tagged MainCamera, sees 1.5 km, and gets URP
post-processing when URP is on.

## PNW > Set Up URP

1. `Assets/Settings/PnwCampus_Renderer.asset`: a Universal Renderer with URP's post-processing data;
2. `Assets/Settings/PnwCampus_URP.asset`: `UniversalRenderPipelineAsset.Create(renderer)`, HDR on, soft shadows on,
   main-light shadows to 150 m in 4 cascades on a 4096 map (the campus is about 600 m across; one map over 600 m
   gives 15 cm texels at best, so shadows stay crisp near the camera and the cart);
   The renderer is Forward+ (since 17 Dec, for the lamps: no limit of four extra lights per object);
   the GPU Resident Drawer on, Instanced Drawing, its GPU occlusion culling off (since 18 Dec: [Performance](#performance)),
   and Graphics > BatchRendererGroup Variants Keep All, which the drawer needs;
3. Graphics > Default Render Pipeline and every Quality level = that asset (`QualitySettings.ForEach`, then checked
   with `GetRenderPipelineAssetAt`);
4. `Assets/Settings/PnwCampus_VolumeProfile.asset` with Tonemapping Neutral (mild), and a global Volume with it in
   the open campus scene (and in every scene the builder makes from then on);
5. reloads the scripts, then reimports `campus.glb` and every layer GLB: glTFast picks its shaders when it imports,
   by the pipeline it detected once per script domain (`Runtime/Scripts/RenderPipelineUtils.cs`), so a reimport
   before the reload would still make Built-in materials (magenta under URP);
6. then **rebuild the scene** (PNW > Build Campus Scene). Commit `Assets/Settings/`, `ProjectSettings/GraphicsSettings.asset`
   and `QualitySettings.asset`.

Run it again at any time: it reuses the assets and rewrites their settings. URP 17.3 has no setter for soft
shadows (`supportsSoftShadows` is get only), so that one is written to the serialized field
`m_SoftShadowsSupported`; if the field has another name the Console says to tick it by hand.

## Driving it from the CLI

Jih wants the campus built by an agent driving the Unity CLI, not by someone clicking menus. `Editor/CampusBatch.cs`
(namespace `Pnw.CampusSim.Editor`) has seven static methods with no parameters:

| Method | Does |
| --- | --- |
| `SetUpUrp` | PNW > Set Up URP without dialogs. In batch mode it leaves the reload to the next process and writes `Library/PnwCampusSim.reimport-after-urp`, which the next `BuildCampusScene` takes up |
| `BuildCampusScene` | reimports the campus GLBs if a URP switch asked for it, then PNW > Build Campus Scene |
| `AddCart` | opens the campus scene, PNW > Add Cart To Scene, saves |
| `AddWalkAroundCamera` | opens the campus scene, PNW > Add Walk-Around Camera, saves |
| `BuildAll` | the four above in order, then saves the scene. If it had to switch the project to URP in this process it stops after that step with exit code 2: run it again (glTFast has already imported the GLBs under the old pipeline in this process) |
| `Screenshot` | PNGs from the campus scene: the three below, and when they are in the scene `bell_tower`, `bell_tower_close`, `nelson_northwest`, `peregrine_northwest`, `porter_south`, `street_traffic` (from the kerb behind the standing car nearest the campus's middle) and `car_park` (6 m up off the south-east corner of the stalls that come and go). The first three, placed from the manifest: `overview.png` (from the south over the buildings' box), `main_walk_south.png` (1.6 m eye height at the start of the route's longest southward stretch, looking along it), `student_union_west.png` (30 m west of the Student Union, 1.7 m up, looking at its west front). `-outDir <folder>` (default `unity/CampusSim/Screenshots`), `-width`, `-height` (default 1920 x 1080), `-hour <h>` (the clock hour to show: sun, sky, haze, lit lamps and the cars the schedule parks then; default the saved 10:00 light with the stalls empty). Needs a graphics device: no `-nographics` |
| `Report` | `campus_report.json` in `-outDir`, or `-reportFile <path>`: layers (files there, in the scene, nodes, marked objects), marked objects by layer and surface, colliders by type, doors (in the manifest, with a controller, leaves, ids without one), both NavMeshes baked and the total area, the anchor check (100 / 100 / 10 m, handedness, worst anchor error, ok), landmarks (replaced nodes off and hit by nothing, collision-only nodes not drawn, motions against components, flags, alpha MASK materials that clip), life (clock, car pool, backdrop, sky, haze), people, cart, walker, the render pipeline, errors and warnings. It fails when there are errors |

Every method logs one `[CampusBatch]` line per step (and the scene builder its 11 `[CampusSim]` lines). In a batch
Editor started with `-executeMethod` naming a CampusBatch method, it ends the process with `EditorApplication.Exit`:
**0** done, **1** a step failed, **2** run BuildAll again. In any other Editor (one driven through `unity command`)
it never exits: a failure throws, so the command fails, and `CampusBatch.LastResult` holds a one-line summary.

One-shot batch runs, the Editor closed (the CLI adds `-batchmode`, `-quit` and `-projectPath` itself and refuses
them after `--`; `build-run-test.md` of the unity-cli skill). From the repo root:

```
unity run unity/CampusSim --log-file /tmp/campus-build.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll
# exit 2 the first time on a fresh project (URP was just switched on): run the same line again
unity run unity/CampusSim --log-file /tmp/campus-shots.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir /tmp/campus-shots
unity run unity/CampusSim --log-file /tmp/campus-report.log -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report -outDir /tmp/campus-shots
unity test unity/CampusSim --mode EditMode --output /tmp/campus-tests.xml
unity test unity/CampusSim --mode PlayMode --output /tmp/campus-play.xml    # 12 s of Play mode, headless
grep "\[CampusBatch\]\|\[CampusSim\]" /tmp/campus-build.log
```

Without the Unity CLI, the Editor binary itself:
`<Unity> -batchmode -quit -projectPath unity/CampusSim -logFile /tmp/campus-build.log -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll`.

A running Editor with `com.unity.pipeline` (add it once: `unity pipeline install --project-path unity/CampusSim`;
unity-pipeline skill, section 5). The URP switch reloads the scripts, so run `SetUpUrp` alone first and wait:

```
unity status --until-ready --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.SetUpUrp(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
unity status --until-ready --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.BuildAll(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --timeout 1800 --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.Screenshot(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
unity command script eval "Pnw.CampusSim.Editor.CampusBatch.Report(); return Pnw.CampusSim.Editor.CampusBatch.LastResult;" --project-path unity/CampusSim
```

In a running Editor the arguments of `Screenshot` and `Report` are the Editor's own command line, so they fall
back to their defaults (`unity/CampusSim/Screenshots/`). A failed eval exits 6 with the exception's message.

Checked: `-executeMethod` takes a static method in an Editor folder, and its arguments are read with
`System.Environment.GetCommandLineArgs` (Unity Manual 6000.3, "Unity Editor command line arguments reference";
the call itself is native, not in the C# reference); `EditorApplication.Exit(int)` in
`Editor/Mono/EditorApplication.bindings.cs`; the CLI's `unity run` forwarding and reserved flags in the unity-cli
skill's `references/build-run-test.md`; `script eval` and its `--timeout` in the unity-pipeline skill. Never run.

## Python

`people_count`, `people_speed`, `human_speed_mps`, `dynamic_objects_enabled`, `clock_start_hour`, `vehicle_count`,
`class_change_people`, `campus_rhythm`, `campus_weekend`, `campus_crowd`, `cyclist_count` and `parking_cars` are plain
ML-Agents float parameters:
`EnvironmentParametersChannel.set_float_parameter(name, value)` before `env.reset()`. `unity_bridge/` does not set
them yet (not changed here).

## Verified against source, and never run

"Source" is the cloned repository named, read on 10 Dec 2026: UnityCsReference tag 6000.3.30f1 (`1f5017e`; files
read through the partial clone), com.unity.ml-agents release/4.2.0 (`82ce499`), com.unity.inputsystem 1.20.1
(`a934411`), com.unity.ai.navigation 2.0.17, com.unity.cloud.gltfast main (`fdb5805`, after 6.19.0). The comment
above each call in the code names its file.

| Claim | How it was checked |
| --- | --- |
| Every C# file under `unity/` parses | Roslyn 4.8 (C# 9) with four define sets, and tree-sitter-c-sharp: 0 errors |
| The package binds: Runtime, Editor and Tests compile as the asmdefs split them (Runtime cannot see the Editor) | Roslyn, against stand-in assemblies written from the sources; four define sets (Input System + URP, legacy input, both inputs, none): 0 errors. Proves names and types only |
| Every stand-in member exists in the source | a script looked each of 381 members up in the file that declares its type: 370 found that way, the other 11 by hand (SessionState.GetString/SetString/EraseString in `Editor/Mono/EditorGUIUtility.bindings.cs`, `EditorSceneManager.SaveScene(Scene, string)` in `Editor/Mono/EditorSceneManager.cs`; Volume and VolumeProfile from the SRP Core 17.3 API reference). It checks that a member of that name is declared there; the signatures were read by hand at the call sites |
| The lawn law and its table | `LawnDragLaw` and `DiffDrive` compiled with Unity's own `Mathf` bodies (copied from `Runtime/Export/Math/Mathf.cs`) and run under .NET 8: every row of the table above, 22 checks pass |
| Doors open to the outside | numpy emulation of glTFast's conversion (translation (-x, y, z), rotation (x, -y, -z, w)) on `campus_buildings.glb` of 10 Dec 03:22: all 109 leaves open towards their swing side with the builder's sign, and that sign is minus the generator's own glTF sign for all 109 (the generator says Unity's mirror flips it); every leaf origin within 0.0001 m of its manifest hinge |
| The layer files pass the builder's rules | a script running `FindProblem`'s rules and the loader's checks on the files of 10 Dec: buildings (273 nodes, 76 doors) and props (111 nodes) pass: root node named right, `anchor_origin` at (0, 0, 0), every node in the GLB, no repeated names, no name shared with `campus.glb`, every group they hide or replace exists. Ground was not written yet |
| URP calls | the URP 17.3 and SRP Core 17.3 API reference on docs.unity3d.com (the package source could not be downloaded here): `UniversalRenderPipelineAsset.Create(ScriptableRendererData = null)`, `shadowDistance`, `shadowCascadeCount`, `mainLightShadowmapResolution`, `supportsHDR` (get; set), `supportsSoftShadows` (get only), `UniversalRendererData.postProcessData` (field), `Tonemapping.mode`, `TonemappingMode`, `VolumeProfile.Add<T>/TryGet<T>`, `VolumeParameter<T>.Override`, `Volume.isGlobal/sharedProfile/priority`, `UniversalAdditionalCameraData.renderPostProcessing`. Assembly names `Unity.RenderPipelines.Universal.Runtime` and `Unity.RenderPipelines.Core.Runtime`: glTFast's own asmdefs |
| `GraphicsSettings.defaultRenderPipeline`, `QualitySettings.renderPipeline`, `ForEach`, `GetRenderPipelineAssetAt` | UnityCsReference 6000.3 `GraphicsSettings.bindings.cs`, `GraphicsManagers.bindings.cs` |
| The cart's agent type is made the way the AI Navigation package makes one | its `Editor/NavigationWindow.cs` (2.0.17); `NavMesh.CreateSettings` in `Modules/AI/NavMesh/NavMesh.bindings.cs`; `Unsupported.GetSerializedAssetInterfaceSingleton` in `Editor/Mono/Unsupported.bindings.cs` |
| `Academy.IsInitialized`, `OnEnvironmentReset` (raised at the first step and every reset), `EnvironmentParameters.GetWithDefault` | ML-Agents 4.2.0 `Runtime/Academy.cs`, `Runtime/EnvironmentParameters.cs`; IndustryNav's parameter names in its `nav/harness/motion.py` and `env_setup.py` |

**NOT verified:** the serialized field names `m_SoftShadowsSupported` and `m_MainLightShadowsSupported` and the
path `Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset` (no URP source here; the
code falls back and says so); NUnit's attributes (from NUnit 3's documented shape, no source here); the body
proportions (from memory).

**Never run in Unity:** any compile; every `CampusBatch` method, its exit codes and its screenshots (whether
`Camera.Render()` into a RenderTexture gives URP's post-processing in a batch Editor is not checked); the layer import and how long it takes; every collider, physic material and
NavMesh bake; the cart's agent type; doors opening in Play mode (triggers, `MoveRotation`); people spawning,
walking, avoiding and stepping aside; the walk cycle's look; LawnDrag on the real campus colliders; the
walk-around camera; the URP switch, the reload and reimport, the Volume; every test. Simulation only.
