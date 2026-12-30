---
name: cad-orchestrator
description: Design a part, a mount, a subsystem or the whole delivery cart step by step the way engineers do, with one orchestrator (Claude Duet or any Claude session) that hands the steps to a swarm of agents - requirements, research, concepts, layout, parts in parallel, assembly, proof, review, release. Says what each agent gets, which steps run in parallel, how a hand-back is checked and how the team reviews by working in the CAD file. Use when someone says "design the X", "CAD process", "swarm the CAD", "run a CAD round" or "orchestrate the CAD". For one small edit to an existing part use cad-iterate instead.
---

# CAD orchestrator

One agent is the **orchestrator**. It plans, writes briefs, starts agents, checks what comes back and hands
the team a CAD file to work in. It does not model parts. The other agents each do one job and stop.

Why it is built this way, with sources and what is unproven: [references/sources.md](references/sources.md).

| You need | Read |
| --- | --- |
| The message that starts a round, and Duet's setup | [references/kickoff.md](references/kickoff.md) |
| The brief for each kind of agent, ready to fill in | [references/briefs.md](references/briefs.md) |
| The checks for a part, an assembly and the cart | [references/checklists.md](references/checklists.md) |

## 1. Rules that never bend

1. Read `CLAUDE.md`, `log/STATUS.md`, `log/BLOCKERS.md`, the newest 10 files in `log/entries/` (then `log/LOG.md`), and D-012 to D-017, D-030 and D-031 first.
2. **Measure, don't look.** A number comes from the geometry. A picture shows arrangement only. A check that did not
   run is "NOT CHECKED", never a pass.
3. **Choose, never invent.** `docs/order-plan-v4.csv` and `params/components.yaml` say what is chosen. If a part is not,
   pick a real product with a maker's drawing, mark it **provisional** with the reason, and carry on (D-031). Its sizes go
   in `params/`, so another product is a change of numbers. Never make up a size, and buy nothing.
4. **One writer per file.** The lead alone edits `params/`, `cad/src/cart.py`, `frame.py`, `checks.py`,
   `exports.py` and `log/`. A part agent edits only its own files.
5. **Do not stop for a yes before step 9** (D-031, until further notice). The team reviews by working in the CAD file. Gates 1
   to 3 are lists the work must meet, not waits. A failed safety check stays a fail; nobody waives it but a person.
6. The repo is public: no personal data, nothing from anyone's mail, chat or calendar, no third-party CAD files.
7. Never push to `main`, never merge, never force-push. Push round branches only if the person's kickoff message says so.
8. No agent runs on Fable. Section 4 says which model does what.

## 2. The steps

Steps 3, 4, 6 and 8 are where the swarm runs. The rest has one agent, on purpose: agents working in parallel on
things that depend on each other produce parts that do not fit.

| # | Step (engineers call it) | Who | Leaves behind | Done when |
| --- | --- | --- | --- | --- |
| 1 | Say what the thing is for (design brief) | orchestrator | `round.yaml`, first lines of `spec.md` | one paragraph: what it does, what it touches, what is out of scope |
| 2 | Turn that into numbers (requirements) | lead | `spec.md` | every row has a number, a source and a way to prove it. **Gate 1** |
| 3 | Find the facts (research) | **swarm**, 1 agent per question | `research.md` | each bought part has size, mass, hole pattern, cable exits and a link to the maker's drawing |
| 4 | Sketch different ideas and compare (concepts) | **swarm**, 3 agents, 1 idea each | `concepts.md` | 3 different ideas, rough sums, one scoring table. **Gate 2** |
| 5 | Fix the skeleton (layout, interfaces) | lead | params, `interfaces.md`, failing checks | everything two parts share is written down once. **Gate 3** |
| 6 | Model the parts (detail design) | **swarm**, 1 agent per part | `cad/src/<part>.py`, `cad/src/check_<part>.py` | each part passes its own checks and the part checklist |
| 7 | Put it together, one part at a time (assembly) | lead | `cart.py`, `checks.py` | nothing collides, everything moves through its full range, mass and balance hold |
| 8 | Try to break it (verification) | **swarm**: strength, making, fresh verifier | `proof.md` | every row of `spec.md` has a result, or "not proven" and why |
| 9 | Give the team the CAD file (design review) | fresh reviewer, then the team | `review.md`, a STEP file | the team has worked in the file, and their changes are back in the code. **Gate 4** |
| 10 | Freeze it (release to make one) | lead | drawings, parts list, STEP, version | `onshape-release` skill done |
| 11 | Make one, fit it, try it (validation) | a person, with the lead | results in `proof.md` | every "test" row is done on the real part, and someone who will use it has tried it |

`round.yaml`, `spec.md`, `research.md`, `concepts.md`, `interfaces.md`, `proof.md` and `review.md` live in
`docs/reports/<date>-cad-<round>/`. Until step 11 is done the design is "released to make one", never "finished".

**When something fails, go back to the step that caused it:** a bad part to 6, two parts that do not fit to 5, an
idea that cannot meet the numbers to 4, two requirements that fight to 2 and the person.

**Scale it.** One bracket with known bought parts: skip step 4's swarm (say why one idea is enough), one part agent,
one verifier. A subsystem: every step. The whole cart: one round per subsystem, never one giant round.

### Step 2, requirements

| ID | Must | Demand or wish | Target / limit | Why, and source | Proof | Result |
| --- | --- | --- | --- | --- | --- | --- |
| R3 | hold the LiDAR level | demand | 0.2 / 0.5 deg | **assumed**; the team confirms at step 9 | analysis: FEA | |

(An example of the form, not a requirement of the cart.)

- A **demand** rejects an idea that misses it. A **wish** only ranks ideas.
- Say what, not how. One thought per row. No word nobody can measure ("easy", "robust").
- **Proof** is one of four: **test** (do it and measure), **analysis** (calculate or simulate), **inspection** (measure
  the model or the part), **demonstration** (show it works).
- An assumed number says where it came from and what changes if it is wrong. A standard's name without its number helps nobody.
- Always ask about: size, mass, loads (weight, a hard stop, a knock), shaking, how it is made, how many and by when,
  cables and power, how a person gets at it to fix it, rain and sun, cost, and the safety of people nearby.
- Safety goes in this order: change the shape so the danger is gone, then guard it, then warn. A label never closes a
  row that a shape could.
- End `spec.md` with **What could go wrong** (a small FMEA), at most 10 rows: part, how it fails, what happens, why, how
  we would notice, priority H / M / L, action, owner. Anything that can hurt someone is H. Step 8 closes every H.

Look at the numbers again after gate 2: the chosen idea may change them.

### Step 4, concepts

Ideas must differ in principle (how the load travels, how it is made), not in size, and be worked out equally far.
First drop every idea that misses a demand. Then score the rest `+`, `0` or `-` against the simplest idea on the wishes,
and combine the good halves. Ask of every part, screws first: does it move against its neighbour, must it be another
material, must it come off? Three times no means it can go. Keep the rejected ideas and why. The table helps the person
decide; it does not decide.

### Step 5, layout: the step that makes a swarm possible

The lead writes, before any part is modelled:

1. **The frame:** `base_link`, X forward, Y left, Z up, origin on the ground under the drive axle, millimetres in CAD,
   metres in params. Each part's own origin sits on its mounting face; say where and which way it points.
2. **The shared numbers:** every hole pattern, mating face, gap and keep-out zone that two parts share. They go in
   `params/cart.yaml` under `interfaces:` (the Unity export ignores keys it does not know); a part imports them and
   never copies them.
3. **One row per interface** in `interfaces.md`: both parts, who owns it, axes, holes and faces, the load across it, the
   cable, and its state (open, settled, frozen). Bought parts freeze first. For the frame that means the exact rail:
   maker, slot width ("2020" rails come with 5 or 6 mm slots), nut and the maker's torque.
4. **Space for each part**, bought parts at their real size, room for screwdriver, hand and cable.
5. **The checks first:** a check for each interface that fails now, because the part does not exist yet.
6. **Rough sums:** mass, balance, tipping, and how much mass and power is **left over**. If these fail, no detail will
   save it. Update the left-over figures at steps 7 and 8.
7. **The order of assembly**, so step 7 can join one part, check, then join the next.

After gate 3, changing an interface is a *big* change (see steps 10 and 11): only the lead makes it, and every part agent it
touches is told before it goes on.

### Step 6, parts

One agent, one part, its own two files. Loop: write, `cad run`, fix errors, **measure against the brief's numbers**,
fix, then look at pictures from the front, side, top and an angle. At most 3 tries at one error and 5 rounds on the
shape. Then stop and report the best version and what still fails; the orchestrator restarts with a clean agent or
goes back a step.

### Step 8, proof

- **Strength:** a hand calculation first, then the `fea` skill on three meshes, each finer, with inside corners drawn as
  they will be made. The last step changes the peak stress by under 5 %. For a plain beam or plate, hand and computer
  agree within about 20 %; if not, find out why before believing either.
- **Starting safety factors, until a test gives better:** metal 2 on yield. Printed ASA 4 on its strength across the
  layers, taken as 9 MPa, so about 2 MPa allowed; halve its stiffness for a load that stays on. These are our choices.
- **Making:** `cad model dfm "$ID" --process ...` for the process named in the brief.
- **Fresh verifier:** gets `spec.md`, `interfaces.md` and the model, not the part agent's reasoning. It writes its own
  measurements and tries cases the part agent never saw: each parameter at its limits, other loads, other poses.
  It shows each of its checks failing on a deliberately broken copy once.
- Everything here is simulation or calculation, not evidence about the real cart (CLAUDE.md rule 4). Say which rows
  need a real test: step 11 does them.

### Steps 10 and 11, release, make one, and changes

- Drawings carry tolerances as numbers, not the name of a standard. Datum A is the face the part mounts on.
- Print or buy one set, hang a known weight on one, fit it, connect the cables, and let someone use it. A failure goes
  back to the step that caused it.
- **A change after a gate** starts as a GitHub issue: what, why, what it touches. The pull request carries it out.
  *Small* (same fit, function, loads and safety): the lead does it, runs the checks again and raises the version.
  *Big* (a `spec.md` row, an interface, mass, movement, safety, cost, or a part already made): the work goes back to that
  step. Before the team has the file the lead decides and writes down why; after that, the team does.
- Mark the version on every printed part, so nobody fits an old one.

### Step 9, the team works in the file

- `cad run cad/src/exports.py` writes `cad/STEP/cart.step`; the `onshape-release` skill gets it into Onshape, every part named.
- `review.md` is one page: what it is, what is proven and not, and the provisional choices, biggest risk first.
- **The file carries shapes, not the code's steps.** The team can move, cut and add, but nothing they change reaches the
  code by itself. So they work in their own copy, and say when they are done.
- **Bring their changes back.** The lead exports their copy, measures it against ours part by part, lists every
  difference, and puts each one in the code or asks what it was for. Then the checks run again.
- **Never replace a file they are working in.** The next version is a new one, made after their changes are in the code.

### The four gates

Gates 1 to 3: a fresh agent checks the list, the orchestrator writes the result and every provisional choice in `round.yaml`,
and the work goes on without waiting. Gate 4 is the team's, in the CAD file.

| Gate | It passes when |
| --- | --- |
| 1, the numbers | every row has a proof; what the part touches is named; each assumed number is marked, with what changes if it is wrong |
| 2, the idea | every demand checked for every idea; ideas compared at equal detail; losers kept with the reason |
| 3, the skeleton | interfaces settled; every bought part chosen or provisional, with its drawing; assembly order and proof plan written; mass and power left over; it can be made |
| 4, the design | the team's changes are in the code and the checks pass again; model, drawings, parts list and `proof.md` complete; demands met with margin; every H risk closed; the step 11 tests written |

A missed demand passes only if a named person accepts it, in writing, in `round.yaml`.

## 3. Checking a hand-back

An agent's report is a claim. Before using it, the orchestrator (or the lead, if the orchestrator has no shell):

1. Reads the diff: only the files the brief allowed, no check or tolerance loosened, nothing required dropped.
2. Runs the build and the checks again: `cad run cad/src/check_<part>.py`, `cad run cad/src/checks.py`.
3. Compares measured numbers with the brief's table, row by row.
4. Looks at the pictures for anything the numbers cannot say.
5. Accepts it, or sends it back once with the exact failure. A second failure goes to a clean agent.

## 4. The swarm

| Role | Model | How many at once | Writes |
| --- | --- | --- | --- |
| Orchestrator | Opus | 1 | `round.yaml`, briefs |
| Lead designer | Opus | 1, the same one all round | spec, layout, assembly, params, log |
| Researcher | Sonnet | up to 4 | its section of `research.md` |
| Concept designer | Opus | 3 | its section of `concepts.md` |
| Part modeller | Opus | up to 4 | its own part and check file |
| Analyst (strength, making) | Opus | up to 2 | its section of `proof.md` |
| Verifier, reviewer | Opus, never one that made the part | 1 each | `proof.md`, `review.md` |

More agents cost more and only help where the work is truly separate. Agents working in separate copies return
their section as text or on their own branch; the lead merges it, so two never edit one shared file.

**Branches:** `cad/<round>` belongs to the lead. A part agent works on `cad/<round>-<part>`, cut from `cad/<round>`
after gate 3. The lead merges part branches into `cad/<round>`. One draft pull request, from `cad/<round>` to `main`.

**`round.yaml`** is the round's memory, so any orchestrator can pick it up cold:

```yaml
round: sensor-mounts
step: 6
gates:            # 1 to 3: checked against the list, no waiting (D-031). 4: the team, in the CAD file
  1: {checked_by: <agent>, date: <date>, commit: <sha>, open_actions: []}
  4: {passed_by: <name>, date: <date>, words: "<what they wrote>", commit: <sha>, accepted_misses: []}
provisional:      # what we picked because nobody had
  - {what: 2020 rail, pick: <maker and part>, why: <reason>, if_changed: <numbers that change>}
packages:
  lidar_riser: {branch: cad/sensor-mounts-lidar-riser, state: building, tries: 1}   # waiting | building | back | accepted | stopped
open_questions: []
```

## 5. Commands

```bash
uv tool install cad==0.11.21 && cad telemetry off && export DO_NOT_TRACK=1 && cad server start   # once per machine
cad run cad/src/<part>.py                  # builds, prints the id, size and part count
cad model inspect "$ID"                    # parts, bounds, volume, mass
cad model interference "$ID"               # every pair of parts that overlaps
cad model dfm "$ID" --process printing --technology fdm --material asa    # see the cad skill for cnc and sheet
cad model snapshot "$ID" out.png --camera top
cad run cad/src/checks.py                  # the whole cart; CI runs this one
python tools/unity_look/build_all.py       # after a params change: cart.json must repeat the params
```

Existing skills do the detail: `cad` (modelling), `cad-iterate` (the repo's loop), `component-placement`, `fea`,
`engineering-drawing`, `cad-to-sim`, `onshape-release`, `print3d`. None of this needs the Mac except looking at the
cart in Unity.

## 6. What to swarm first (24 Dec 2026; update every round)

The cart is a concept: brackets, bearings, fasteners and the electronics box are not designed.

| Package | Can it start? |
| --- | --- |
| **Sensor mounts:** LiDAR riser, camera bracket, two curb-sensor brackets, 3D LiDAR bracket | **Yes, first**, all the way to step 9. The sensors are chosen, the poses are in `params/cart.yaml`, the parts are separate and printable. The 2020 rail is a provisional pick |
| Frame joints and deck plate (issue #19) | Yes, after the sensor mounts name the rail. Plate and joining hardware are provisional picks |
| Drive wheel on its own bearings (RG-A3, issue #3) | Yes. The motor is chosen (D-030); the bearing layout and its sums are in `docs/reports/2026-12-24-motor-5204/`. Wheel, hub and bearing are provisional picks |
| Electronics box | Yes. Converters, fuse block and contactor are provisional picks; check heat and wire size |
| Mast, GPS plate, E-stop mount | Yes. E-stop button and antenna are provisional picks; how the cart holds on a ramp stays a **fail** until designed |
| Caster plates | Last: the lip survey and issue #25 may change the casters themselves |
| Bucket mount | Yes, with a provisional bucket |

## 7. End of a round

A log entry (`log/entries/`), `log/STATUS.md` and `log/state.yaml` in the same pull request (`project-log` skill), section 6 above
brought up to date, open choices in `log/BLOCKERS.md` with a `needs-human` issue. Tell the person in plain words what
exists now, what was proven, what was not, and which provisional choices matter most.
