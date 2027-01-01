"""The attacker's world and cases (exam/attacks). Run: python -m pytest -q exam/tests/test_attacks.py. No trip is driven."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ATTACKS = Path(__file__).resolve().parents[1] / "attacks"


def test_the_world_does_what_it_says():
    """In a process of its own: its modules have the names of version 2's"""
    home = subprocess.run([sys.executable, str(ATTACKS / "compose.py")], capture_output=True, text=True, check=True).stdout.strip()      # stops if a frozen file has changed
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(ATTACKS), str(ATTACKS / "check_world.py")],
                          env={**os.environ, "PYTHONPATH": f"{home}{os.pathsep}{os.environ.get('PYTHONPATH', '')}"}, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-1000:]


def test_the_quick_cases_still_run():
    """Two short ones. Whether the trouble does harm is what a fix changes, so only the drives without it are held here."""
    for name in ("dead brake", "Pi hangs"):
        done = subprocess.run([sys.executable, str(ATTACKS / "near.py"), "--only", name, "--n", "1", "--jobs", "1"], capture_output=True, text=True, check=False)
        assert done.stdout.rstrip().endswith("| 0 of 1 |"), done.stdout + done.stderr[-1000:]
