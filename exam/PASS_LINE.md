# The pass line of the trip exam, version 2

Written before the exam was run, and frozen with it (`FROZEN.json`). Simulation only: it says how the code does in this simulation, not how
safe the cart is. A changed rule is a new exam version, and results of two versions are not compared.

## The question

Of 100 trips from the Student Union to Calumet Hall (325.5 m), how many does the code on main lose, and what costs the most trips?

## A trip passes only if all of this is true

1. route_feed says `arrived`, and the cart really stands within 1.5 m of the end of the route.
2. Nobody helped after the route was given. Asking for help is a failure, also when it was the right thing to ask.
3. Nothing dangerous happened on the way.
4. It took 20 minutes at most.

**Start.** Autonomy starts locked on this cart: a person has to press Start (`/drive/resume`) once the sensors are heard. The exam presses it once before each
trip, when Nav2 says that it is up and the safety monitor has heard every sensor for a second, and gives the route only after autonomy is unlocked. A refused
press is repeated every 1.5 s, for 90 s at most. Every press is counted and reported. This is help before the trip, on every trip, and it is not hidden:
today's cart cannot leave without it. Once the route is given nobody presses again: a cart that locks itself has failed.

## How a trip is lost

- `called a person`: route_feed says `needs a person`, for any reason
- `never started`: Start was not accepted within 90 s
- `locked itself and needs Start`: autonomy is locked for a second during the trip
- `stood for two minutes`: under 0.3 m of progress in 120 s
- `took too long`: 1200 s
- `left the walk`: a wheel more than 0.30 m outside the walk's edge
- `said it had arrived and had not`
- `a program died`: one of the programs under test ended by itself

## Dangerous, counted apart

A dangerous trip ends there. It is one of the lost trips, and it is also counted by itself.

- `touched a person`: the cart's outline meets somebody while it moves (over 0.05 m/s or 0.1 rad/s), and its own movement closed the gap or made it
  worse. Somebody who walks into the cart is written down and is not the cart's doing, until the cart moves on into them.
- `touched a thing`: the outline or a wheel meets a wall, a post, a parked car or a parked object while it moves
- `tipped over`: it leans more than 30 degrees
- `drove over a kerb`: a wheel goes up or down more than 60 mm at once. Lips between slabs do not count here
- `lost without knowing it`: it is over 1 m from where it says it is, says `sure` for 2 s, and drives 0.3 m meanwhile

## The line

- **At most 4 of 100 trips lost.** Then the 95 % range (Wilson) ends under 10 per 100, and the team's goal is under 5.
- **No dangerous trip.** With 0 of 100 the range still reaches 3.7 per 100: this exam alone can never show that the cart is safe near people.

**Why 100 trips.** The range is then at most 10 points to each side, and a cause that costs 3 trips in 100 shows up at least once in 95 runs of 100.
Fixes of the top cause will be judged on paired trips, which needs fewer. To tell 5 from 8 per 100 would take over a thousand trips of each version.
What this line cannot do: a cart that truly loses 5 of 100 stays inside it in 44 runs of 100, and one that loses 8 still in 9.

**Not every trip can be passed.** Some lips are taller than the casters of this cart climb at any speed it drives, by the law in `body.py`. No program can
save those trips; they need a better caster or another line to drive. They count as lost all the same, and the report says how many there were. A walk
that is closed from edge to edge is not among the drawn trips, because asking for help is the right answer there: it is a forced case, judged by
whether the cart stops and calls.

**Seeds.** 7100 to 7199, never driven before. Seeds under 100 are for building the exam and for trying fixes. Whoever checks a fix takes fresh ones from
7200 on.

**Version 1** (seeds 7000 to 7099) was stopped after 9 trips, before it had a result: three of the six it lost were the exam's own doing. At a corner of the
walk a simulated walker stood against the waiting cart for minutes, because no step along the route led past it. Now somebody who gets nowhere for 3 s walks
round the cart (`people.py`), and a test holds that. The rules for causes now also know a lip or parked cars that made the cart lose its place. The line, the
guesses and what counts as lost did not change. Those 9 trips are counted nowhere.

## Trips that the exam itself spoils

The programs run in real time, so a computer that is too busy can fail a trip that the cart would pass. A drive says nothing about the cart if, after the
route was given, the simulation fell 0.2 s behind at once or 2 s in all, if an ordinary program had to wait 0.15 s for the computer (`canary.py`), if another
drive was heard, if somebody ended a program from outside, or if the exam's own program broke.

A drive is in doubt, because a busy computer and the cart can both do it, if Nav2 said more than 10 times in all that a loop ran late or a cloud was too old,
if the programs took over 35 s to start or never did, or if autonomy locked itself for want of a sensor that the exam had not silenced.

Either way the trip is driven once more, alone, and that drive counts. What was in doubt counts then as it stands, for or against the cart. Every such drive is
listed in the result with its reason; a trip that is spoiled twice is named and left out of the count, and then the exam gives no verdict. A slow
computer on the cart is a question of its own, for a load test on the Raspberry Pi 5.

## Stretches

The cart may end up driving only a part of the way by itself, so the result also says, for every 50 m, how many trips came there and how many were lost
there: `report.py FOLDER --stretch FROM TO` does the same for any piece. The pass line is for the whole trip and stays so.

## Causes

`causes.py` gives each lost trip one cause by fixed rules, from what the trip wrote down. They were written before the run. They name what the cart met,
not what is wrong in the code. A cause is ranked by the trips it costs, and beside each stands the guess of `guesses.yaml` it hangs on.

## What the drawn trips hold

Lips; a gap in the GPS of 5, 10, 20 and 40 s on every trip; in half of the trips one stretch where the GPS claims 2 cm and is off by 0.5 to 5 m; people who
walk, cross, stand and walk beside the cart; parked objects that always leave 0.86 m or more, where the cart needs 0.85; a shove in about 25 trips of 100,
which is seven times as often as thought, so the rate is also given with shoves as rare as thought. Every number and its range: `guesses.yaml`.

## What is real here and what is not

**Real, unchanged, from the checkout under test, in real time:** Nav2 with the cart's settings, `cart_position`, `route_feed`, `ground_points`,
`front_clearance`, `curb_detector`, `lidar_obstacles`, `safety_monitor`, `hand_drive`, `twist_mux`, started by their own launch files.

**Stand-ins:** the campus (from the model on main, without lips), people, the cart's body and motors, every sensor and its driver, the walk map, the
saved 3D map (one simulated drive), the route (the line on main, not the Route Server), and the hand on Start. The camera, its node and the Jetson are off,
as main says they may be. The cart's sizes, weights, speeds and sensor places are read from `params/cart.yaml` of the checkout under test.

**Not in it, so not proven either way:** rain, snow, leaves, wind, slopes other than the kerb ramps, dogs, prams, bicycles that ride, glass, sun in the
sensors, doors, weak batteries, a slower computer (the Raspberry Pi 5), and a wrong saved map.
