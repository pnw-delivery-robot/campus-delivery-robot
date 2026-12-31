# Starting a round

## Claude Duet as the orchestrator

What Anthropic's help page says (read 24 Dec 2026,
[Get started with Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)):

- Duet works on its own computer in the cloud and keeps going when the app is closed.
- It can start Claude Code sessions. It is designed to ask before it messages a session, unless you choose "always allow".
- It cannot see files on your computer, except files you attach or folders you allow in the Mac app.
- It shares your plan's usage limits, and larger jobs use more of them.

So Duet plans, starts and checks; **Claude Code cloud sessions on the GitHub repo do the CAD**. Each agent is one session
with one brief. They share work only through GitHub, so nothing that exists only on the Mac reaches them.

The help page does not say how many sessions Duet can run at once, or whether it can pick a session's model. The kickoff
message makes it find out first. If it cannot run several, one Claude Code session is the lead and runs the others as
its own subagents; the steps, briefs and gates stay the same.

### Once, before the first round (the person)

1. This skill is on GitHub: merged to `main`, or on a pushed branch named in the message below.
2. Claude Code on the web can open `pnw-delivery-robot/campus-delivery-robot`.
3. In Claude: Settings > General > Change Claude's access: Duet may work with Claude Code sessions.
4. In Duet's settings the model is Opus, not Fable.

### The message to send Duet

An example: the round of 24 Dec 2026, which is done. That bracket for the camera is not needed any more.

```text
You are the orchestrator of a CAD round for our campus delivery cart.
Repo: github.com/pnw-delivery-robot/campus-delivery-robot, branch main.
The playbook is .claude/skills/cad-orchestrator/SKILL.md. Read it and its references folder through a Claude Code session
on that repo, and follow it exactly.

Round: sensor-mounts. Design the brackets that hold the sensors we already chose: the RPLIDAR C1 riser, the OAK-D Lite
camera bracket, the two VL53L1X curb-sensor brackets and the Unitree L2 bracket. They bolt to the 2020 aluminium frame,
keep each sensor exactly where params/cart.yaml puts it, and are 3D printed in ASA unless the numbers say otherwise.

Before you start, tell me: can you run several Claude Code sessions at the same time, how many, and can you choose their
model? If not, run one lead session and let it use subagents.

You do not model anything yourself. Start one Claude Code session per agent, each with a filled-in brief from
references/briefs.md. Use Opus for design and checking, Sonnet for research, never Fable. At most 4 part agents at once.

You may create and push branches that start with cad/sensor-mounts and open one draft pull request. Never push to main,
never merge, never spend money, never contact anyone.

We are making a first version. Do not wait for anyone's approval before step 9: check gates 1 to 3 against their lists and
go on. If something is not chosen (the 2020 rail is not), pick a real product with a maker's drawing, mark it provisional
and say why. Never buy anything, and never call a failed safety check a pass.

The round ends at step 9 with a CAD file (STEP) our team can open and work in, and one page in plain words: what it is, what
is proven, what is not, and what you picked for us. I am not an engineer. The team reviews by changing the file; their
changes then go back into the code. Put nothing from my mail, calendar or chats in the repo.

First message back: the plan for the round, then start.
```

For another round, change the "Round:" paragraph and the branch name. Section 6 of the playbook says what can start.

## Any Claude Code session as the orchestrator

Say "run a CAD round for <thing>" in a session on the repo. The session is the orchestrator, its subagents are the
swarm. Give part agents separate worktrees.

## Picking up a round someone else started

Read `docs/reports/<date>-cad-<round>/round.yaml` on the branch `cad/<round>`, check each package's branch against its
`state`, re-run the checks of everything marked "accepted", and go on from `step`.
