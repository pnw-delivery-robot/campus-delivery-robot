#!/usr/bin/env python3
"""Create GitHub labels, milestones and one issue per research goal from goals/research_goals.yaml.

Idempotent: a goal whose id (e.g. "RG-A1") already appears in an issue title is skipped, open or closed.
Needs the GitHub CLI (`gh`) logged in, or GH_TOKEN set (the workflow uses GITHUB_TOKEN).

    python tools/seed_issues.py --repo pnw-delivery-robot/campus-delivery-robot --dry-run
    python tools/seed_issues.py --repo pnw-delivery-robot/campus-delivery-robot
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

LABELS = {  # name: (colour, description)
    "research-goal": ("5319e7", "Find something out and report it in the issue"),
    "task": ("0e8a16", "Build or change something"),
    "bug": ("d73a4a", "Something is broken"),
    "needs-human": ("fbca04", "A person must decide; agents stop here"),
    "good first issue": ("7057ff", "Small, well-described, good for a new teammate"),
    "team:mechanical": ("c5def5", "Adrian"),
    "team:mechatronics": ("c5def5", "Ian, Hunter"),
    "team:electrical": ("c5def5", "Electrical team"),
    "team:cs": ("c5def5", "Jih, Justin, Andre"),
    "area:cad": ("bfdadc", ""),
    "area:sim": ("bfdadc", ""),
    "area:perception": ("bfdadc", ""),
    "area:routing": ("bfdadc", ""),
    "area:hardware": ("bfdadc", ""),
}

TEAM_LABEL = {"mechanical": "team:mechanical", "mechatronics": "team:mechatronics",
              "electrical": "team:electrical", "cs": "team:cs", "software": "team:cs"}


def gh(*args: str, dry: bool, read: bool = False) -> str:
    cmd = ["gh", *args]
    if dry and not read:
        print("DRY", " ".join(cmd)[:160])
        return ""
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def body_for(g: dict) -> str:
    lines = [f"**Owner:** {g.get('owner', 'unassigned')} · **Team:** {g.get('team', '?')} · "
             f"**Due:** {g.get('due', 'none')}", "", "### Why", str(g.get("why", "")).strip(), "",
             "### Find out"]
    lines += [f"- [ ] {item}" for item in g.get("find", [])]
    lines += ["", "### Done when", str(g.get("done_when", "")).strip()]
    if g.get("sources"):
        lines += ["", "### Starting sources"] + [f"- {s}" for s in g["sources"]]
    lines += ["", "---", f"Seeded from `goals/research_goals.yaml` ({g['id']}). Post findings as comments "
              "with a source for every number; close the issue when *Done when* is met."]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--file", default=str(ROOT / "goals/research_goals.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    goals = yaml.safe_load(Path(a.file).read_text())["goals"]
    dry = a.dry_run

    for name, (colour, desc) in LABELS.items():
        gh("label", "create", name, "--repo", a.repo, "--color", colour, "--description", desc, "--force", dry=dry)

    existing_ms = {} if dry else {m["title"]: m["number"] for m in json.loads(gh(
        "api", f"repos/{a.repo}/milestones?state=all&per_page=100", dry=dry, read=True))}
    titles = "" if dry else gh("issue", "list", "--repo", a.repo, "--state", "all", "--limit", "500",
                               "--json", "title", "--jq", ".[].title", dry=dry, read=True)

    created = skipped = 0
    for g in goals:
        if f"[{g['id']}]" in titles:
            skipped += 1
            continue
        ms = f"Due {g['due']}" if g.get("due") else None
        if ms and ms not in existing_ms:
            gh("api", f"repos/{a.repo}/milestones", "-f", f"title={ms}", "-f", f"due_on={g['due']}T23:59:00Z",
               dry=dry)
            existing_ms[ms] = -1
        labels = ["research-goal"]
        team = str(g.get("team", "")).lower().split()[0] if g.get("team") else ""
        if team in TEAM_LABEL:
            labels.append(TEAM_LABEL[team])
        args = ["issue", "create", "--repo", a.repo, "--title", f"[{g['id']}] {g['title']}",
                "--body", body_for(g), "--label", ",".join(labels)]
        if ms:
            args += ["--milestone", ms]
        gh(*args, dry=dry)
        created += 1
    print(f"goals: {len(goals)}, created: {created}, skipped (already exist): {skipped}")


if __name__ == "__main__":
    main()
