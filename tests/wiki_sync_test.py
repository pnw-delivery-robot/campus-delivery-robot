"""tools/wiki_sync.py on a pretend repository and a pretend wiki: python -m pytest -q tests/wiki_sync_test.py"""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/wiki_sync.py"


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True, capture_output=True)


def commit(cwd, folder, pages):
    """Write the pages (None deletes one) and commit."""
    for name, text in pages.items():
        path = cwd / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink() if text is None else path.write_text(text)
    git(cwd, "add", "--all")
    git(cwd, "commit", "-m", "change")


@pytest.fixture
def both(tmp_path):
    """A repository and a wiki that match."""
    repo, wiki = tmp_path / "repo", tmp_path / "wiki"
    for clone, folder in ((repo, "docs/wiki"), (wiki, ".")):
        clone.mkdir()
        git(clone, "init")
        commit(clone, folder, {"Home.md": "home 1\n", "Setup.md": "setup 1\n"})
    return repo, wiki


def sync(repo, wiki):
    run = subprocess.run([sys.executable, SCRIPT, "--repo", repo, "--wiki", wiki], capture_output=True, text=True)
    return run.returncode, run.stdout + run.stderr


def pages(wiki):
    return {p.name: p.read_text() for p in wiki.glob("*.md")}


def test_matching_pages_are_left_alone(both):
    code, _ = sync(*both)
    assert code == 0 and pages(both[1]) == {"Home.md": "home 1\n", "Setup.md": "setup 1\n"}


def test_old_copies_are_updated_even_several_versions_behind(both):
    repo, wiki = both
    commit(repo, "docs/wiki", {"Home.md": "home 2\n", "New.md": "new\n"})
    commit(repo, "docs/wiki", {"Home.md": "home 3\n", "Setup.md": None})
    assert sync(repo, wiki)[0] == 0
    assert pages(wiki) == {"Home.md": "home 3\n", "New.md": "new\n"}


def test_an_edit_on_the_wiki_stops_everything_and_is_shown(both):
    repo, wiki = both
    commit(repo, "docs/wiki", {"Home.md": "home 2\n", "Setup.md": "setup 2\n"})
    commit(wiki, ".", {"Setup.md": "typed on the wiki\n"})
    before = pages(wiki)
    code, said = sync(repo, wiki)
    assert code == 1 and "+typed on the wiki" in said and pages(wiki) == before


def test_a_page_deleted_on_the_wiki_is_not_put_back(both):
    repo, wiki = both
    commit(wiki, ".", {"Setup.md": None})
    code, said = sync(repo, wiki)
    assert code == 1 and "Setup.md" in said and "Setup.md" not in pages(wiki)


def test_a_page_that_only_the_wiki_has_stays(both):
    repo, wiki = both
    commit(repo, "docs/wiki", {"Home.md": "home 2\n"})
    commit(wiki, ".", {"Notes.md": "ours\n"})
    assert sync(repo, wiki)[0] == 0
    assert pages(wiki) == {"Home.md": "home 2\n", "Setup.md": "setup 1\n", "Notes.md": "ours\n"}


def test_a_clone_without_history_is_refused(both, tmp_path):
    repo, wiki = both
    commit(repo, "docs/wiki", {"Home.md": "home 2\n"})
    git(tmp_path, "clone", "--depth", "1", repo.as_uri(), "shallow")
    code, said = sync(tmp_path / "shallow", wiki)
    assert code == 1 and "history" in said and pages(wiki)["Home.md"] == "home 1\n"
