# Skills in this folder

Claude Code loads every `<name>/SKILL.md` here. Project skills were written for this repo; vendored
skills were copied from public repos at a pinned commit, with their licence file kept next to them.

Since D-022 (10 Dec 2026) the simulator is Unity. The Gazebo simulator is finalized at the tag `gazebo-final`
and kept as history: skill text about Gazebo describes that version only. D-024 removed the project skills
`rocker-bogie` and `sim-robustness` and the vendored `gazebo` skill from `main`; they are at the tag
`gazebo-final`.

## Project skills (written here, Apache-2.0 like the repo)

| Skill | Use it when |
| --- | --- |
| `project-log` | starting or finishing any task (read and update `log/`) |
| `status` | someone asks "where are we?" |
| `repo-conventions` | branching, commits, PRs, secrets |
| `research-goal` | adding, closing or updating a research goal / GitHub issue |
| `cad-iterate` | changing the cart's CAD (`cad/src/`) |
| `cad-orchestrator` | designing a part, a mount or a subsystem step by step with a swarm of agents (Claude Duet or any session as orchestrator): steps, briefs, checks, the four places a person decides |
| `cad-to-sim` | carrying params or CAD changes into the Unity cart (`cart.json`); its Gazebo model part is history |
| `onshape-release` | exporting STEP for Adrian's Onshape work |
| `sim-run` | running or debugging the Unity simulation and its checks; how to reach the finalized Gazebo one |
| `unity-campus` | building, running and checking the campus inside Unity through the Unity CLI |
| `campus-orchestrator` | running a round of campus work as one orchestrator: every stage and folder, which evidence may be used, agents, Unity, what the human does, what goes to which GitHub repo |
| `add-sensor` | adding or correcting a sensor (datasheet first) |
| `add-world` | changing the world the cart drives in (the generated campus and its Unity layers); the Gazebo worlds are history |
| `ros2-package` | creating a new ROS 2 package in this repo |
| `routing-interface` | Nav2 Route Server graph, Andre's edge costs, traversal logs |
| `perception-eval` | detector evaluation, datasets, privacy (blur) rules |
| `dev-env-doctor` | an environment won't build or run on someone's machine |
| `campus-replica` | making the generated campus (the one Unity is built from) match the real PNW Hammond campus (sources, tracing, rules) |
| `campus-landmarks` | modelling a building, the bell tower, a sign or lamp one to one (landmarks layer, evidence incl. floor plans per D-026, the photo-versus-render loop) |
| `street-view-survey` | checking curbs, ramps and crossings in Google Maps / Street View and recording what was seen (look, don't take) |
| `component-placement` | deciding and checking where the bought parts go: fields of view, blind zones, ramps vs curbs, heat, cables |

## Vendored skills

| Skills | Source | Commit | Licence |
| --- | --- | --- | --- |
| `cad`, `render`, `engineering-drawing`, `fea`, `print3d`, `pcb`, `robot-simulation` | [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) | `bc9d27d8` | MIT (Thompson Labs LLC) |
| `ros2-engineering-skills` (SKILL.md, references/, scripts/) | [dbwls99706/ros2-engineering-skills](https://github.com/dbwls99706/ros2-engineering-skills) | `99b9bc6a` | Apache-2.0 |
| `navigation`, `foxglove`, `rviz2`, `testing` | [robium-ai/robium](https://github.com/robium-ai/robium) | `ce944953` | MIT (robium) |
| `robot-perception`, `robotics-security`, `docker-ros2-development`, `robot-bringup` | [arpitg1304/robotics-agent-skills](https://github.com/arpitg1304/robotics-agent-skills) | `8a39029a` | Apache-2.0 |
| `skill-creator` | [anthropics/skills](https://github.com/anthropics/skills) | `e4bb5d96` | Apache-2.0 |
| `find-skills` | [vercel-labs/skills](https://github.com/vercel-labs/skills) | `43423acd` | MIT (Vercel, Inc.) |
| `scenario-unity-expert`, `scenario-unity-world-building`, `scenario-unity-rendering-lighting`, `scenario-unity-performance` (SKILL.md and references/ only) | [scenario-labs/skills](https://github.com/scenario-labs/skills) | `65cdc363` | MIT (Scenario Inc.) |
| `unity-navmesh`, `unity-csharp-scripting` (SKILL.md, references/, scripts/), `unity-physics` | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | `38c4a026` | Apache-2.0 (LICENSE and NOTICE kept) |
| `unity-physics-queries` | [Nice-Wolf-Studio/unity-claude-skills](https://github.com/Nice-Wolf-Studio/unity-claude-skills) | `a149d3e9` | MIT (Nice-Wolf-Studio) |

### Local patches

- `navigation/SKILL.md`: one line, marked `[campus-delivery-robot patch]`, pointing to this repo's stack and
  `routing-interface` skill instead of robium's own project layout. Keep the marker so a re-vendor can find it.
  Nav2 is for the real cart, and no simulator runs it today. The vendored `gazebo` skill (with its own patch
  line) was removed by D-024 and is at the tag `gazebo-final`.
- Unity skills (added 2026-12-10, for the Unity 6 simulator; vetting in the 2026-12-09 skills report): each
  vendored `SKILL.md` has a `> **Vendored** from ...` header under its frontmatter naming the repo, commit,
  licence and what was removed. Frontmatter is unchanged.
  - `scenario-unity-*` (four skills): removed the sentence telling the agent to load missing sibling skills
    with `skill_get` (Scenario's MCP server) or from Scenario's install page; in
    `scenario-unity-expert/references/live-channels.md` removed the `curl ... | bash` installer command and the
    `claude mcp add` line. The `scripts/` folders (macOS-only Python toolkit `ut_*.py`, AgentKit and runtime C#
    that the toolkit copies into a Unity project) are **not vendored**; the text still names `ut_*` and
    `AgentKit`, and each header says so. Treat their Unity 6.3 facts as unverified until reproduced here,
    and the "MCP" and Unity CLI sections of `live-channels.md` as background only: this repo adds no MCP server.
  - `unity-csharp-scripting`: removed the `curl ... | bash` installer command from `references/agent-checks.md`.
    `scripts/check_unity_project.py` is kept (standard library only; reads project files, writes nothing,
    starts no process, no network; checked when vendored). Nothing runs it automatically.
  - `unity-navmesh`, `unity-physics`, `unity-physics-queries`: text unchanged apart from the header.
    `unity-physics-queries` names a `unity-foundations` skill that is not vendored.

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

- **Unity packs not vendored** (vetting 2026-12-09): `tjboudreaux/cc-plugin-unity-gamedev` (wrong code, paid A*
  package), `IdoCohen560/claude-unity-game-studio` (hooks, MCP server, setup script; only
  `unity-physics-queries` was taken, from its upstream), `Privnoval016/Unity-Skills` and `punkouter26/PoSumo`
  (no licence file), `akillness/oh-my-unity3d` (no licence file, wrong facts), `Besty0728/Unity-Skills` and
  `akiojin/unity-mcp-server` (editor-control servers), Unity App UI skills (Unity Companion License).
  `unity-3d-math` from Nice-Wolf-Studio has a wrong cross-product line.
- **scenario-labs toolkit and repo hooks**: the repo root carries `SessionStart` and `PreToolUse` hooks and the
  skills ship macOS-only scripts; none were copied. A person on a Mac may read the toolkit later.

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
