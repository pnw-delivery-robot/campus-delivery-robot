#!/bin/bash
# Drives only the stretch where an earlier trip was lost. See quick.py
EXAM_PROGRAM=quick.py exec bash "$(dirname "$0")/run.sh" "$@"
