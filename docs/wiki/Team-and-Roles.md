# Team and roles

| Team | People | Owns | Main repo |
| --- | --- | --- | --- |
| Leads, AI / Perception | Jih, Justin | perception, integration, sim, repo | `perception`, `campus-delivery-robot` |
| AI / Routing | Andre (senior design) | adaptive rerouting, route graph | `rerouting` |
| Mechanical | Adrian | frame, wheel and caster mounts, cargo box. Jih decides on the cart's shape and weight for now | `campus-delivery-robot` (`cad/`, `params/`) |
| Mechatronics / Drivetrain | Ian, Hunter | wheels, axles, motors, motor control | `firmware`, `params/` |
| Electrical | Electrical team | battery, power, wiring | `firmware`, BOM |
| Cybersecurity / Comms | Cyber team | network, remote access, secrets | all (`robotics-security` skill) |

Agents (Claude Code, Opus) do implementation work under the same rules as people: they read the log,
work on a branch, open PRs, and stop at decisions that belong to a person (`needs-human` issues).
