#!/bin/bash
# Drives the attacker's cases with the cart's real programs, in simulation. Takes everything ../run.sh takes. See README.md
set -e
here="$(cd "$(dirname "$0")" && pwd)"
export EXAM_FOLDER; EXAM_FOLDER="$(python3 "$here/compose.py")"
exec bash "$here/../run.sh" --repo "$here/../.." --cases "$here/../cases/attacker_v1.json" --out "$HOME/exam-runs/attacker-v1" "$@"
