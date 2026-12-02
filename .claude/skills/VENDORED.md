# Skills in this folder

Claude Code loads every `<name>/SKILL.md` here. Project skills were written for this repo; vendored
skills were copied from public repos at a pinned commit, with their licence file kept next to them.

## Project skills (written here, Apache-2.0 like the repo)

| Skill | Use it when |
| --- | --- |
| `project-log` | starting or finishing any task (read and update `log/`) |
| `status` | someone asks "where are we?" |
| `repo-conventions` | branching, commits, PRs, secrets |
| `research-goal` | adding, closing or updating a research goal / GitHub issue |
| `cad-iterate` | changing the cart's CAD (`cad/src/`) |
| `cad-to-sim` | moving CAD changes into the Gazebo model |
| `rocker-bogie` | anything about suspension geometry, stops, the differential |
| `onshape-release` | exporting STEP for Adrian's Onshape work |
| `sim-run` | running or debugging the Gazebo sim and its tests |
| `add-sensor` | adding or correcting a sensor (datasheet first) |
| `add-world` | building or changing a world (test track, the OSM campus world) |
| `ros2-package` | creating a new ROS 2 package in this repo |
| `routing-interface` | Nav2 Route Server graph, Andre's edge costs, traversal logs |
| `perception-eval` | detector evaluation, datasets, privacy (blur) rules |
| `dev-env-doctor` | an environment won't build or run on someone's machine |
| `sim-robustness` | domain randomization batches, the turning test, the campus route drive |
| `campus-replica` | making the Gazebo campus match the real PNW Hammond campus (sources, tracing, rules) |
| `street-view-survey` | checking curbs, ramps and crossings in Google Maps / Street View and recording what was seen (look, don't take) |
| `component-placement` | deciding and checking where the bought parts go: fields of view, blind zones, ramps vs curbs, heat, cables |

## Vendored skills

| Skills | Source | Commit | Licence |
| --- | --- | --- | --- |
| `cad`, `render`, `engineering-drawing`, `fea`, `print3d`, `pcb`, `robot-simulation` | [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) | `bc9d27d8` | MIT (Thompson Labs LLC) |
| `ros2-engineering-skills` (SKILL.md, references/, scripts/) | [dbwls99706/ros2-engineering-skills](https://github.com/dbwls99706/ros2-engineering-skills) | `99b9bc6a` | Apache-2.0 |
| `gazebo`, `navigation`, `foxglove`, `rviz2`, `testing` | [robium-ai/robium](https://github.com/robium-ai/robium) | `ce944953` | MIT (robium) |
| `robot-perception`, `robotics-security`, `docker-ros2-development`, `robot-bringup` | [arpitg1304/robotics-agent-skills](https://github.com/arpitg1304/robotics-agent-skills) | `8a39029a` | Apache-2.0 |
| `skill-creator` | [anthropics/skills](https://github.com/anthropics/skills) | `e4bb5d96` | Apache-2.0 |
| `find-skills` | [vercel-labs/skills](https://github.com/vercel-labs/skills) | `43423acd` | MIT (Vercel, Inc.) |

### Local patches

- `gazebo/SKILL.md`, `navigation/SKILL.md`: one line each, marked `[campus-delivery-robot patch]`,
  pointing to this repo's `sim-run`, `add-world` and `routing-interface` skills instead of robium's
  own project layout. Keep the marker so a re-vendor can find them.

### How `find-skills` is used here

It searches the public skills index with `npx skills find <words>`. Two house rules on top of its text:
(1) never install what it finds with `-g -y`: a skill that looks useful is read first, its licence checked
(MIT / Apache-2.0 only), then copied here at a pinned commit and listed in the table above; (2) the cloud
workspace cannot reach `skills.sh` (every search returns "No skills found", even for "react"), so run the
search on your own machine or use a web search. Searched 2026-12-02 for sensor placement, street-level
survey and curb/accessibility skills: nothing better than what is already vendored (`robot-perception`
covers sensor choice and calibration, not placement), so `street-view-survey` and `component-placement`
were written here.

### Left out on purpose

- **dbwls99706 hooks**: the upstream repo ships Claude Code hooks; hooks run commands automatically,
  so they were not copied. Only the skill text and its helper scripts are here.
- **flowful-ai skills**: PolyForm licence (non-commercial terms), not compatible with an Apache-2.0
  public repo.
- **Third-party reference CAD** (the `autonomous-delivery-robot-2` SolidWorks snapshot): style reference
  only, assembly without part files and of unclear licence. Never commit it.

## Rules for the `cad` CLI (text-to-cad)

- Telemetry is **on** by default. Turn it off once per machine: `cad telemetry off`, and keep
  `DO_NOT_TRACK=1` (CI sets it).
- Install: `uv tool install cad` (PyPI package `cad`; 0.11.21 used here), then `cad server start`.
  `cad run` resolves build123d through uv on its own, separate from the ROS conda env.

## Updating a vendored skill

1. Copy the new upstream folder over the old one (keep `LICENSE`).
2. Re-apply the local patches above.
3. Update the commit in this table and add a `log/LOG.md` entry.
