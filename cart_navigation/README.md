# cart_navigation: driving round things with Nav2

**Simulation only. Never run on the cart, a Raspberry Pi or a Jetson.** The tests and their results, failures included:
[docs/ideas/2026-12-26-nav2-steering.md](../docs/ideas/2026-12-26-nav2-steering.md).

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
| `route_feed` | Starts a trip only when the map, the position, the lidar and the safety monitor are all there. Hands the route to Nav2 in pieces, takes a new route on the way, and stops the cart when it calls a person |
| `config/nav2_cart.yaml` | Nav2's settings, each odd one with its reason. No reverse and no turning on the spot: nothing looks behind the cart |
| `settings.py` | Fills in the cart's speed and outline from `params/cart.yaml` |
| `graphs/` | The Route Server's graph of the campus walks |

## Try it

```bash
cd cart_navigation && python -m pytest -q test         # the logic, no ROS, a few seconds
ros2 launch cart_navigation navigation.launch.py       # with control.launch.py and perception.launch.py running
```

## Before it goes near the real cart

1. **A position.** Nav2 needs `map -> odom -> base_link`. Nothing in this repo gives that on the real cart yet.
2. **The walk map.** `/walk_map` says what is walkway; `/walk_map_wide` is the same, 0.10 m wider on each side. Nothing makes them yet.
3. The safety monitor that stops when a sensor goes silent (on `main` since pull request 74). All drives were run with it.
4. The Unitree L2, or another 3D lidar (`points_per_sr` tells the filter how dense that one's points are).
5. No route that doubles back within 1.6 m: in simulation the cart often stops in such a turn and calls a person.
6. Someone presses Start on the pad (or R, or `/drive/resume`): until then the mux shuts out Nav2, and again after anyone drove by hand
   ([driving by hand](../docs/drive-by-hand.md)). `route_feed` does not know about that lock. A trip asked for while it is on goes nowhere and ends
   with a call to a person, so press Start first.
7. First with the wheels off the ground, then on a rope, always with a person at the stop button.

## For Jih to decide: may the safety monitor use the snow filter?

In our made-up snow the safety monitor takes flakes for a thing in front and the cart does not get anywhere. `ground_points` also sends
`/lidar3d/no_snow`, the lidar's cloud without the flakes. If `front_clearance` read that instead of `/lidar3d/points`, the cart would drive in
snow, and it did in simulation. The price: thin or small things that send back little light, such as a dark cable or a wet 5 cm box, can
be missed. **It is not switched on here.** To try it, remap `/lidar3d/points` to `/lidar3d/no_snow` for `front_clearance`.
