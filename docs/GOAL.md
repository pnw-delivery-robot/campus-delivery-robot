# What we are building, and why this way

Set by Jih on 25 December 2026, written down here so the whole team works toward the same thing.

## The goal

1. **A working robot.** A cart that carries food, school supplies and parcels between buildings at PNW Hammond, first from the
   Student Union (SULB) to Calumet Hall, with a person walking beside it.
2. **It uses and tests new technology.** When someone says "I think this could work", we connect the idea to this project, test it,
   and tell people what happened.
3. **Everything is documented.** Anyone can open this repo and see how each part works, what has been tested, and what has not.
4. **It is a team project.** CAD, electronics, software and routing all get the same care: build it, let someone else review it,
   improve it. That goes for the team's other repos too.

The first working version is due by May 2027. The steps on the way are the gates in [roadmap.md](roadmap.md).

## How we work toward it

- **Decide what "it works" means before the run.** Write the pass line first, then test. Otherwise any result looks fine.
- **Report failures the same way as successes.** A tool we dropped still taught us something, and the next person should not
  have to try it again (D-029).
- **Say how something is known.** Worked out, simulated, tried on a bench, or done by the real cart are four different claims.
  The [proof levels](how-it-works.md#how-sure-are-we) keep them apart.
- **Whoever builds a thing does not approve it.** Someone else, a person or an agent, checks it. Every pull request needs a
  person's review.
- **Simulate first, then measure the real thing.** The simulator finds bad ideas cheaply. It never proves that the real cart works.
- **Safety is not an experiment.** A new tool may make the cart stop more often. It never replaces the stop button, the safety
  monitor or the person beside the cart.

## Trying a new idea

1. Copy the [one-page template](ideas/TEMPLATE.md) and fill in part 1, with the pass line. Push it before the run.
2. Run it. Compare it with what we do today, on the same cases.
3. Fill in part 2: the result, whether we keep it, and what went wrong.
4. Add a row to the [list of ideas](ideas/README.md).

## What this goal does not say

It does not allow spending money, driving near people, or skipping a review. Purdue's permission for the cart has not been
requested yet ([open questions](../log/BLOCKERS.md)).
