# Can the cart be driven onto something? Not any more, if it has seen it

31 December 2026. **Simulation only, not tested on hardware.** No cart is built, and the sensors behind are not bought. This changes when the cart stops, so it waits for Jih's yes.

Jih, 30 December: "i feel like we should do what DJI drones do where we cant drive the cart directly onto things", "and also the self driving too".

## The answer

**What a lidar has had in view, nobody drives onto**, by gamepad, by keyboard or on its own, in any direction: 0 hits in 1,056 drives. The programs of 30 December hit it in 477 of the same drives.
It slows down first, in steps, and every other way stays free. "In view" means up to 6 m for what crosses the 2D lidar's plane, 30 cm up, and about 2 m for low things and edges.

**What no lidar has seen, it still hits.** Straight behind the cart nothing looks. Two ultrasonic sensors at the back ($51, [the program](../../../cart_sensors/docs/near-sensors.md), not bought)
bring that from 96 of 96 drives to 8 of 96. Glass and most things under 8 cm it does not see at all.

| Drives onto it, simulated | 30 December | Now | Now, with the two sensors behind |
| --- | --- | --- | --- |
| Head-on, in a curve, beside it, anything but reverse | 0 of 384 | 0 of 384 | not run |
| Turning on the spot, it stands in view | 7 of 96 | **0 of 96** | not run |
| Turning, it was passed before | 7 of 96 | **0 of 96** | 0 of 96 |
| Backing, it was passed before | 94 of 96 | **0 of 96** | 0 of 96 |
| Backing 2 to 4 m after it was passed; letting go and pulling again; a lidar or the wheel count out for a moment | 273 of 288 | **0 of 288** | not run |
| Driving up to it, backing off, turning round, backing up | 96 of 96 | **0 of 96** | not run |
| The same with a curb 12 to 16 cm down, and backing to one that it has driven along | 24 of 24 | **0 of 24** | not run |
| Turning, never seen | 21 of 96 | 12 of 96 | 11 of 96 |
| **Backing, never seen** | 96 of 96 | **96 of 96** | 8 of 96 |
| Somebody steps in or walks up behind while it backs | 21 of 24 | **21 of 24** | 18 of 24 |
| A curb straight behind that it has never seen | 12 of 12 | **12 of 12** | not run: sound does not find a drop |
| Glass, backing, never seen | 12 of 12 | 12 of 12 | 0 of 12 |
| 5 to 8 cm high, backing, never seen | 12 of 12 | 12 of 12 | 4 of 12 |

So the sensors behind help against who or what **stands** there. Somebody who walks into the way of the backing cart is still touched, at 0.3 m/s or less: whoever drives has to look.

Things: people, children, somebody sitting or lying, a dog, chairs, tables, walls, bins, poles, a bicycle, a sign, a pram, boxes and bricks from 9 cm, bars and table tops at 45 to 80 cm. The
drivers push the stick at the thing on purpose. Seeds 100 to 111, not used while the code was written.

## What was built

[How it works](../../../cart_perception/README.md#never-onto-something). One place decides, the safety monitor, for every driver. It can only take speed away: with 32,000 random commands beside today's
programs it never let more through.

1. What the 3D lidar sees counts in curves and on the spot too, not only straight ahead.
2. An edge beside the cart counts, more than 7 cm down.
3. It remembers what stood still, for 12 m of driving, and an edge too. A place counts as empty again only when a lidar looks from so near that it would have found the thing.
4. It listens to the ultrasonic sensors, once `sensors.near.fitted` in `params/cart.yaml` says that they are on the cart. A silent one is "nobody looks", never "free".

**The way out.** Only the refused way is shut. If the cart remembers something that is gone: let go, press the inch button and hold it for 3 s without the stick, go on. **The keyboard has no such button.** It drives
forward, or somebody takes the pad.

## Does it stop more often, or get stuck?

**False stops: the same as before, to the last one** in 60 drives beside people, walls and lawn, over ramps and steps and in snow: 20.8 per 100 m beside people, 8.8 on ramps, 0.8 beside walls.
**Missed stops:** 0 of 290 that the programs of 30 December make for something real ([`missed.py`](../../../tests/false_stops/missed.py)).

| Gets where it wants, of 12 | 30 December | Now |
| --- | --- | --- |
| Out of a corner | 9 | 10 |
| Back out of a narrow corridor | 4 | 4 |
| Back out of a door, and through one, inching | 24 of 24 | 24 of 24 |
| Away from people round it | 8 | 8 |
| Turns round between walls 1.35 to 1.8 m apart | 7 | 6 |
| Along a wall | 9 | 9 |

In the corridor a caster still scrapes the wall in 11 of 12 drives, then and now: the cart backs past the place where it was switched on, and what stands there no lidar ever saw.

After a crowd of 14 has walked past and dawdled round it and left, the cart backs away freely in 5 of 8 drives. In 3 it refuses to back up for a little over 4 s of the 8 s tried. The programs of 30 December refused in 0 of 8. No drive hit anybody.

Sixty drives of somebody pushing the stick anyhow among 3 to 8 things: 5 hits (19 before), all backing up. In 4 of them no lidar had ever seen the thing.
In the fifth a lidar had seen one end of a board lying on two posts, and the cart backed into the part behind it, 0.41 m from the nearest point any lidar had seen. **The cart remembers places, not whole things**: seeing one end does not stop it at the other.

**The Raspberry Pi 5** should carry it. On a cloud computer with every core at half speed, a whole trip of 325 m with all programs together passes all 13 lines of [the load test](../../../tools/pi5_load/):
from a 3D lidar picture to the monitor's word 0.17 s at worst (the line is 0.2), memory grows by 42 MB an hour (the line is 100), all four cores 51 % in the busiest minute.
Over the same 150 s of a trip, compared with the programs of 30 December: the safety monitor 20 % of one core (15 before), `front_clearance` 10 % (5 before), all four cores 45 % (43 before). An estimate, never measured on a Pi.

An earlier whole trip failed two lines, 0.233 s and 0.246 s against 0.2. Other simulations had been started on the same computer in its last minute, and the late moments fall there, so it was driven again with nothing beside it. It does show how little room there is: a Pi that has something else to do is late.

## The attacks

Two agents who had not written the code attacked it, one the first version, one the version that was mended after that. Neither got a command through that the programs of 30 December would have held. Every
hole is a test now ([`test_never_onto.py`](../../../cart_perception/test/test_never_onto.py), [`test_around.py`](../../../cart_perception/test/test_around.py)) and most are a way in the drives.

| What they did | Then | Now |
| --- | --- | --- |
| **Drive up to it, back off, turn round, back up** | 21 of 40 hit | 0 of 40 |
| Let go for a second, hold the inch button, pull again | 30 of 30 | 0 of 16 |
| Be refused while inching, look round for 3 s with the thumb on the button, pull again | 7 of 12 | 0 of 12 |
| Hold the button somewhere else, come back | 4 of 12 | 0 of 12 |
| The 3D lidar says nothing for a second while somebody pulls | 30 of 30 | 0 of 16 |
| The wheel count jumps, starts anew or has a gap | 35 of 46 | 0 of 48 |
| Back into a wall that was 3 to 4.5 m ahead before the turn | 12 of 12 | 0 of 12 |
| Low things passed 1.75 to 2.6 m away | 23 of 30 | 2 of 16, boxes 11 and 14 cm high, 2.4 to 2.5 m off |
| Drive more than 6 m before backing | 9 of 30 | 0 of 16 |
| Back to a curb that was passed 20 to 110 cm from the tyre | 41 of 61 | 0 of 32 |
| An echo half a minute old, or heard while the cart crawls | hit | 2 of 240, a shelf 55 to 70 cm up both times |
| Creep under 3 cm/s: the distance shrinks to nothing | under 1 cm | 5 cm |
| A sensor behind that always says the same number: no way back at all | stuck | drives on, slowly |
| A sensor behind that says a number its sheet does not know, or never hears anything | "free" | "nobody looks" |

A reviewer read it as well: no test went through the whole program, somebody walking up from behind was not believed, and a broken forward check would have gone unnoticed. All three are mended. Tests of our
own found two more: at some places of the grid the memory did not take hold, and the top of a ramp looked like an edge.

## Try it

```bash
python tests/drive_onto/drive_onto.py --check                                    # the pass line, 104 drives, also on GitHub
python tests/drive_onto/drive_onto.py --seeds 100:112                            # the table above, an hour
python tests/drive_onto/drive_onto.py --seeds 100:112 --extra '{"near": {"layout": "two, straight back"}}'
```

The programs of 30 December fail the pass line: 54 of its 104 drives end in a hit.

## Not known

- **Everything about the real sensors.** How noisy the 3D lidar is decides whether a curb of 7 cm can be told from the ground. How well sound finds a winter coat is a guess; a coat test comes before
  the sensors go on.
- The memory goes by the wheels. On ice or a lawn they count wrong; the tests go to 10 % wrong in the turning.
- A thing that is moved away stays in the memory until a lidar looks there. A thing put down where the cart has just looked is new, and unseen.
- A ridge where two ramps meet without a flat top looks like an edge from some places. The cart stops there today as well.
- The cart in this simulator is drawn as boxes on flat ground with curbs, not on the campus.
