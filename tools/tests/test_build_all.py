"""The campus build runs its programs side by side. A failure must still end it, with that program's exit code, and nothing may start too early."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unity_look"))
import build_all  # noqa: E402 - found through the path above


@pytest.fixture
def runner():
    r = build_all.Runner(4)
    yield r
    r.close()


def python(code):
    return [sys.executable, "-c", code]


def test_a_failure_stops_the_others_and_gives_its_own_exit_code(runner, tmp_path, capsys):
    began = time.time()
    slow = runner.start(python(f"import time; time.sleep(30); open({str(tmp_path / 'late')!r}, 'w')"), "slow")
    bad = runner.start(python("import sys, time; time.sleep(.3); print('what went wrong'); sys.exit(7)"), "bad")
    with pytest.raises(build_all.Failed) as e:
        runner.wait(slow, bad)
    assert e.value.args == (7,) and time.time() - began < 10
    with pytest.raises(build_all.Failed):              # what was stopped or never started does not count as done
        runner.wait(slow)
    with pytest.raises(build_all.Failed):
        runner.wait(runner.start(python("pass"), "after"))
    said = capsys.readouterr().out
    assert "what went wrong\n[build_all] FAILED: bad (exit 7)" in said and "ok:" not in said and not (tmp_path / "late").exists()


NEEDS = {"campus generator": set(), "truth layer": {"campus generator"}, "ground layer": {"truth layer"}, "buildings layer": {"truth layer"}, "props layer": {"truth layer"},
         "landmarks layer": {"buildings layer", "props layer"}, "campus life data": {"buildings layer", "landmarks layer"}}


def pretend(monkeypatch, slowest="", fails=""):
    """The build with programs that only say when they began and ended. Every check needs every file."""
    begun, ended = [], []

    def run(*step):
        what = step[-1]
        missing = NEEDS.get(what, set(NEEDS)) - set(ended)
        assert not missing, f"{what} began before {missing} ended"
        begun.append(what)
        time.sleep(.15 if what == slowest else 0)
        if what == fails:
            raise build_all.Failed(9)
        ended.append(what)

    monkeypatch.setattr(build_all.Runner, "_run", run)
    monkeypatch.setattr(build_all, "share_layout", lambda work: None)
    return begun


@pytest.mark.parametrize("slowest", NEEDS)
def test_every_program_waits_for_the_files_it_reads(monkeypatch, tmp_path, slowest):
    begun = pretend(monkeypatch, slowest)
    monkeypatch.setattr(sys, "argv", ["build_all.py", "--out", str(tmp_path), "--work", str(tmp_path)])
    build_all.main()
    assert len(begun) == 12 and set(NEEDS) <= set(begun)


@pytest.mark.parametrize("fails", [*NEEDS, "truth layer check", "landmarks layer check"])
def test_a_failed_program_is_a_failed_build(monkeypatch, tmp_path, fails):
    pretend(monkeypatch, fails=fails)
    monkeypatch.setattr(sys, "argv", ["build_all.py", "--out", str(tmp_path), "--work", str(tmp_path)])
    with pytest.raises(SystemExit) as e:
        build_all.main()
    assert e.value.code == 9
