"""Does every link and every file path in the pages people read lead somewhere, and is every dated report in the index?

    python tests/docs_links_check.py          # no simulator, no network; exits 1 and lists the places

Read: the pages that describe today, and the skills written here. A path in `backticks` counts when it starts with a
folder of this repository; it may also lead there from the page's own folder. Files a tool builds (git ignores them)
may be named, and so may a file that is gone, when its paragraph says it is at the tag `gazebo-final`. The log, the
decisions, the dated reports and a frozen pass line describe their own day and are not read; `docs/reports/README.md` has to list every report.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATED = ("log/", "docs/reports/", "docs/spikes/", "docs/unity/research/", "docs/survey/",
         "tests/false_stops/PASS_LINE.md")            # frozen by checksum on 30 Dec 2026, so it keeps the names of that day
INDEX = "docs/reports/README.md"
LINK = re.compile(r"\]\(([^)\s]+)\)")
PATH = re.compile(r"`([\w.\-]+/[\w.\-/]*)`")
ELSEWHERE = re.compile(r"^(?:[a-z]+:|#|(?:\.\./)+(?:issues|wiki|pulls)\b)")      # an address, this page, or a tab of GitHub's


def git_files() -> set[str]:
    return set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines())


def built(paths: set[str]) -> set[str]:
    """The ones git ignores, or whose files it ignores: a tool makes them."""
    asked = "\n".join(sorted(p for path in paths for p in (path, f"{path}/", f"{path}/any.json")))
    said = subprocess.run(["git", "check-ignore", "--stdin"], cwd=ROOT, input=asked, capture_output=True, text=True, check=False).stdout
    return {p.removesuffix("/any.json").rstrip("/") for p in said.splitlines()}


def named(page: str, text: str, folders: set[str]) -> list[tuple[int, str, str]]:
    """(line, path from the repository's root, the paragraph) for every link and every path in backticks."""
    found, line = [], 1
    text = re.sub(r"```.*?```", lambda m: "\n" * m[0].count("\n"), text, flags=re.DOTALL)      # code blocks: keep the line count
    for paragraph in re.split(r"(\n\s*\n)", text):
        places = [(m, os.path.normpath(os.path.join(os.path.dirname(page), m[1].split("#")[0])))
                  for m in LINK.finditer(paragraph) if not ELSEWHERE.match(m[1])]
        places += [(m, m[1].rstrip("/")) for m in PATH.finditer(paragraph)
                   if m[1].split("/")[0] in folders and "..." not in m[1] and "YYYY" not in m[1]]
        found += [(line + paragraph.count("\n", 0, m.start()), target, paragraph) for m, target in places]
        line += paragraph.count("\n")
    return found


def is_today(file: str, copied_skills: tuple[str, ...]) -> bool:
    return file.endswith(".md") and (file == INDEX or not file.startswith((*DATED, *copied_skills)))


def dead_paths(files: set[str]) -> list[str]:
    there = files | {str(folder) for f in files for folder in Path(f).parents}
    folders = {f.split("/")[0] for f in files if "/" in f}
    copied_skills = tuple(f"{Path(f).parent}/" for f in files if f.startswith(".claude/skills/") and Path(f).name.startswith("LICENSE"))
    pages = [f for f in sorted(files) if is_today(f, copied_skills)]
    gone = [(page, *place) for page in pages for place in named(page, (ROOT / page).read_text(encoding="utf-8"), folders)
            if not there & {place[1], str(Path(page).parent / place[1])}]
    made = built({path for _, _, path, _ in gone})
    return [f"{page}:{line}  {path} is not in the repository"
            for page, line, path, paragraph in gone if path not in made and "gazebo-final" not in paragraph]


def unlisted_reports(files: set[str]) -> list[str]:
    index = (ROOT / INDEX).read_text(encoding="utf-8")
    reports = sorted({f.split("/")[2] for f in files if f.startswith("docs/reports/") and f.count("/") > 2})
    return [f"{INDEX}  does not list {name}" for name in reports if f"({name}/" not in index]


def main() -> int:
    files = git_files()
    problems = dead_paths(files) + unlisted_reports(files)
    print(*problems, sep="\n")
    print(f"{len(problems)} dead links and reports missing from the index")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
