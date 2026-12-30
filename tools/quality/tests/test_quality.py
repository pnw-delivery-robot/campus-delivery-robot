"""The checks have to find planted bad code, leave good code alone, and count only what a change adds."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import check  # noqa: E402 - after the path
import functions as fn  # noqa: E402 - after the path


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    """The planted files measured as if they were part of the project."""
    root = tmp_path_factory.mktemp("project")
    (root / "tools").mkdir()
    for file in (HERE / "planted").iterdir():
        shutil.copyfile(file, root / "tools" / file.name)
    return check.measure(root)


@pytest.mark.parametrize("name", ["bad_code.py", "BadCode.cs"])
def test_every_planted_problem_is_found(planted, name):
    text = (HERE / "planted" / name).read_text()
    expected = {rule for line in re.findall(r"EXPECT: (.+)", text) for rule in line.split()}
    assert expected - {f.rule for f in planted if f.file == f"tools/{name}"} == set()


def test_good_code_has_no_findings(planted):
    assert [str(f) for f in planted if f.file == "tools/good_code.py"] == []


def finding(message="x", rule="F401", file="a.py", **more):
    return check.Finding(rule, file, 1, message, **more)


def test_old_findings_pass_and_one_more_fails():
    old = [finding("os unused"), finding("re unused")]
    assert check.new_findings(old, old, {}) == []
    assert [f.message for f in check.new_findings(old, [*old, finding("math unused")], {})] == ["math unused"]


def test_fixing_one_file_does_not_pay_for_another():
    assert check.new_findings([finding(file="a.py")], [finding(file="b.py")], {}) == [finding(file="b.py")]


def test_a_moved_file_keeps_its_old_findings():
    assert check.new_findings([finding(file="old.py")], [finding(file="new.py")], {"new.py": "old.py"}) == []


@pytest.mark.parametrize(("lines", "fails"), [(310, False), (400, True), (200, False)])
def test_a_function_over_the_limit_may_not_keep_growing(lines, fails):
    before = finding("long", "LONG", subject="build", size=300)
    after = finding("longer", "LONG", subject="build", size=lines)
    assert bool(check.new_findings([before], [after], {})) is fails


@pytest.mark.parametrize("change", ["x = data[0]", "y = total(rows) + 2"])
def test_a_different_body_is_not_a_copy(change):
    body = "\n".join(f"    v{i} = step{i}(v{i - 1})" for i in range(1, 25))
    a = f"def first(v0):\n{body}\n"
    b = "def second(rows):\n    " + change + "\n" + "\n".join(f"    w{i} = other{i}(w{i})" for i in range(25)) + "\n"
    assert list(fn.twins(fn.index([("a.py", a), ("b.py", b)]))) == []


def facade(marker=""):
    """Two times the same long function, in a project where most of its code is so common that it says nothing."""
    common = "\n".join(f"    parts.append(kit.box{i}(x, y, z))" for i in range(12))
    special = "\n".join(f"    special{i}(top, {i})" for i in range(4))
    twin = f"def facade(kit, top):{marker}\n{common}\n{special}\n    return parts\n"
    others = [(f"o{k}.py", f"def part{k}(kit):\n{common}\n    return only{k}(parts)\n") for k in range(45)]
    return [(a.file, b.file) for a, b, _ in fn.twins(fn.index([("a.py", twin), ("b.py", twin), *others])) if {a.name, b.name} == {"facade"}]


def test_an_exact_copy_made_of_common_code_is_found():
    assert facade() == [("a.py", "b.py")]


@pytest.mark.parametrize(("marker", "found"), [("  # copy on purpose: this check judges the tool with its own code", False), ("  # copy on purpose:", True)])
def test_a_copy_on_purpose_needs_a_reason(marker, found):
    assert bool(facade(marker)) is found


def test_search_finds_a_function_by_what_it_does():
    source = 'def pip(x, y, ring):\n    """True when a point lies inside a polygon."""\n    return x\n\n\ndef load(path):\n    return path\n'
    assert [f.name for f in fn.search(fn.index([("a.py", source)]), "is a point inside the polygon")] == ["pip"]


def test_a_test_without_a_check_is_found():
    empty, real = "def test_a():\n    run()\n", "def test_b():\n    assert run() == 1\n"
    assert [f.message.split("'")[1] for f in check.patterns({"test_x.py": empty + real})] == ["test_a"]


def test_the_edit_hook_reports_a_planted_edit():
    """End to end: what Claude Code sends after an edit, on a file that git does not know yet."""
    file = check.ROOT / "tools" / "quality_hook_probe.py"
    ask = [sys.executable, str(HERE.parent / "after_edit.py")]
    try:
        for text, code in (("import os\n", 2), ("SPEED = 0.85\n", 0)):
            file.write_text(text)
            message = json.dumps({"tool_input": {"file_path": str(file)}})
            result = subprocess.run(ask, input=message, capture_output=True, text=True, check=False)
            assert (result.returncode, "F401" in result.stderr) == (code, code == 2)
    finally:
        file.unlink()
