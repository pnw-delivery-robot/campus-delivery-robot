#!/usr/bin/env python3
"""Compare cad/renders/*.png with the versions in a git revision (default HEAD).

    python tools/compare_renders.py [--rev HEAD] [--out cad/tmp/compare]

Writes one side-by-side image per render (left: before, right: now) and prints the share of
pixels that changed. Exit code is always 0: a change is information, the reviewer decides.
"""
import argparse
import io
import subprocess
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]


def old_png(rev: str, rel: str):
    try:
        data = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, check=True, capture_output=True).stdout
        return Image.open(io.BytesIO(data)).convert("RGB")
    except subprocess.CalledProcessError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--out", default=str(ROOT / "cad/tmp/compare"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for png in sorted((ROOT / "cad/renders").glob("*.png")):
        rel = png.relative_to(ROOT).as_posix()
        new = Image.open(png).convert("RGB")
        old = old_png(args.rev, rel)
        if old is None:
            print(f"NEW      {rel}")
            continue
        if old.size != new.size:
            old = old.resize(new.size)
        diff = ImageChops.difference(old, new).convert("L").point(lambda v: 255 if v > 24 else 0)
        changed = sum(diff.histogram()[255:]) / (new.width * new.height)
        side = Image.new("RGB", (new.width * 2, new.height), "white")
        side.paste(old, (0, 0))
        side.paste(new, (new.width, 0))
        side.save(out / png.name)
        print(f"{'CHANGED ' if changed > 0.001 else 'same    '} {rel}  {changed:6.2%} of pixels  -> {out / png.name}")


if __name__ == "__main__":
    main()
