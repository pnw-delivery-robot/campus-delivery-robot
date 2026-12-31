"""No step of the GitHub checks can pass while its check fails: python -m pytest -q tests/ci_no_hidden_failure_test.py

From 27 to 30 December 2026 one case of tests/teleop_mux_check.py failed in nearly every run and nobody saw it: the step was "check | tee file" in a shell without
pipefail, and such a step has the exit code of tee. These are rules about the text of the workflows; what a check itself does with its findings they can't see.
"""
import ast
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((ROOT / ".github/workflows").glob("*.yml"))}
STEPS = [(f"{file}, {job}, step {i}", step, flow) for file, flow in WORKFLOWS.items() for job, j in flow["jobs"].items() for i, step in enumerate(j["steps"], 1)]
RUNS = [(where, step["run"], step.get("shell") or flow.get("defaults", {}).get("run", {}).get("shell", "none")) for where, step, flow in STEPS if "run" in step]
GITHUB = {"bash": "bash --noprofile --norc -eo pipefail {0}", "none": "bash -e {0}"}        # what GitHub makes of the short name, and of no name at all
SWALLOWS = r"\|\|\s*(true|:|echo|exit 0)(?!\w)|;\s*(true|:|exit 0)\s*$|\bset \+e|\bset \+o pipefail"
NOT_ON_GITHUB = {"tools/ask_cart/test_read_only.py": "needs the ros_mcp package, which only the laptop that asks the cart has"}


def exit_code(shell, script, folder):
    (folder / "step.sh").write_text(script)
    return subprocess.run(GITHUB.get(shell, shell).replace("{0}", "step.sh").split(), cwd=folder, capture_output=True, check=False).returncode


@pytest.mark.parametrize("where,run,shell", RUNS, ids=[r[0] for r in RUNS])
def test_a_failing_check_fails_its_step(where, run, shell, tmp_path):
    assert exit_code(shell, "false | tee out.txt\n", tmp_path) and exit_code(shell, "false\ntrue\n", tmp_path), f"{where}: its shell ({shell}) lets a failure through"
    assert not re.search(SWALLOWS, run, re.MULTILINE), f"{where}: throws an exit code away"
    if "\n" in run.strip():       # bash -e goes on after "a && b" when a fails, unless it is the last thing the step does
        assert not re.search(r"^(?!\s*(if|#)).*&&", run, re.MULTILINE), f"{where}: write the two commands on two lines"
    for name in re.findall(r"(?<![&>])&\s*(\w+)=\$!", run):
        assert re.search(rf"^\s*wait \${name}\s*$", run, re.MULTILINE), f"{where}: nobody asks how {name} ended"
    assert len(re.findall(r"(?<![&>\d])&(?![&>\d])", run)) == len(re.findall(r"&\s*\w+=\$!", run)), f"{where}: something runs behind it and nobody waits for it"


def test_the_shell_we_had_did_hide_it(tmp_path):
    assert exit_code("bash -el {0}", "false | tee out.txt\n", tmp_path) == 0


def test_no_job_or_step_is_allowed_to_fail():
    jobs = [(f"{file}, {name}", j) for file, flow in WORKFLOWS.items() for name, j in flow["jobs"].items()]
    assert not [where for where, x in [*jobs, *((w, s) for w, s, _ in STEPS)] if "continue-on-error" in x]


def test_a_test_file_that_skips_itself_without_a_package_is_run_by_name_somewhere():
    """In the step where the package is there. Elsewhere it is one quiet "1 skipped"."""
    listed = subprocess.run(["git", "ls-files", "*test*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    whole = [f for f in listed if not f.startswith(".claude/") and any(
        isinstance(n, (ast.Expr, ast.Assign)) and "importorskip" in ast.unparse(n) for n in ast.parse((ROOT / f).read_text(encoding="utf-8")).body)]
    assert whole, "none found: this check looks in the wrong place"
    everything = "\n".join(run for _, run, _ in RUNS)
    assert not [f for f in whole if f not in NOT_ON_GITHUB and Path(f).name not in everything]
