"""Putting approved entries into the public decision log. No AI here, and nothing a person hasn't merged."""
from __future__ import annotations

import re
from pathlib import Path

from .guard import private_details
from .write import END, NO_REASON, START

NUMBER = re.compile(r"^## D-(\d+)\b", re.MULTILINE)


class NotSafe(RuntimeError):
    pass


def headings(log: str) -> str:
    return "\n".join(re.findall(r"^## (D-\d+.*)$", log, re.MULTILINE))


def publish(private: Path, repo: Path, config: dict) -> str | None:
    """Add every approved draft to the log. Returns the pull request text, or None if there's nothing to do."""
    drafts = sorted((private / "drafts").glob("*.md"), key=lambda p: int(p.stem))
    if not drafts:
        return None
    texts = {d: d.read_text(encoding="utf-8") for d in drafts}
    entries = {d: public_part(d, t) for d, t in texts.items()}  # check all of them before changing anything

    log_path = repo / config["decision_log"]
    log = log_path.read_text(encoding="utf-8").rstrip()
    done = private / "published"
    done.mkdir(exist_ok=True)
    used = [int(n) for source in [log, *(p.read_text(encoding="utf-8") for p in done.glob("*.md"))] for n in NUMBER.findall(source)]
    number = max(used, default=0)

    added, no_reason, words = [], [], []
    for draft, entry in entries.items():
        number += 1
        numbered = entry.replace("## D-NEXT", f"## D-{number:03d}", 1)
        log += f"\n\n{numbered}"
        added.append(numbered.splitlines()[0].removeprefix("## "))
        if NO_REASON in " ".join(entry.split()):
            no_reason.append(f"D-{number:03d}")
        words += re.findall(r"^- (.+)$", texts[draft].split(END, 1)[1], re.MULTILINE)
        (done / draft.name).write_text(texts[draft].replace("## D-NEXT", f"## D-{number:03d}", 1), encoding="utf-8")
        draft.unlink()
    log_path.write_text(log + "\n", encoding="utf-8")

    body = ["The team decided this and a person approved the wording. It adds to the decision log:", ""]
    body += [f"- {title}" for title in added]
    if no_reason:
        body += ["", f"No reason is written down yet for {', '.join(no_reason)}. If you know why, please add it here."]
    stale = maybe_out_of_date(repo, [w for w in words if w != "none"], config)
    if stale:
        body += ["", "These lines mention something this may have changed. Worth a look:", "", *stale]
    return "\n".join(body) + "\n"


def public_part(draft: Path, text: str) -> str:
    if text.count(START) != 1 or text.count(END) != 1:
        raise NotSafe(f"{draft.name}: keep the two 'public text' markers so it's clear what gets published.")
    entry = text.split(START)[1].split(END)[0].strip()
    if not entry.startswith("## D-NEXT") or entry.count("## D-NEXT") != 1:
        raise NotSafe(f"{draft.name}: the entry has to start with '## D-NEXT', once.")
    problems = private_details(entry)
    if problems:
        raise NotSafe(f"{draft.name}: the text seems to hold {', '.join(problems)}. Take it out, then try again.")
    return entry


def maybe_out_of_date(repo: Path, words: list[str], config: dict, limit: int = 15) -> list[str]:
    if not words:
        return []
    pattern = re.compile("|".join(rf"(?<!\w){re.escape(w)}(?!\w)" for w in dict.fromkeys(words)), re.IGNORECASE)
    hits = []
    for glob in config.get("documents") or []:
        for path in sorted(repo.glob(glob)):
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if pattern.search(line):
                    hits.append(f"- `{path.relative_to(repo).as_posix()}` line {number}")
    extra = len(hits) - limit
    return hits[:limit] + ([f"- and {extra} more"] if extra > 0 else [])
