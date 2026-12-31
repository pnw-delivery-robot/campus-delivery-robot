"""Holds exam version 4: version 3 with the files of this folder laid over it; see compose.py.

    EXAM_PROGRAM=freeze.py bash exam/version4/run.sh     # says whether it is still the same
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import freeze_2
import freeze_3  # noqa: F401 - adds version 3's files to the list
from freeze_2 import *  # noqa: F403 - run_exam.py asks this module what it asks version 2's

freeze_2.VERSION = VERSION = 4
freeze_2.EXAM_SEEDS = EXAM_SEEDS = range(8700, 8800)
freeze_2.FILES += ("sensors_2.py", "freeze_3.py")


def write(repo: Path) -> None:                         # copy on purpose: version 3's is frozen and writes to its own folder
    commit = subprocess.run(["git", "log", "-1", "--format=%H", "origin/main"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    told = {"exam_version": VERSION, "seeds": [EXAM_SEEDS.start, EXAM_SEEDS.stop - 1], "code_commit": commit, "versions": freeze_2.versions(),
            "cart": freeze_2.cart(repo), "trips": freeze_2.trips_sum(), "files": freeze_2.files()}
    (repo / "exam" / "version4" / "FROZEN.json").write_text(json.dumps(told, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--write":
        write(Path(sys.argv[2]))
    else:
        print("\n".join(freeze_2.differences()) or "this is the frozen exam, version 4")
