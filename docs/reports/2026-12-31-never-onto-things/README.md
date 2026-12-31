# Can the cart be driven onto something? Not any more, if it has seen it

31 December 2026. **Simulation only, not tested on hardware.** No cart is built, and the sensors behind are not bought. This changes when the cart stops, so it waits for Jih's yes.

Jih, 30 December: "i feel like we should do what DJI drones do where we cant drive the cart directly onto things", "and also the self driving too".

## The answer

**What a lidar has seen, nobody drives onto**, by gamepad, by keyboard or on its own, in any direction: 0 hits in 1,056 drives; the programs of 30 December hit it in 473 of the same drives.
It slows down first, in steps, and every other way stays free.

**What no lidar has seen, it still hits.** Straight behind the cart nothing looks. Two ultrasonic sensors at the back ($51, [the program](../../../cart_sensors/docs/near-sensors.md), not bought)
bring that from 96 of 96 drives to 8 of 96. Glass and things under 8 cm it does not see at all.

| Drives onto it, simulated | 30 December | Now | Now, with the two sensors behind |
| --- | --- | --- | --- |
| Head-on, in a curve, beside it | 0 of 384 | 0 of 384 | the same |
| Turning on the spot, it stands in view | 7 of 96 | **0 of 96** | the same |
| Turning, it was passed before | 7 of 96 | **0 of 96** | 0 of 96 |
| Backing, it was passed before | 94 of 96 | **0 of 96** | 0 of 96 |
| Backing 2 to 4 m after it was passed; letting go and pulling again; a lidar or the wheel count out for a moment | 273 of 288 | **0 of 288** | not run |
| Backing or turning over a curb that it has driven along | 12 of 12 | **0 of 12** | not run |
| Turning, never seen | 21 of 96 | 12 of 96 | 11 of 96 |
| **Backing, never seen** | 96 of 96 | **96 of 96** | 8 of 96 |
| Somebody steps in or walks up behind while it backs | 21 of 24 | **21 of 24** | 17 of 24 |
| A curb straight behind that it has not driven along | 12 of 12 | **12 of 12** | not heard: sound does not find a drop |
| Glass | all but a few | all but a few | none of 12 backing |
| 5 to 8 cm high | about half | about half | a third of 12 backing |

Things: people, children, somebody sitting or lying, a dog, chairs, tables, walls, bins, poles, a bicycle, a sign, a pram, boxes and bricks from 9 cm, bars and table tops at 45 to 80 cm. The
drivers push the stick at the thing on purpose. Seeds 100 to 111, not used while the code was written.

## What was built

[How it works](../../../cart_perception/README.md#never-onto-something). One place decides, the safety monitor, for every driver. It can only take speed away: with 32,000 random commands beside today's
programs it never let more through.

1. What the 3D lidar sees counts in curves and on the spot too, not only straight ahead.
2. An edge beside the cart counts, more than 7 cm down.
3. It remembers what stood still, for 12 m of driving, and an edge too.
4. It listens to the ultrasonic sensors, once `sensors.near.fitted` in `params/cart.yaml` says that they are on the cart. A silent one is "nobody looks", never "free".

**The way out.** Only the refused way is shut. If the cart remembers something that is gone: stick to the middle, hold the inch button for 3 s, go on. **The keyboard has no such button.** It drives
forward, or somebody takes the pad.

## Does it stop more often, or get stuck?

FALSE_STOPS

| Gets where it wants, of 12 | 30 December | Now |
| --- | --- | --- |
| Out of a corner | 9 | 10 |
| Back out of a narrow corridor | 4 | 4 |
| Back out of a door, and through one, inching | 24 of 24 | 24 of 24 |
| Away from people round it | 8 | 8 |
| Turns round between walls 1.35 to 1.8 m apart | 7 | 6 |
| Along a wall | 9 | 9 |

In the corridor a caster still scrapes the wall in 11 of 12 drives, then and now: the cart backs past the place where it was switched on, and what stands there no lidar ever saw.

LOAD

## The attack

An agent who had not written the code attacked the first version. It never got a command through that today's programs would have held, but it found nine ways to back into something that the cart had
seen. Every one is a test now ([`test_never_onto.py`](../../../cart_perception/test/test_never_onto.py), [`test_around.py`](../../../cart_perception/test/test_around.py)) and a way in the drives:

| What it did | Then | Now |
| --- | --- | --- |
| Let go for a second, hold the inch button, pull again | 30 of 30 hit | 0 of 16 |
| The 3D lidar says nothing for a second while somebody pulls | 30 of 30 | 0 of 16 |
| The wheel count jumps, starts anew or has a gap | 35 of 46 | 0 of 60 |
| The thing was passed 1.75 to 2.6 m away | 23 of 30 | FAR |
| More than 6 m driven before it backs | 9 of 30 | 0 of 16 |
| A curb passed 20 to 110 cm from the tyre | 41 of 61 | CURBS |
| An echo half a minute old, or heard while the cart crawls | hit | SONIC |
| Creeping under 3 cm/s: the distance shrinks to nothing | under 1 cm | 5 cm |
| A sensor behind that always says the same number: no way back at all | stuck | drives on, slowly |

A reviewer read it as well. From that: no test went through the whole program, somebody walking up from behind was not believed, and a broken forward check would have gone unnoticed. All three are mended.
A later test of our own found one more: at some places of the grid the memory did not take hold.

## Try it

```bash
python tests/drive_onto/drive_onto.py --check                                    # the pass line, 90 drives, also on GitHub
python tests/drive_onto/drive_onto.py --seeds 100:112                            # the table above, an hour
python tests/drive_onto/drive_onto.py --seeds 100:112 --extra '{"near": {"layout": "two, straight back"}}'
```

The programs of 30 December fail the pass line: 37 of its 90 drives end in a hit.

## Not known

- **Everything about the real sensors.** How noisy the 3D lidar is decides whether a curb of 7 cm can be told from the ground. How well sound finds a winter coat is a guess; a coat test comes before
  the sensors go on.
- The memory goes by the wheels. On ice or a lawn they count wrong; the tests go to 10 % wrong in the turning.
- A thing that is moved away stays in the memory until a lidar looks there. A thing put down where the cart has just looked is new, and unseen.
- The cart in this simulator is drawn as boxes on flat ground with curbs, not on the campus.
