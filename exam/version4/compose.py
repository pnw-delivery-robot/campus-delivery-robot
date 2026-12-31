"""Lays exam version 4 out in a folder of its own and prints where: version 3 as its own compose.py lays it out, and over it the few files that version 4 changes.

Versions 2 and 3 are not touched. If a file of version 2 is no longer as it was frozen, there is no version 4 either.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAM = HERE.parent
spec = importlib.util.spec_from_file_location("compose_3", EXAM / "version3" / "compose.py")
version3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(version3)

parts_3 = version3.parts
OURS = ("sensors.py", "freeze.py", "PASS_LINE.md", "FROZEN.json")


def parts() -> dict[str, Path]:
    """Name in the new folder -> the file it comes from"""
    out = parts_3() | {"sensors_2.py": EXAM / "sensors.py", "freeze_3.py": EXAM / "version3" / "freeze.py"}
    return out | {name: HERE / name for name in OURS if (HERE / name).exists()}


def compose() -> Path:
    version3.parts, version3.CACHE = parts, Path.home() / ".cache" / "cart-exam" / "version4"
    return version3.compose()


if __name__ == "__main__":
    print(compose())
