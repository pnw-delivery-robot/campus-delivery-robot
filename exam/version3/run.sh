#!/bin/bash
# Exam version 3 in one command, with everything ../run.sh takes. EXAM_PROGRAM=pairs.py, quick.py, causes_after.py or freeze.py starts that one
set -e
here="$(cd "$(dirname "$0")" && pwd)"
export EXAM_FOLDER; EXAM_FOLDER="$(python3 "$here/compose.py")"
case "${EXAM_PROGRAM:-run_exam.py}" in
    run_exam.py) exec bash "$here/../run.sh" --repo "$here/../.." --out "$HOME/exam-runs/main-v3" "$@" ;;
    quick.py) exec bash "$here/../run.sh" --repo "$here/../.." "$@" ;;
    *) exec bash "$here/../run.sh" "$@" ;;
esac
