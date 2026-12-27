"""Start a set of cases, each on a bench of its own under a name that says nothing, and note what no-AI answers.

    python run_cases.py up practice|test RUN_FOLDER [--only name,name] [--ws WORKSPACE]
    python run_cases.py down RUN_FOLDER
RUN_FOLDER/key.json has the truth: whoever is being tested must not see it.
"""
import argparse
import json
import os
import random
import secrets
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench
import cases
import rules


def up(c, ws):
    name = "b" + secrets.token_hex(3)
    s = bench.start(c["scenario"], name, ws)
    row = {"bench": name, "case": c["id"], "ask": c["ask"], "causes": c["causes"], "state": s,
           "first_word": rules.first_word(s["safety"]), "rules": rules.rules(name)}
    (bench.HOME / name / "calls.jsonl").unlink(missing_ok=True)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("up", "down"))
    ap.add_argument("rest", nargs="+")
    ap.add_argument("--only")
    ap.add_argument("--ws", default=os.environ.get("ASK_CART_WS"))
    a = ap.parse_args()
    folder = Path(a.rest[-1])
    key = folder / "key.json"
    rows = json.loads(key.read_text()) if key.exists() else []
    if a.what == "down":
        for r in rows:
            bench.stop(r["bench"])
        return
    todo = [c for c in getattr(cases, a.rest[0].upper()) if not a.only or c["id"] in a.only.split(",")]
    random.shuffle(todo)
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for r in pool.map(lambda c: up(c, a.ws), todo):
            rows.append(r)
            key.write_text(json.dumps(rows, indent=1))
            print(r["bench"], "|", r["ask"])


if __name__ == "__main__":
    main()
