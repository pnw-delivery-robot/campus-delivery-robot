#!/bin/bash
# Drives with the cart's own recorder running. See live.py. Installs ROS 2 the first time, as exam/run.sh does
EXAM_PROGRAM=../tools/drive_loop/live.py exec bash "$(dirname "$0")/../../exam/run.sh" "$@"
