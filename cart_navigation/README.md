# cart_navigation: driving round things with Nav2, and knowing where the cart is

**Simulation only. Never run on the cart, a Raspberry Pi or a Jetson.** The tests and their results, failures included:
[steering](../docs/ideas/2026-12-26-nav2-steering.md), [position](../docs/ideas/2026-12-26-position.md) and [its three switches](../docs/ideas/2026-12-30-position-parked-cars.md).

Today the cart stops for whatever is in front of it. This package makes it look for a way round, and calls a person when there is none.
The safety monitor keeps the last word: nothing here can make the cart drive when it says stop.

```
/lidar3d/points ─► ground_points ─► /nav/points ──────► Nav2: planner ─► controller ─► collision monitor ─► /cmd_vel_auto
/route ─► route_feed ─► goals, at most 10 m ahead ────►                                                        │
              └► /mission/state: "driving to 8.0 of 325.5 m", "needs a person: no way through"                 ▼
                                                      gamepad and keyboard win ─► twist_mux ─► safety monitor ─► motors
```

| Part | What it does |
| --- | --- |
| `ground_points` | Turns the 3D lidar's points into heights over the ground around them, so that a ramp is not a wall. Marks steps and drops from 5 cm. Takes falling snow out |
| `route_feed` | Starts a trip only when the map, the position, the lidar and the safety monitor are all there. Hands the route to Nav2 in pieces, takes a new route on the way, and stops the cart when it calls a person. Waits for Start, and again after somebody drove by hand |
| `edge_guide` | **Off unless started with `slab_edges:=true`.** Finds steps between slabs from about 1.5 cm in the 3D lidar's points, 3 to 4 m ahead, and shows the planner those it should go round. It never reaches what stops the cart. `slab_edges.py` finds them, `edge_marks.py` decides ([report](../docs/reports/2026-12-30-slab-edges/README.md)) |
| `config/nav2_cart.yaml` | Nav2's settings, each odd one with its reason. No reverse and no turning on the spot: nothing looks behind the cart |
| `settings.py` | Fills in the cart's speed and outline from `params/cart.yaml` |
| `graphs/` | The Route Server's graph of the campus walks |

## Where the cart is

```
/odom (wheels, gyro) ─┐
/imu (roll, pitch) ───┤
/gps (campus metres) ─┼─► cart_position ─► map -> odom, /position/pose
/lidar3d/points ──────┘        ▲       └─► /position/state: "sure", or "unsure: GPS, wheels and the map disagree"
                     saved 3D map of the campus            └─► route_feed: stands while it isn't sure, calls a person after 30 s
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

### Three switches, off by default

| Switch | On | Why |
| --- | --- | --- |
| `cars_out:=true` for `position.launch.py` | Parked cars are no landmarks, on the map or today | Other cars stand there than on the day of the map: the cart doubted a right place, or leapt one stall over |
| `witnesses:=true` for `position.launch.py` | When GPS and the wheels part, the saved map or what stands round the cart now says which is wrong | GPS can be metres off while it claims 2 cm |
| `unsure_for:=90.0` for `navigation.launch.py` | The cart stands up to 90 s, not 30 s, before it calls a person | Many GPS errors are over by then |

They were tried together. `witnesses` needs a GPS fix at least three times a second: with fewer, a jump looks like a gap. **What still fools it:** somebody pushes the cart more than a metre, or its wheels
spin for seconds, just while GPS is wrong or gone; or the gyro starts to drift by 0.2 degrees a second in a gap. So someone keeps walking beside the cart.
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
   the receiver's latitude and longitude: nothing publishes them on the real cart yet. Nothing publishes tf
   `odom -> base_link` either. And a saved 3D map from a real drive with the L2.
2. **The walk map.** `/walk_map` says what is walkway; `/walk_map_wide` is the same, 0.10 m wider on each side. Nothing makes them yet.
   Nothing publishes `/route` on the real cart yet either.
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
