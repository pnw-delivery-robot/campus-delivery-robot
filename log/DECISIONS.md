# Decisions

## D-001 · 2026-12-01 · Six-wheel rocker-bogie, all six driven
Chose: rocker-bogie, 6 × Pololu 37D 50:1, 150 mm wheels. Extra motor cost spread across teams.
Rejected: double wishbone (Adrian's proposal option B); 4 driven + 2 idlers (not enough thrust on ramps).
Why: online and commercial practice for sidewalk robots; no prior design work to lose.

## D-002 · 2026-12-01 · Differential modelled as a spring coupler on DART
Chose: `rocker_differential.py`, k = 3000 N·m/rad, c = 20.
Rejected: `<mimic>` on DART (refused by the engine), `<mimic>` on Bullet (stalls at bumps), no differential.
Why: see docs/spikes/2026-12-01-rocker-differential.md. Revisit when DART in gz-physics supports mimic.

## D-003 · 2026-12-01 · Stack
ROS 2 Jazzy + Gazebo Harmonic, Ubuntu 24.04 / JetPack 7.2. RF-DETR Nano detector (Apache-2.0).
Public repo, Apache-2.0, under a GitHub org.

## D-004 · 2026-12-01 · Secrets live in Discord, never in git
Private resources channel in the team Discord holds env files and webhooks. `.env.example` in git.
