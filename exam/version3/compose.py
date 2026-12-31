"""Lays exam version 3 out in a folder of its own and prints where: the frozen files of version 2, and over them the few that version 3 changes.

Version 2 is not touched, and nothing of it is kept twice in the repository. If one of its files is no longer as it was frozen, there is no version 3 either.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAM = HERE.parent
CACHE = Path.home() / ".cache" / "cart-exam"
CHANGED = ("campus.py", "freeze.py")                   # version 2's stay beside them as campus_2.py and freeze_2.py
OURS = (*CHANGED, "PASS_LINE.md", "FROZEN.json", "pairs.py")
TOO = ("causes_after.py", "quick.py")                  # tools that read a run or drive pieces; not frozen in version 2 either


def parts() -> dict[str, Path]:
    """Name in the new folder -> the file it comes from"""
    old = json.loads((EXAM / "FROZEN.json").read_text(encoding="utf-8"))["files"]
    wrong = [name for name, told in old.items() if hashlib.sha256((EXAM / name).read_bytes()).hexdigest() != told]
    if wrong:
        raise SystemExit(f"version 2 is not as it was frozen: {', '.join(wrong)}")
    out = {name: EXAM / name for name in (*old, *TOO)}
    out |= {name.replace(".py", "_2.py"): EXAM / name for name in CHANGED}
    return out | {name: HERE / name for name in OURS if (HERE / name).exists()}


def compose() -> Path:
    found, params = parts(), EXAM.parent / "params" / "cart.yaml"      # trip.py reads the cart's speed from beside the exam
    h = hashlib.sha256(params.read_bytes())
    for name, file in sorted(found.items()):
        h.update(name.encode() + b"\0" + file.read_bytes())
    home = CACHE / f"version3-{h.hexdigest()[:12]}"
    if not home.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        new = Path(tempfile.mkdtemp(dir=CACHE))
        for name, file in [(f"exam/{name}", file) for name, file in found.items()] + [("params/cart.yaml", params)]:
            (new / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(file, new / name)
        new.chmod(0o755)
        try:
            new.rename(home)
        except OSError:                                # somebody else was quicker
            shutil.rmtree(new)
    return home / "exam"


if __name__ == "__main__":
    print(compose())
