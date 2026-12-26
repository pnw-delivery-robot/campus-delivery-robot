#!/usr/bin/env python3
"""Bring a clone of the public wiki up to date with docs/wiki/, without losing an edit made by hand on the wiki.

    python tools/wiki_sync.py --wiki <clone of the wiki>

Only the wiki's files on disk change; `.github/workflows/wiki-sync.yml` commits and pushes them. A page may be
replaced or removed only when its text on the wiki is a text docs/wiki/ had at some commit: then it is an old copy.
Any other text was typed on the wiki itself, and a copied page that is missing was deleted or renamed there. In that case nothing at all is written, the differences are printed
and the exit code is 1. Pages that never were in docs/wiki/ are left alone. Needs the repository's full history.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/wiki"
GONE = "0" * 40                  # the blob id git gives a deleted file


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def past_texts(repo: Path) -> dict[str, set[str]]:
    """For each page that is or was in docs/wiki/: the git blob ids of every text it had, and GONE if it was deleted."""
    texts: dict[str, set[str]] = {}
    log = git("log", "--full-history", "-m", "--format=", "--raw", "--no-abbrev", "--no-renames", "HEAD", "--", SOURCE,
              cwd=repo)
    for line in log.splitlines():
        fields, path = line.split("\t", 1)
        blob = fields.split()[3]
        page = texts.setdefault(Path(path).relative_to(SOURCE).as_posix(), set())
        page.add(blob)
    return texts


def plan(repo: Path, wiki: Path) -> tuple[list[str], list[str], list[str]]:
    """(pages to write, pages to remove, pages edited by hand on the wiki)."""
    write, remove, by_hand = [], [], []
    for page, texts in sorted(past_texts(repo).items()):
        source, published = repo / SOURCE / page, wiki / page
        if not published.exists():
            deleted_on_wiki = GONE not in texts and git("log", "--format=%h", "--", page, cwd=wiki)
            if source.exists():
                (by_hand if deleted_on_wiki else write).append(page)
        elif source.exists() and source.read_bytes() == published.read_bytes():
            continue
        elif git("hash-object", "--no-filters", str(published.resolve()), cwd=repo).strip() not in texts:
            by_hand.append(page)
        else:
            (write if source.exists() else remove).append(page)
    return write, remove, by_hand


def show_edit(repo: Path, wiki: Path, page: str) -> None:
    source = repo / SOURCE / page
    old, new = (str(p) if p.exists() else "/dev/null" for p in (source, (wiki / page).resolve()))
    diff = subprocess.run(["git", "diff", "--no-index", "--", old, new], cwd=repo, capture_output=True, text=True)
    print(f"\n{page}: from {SOURCE}/ to the wiki\n{diff.stdout}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wiki", type=Path, required=True, help="a clone of the wiki's git repository")
    ap.add_argument("--repo", type=Path, default=ROOT, help="this repository, with its full history")
    a = ap.parse_args()
    if git("rev-parse", "--is-shallow-repository", cwd=a.repo).strip() == "true":
        sys.exit("this clone has no full history, so old copies can't be told from edits by hand: git fetch --unshallow")

    write, remove, by_hand = plan(a.repo, a.wiki)
    if by_hand:
        for page in by_hand:
            show_edit(a.repo, a.wiki, page)
        print(f"Edited by hand on the wiki: {', '.join(by_hand)}. Nothing was written. To keep an edit, put it in {SOURCE}/ "
              "with a pull request. To drop it, revert it in the page's history on the wiki. Then run this again.")
        return 1
    for page in write:
        (a.wiki / page).parent.mkdir(parents=True, exist_ok=True)
        (a.wiki / page).write_bytes((a.repo / SOURCE / page).read_bytes())
    for page in remove:
        (a.wiki / page).unlink()
    print(f"written: {', '.join(write) or 'none'}; removed: {', '.join(remove) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
