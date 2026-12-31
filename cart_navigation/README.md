# cart_navigation: driving round things with Nav2, and knowing where the cart is

**Simulation only. Never run on the cart, a Raspberry Pi or a Jetson.** The tests and their results, failures included:
[steering](../docs/ideas/2026-12-26-nav2-steering.md), [position](../docs/ideas/2026-12-26-position.md) and [its three switches](../docs/ideas/2026-12-30-position-parked-cars.md).

Today the cart stops for whatever is in front of it. This package makes it look for a way round, and calls a person when there is none.
The safety monitor keeps the last word: nothing here can make the cart drive when it says stop.

```
/lidar3d/points ─► ground_points ─► /nav/points ──────► Nav2: planner ─► controller ─► collision monitor ─► /cmd_vel_auto
route_sender ─► /route ─► route_feed ─► goals, at most 10 m ahead ────►                                        │
              └► /mission/state: "driving to 8.0 of 325.5 m", "needs a person: no way through"                 ▼
                                                      gamepad and keyboard win ─► twist_mux ─► safety monitor ─► motors
```

| Part | What it does |
| --- | --- |
| `ground_points` | Turns the 3D lidar's points into heights over the ground around them, so that a ramp is not a wall. Marks steps and drops from 5 cm. Takes falling snow out |
| `route_feed` | Starts a trip only when the map, the position, the lidar and the safety monitor are all there. Hands the route to Nav2 in pieces, takes a new route on the way, and stops the cart when it calls a person. Waits for Start, and again after somebody drove by hand |
| `edge_guide` | **Off unless started with `slab_edges:=true`.** Finds steps between slabs from about 1.5 cm in the 3D lidar's points, 3 to 4 m ahead, and shows the planner those it should go round. It never reaches what stops the cart. `slab_edges.py` finds them, `edge_marks.py` decides (20 mm up, 40 mm down), `sunken.py` keeps it out of slabs it could not leave ([report](../docs/reports/2026-12-30-slab-edges/README.md)) |
| `route_sender`, `route_graph.py` | Gives the cart its route, from where it stands to the next stretch that a person drives: see [below](#the-route). Off unless you ask for it |
| `config/nav2_cart.yaml` | Nav2's settings, each odd one with its reason. No reverse and no turning on the spot: nothing looks behind the cart |
| `settings.py` | Fills in the cart's speed and outline from `params/cart.yaml` |
| `graphs/` | The Route Server's graph of the campus walks |
| `walk_maps`, `maps/` | What is walkway, for Nav2 and `route_feed`: see [below](#the-walk-map). Off unless you ask for it |

## Where the cart is

```
/odom (wheels, gyro) ─┐
/imu (roll, pitch) ───┤
/gps (campus metres) ─┼─► cart_position ─► map -> odom, /position/pose
/lidar3d/points ──────┘        ▲       └─► /position/state: "sure", or "unsure: GPS, wheels and the map disagree"
                     saved 3D map of the campus            └─► route_feed: stands while it isn't sure, calls a person after 90 s
```

| Part | What it does |
| --- | --- |
| `position.py` | The filter. Wheels and gyro move the place, the lidar on the saved map and GPS hold it. Most of it is about noticing that the place is wrong |
| `cloud_match.py` | Lays a cloud onto the map near a place, and looks round for other places that fit |
| `saved_map.py` | The map: what stands up on it, the ground's height, and what the lidar should see of it |
| `car_parks.py` | Which points stand low in a car park. `config/car_parks.json` holds the outlines, from OpenStreetMap |
| `gps_jumps.py` | Settles once whether GPS jumped away from the cart or back to it |
| `surroundings.py` | How far the cart really moved, by what stands round it now |
| `position_node.py` | The same as a ROS 2 program. `route_feed` works without it, but then nobody says when the place is wrong |

The map is an `.npz` with `points`, (N, 3) in campus metres, from one earlier drive. Nothing here makes it from a recording yet: the
simulated one came from our test programs, and a ready-made offline mapper (GLIM, RTAB-Map) should do it for the real one.

## The walk map

Nav2 may only drive where `/walk_map` says walkway; the cart does not see where a path ends. Every simulator makes up its own: a band of even width
round the route line. This is the one for the real campus. **Not tested on hardware. Nobody has measured the walks on site.**

```
built campus (build_all.py) ─► tools/walk_map.py ─► maps/pnw_hammond_walk.npz ─► walk_maps ─► /walk_map, /walk_map_wide (latched, once)
      a laptop                     a laptop              100 kB, committed          the Pi  └─► /walk_map/state: "sent: ..." or "no walk map: ..."
```

| Question | Answer |
| --- | --- |
| What is walkway? | Pavement of the campus model with no step over 20 mm, 0.20 m away from every kerb that goes down, with nothing on it, wide enough for the cart, and reachable from the route |
| Roads? | Shut, car parks too. A strip 2 m wide is open where the route or a way round crosses: 4 places, listed in the file. The first is the drive west of the Student Union, 38 m along the yellow walking lane. **There the 2 m is a choice, not an edge the cart could feel.** One, for a way round only, runs 13 m slantwise over that drive where nothing is painted |
| Is all of it seen on the photo? | **No. The last 26 m, from 299 m to Calumet Hall, are a guess.** The hall is newer than the photo, which shows a car park there. How far the new paving reaches is estimated from press pictures and drawn as one plain plaza; its planting beds, young trees and tables are not in the map |
| How far does it reach? | 129 by 334 m: the route, the shortest way round each of its links, and 15 m more. 17 million cells |
| `/walk_map_wide`? | The same with the edge 0.10 m further out, over lawn or a kerb's top; never over a step, onto a shut road or into a thing. So the strips across roads are 2.2 m wide in it, and it keeps 0.10 m from a kerb that goes down, not 0.20 |
| Memory? | A byte a cell in every program that takes it. Against a tiny map, on a cloud computer: planner and controller 87 MB more each, `route_feed` 90, `walk_maps` 34, so about 300 MB in all (measured with a map of 18 million cells). The simulators' maps have 4 million cells, a quarter of that |
| Processor? | Half a second at the start, then nothing |
| What is not in it? | **Snow, puddles, building works, people, parked cars and bicycles, anything newer than the 2023 photo.** The lidar and the safety monitor have to see those |

```bash
python tools/unity_look/build_all.py --skip-checks && python tools/walk_map.py --look /tmp/look    # make it again, with pictures; commit the .npz
python tests/walk_maps_check.py                                        # does the route fit? how wide is it at every metre (--json)? is the file stale?
python tests/walk_maps_ros_check.py                                    # the real programs with a cart that only stands (ROS 2, after colcon build)
ros2 launch cart_navigation navigation.launch.py walk_maps:=true       # on the cart. NOT together with a simulator: it sends its own
```

**It goes stale.** The file remembers the route graph it was made from. After a change of the graph the check fails and says what to run, and `walk_maps`
sends nothing. **When only a kerb, a walk or a bench in the campus model changed, nothing fails:** the check prints a note. Then make the map again.

**Compare it with a built campus by hand**, after making it and before committing. GitHub does not do this. It takes 15 s once the campus is built, and it is
the only check that sees a forgotten post, a map half a cell off or a piece of road called walkway:

```bash
python tools/unity_look/build_all.py --skip-checks --out /tmp/unity_campus --work /tmp/unity_work
python tests/walk_maps_check.py --truth /tmp/unity_campus --from /tmp/unity_work
```

The committed file was made on a full install, with the packages that GitHub uses. A first one, made with small stand-ins for four of them, had the same 17 million cells in both maps. Made again after
campus round 9, whose kerbs narrow at the ramps: 3 m² less walkway, and every number below stayed the same.

If `walk_maps` dies, the launch file starts it again after 3 s and it sends both maps once more. Nav2 keeps the old ones until then (tried, with a cart that stands).

Why not Nav2's own map server: it is not in our environment, it has no checksum and does not know the route graph, and it would be two programs more.

What the check found on 30 December 2026 (simulation inputs only):

- The cart with 0.15 m on each side fits along the whole route. Until campus round 7 it did not at 305 m, where the line cut a corner of the paving before Calumet
  Hall. **That corner is gone because the paving was drawn anew, not because anybody saw it:** it is still a guess.
- Walkway across the route: 1.9 to 2.0 m on the drive (our strip), 2.0 to 2.1 m on the crossing before Calumet Hall (our strip too), 3.0 m to 4.1 m on most of the long
  walk. Off the road it is narrowest, 2.1 m, at 59 m, where the kerb beside the ramp south of the drive reaches into the walk, and at 300 m, on the kerb ramp before
  Calumet Hall, which the model only assumes. The simulators' even band is 2.4 to 3.0 m.
- If the map or the line is off by 0.3 m, the bare cart still stays on the walkway everywhere; at 0.5 m it leaves it for 1 m, at 59 m; at 1 m it leaves it for
  81 m, mostly on the drive and the walk before it.
- Five links that only a way round uses run too close to an edge for the cart with its 0.15 m. Beside each line there is room. The check lists them.

**The first hour on the campus.** By hand, with a tape:

1. `ros2 topic echo --once /walk_map/state` says `sent`, with the size of the map and the commit of the campus.
2. Look at `/walk_map` in Foxglove or RViz over the aerial photo: does the walk lie on the walk?
3. Push the cart along the route with the position program running. Every 20 m stop, and measure from a wheel to the edge of the walk. Compare with the map.
4. At 17 m, 55 to 59 m and 299 m, and wherever the map shows a kerb ramp: is there one, and is it as wide as on the map?
5. On the drive: is the yellow lane still painted, and does the cart's place lie in it? This edge is painted, no sensor finds it.
6. From 299 m to the door of Calumet Hall: where does the paving really end, and what stands on it? The map guesses here. Look at the corner at 305 m first.
7. Is there anything new that the model does not have: a post, a bench, a fence?

For Jih to decide: whether the cart may drive the 38 m on the drive by itself at all. Cars use it, and the lane is only paint. And whether it may drive the last 26 m by itself
before somebody has measured them. Until then a person drives both ([the route](#the-route)).

## The route

`route_sender` sends `/route` on the real cart; the simulators send their own. **Not tested on hardware.**

```bash
ros2 launch cart_navigation navigation.launch.py walk_maps:=true send_route:=true
ros2 topic echo /route/state                   # what a person has to do next
ros2 param set /route_sender to SULB           # the way back; "Calumet Hall" is the way there
```

What happens on a trip, today:

| Where, m from the Student Union | Who drives |
| --- | --- |
| 0 to 16 | the cart, after Start |
| 16 to 57, the service drive | a person: cars use it, and the lane is only paint |
| 57 to 292 | the cart, after Start again |
| 293 to 326, a road and the paving before Calumet Hall | a person: nobody has measured that ground |

**This split is our careful guess: Jih has not decided which part the cart drives.** It stands in `config/by_hand.json`, as places in campus metres. Take a stretch out of
the list and the cart drives it too; put one in and it stops before it. The whole cart stays half a metre outside, at both ends. If a place of the list is not on the route any more, after a change of the campus
for example, there is no route at all and a check on GitHub fails.

- **It never starts a trip.** A route goes out only while the autopilot is locked, or within 2 s of a press of Start, and then that press starts the trip.
- **After a trip it locks the autopilot**, whether the cart arrived or called a person. One press of Start then goes on from where the cart stands. The same when `route_feed` died on the way: it is started again and drives
  nothing before somebody pressed Start. The pad and the keyboard win as before. Whoever grabs the pad in the same twentieth of a second in which a trip ends has to let go and press again.
- Put the cart on the route within 0.9 m of the line, looking along it, and stand still for 2 s. Otherwise `/route/state` says what is wrong, and Start does nothing.
- It uses the shortest way in the graph, the one the walk map was made for. It does not plan round a closed walk. That is Andre's rerouting, which plans on the same graph with Nav2's
  Route Server. When that steers, something has to send its way to `/route`, and `route_sender` stays off: two senders would overrule each other.

```bash
python tests/route_sender_check.py             # the real programs with a pretend Nav2, cart and person, about a minute
python tests/route_drive_check.py --at 4       # one piece with the real Nav2 on an empty, flat campus; its help lists the others
```

### Three switches, on by default

On since 31 December 2026, on Jih's word, after 60 simulated trips: 26 were lost over the position with all three off, none with them on. Set to `false`, `false` and `30.0` the cart does
exactly what it did before.

| Switch | What it does when on | Why |
| --- | --- | --- |
| `cars_out:=true` for `position.launch.py` | Parked cars are no landmarks, on the map or today | Other cars stand there than on the day of the map: the cart doubted a right place, or leapt one stall over |
| `witnesses:=true` for `position.launch.py` | When GPS and the wheels part, the saved map or what stands round the cart now says which is wrong | GPS can be metres off while it claims 2 cm |
| `unsure_for:=90.0` (s) for `navigation.launch.py` | The cart stands up to 90 s, not 30 s, before it calls a person | Many GPS errors are over by then |

They were tried together, and on those 60 trips together with a fourth change that is still off (steering round slab edges, pull request 127).
Without that one only 24 pairs of trips stand behind them, until the next run. `witnesses` needs a GPS fix at least three times a second: with fewer, a jump looks like a gap.

**What still fools it:** in 6 of 124 planted faults the cart ends sure of a wrong place (19 with the three off), all six
because somebody pushes the cart more than a metre, or its wheels spin for seconds, just while GPS is wrong or gone. A gyro that starts to drift by 0.2 degrees a second in a gap can do it too.
So someone keeps walking beside the cart.
A new car park, or one that OpenStreetMap does not draw, has to go into `config/car_parks.json`.

## Try it

```bash
cd cart_navigation && python -m pytest -q test         # the logic, no ROS, a few seconds
ros2 launch cart_navigation position.launch.py map:=/path/to/campus_cloud.npz start:="[12.0, 3.5, 1.57]"      # x, y, heading where it stands
ros2 launch cart_navigation navigation.launch.py       # with control.launch.py and perception.launch.py running
ros2 launch cart_navigation navigation.launch.py slab_edges:=true       # the same, going round slab edges; the trip exam's older cart needs edge_climbs:=0.028 too
```

## Before it goes near the real cart

Who is to send each reading, and which ready-made drivers do not fit: [the readings the cart needs](../docs/readings-the-cart-needs.md).

1. **What the position needs.** `/odom` from the wheels and the gyro, `/imu`, and `/gps` in campus metres, made from
   the receiver's latitude and longitude: [each has its program, or waits for one](../docs/readings-the-cart-needs.md), none has met a real part. `cart_base` also
   sends tf `odom -> base_link`. And a saved 3D map from a real drive with the L2, which nobody has made.
2. **The walk map**, [checked on site](#the-walk-map). It comes from a photo of 2023 and nobody has laid a tape on it.
   [`route_sender`](#the-route) sends the route.
3. The safety monitor that stops when a sensor goes silent (on `main` since pull request 74). All drives were run with it.
4. The Unitree L2, or another 3D lidar (`points_per_sr` tells the filter how dense that one's points are).
5. No route that doubles back within 1.6 m. In simulation the cart often stopped in such a turn; since the planner draws wider turns all 5 later tries made it.
6. Someone presses Start on the pad (or R, or `/drive/resume`): until then the mux shuts out Nav2, and again after anyone drove by hand
   ([driving by hand](../docs/drive-by-hand.md)). `route_feed` knows about that lock: it sends Nav2 nothing and says "waiting for someone to press
   Start" for as long as it takes. When the lock comes on during a trip, Nav2's goal is taken back. **After the next Start the cart goes on by
   itself** from where it stands, if that is on the route (1 m) and it looks along it. A silent `hand_drive` counts as locked, as in the mux.
   Start it at the end of the route and it has arrived. If a silent sensor locked the cart and not a person, `route_feed` says "needs a person"
   after 40 s, and after Start that trip still goes on. After every other "needs a person" the trip is over: it needs a new route, from its start.
7. First with the wheels off the ground, then on a rope, always with a person at the stop button.

## For Jih to decide: may the safety monitor use the snow filter?

In our made-up snow the safety monitor takes flakes for a thing in front and the cart does not get anywhere. `ground_points` also sends
`/lidar3d/no_snow`, the lidar's cloud without the flakes. If `front_clearance` read that instead of `/lidar3d/points`, the cart would drive in
snow, and it did in simulation. The price: thin or small things that send back little light, such as a dark cable or a wet 5 cm box, can
be missed. **It is not switched on here.** To try it, remap `/lidar3d/points` to `/lidar3d/no_snow` for `front_clearance`.
