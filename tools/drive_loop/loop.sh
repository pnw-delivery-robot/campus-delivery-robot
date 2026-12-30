#!/bin/bash
# loop.py in the exam's environment, which the exact cases of simulated drives need. Installs it the first time, as exam/run.sh does
EXAM_PROGRAM=../tools/drive_loop/loop.py exec bash "$(dirname "$0")/../../exam/run.sh" "$@"
