"""Lays the attacker's world out in a folder of its own and prints where: exam version 3, and over it the files of this folder. SIMULATION ONLY.

Nothing frozen is touched. What a file here replaces stays beside it as NAME_3.py and is used by it, so version 3's rules, referee and cart are the same.
"""
from __future__ import annotations

import hashlib
import importlib.util
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHANGED = ("campus.py", "people.py", "sensors.py", "trip.py", "drive.py")


def version_3():
    spec = importlib.util.spec_from_file_location("compose_3", HERE.parent / "version3" / "compose.py")
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


def compose() -> Path:
    three = version_3()
    old, h = three.compose(), hashlib.sha256()
    h.update(old.parent.name.encode())
    for name in CHANGED:
        h.update(name.encode() + b"\0" + (HERE / name).read_bytes())
    home = three.CACHE / f"attacks-{h.hexdigest()[:12]}"
    if not home.exists():
        new = Path(tempfile.mkdtemp(dir=three.CACHE)) / "new"
        shutil.copytree(old.parent, new, ignore=shutil.ignore_patterns("__pycache__"))
        for name in CHANGED:
            (new / "exam" / name).rename(new / "exam" / name.replace(".py", "_3.py"))
            shutil.copy(HERE / name, new / "exam" / name)
        try:
            new.rename(home)
        except OSError:                                # somebody else was quicker
            shutil.rmtree(new)
        new.parent.rmdir()
    return home / "exam"


if __name__ == "__main__":
    print(compose())
