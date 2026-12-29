"""Fixes the exam before it is run, and says whether it is still the same one.

    python exam/freeze.py            # check: every file of the exam against FROZEN.json
    python exam/freeze.py --write    # freeze; only before a run, and under a new exam version

FROZEN.json holds a checksum of every file that can change a result, of the trips the exam seeds give, and which code the first run tested with which software.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from stack import fingerprint, versions
from trips import drawn

HERE = Path(__file__).parent
FROZEN = HERE / "FROZEN.json"
VERSION = 1
EXAM_SEEDS = range(7000, 7100)
# what is frozen; the tests, the readme, the case format and the tools that made the .npz files are not
FILES = ("*.c", "*.npz", "PASS_LINE.md", "guesses.yaml", "stack.launch.py", "cases/forced_v1.json",
         *(f"{name}.py" for name in "body campus canary cart_node causes drive freeze gps people rays referee report run_exam sensors stack trip trips".split()))


def checksum(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def files() -> dict[str, str]:
    return {str(f.relative_to(HERE)): checksum(f.read_bytes()) for pattern in FILES for f in sorted(HERE.glob(pattern))}


def trips_sum() -> str:
    return checksum(json.dumps(drawn(EXAM_SEEDS), sort_keys=True).encode())


def cart(repo: Path) -> str:
    return checksum((repo / "params" / "cart.yaml").read_bytes())


def differences() -> list[str]:
    """What is not as it was frozen; empty: the frozen exam. The checkout under test may differ, that is what is tested."""
    if not FROZEN.exists():
        return ["not frozen yet"]
    old, now = json.loads(FROZEN.read_text(encoding="utf-8")), files()
    out = [f"{name} differs" for name in sorted(old["files"].keys() | now.keys()) if old["files"].get(name) != now.get(name)]
    out += [f"{name} is {now} here, {old['versions'].get(name)} in the first run" for name, now in versions().items() if old["versions"].get(name) != now]
    return out + ([] if old["trips"] == trips_sum() else ["the seeds give other trips (another numpy?)"])


def same_cart(repo: Path) -> bool:
    """Whether params/cart.yaml is the one of the first run. Another cart may be tested, and the result says that it is another one."""
    return FROZEN.exists() and json.loads(FROZEN.read_text(encoding="utf-8"))["cart"] == cart(repo)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--write", action="store_true")
    if a.parse_args().write:
        repo = HERE.parent
        commit = subprocess.run(["git", "log", "-1", "--format=%H", "origin/main"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
        FROZEN.write_text(json.dumps({"exam_version": VERSION, "seeds": [EXAM_SEEDS.start, EXAM_SEEDS.stop - 1], "code_commit": commit,
                                      "code_fingerprint": fingerprint(repo), "versions": versions(), "cart": cart(repo), "trips": trips_sum(), "files": files()}, indent=1) + "\n", encoding="utf-8")
    print("\n".join(differences()) or "this is the frozen exam")


if __name__ == "__main__":
    main()
