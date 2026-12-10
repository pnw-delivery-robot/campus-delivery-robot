> Research note written by Claude agents on 9 to 10 Dec 2026 for the move to Unity (D-018). Paths under `/home/claude/` are the cloud session's working copies of the cited repositories, not files in this repo. Every claim is marked with its source in the text; nothing here was run in Unity. Simulation only.

# Third-party Unity skill packs: vetting for the Unity 6 + ML-Agents simulator

Vetted 2026-12-09 (UTC). Research only: every repo was shallow-cloned into its own folder under
`/home/claude/dl/skills-vet/`, read as text, and nothing from it was installed or run.
Needs judged against: (a) a real-world environment at true scale (terrain, mesh import, colliders,
NavMesh, lighting, large scenes), (b) ML-Agents or a Python bridge, (c) EditMode/PlayMode tests,
(d) performance profiling. House rule applied: `CLAUDE.md` section 8 and
`.claude/skills/VENDORED.md` (copy at a pinned commit, licence file kept, MIT / Apache-2.0 only,
no hooks from third-party packs).

## 1. Verdicts

| # | Pack (as given -> what it really is) | Exists? | Licence | Last commit | Relevant skills | Verdict | One-line reason |
|---|---|---|---|---|---|---|---|
| 1 | `scenario-labs/skills` (Unity "expert tools" family, 14 skills) | Yes, all three named skills exist | MIT (Scenario Inc.) | 2026-12-06 | `scenario-unity-expert`, `-world-building`, `-rendering-lighting`, `-performance` (also `-gameplay`, `-pipeline-automation`) | **Adopt parts** | Best Unity 6.3 content found and its checked claims held; but macOS-only toolkit, 12k lines of C# it copies into the Unity project, and every SKILL.md tells the agent to fetch missing skills through Scenario's MCP. Take the text first, scripts later. |
| 2 | `tjboudreaux/cc-plugin-unity-gamedev` | Yes, 21 skills as claimed | MIT | 2026-02-05 (one commit) | `tools-unity-navmesh`, `tools-unity-test-framework`, `tools-unity-profiling` | **Skip** | The NavMesh skill is mostly the paid A* Pathfinding Project API; the test and profiling skills contain code that does not compile and a wrong CLI flag. |
| 3 | `gamedev-skills/awesome-gamedev-agent-skills` | Yes (79 skills + router; 9 Unity, `unity-tilemap-2d` included) | Apache-2.0 + NOTICE | 2026-12-07 | `unity-navmesh`, `unity-csharp-scripting` (tests from the command line, `.meta` checker), `unity-physics`, `performance-optimization`, glTFast note | **Adopt parts** | Short, version-pinned to Unity 6.3, sources cited, every claim checked held, licence matches the repo's. |
| 4 | `majiayu000/claude-skill-registry` ("Shader Techniques") | Yes, but it is a crawled index of 364,722 skills, not a pack | MIT for the index only; entries keep their authors' licences | 2026-12-09 | none | **Skip** | "Shader Techniques" is a generic shader primer from `pluginagentmarketplace/custom-plugin-game-developer` under an all-rights-reserved custom licence. Useful only as a search index. |
| 5 | "Claude Unity Game Studio" -> `IdoCohen560/claude-unity-game-studio` | Yes | MIT wrapper; parts MIT and Apache-2.0 | 2026-07-07 | `unity-procedural-gen` exists, but it is a copy of `Nice-Wolf-Studio/unity-claude-skills` | **Skip the bundle; adopt parts of the upstream** | 127 MB re-bundle of five projects with 12 hooks, an MCP server and a setup script that overwrites `.claude` and `CLAUDE.md`. From the upstream (MIT, 2026-09-15) only `unity-physics-queries` earns a place. |
| 6a | MCP Market `unity-procedural-generation` | No listing under that name found; nearest real skills are Nice Wolf `unity-procedural-gen` and gamedev-skills `procedural-gen` | MIT / Apache-2.0 | see rows 5 and 3 | none | **Skip** | Random game content (noise, dungeons, loot). A surveyed campus is the opposite problem. |
| 6b | MCP Market `vrc-worlds` | Listing exists ("VRChat World Building"), source `AlexanderStephenThompson/claude-hub` could not be cloned (git asked for credentials) | Not verifiable | Not verifiable | none | **Skip** | VRChat SDK and Quest limits; source not reachable. |
| 6c | "Unity Development Skill" + `unity-mcp-server` -> `akiojin/unity-mcp-server` | Yes (listing seen on other directories; not located on MCP Market itself) | MIT | 2026-02-27 | none | **Skip** | Repo is marked deprecated by its author; the skill only routes to that MCP server's tools. |
| 7 | "Skills Hub" `level-design` | Ambiguous: at least seven different `level-design` skills exist; no single "Skills Hub" source identified | Varies (Apache-2.0 to all-rights-reserved) | Varies | none | **Skip** | All are game level design (pacing, gating, encounters). |
| 8 | Unity App UI skills (`com.unity.dt.app-ui`) | Yes: a Claude Code plugin ships inside the package (`Plugins~`), 5 skills | Unity Companion License | package 2.2.x; docs only, package not downloaded | none | **Skip** | UI library skills (MVVM, Redux, theming). Licence is not MIT/Apache, so it cannot be copied into the repo. |
| 9 | `Privnoval016/Unity-Skills` | Yes | **No licence file** | 2026-12-04 | `u-test` (ideas only) | **Skip** | No licence means no right to copy. It is one developer's house style for one game; skills ask to rewrite themselves. |

Extra packs found while searching for the uncovered topics:

| Pack | Exists? | Licence | Last commit | Verdict | Reason |
|---|---|---|---|---|---|
| `akillness/oh-my-unity3d` (`npc-ml-agents`) | Yes | README says MIT, but there is no LICENSE file | 2026-03-28 | **Skip** | Generic NPC tutorial with two wrong facts (section 3.5); the pack's setup prompt tells agents to install everything without asking. |
| `punkouter26/PoSumo` (project skill `ml-agents`) | Yes | No licence file | 2026-12-07 | **Skip (read only)** | Written for one sumo game, but the most useful ML-Agents failure notes found. Cannot be copied. |
| `Besty0728/Unity-Skills` (`unity-terrain`; its README counts 873 REST "skills") | Yes | MIT | 2026-12-09 | **Skip** | A REST server inside the Editor plus Python client. A second editor-control channel next to the Unity CLI the team already adopted. |
| `edemaistre/unity-expert-skills` (upstream of row 1) | Yes | No licence file | 2026-09-24 | Use row 1 instead | Only the `scenario-labs` port carries the MIT grant. |

### Does anything cover the other topics?

| Topic | Result |
|---|---|
| ML-Agents / Python bridge | **Nothing adoptable.** Two real skills exist (`npc-ml-agents`, PoSumo `ml-agents`); neither has a usable licence and neither covers the Python low-level API, side channels, camera or ray sensors. |
| ROS / URDF in Unity (URDF Importer, ROS-TCP-Connector) | **Nothing exists.** The URDF skills found are for ROS, Gazebo and MuJoCo. |
| LiDAR or sensor simulation in Unity | **Nothing exists.** `sensor-simulation` in the registry is Gazebo SDF. Closest material: `unity-physics-queries` (row 5) and the `RaycastCommand` batch in `scenario-unity-gameplay`. |
| Terrain from heightmaps / DEM | **Partial.** `scenario-unity-world-building` procedure P4 covers 16-bit RAW import and the resolution rules. Nothing handles georeferencing, vertical datum or lidar-derived elevation. |
| GIS import | **Nothing exists** for Unity. One registry entry (`leeway-3d-terrain-geospatial`) is three sentences. The CesiumJS skills are for the web library, not Cesium for Unity. |
| glTF import | **One reference file**: `unity-build-size/references/gltf-textures.md` in gamedev-skills (glTFast 6.20 textures and heavy geometry). No skill for import settings or colliders. |
| Digital twins | **Nothing exists** for Unity. Registry entries are about IoT, clinical and supply-chain twins. |

These gaps are the team's own work. The repo already has the sources for it (`campus-replica`,
`add-sensor`, `tools/gen_campus.py`, IndustryNav); project skills written there would beat anything
found here.

## 2. Commits read

| Repo | Commit | Size (no `.git`) | Local folder |
|---|---|---|---|
| scenario-labs/skills | `65cdc363ac004173c644c0758265946c1fcdef22` | 69 MB, 2,257 files, 192 SKILL.md (Unity family 6.4 MB) | `scenario-labs-skills/` |
| tjboudreaux/cc-plugin-unity-gamedev | `3c7670af7abbec82763d3ae33309e8674031d6e0` | 460 KB, 26 files | `tjboudreaux-cc-plugin-unity-gamedev/` |
| gamedev-skills/awesome-gamedev-agent-skills | `38c4a0267b7fc7e454a53186992ba30d209f04ac` | 8 MB, 321 files, 80 SKILL.md | `gamedev-skills-awesome/` |
| majiayu000/claude-skill-registry | `46b1d52793ac8eab602662d9289397be2fd51e32` (sparse clone; archived skill text read from `claude-skill-registry-data` at `a21980a5b576646393ed574f158d7dd92fae4c3f`) | 313,220 paths | `majiayu000-claude-skill-registry/` |
| IdoCohen560/claude-unity-game-studio | `b8c3c8ae0c2854042875e10a3055da40d832601a` | 127 MB, 2,541 files, 348 SKILL.md | `idocohen560-claude-unity-game-studio/` |
| Nice-Wolf-Studio/unity-claude-skills | `a149d3e995420432f52b0899092daa4b069f441f` | 7 MB, 189 files, 37 SKILL.md | `nice-wolf-studio-unity-claude-skills/` |
| Privnoval016/Unity-Skills | `88a0468528b4fd175200b18b5c50be608bfaa25b` | 1.1 MB, 71 files | `privnoval016-unity-skills/` |
| akiojin/unity-mcp-server | `d18cb8a6622aee03463606e9b8494993f82a4cc5` | 15 MB, 1,157 files | `akiojin-unity-mcp-server/` |
| pluginagentmarketplace/custom-plugin-game-developer | `aa7edfe267b34eac63d888f60b13e08aca7850ed` | 1.3 MB, 107 files | `pluginagentmarketplace-custom-plugin-game-developer/` |
| edemaistre/unity-expert-skills | `d757ae8b1ebf5af4002dad5ecdf8b8ebb066213e` | 5.9 MB, 391 files | `edemaistre-unity-expert-skills/` |
| punkouter26/PoSumo | `6213b3008eed906f0ada098b813c71fdeaf19c13` | 98 MB | `punkouter26-posumo/` |
| akillness/oh-my-unity3d | `6cf7db85ec198d5854229211d70c29a49b3d824d` | 2 MB, 209 files, 52 SKILL.md | `akillness-oh-my-unity3d/` |
| Besty0728/Unity-Skills | `7397af60fc1e5e2e4dab37339fc26c412e55c78a` | 125 MB | `besty0728-unity-skills/` |

Not cloneable (git asked for credentials, so private, renamed or removed):
`AlexanderStephenThompson/claude-hub`, `Totes-MickGOATs/r8eo-x-unity`.

## 3. Relevant skills, one by one

Spot-checks were made against the Unity 6.3 manual and scripting reference and the package manuals.
"Holds" means the documentation says the same thing; "Fails" means it says otherwise; "Not confirmed"
means the page checked does not state it.

### 3.1 scenario-labs: `scenario-unity-expert` (lead skill, required by the others)

What it teaches: how an agent without a mouse drives Unity: batch jobs with `-executeMethod`, a
resident headless editor, the Unity CLI, the test runner; a result is accepted only on a parsed
result line plus a log scan; every stage is measured and its capture looked at. Ships a Python
toolkit (`ut_env`, `ut_run`, `ut_live`, `ut_review`, `ut_stat`; 2,105 lines) and a C# "AgentKit" that
`ut_env.install_agentkit` copies into the Unity project. `references/unity-6.3-traps.md` (51 KB) is a
list of 6.3 pitfalls. Stated as verified on Unity 6000.3.21f1, macOS Apple Silicon only.

| Claim | Result |
|---|---|
| A project cannot be opened in batch mode while an Editor has it open | Holds (6.3 manual, command-line reference, same wording) |
| Never pass `-quit` with `-runTests` | Holds (manual: `-quit` ends the Editor before tests finish; test-framework reference: not supported while tests run) |
| `-nographics` cannot bake lighting | Holds |
| "Target switches inside a batch job silently do nothing (6.3 Manual)" | Not confirmed. The page does not say this, and its `-activeBuildProfile` entry describes switching targets in one batch session. The advice itself (fix the target at launch) is consistent with the manual. |
| `Rigidbody.linearVelocity`; `FindObjectsByType<T>(FindObjectsSortMode.None)` | Holds (both documented for 6000.3) |

Risks: (1) each of the 14 SKILL.md files contains a sentence telling the agent to load a missing
sibling skill with `skill_get` through the Scenario MCP server, or to send the user to the install
page: remote content fetched at run time from a commercial service. (2) `HUB_EDITORS` is hard-coded
to `/Applications/Unity/Hub/Editor`; profiling helpers call `xcrun`; nothing was run on Linux or
Windows. (3) The toolkit starts and stops Unity processes by PID, edits `Packages/manifest.json`, and
can add the experimental `com.unity.pipeline` package. (4) The repo root (not the skills) carries a
`SessionStart` hook that runs `pnpm install` and a `PreToolUse` hook; they are contributor tooling
and would fire only if the clone were opened as a Claude Code project and its settings accepted.
(5) No network calls were found in the Python of the four skills read; `live-channels.md` mentions
Unity's `curl | bash` CLI installer and says the CLI sends an anonymous telemetry ping on each run.

### 3.2 scenario-labs: `scenario-unity-world-building` (need a)

What it teaches: lock terrain size and every resolution before content; generate, never hand-edit,
so the scene can be rebuilt; exit gates that are mechanical (door width from agent radius, one
NavMesh Surface per area, roofs not walkable, `PathComplete` into every building); additive scene
streaming judged in a built player; profile the worst viewpoint over about 200 frames. Procedure P4
exports and imports 16-bit RAW heightmaps. Targets ProBuilder 6.1.2, Splines 2.9.0, AI Navigation
2.0.14.

Not covered: georeferenced data, DEM datum, mesh import (glTF, OBJ, FBX), MeshCollider strategy,
floating-point precision far from the origin, wheeled-vehicle NavMesh agents. Its defaults are a
character capsule (0.4 x 1.8 m, step 0.3 m) and an invented island, not a surveyed site and a cart.

| Claim | Result |
|---|---|
| Heightmap resolution must be 2^n + 1 | Holds |
| Detail Resolution Per Patch 16 | Holds (manual: recommended value 16) |
| Changing resolutions or terrain size later resamples or rescales what is on the tile | Holds |
| Async integration budget 2 / 4 / 10 / 50 ms by priority, built player only | Holds (manual adds that the setting has no effect in the Editor) |
| Holding `allowSceneActivation = false` stalls queued unloads | Holds |
| `treeDistance` does nothing for LOD Group trees | Partly: the manual says so for SpeedTree trees; the general claim is the author's measurement |
| `NavMeshModifier.ignoreFromBuild` on door leaves | Concept holds (Mode: Remove Object); the script property name is not on the manual page |

Risk: same toolkit and `skill_get` line as 3.1. `ut_world.py` also runs
`git update-index --skip-worktree` on generated scenes.

### 3.3 scenario-labs: `scenario-unity-rendering-lighting` (need a)

What it teaches: lighting as a measured loop (grey card, fixed exposure, then lights, bake, grade),
per-tier URP assets, shadow distance before shadow resolution, when to use lightmaps or Adaptive
Probe Volumes, GPU Resident Drawer prerequisites, shader warm-up. Much of it is mobile tiers and
look development, which a robotics simulator needs less than the URP asset and shadow facts.

| Claim | Result |
|---|---|
| A shadowmask texel stores up to four lights | Holds |
| GPU Resident Drawer needs BatchRendererGroup Variants = Keep All, SRP Batcher, Forward+; static batching off | Holds (the manual lists static batching off as an optimisation, not a prerequisite; the 6.3 page names Forward+ only, later versions add Deferred+) |
| A spot light uses one shadow map, a point light six | Holds (URP shadows manual; read on the pages for older URP versions, not 17.3) |
| Baking needs a graphics device | Holds |

Risk: as 3.1. Overlaps Unity's own `light-scene` and `urp-postprocessing` skills, which the repo
rule says to prefer.

### 3.4 scenario-labs: `scenario-unity-performance` (need d)

What it teaches: name the bound (CPU main, render thread or GPU) before changing anything; Editor
numbers are for iteration and a development player decides; count allocations in bytes and calls;
draw calls in URP 6.3 are SRP Batcher plus GPU Resident Drawer; attribute every spike with kept
markers. Ships `PerfProbe` and `AllocScope` runtime code and `ut_perf.py` (796 lines, uses macOS
`xctrace` for GPU time).

| Claim | Result |
|---|---|
| Below 256 vertices GPU instancing is inefficient | Holds |
| Resident Drawer draws appear as "Hybrid Batch Group" in the Frame Debugger | Holds |
| Mono for iteration, IL2CPP for release | Consistent with the manual (Mono is the default where both are supported) |

Risk: as 3.1; the GPU path is macOS-only.

**Recommendation for row 1.** Vendor the text of these four skills (`SKILL.md` + `references/`) from
commit `65cdc363`, with one marked local patch per file removing the `skill_get` sentence and a note
that the `scripts/` links are not vendored yet. Treat the toolkit as a second step: a person on a Mac
reads it and tries it in a scratch project, and it needs a path patch before Linux or Windows.
`scenario-unity-gameplay` (NavMesh proven by queries, `RaycastCommand` batches) and
`scenario-unity-pipeline-automation` (import rules as code, content tests that gate a build) are the
next two worth reading when the campus import and the LiDAR are built. Take them from
`scenario-labs/skills`, not from `edemaistre/unity-expert-skills`, which has no licence file.

### 3.5 gamedev-skills: `unity-navmesh` (need a)

What it teaches: AI Navigation 2.0 on Unity 6.3: baking is per `NavMeshSurface` component, how to
verify a bake by reading the mesh and a path back, runtime rebuild, `NavMeshLink`, carving obstacles,
and 11 gotchas (agent type mismatch, agent plus Rigidbody, partial paths). 210 lines, no scripts.

| Claim | Result |
|---|---|
| Baking is component-based through `NavMeshSurface` | Holds |
| `OffMeshLink` deprecated in 2.0, replaced by `NavMeshLink` with Transform end points and `activated` | Holds (package "what's new") |
| A bake collects the trees painted on a terrain | Holds (the "since 2.0.16" version was not confirmed) |
| Agents and obstacles are left out of the bake | Holds |

Risk: none found. It says to ask before adding a package.

### 3.6 gamedev-skills: `unity-csharp-scripting` + `references/agent-checks.md` (need c)

What it teaches: MonoBehaviour lifecycle, serialization, `.meta` and GUID discipline, and how to
prove a change without clicking: compile check in batch mode, EditMode and PlayMode test assemblies,
reading NUnit XML rather than exit codes. Ships `scripts/check_unity_project.py` (915 lines, standard
library only; opens files for reading only, no subprocess or network calls found).

| Claim | Result |
|---|---|
| `-runTests` does not support `-quit` | Holds |
| Test asmdef references `UnityEngine.TestRunner`, `UnityEditor.TestRunner` and `nunit.framework.dll`; PlayMode drops the editor one | Holds |
| `-testFilter` takes names or a regular expression | Holds |
| `FindObjectsByType(FindObjectsSortMode.None)` is valid on 6.3 | Holds (its "obsolete from 6.4" note was not checked) |

Risk: low. It mentions Unity's `curl | bash` CLI installer but says to ask the user first.

### 3.7 gamedev-skills: `unity-physics`, `performance-optimization`, glTFast reference

`unity-physics` (223 lines): two physics engines that never interact, `FixedUpdate` rules, layer
matrix, continuous collision modes, concave MeshCollider limits (static or kinematic only), Unity 6
renames. Useful for a cart with colliders on imported meshes. `performance-optimization` (224 lines):
engine-neutral measure-first loop with the Unity profiler entry points.
`unity-build-size/references/gltf-textures.md`: why textures embedded in a `.glb` ship uncompressed
under glTFast and two fixes; checked by its author on Unity 6000.5, not 6.3.

| Claim | Result |
|---|---|
| With `targetFrameRate = -1`, Android and iOS render at 30 fps | Holds |
| `targetFrameRate` is ignored when `vSyncCount` is not 0 | Holds |
| Resident Drawer: Forward+, compute-capable APIs, not OpenGL ES | Holds |

Risk: low. The glTF reference suggests `npx @gltf-transform/cli`, which downloads and runs a package.

**Recommendation for row 3.** Vendor `skills/unity/unity-navmesh`, `skills/unity/unity-csharp-scripting`
(with its reference and checker) and `skills/unity/unity-physics` from commit `38c4a026`; add
`skills/disciplines/performance-optimization` if a second, shorter profiling text is wanted. Keep
both `LICENSE` and `NOTICE` beside them (Apache-2.0 asks for the NOTICE to travel).

### 3.8 tjboudreaux: `tools-unity-navmesh`, `tools-unity-test-framework`, `tools-unity-profiling`

Markdown only, no hooks, no scripts, MIT. Written for a mobile action game stack (VContainer,
UniTask, NSubstitute, Wwise, Sentry, Animancer).

| Skill | Claim | Result |
|---|---|---|
| navmesh | Most code uses `AstarPath`, `Seeker`, `AIPath`, `GraphUpdateObject` | Not Unity: this is the third-party A* Pathfinding Project. Nothing on `NavMeshSurface`, which is the only bake path in AI Navigation 2.0. |
| test-framework | `-testFilter "Category=Critical"` | Fails: categories use `-testCategory`; `-testFilter` matches test names |
| test-framework | Test asmdef with only `nunit.framework.dll` as a precompiled reference | Fails: the manual requires references to `UnityEngine.TestRunner` (and `UnityEditor.TestRunner` for EditMode); `[UnityTest]` would not resolve |
| test-framework | Command line without `-quit` | Holds |
| profiling | `new ProfilerMarker(category, name, ProfilerMarkerDataUnit[])` | Fails: no such constructor; metadata uses `ProfilerMarker<T>` from the Profiling Core package |
| profiling | `ProfilerCounter<T>` | Exists only in `com.unity.profiling.core`; the skill does not say so |
| cinemachine | `using Cinemachine; CinemachineVirtualCamera` | Cinemachine 2 API; the 3.x upgrade guide says 2.x scripts are unlikely to run unchanged |

Risk: wrong code presented as best practice. Licence would allow vendoring; quality does not justify it.

### 3.9 Nice-Wolf-Studio (inside "Claude Unity Game Studio"): five skills read

`unity-ai-navigation`, `unity-testing`, `unity-performance`, `unity-3d-math`, `unity-physics-queries`
were read in full; `unity-procedural-gen` was outlined (noise, tiles, dungeons, seeds, budgets:
invented content, not imported terrain). They are digests of the Unity 6.3 manual with source links.

| Skill | Claim | Result |
|---|---|---|
| ai-navigation | Voxel size 3 per agent radius, tile 256, agents and obstacles excluded from bakes | Holds |
| ai-navigation | Sample code uses `Unity.Sentis` while saying the package is now `com.unity.ai.inference` | Stale by its own text; not checked further |
| testing | `-testFilter`, `-testCategory`, `-runSynchronously`, heartbeat timeout 600 s | Holds |
| testing | PlayMode asmdef references `UnityEditor.TestRunner` | Contradicts the test-framework manual (editor reference is for Edit Mode only) |
| testing | `[RequiresPlayMode]`, sourced from the "Test Framework 2.0" manual | Not confirmed for 6.3: that attribute is documented only in the 2.0 pre-release manual; the 6.3 manual tells the modes apart by assembly references. No warning about `-quit`. |
| performance | "Unity 6 uses IL2CPP by default for most platforms" | Fails for desktop: Mono is the default where both back ends exist |
| performance | `Camera.main` runs a tag search on every call | Fails: the 6.3 reference says the tagged cameras are cached, cost comparable to `GetComponent` |
| 3d-math | "Cross(right, forward) = UP (not down)" | Fails: with Unity's left-hand rule Cross(right, up) is forward, so Cross(right, forward) is down. An error exactly where GIS and ROS axes get converted. |
| physics-queries | Back faces are not hit by default; trigger hits follow a global setting that each query can override | Holds |

`unity-physics-queries` (cast from inside a collider misses it, unsorted `RaycastAll`, buffer sizing,
mask versus layer index, back faces of non-convex mesh colliders) maps directly onto a ray-cast
LiDAR against hollow buildings. Vendor that one skill from `Nice-Wolf-Studio/unity-claude-skills` at
`a149d3e9` (MIT). Leave `unity-3d-math` out unless the Cross line is patched.

Risk in the bundle (`IdoCohen560`): `setup.sh` copies a `.claude` folder with hooks on nine events and
a `CLAUDE.md` into the working directory; a full Unity-MCP server and plugin are included. Risk in
the upstream: a separate `unity-ops` plugin with a `PreToolUse` hook on Bash, Write, Edit and Skill
(logging and advice only, by its own description). Neither is needed to copy one skill folder.

### 3.10 ML-Agents skills (need b)

`npc-ml-agents` (akillness/oh-my-unity3d): a 230-line tutorial: Agent subclass, dense rewards,
matching Behavior Parameters to the observation count, a PPO config, `--resume`, self-play and
curriculum snippets, ONNX hand-off.

| Claim | Result |
|---|---|
| "Python 3.9-3.11 remains the common training range" | Fails: the ML-Agents 4.0 installation page asks for Python 3.10.12 and Unity 6000.0 or later; IndustryNav pins `>=3.10.1,<3.11` |
| Curriculum with no `completion_criteria` on the first lesson | Fails: only the last lesson may omit it |
| `--resume` with the same run id | Holds |
| `self_play` keys `save_steps`, `team_change`, `swap_steps`, `window` | Holds (same keys in the manual's example) |

Missing for this project: the Python low-level API (`mlagents_envs`), side channels, camera and ray
sensors, `--base-port`, several environments, matching the Python package to the Unity package.
Risk: the pack's `setup-all-skills-prompt.md` addresses AI agents directly and tells them to run the
whole installation without asking for confirmation; its scripts set up hooks for several agents and
its `omc` skill targets `~/.claude/settings.json`. Do not install it.

PoSumo `ml-agents`: project notes for ML-Agents 4.1.0 with local patches. Transferable points: the
communicator API version must be equal on the C# and Python sides; pin torch, setuptools and numpy;
always pass `--base-port` and space concurrent runs by `--num-envs`; an observation count that does
not match the `.onnx` gives silent garbage, not an error; do not use the Editor while a run trains.

| Claim | Result |
|---|---|
| `--base-port` is the first of the ports used by concurrent instances | Holds |
| Changing `--num-envs` changes the result | Holds (manual warns of it) |
| `--initialize-from` resolves by behaviour name | Not confirmed on the manual page |

No licence, so it can be read and its lessons re-derived, never copied.

### 3.11 `Privnoval016/Unity-Skills` `u-test` (need c)

A test-writing discipline: never pin a value a designer can tune, relate outcomes to values read from
the asset, prove each test by breaking the code it covers ("break proof") and by tweaking tuned
values ("tweak proof"). Nothing in it is Unity-version-specific, so no documentation check applies.
The last section depends on that game's private scripts. Risks: no licence; installers symlink skills
and agents into `.claude`; each skill offers to edit its own SKILL.md; `u-cli` relies on a
`SessionStart` hook in the consuming project; `vendor/unity/` re-hosts Unity's skills.

## 4. Notes on method and limits

- Unity's versioned manual and scripting reference now live on `docs.unity.com`
  (`/en-us/engine/6000.3/...`). `docs.unity3d.com/6000.3/Documentation/...` redirects there and the
  fetch tool refuses cross-host redirects, so those checks were made on `docs.unity.com`. Package
  manuals (`docs.unity3d.com/Packages/...`) were read where they are.
- The GitHub API was not available in this session, so star counts and "archived" flags were not
  checked. Licences come from the LICENSE files in each clone.
- SKILL.md files named in section 3 were read in full. Scripts were searched for network, process and
  file-changing calls, not read line by line, and never run.
- Only the MCP Market page for `vrc-worlds` was fetched. The other two MCP Market names were traced
  to their source repos through other directories.
- The App UI finding rests on Unity's package documentation; the package itself was not downloaded.
- Two CLAUDE.md files inside clones (`scenario-labs`, `oh-my-unity3d`) were loaded into this session
  automatically when files beside them were read. They and the agent-directed install prompt in
  `oh-my-unity3d` were treated as data and not acted on.
- Side observation, outside the brief: Unity's own skills (`Unity-Technologies/skills`, commit
  `47a7723c`) are under the Unity Companion License, which is not MIT or Apache-2.0. Under the
  VENDORED.md rule they are a plugin to install, not files to copy into the public repo, unless the
  team records an exception.
