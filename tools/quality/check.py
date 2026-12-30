"""Code checks that only let the numbers go down.

    python tools/quality/check.py                 # my working copy against main: fails on new findings only
    python tools/quality/check.py --report        # every finding there is today, counted
    python tools/quality/check.py --report tools/gen_campus.py       # and listed, for one file or folder

Both sides are measured in the same run with the same tools and rules, so there is no list of old findings to keep up to
date, and nothing can be added to such a list to get past the check. What is measured and why: tools/quality/README.md.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from functools import partial
from pathlib import Path

import functions as fn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import repo_git  # noqa: E402 - found through the path above
SOURCES = ["*.py", "*.cs"]
CONFIG = ["ruff.toml", "pyrightconfig.json"]
NOT_JUDGED = re.compile(r"^(\.claude|docs)/|/planted/")   # vendored skills; dated report scripts; bad on purpose
IS_TEST = re.compile(r"(^|/)(tests?/|test_)")

MAX_COMPLEXITY = 20
MAX_FUNCTION_LINES = 100
MAX_PARAMETERS = 9
MAX_FILE_LINES = 800
GROWTH = 1.10              # what is over a limit already may grow by a tenth in one change
NO_PYTHON = "/no/python"     # types from the packages one computer happens to have give findings nobody else sees

UNITY_CALLS = frozenset(   # methods Unity finds by name
    "Awake Start Update FixedUpdate LateUpdate OnEnable OnDisable OnDestroy OnValidate Reset OnGUI OnDrawGizmos "
    "OnDrawGizmosSelected OnApplicationQuit OnTriggerEnter OnTriggerExit OnTriggerStay OnCollisionEnter OnCollisionExit "
    "OnCollisionStay OnInspectorGUI OnSceneGUI Main".split()
)
COPY_NAME = re.compile(r"[_-](v\d+|new|old|copy|backup|bak|final|fixed|temp|tmp|improved|enhanced|refactored)$", re.IGNORECASE)
UNFINISHED = re.compile(
    r"in a real (implementation|application|system)|(rest|remainder) of (the )?(code|implementation)|implement(ation)? (goes )?here|"
    r"simplified (version|implementation) for|\bas an ai\b|not (yet )?implemented",
    re.IGNORECASE,
)
SUPPRESSION = re.compile(r"#\s*(?:noqa(?::\s*[A-Z]+\d*(?:[ ,]+[A-Z]+\d+)*)?|type:\s*ignore(?:\[[\w, -]+\])?|pyright:\s*ignore(?:\[[\w, -]+\])?)\s*(.*)$")


@dataclass(frozen=True)
class Finding:
    rule: str
    file: str
    line: int
    message: str
    subject: str = ""        # what it is about, when the line may move: a function's name
    size: float = 0          # for limits: how large it is

    def __str__(self) -> str:
        return f"{self.file}:{self.line}  {self.rule}  {self.message}"


# ---- the two sides ---------------------------------------------------------------------------------------------------


git = partial(repo_git.git, cwd=ROOT)


def snapshot_working_copy(target: Path) -> None:
    for file in git("ls-files", "-co", "--exclude-standard", *SOURCES).splitlines():
        if (ROOT / file).is_file():
            (target / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / file, target / file)


def snapshot_commit(commit: str, target: Path) -> None:
    archive = subprocess.run(["git", "archive", commit, "--", *SOURCES], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x"], cwd=target, input=archive, check=True)


def renames(base: str) -> dict[str, str]:
    """New path -> old path, for files that moved since the base."""
    rows = (row.split("\t") for row in git("diff", "--name-status", "--find-renames", base).splitlines())
    return {row[2]: row[1] for row in rows if row[0].startswith("R")}


# ---- what is measured ------------------------------------------------------------------------------------------------


def run_tool(name: str, *args: str, cwd: Path) -> str:
    """The output of an installed tool. Findings make these tools exit with 1; anything above that is a real failure."""
    tool = Path(sys.executable).with_name(name)
    result = subprocess.run([str(tool) if tool.exists() else name, *args], cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode not in (0, 1, 3):         # vulture says 3 when it found something
        raise RuntimeError(f"{name} failed ({result.returncode}): {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def lint(root: Path, what: str = ".") -> Iterator[Finding]:
    for d in json.loads(run_tool("ruff", "check", "--no-cache", "--force-exclude", "--output-format", "json", what, cwd=root)):
        file = Path(d["filename"]).resolve().relative_to(root).as_posix()
        yield Finding(d["code"] or "SYNTAX", file, d["location"]["row"], d["message"])


def types(root: Path) -> Iterator[Finding]:
    for d in json.loads(run_tool("pyright", "--threads", "4", "--pythonpath", NO_PYTHON, "--outputjson", cwd=root))["generalDiagnostics"]:
        if d["severity"] == "error":
            file, rule = Path(d["file"]).resolve().relative_to(root).as_posix(), d.get("rule", "SYNTAX")
            if IS_TEST.search(file) and rule.startswith(("reportOptional", "reportGeneral")):
                continue           # a None in a test fails the test: that is its job
            yield Finding(rule, file, d["range"]["start"]["line"] + 1, d["message"].split("\n")[0])


def dead_python(root: Path) -> Iterator[Finding]:
    out = run_tool("vulture", ".", "--exclude", ".claude,planted", "--ignore-names", "generate_launch_description,__getattr__,test_*",
                   "--ignore-decorators", "@pytest.fixture*", cwd=root)
    for file, line, what in re.findall(r"^(.+?):(\d+): (.+?) \(\d+% confidence\)$", out, re.MULTILINE):
        if re.match(r"unused (function|method|class|property)|unreachable", what):
            yield Finding("DEAD", file, int(line), what)


def dead_csharp(sources: dict[str, str], functions: list[fn.Function]) -> Iterator[Finding]:
    """C# methods whose name is written nowhere else. Unity's own hooks, tests and menu items are called from outside."""
    seen = Counter(w for text in sources.values() for w in re.findall(r"[^\W\d]\w*", text))
    for f in functions:
        if f.file.endswith(".cs") and seen[f.name] == 1 and f.name not in UNITY_CALLS:
            above = sources[f.file].splitlines()[max(0, f.line - 4) : f.line]
            if not any("[" in line or "override" in line for line in above):
                yield Finding("DEAD", f.file, f.line, f"unused method '{f.name}'")


def copies(functions: list[fn.Function]) -> Iterator[Finding]:
    for a, b, similarity in fn.twins(functions):
        for this, other in ((a, b), (b, a)):
            yield Finding("COPY", this.file, this.line, f"'{this.name}' is {similarity:.0%} the same code as '{other.name}' "
                          f"({other.file}:{other.line}): use one", subject=this.name)


def sizes(sources: dict[str, str]) -> Iterator[Finding]:
    if fn.lizard is None:
        raise RuntimeError("lizard is missing")
    for file, text in sources.items():
        lines = text.count("\n")
        if lines > MAX_FILE_LINES:
            yield Finding("LONG-FILE", file, 1, f"{lines} lines (limit {MAX_FILE_LINES}): split it by subject", file, lines)
        for f in fn.lizard.analyze_file.analyze_source_code(file, text).function_list:
            for rule, size, limit, advice in (
                ("COMPLEX", f.cyclomatic_complexity, MAX_COMPLEXITY, "paths through it: name the steps as functions"),
                ("LONG", f.nloc, MAX_FUNCTION_LINES, "lines of code: split it"),
                ("PARAMETERS", f.parameter_count, MAX_PARAMETERS, "parameters: group what belongs together"),
            ):
                if size > limit:
                    yield Finding(rule, file, f.start_line, f"'{f.name}' has {size} {advice} (limit {limit})", f.name, size)


def patterns(sources: dict[str, str]) -> Iterator[Finding]:
    """What generated code tends to leave behind and no linter names."""
    for file, text in sources.items():
        if COPY_NAME.search(Path(file).stem):
            yield Finding("COPY-NAME", file, 1, "a second version beside the first: change the first, git keeps the old one")
        for n, line in enumerate(text.splitlines(), 1):
            if UNFINISHED.search(line) and "UNFINISHED" not in line and "NotImplementedError" not in line:
                yield Finding("UNFINISHED", file, n, "says that the real code is still missing")
            found = SUPPRESSION.search(line) if file.endswith(".py") else None
            if found and not found.group(1).strip(" -#:"):
                yield Finding("SUPPRESSED", file, n, "a check switched off without a reason: write why after it")
        if file.endswith(".cs"):
            for m in re.finditer(r"catch\s*(\([^)]*\))?\s*\{\s*\}", text):
                yield Finding("SWALLOWED", file, text.count("\n", 0, m.start()) + 1, "an empty catch hides the failure")
        elif Path(file).name.startswith("test_"):
            yield from tests_without_checks(file, text)


def tests_without_checks(file: str, text: str) -> Iterator[Finding]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            inside = list(ast.walk(node))
            calls = [ast.unparse(n.func) for n in inside if isinstance(n, ast.Call)]
            if not any(isinstance(n, ast.Assert) for n in inside) and not any(re.search(r"raises|assert|check|fail", c) for c in calls):
                yield Finding("NO-ASSERT", file, node.lineno, f"'{node.name}' checks nothing: it passes whatever the code does")


def measure(root: Path) -> list[Finding]:
    for config in CONFIG:
        shutil.copyfile(ROOT / config, root / config)
    root = root.resolve()
    paths = (p.relative_to(root).as_posix() for pattern in SOURCES for p in sorted(root.rglob(pattern)))
    sources = {p: (root / p).read_text(encoding="utf-8") for p in paths if not NOT_JUDGED.search(p)}
    with ThreadPoolExecutor() as pool:             # the tools are separate programs: run them side by side
        tools = [pool.submit(lambda t=tool: list(t(root))) for tool in (lint, types, dead_python)]
        functions = fn.index(sources.items())
        found = [*copies(functions), *dead_csharp(sources, functions), *sizes(sources), *patterns(sources)]
        for tool in tools:
            found.extend(tool.result())
    return [f for f in found if not NOT_JUDGED.search(f.file)]


# ---- before against after --------------------------------------------------------------------------------------------


def new_findings(before: list[Finding], after: list[Finding], moved: dict[str, str]) -> list[Finding]:
    """What a change adds: per file and rule, only when there are more than before. Something already over a limit counts
    again when it grew by more than a tenth."""
    old, now = defaultdict(list), defaultdict(list)
    for f in before:
        old[f.file, f.rule].append(f)
    for f in after:
        now[moved.get(f.file, f.file), f.rule].append(f)
    added = []
    for key, here in now.items():
        known = Counter(f.subject or f.message for f in old[key])
        fresh = []
        for f in here:
            name = key[0] if f.rule == "LONG-FILE" else f.subject or f.message
            if known[name]:
                known[name] -= 1
                largest = max((o.size for o in old[key] if (o.subject or o.message) == name), default=0)
                if f.size > largest * GROWTH:
                    added.append(replace(f, message=f"{f.message}; it had {largest:g}"))
            else:
                fresh.append(f)
        added.extend(fresh[: max(0, len(here) - len(old[key]))])
    return sorted(added, key=lambda f: (f.file, f.line, f.rule))


def measure_commit(commit: str) -> list[Finding]:
    """A commit never changes, so its findings are kept in build/quality/ until the rules or the tools change."""
    rules = [ROOT / c for c in CONFIG] + sorted(p for p in Path(__file__).parent.iterdir() if p.is_file())
    key = hashlib.sha256(b"".join([commit.encode(), sys.version.encode(), *(p.read_bytes() for p in rules)])).hexdigest()[:16]
    kept = ROOT / "build" / "quality" / f"{key}.json"
    if kept.exists():
        return [Finding(**f) for f in json.loads(kept.read_text())]
    with tempfile.TemporaryDirectory() as folder:
        snapshot_commit(commit, Path(folder))
        found = measure(Path(folder))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps([asdict(f) for f in found]))
    return found


def measure_working_copy() -> list[Finding]:
    with tempfile.TemporaryDirectory() as folder:
        snapshot_working_copy(Path(folder))
        return measure(Path(folder))


def compare(base: str) -> int:
    commit = git("merge-base", base, "HEAD").strip()
    with ProcessPoolExecutor(2) as pool:
        one, two = pool.submit(measure_commit, commit), pool.submit(measure_working_copy)
        before, after = one.result(), two.result()
    added = new_findings(before, after, renames(commit))
    for f in added:
        print(f)
    print(f"\n{len(before)} findings at {base} ({commit[:7]}), {len(after)} now, {len(added)} new.")
    if added:
        print("New ones have to go. If one is wrong, switch it off on its line and write why: `# noqa: RULE - reason`, "
              "for a COPY `# copy on purpose: reason` beside the function's name.")
    return 1 if added else 0


def check_edit(file: str) -> list[Finding]:
    """What the last edits added to one file since the last commit, without the two slow tools (types, dead code)."""
    others = [f for f in fn.index(fn.repo_sources(ROOT)) if f.file != file]

    def measure_file(text: str) -> list[Finding]:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(text, encoding="utf-8")
            shutil.copyfile(ROOT / "ruff.toml", root / "ruff.toml")
            found = list(lint(root, file)) if file.endswith(".py") else []
        source = {file: text}
        found += [*copies(others + fn.index(source.items())), *sizes(source), *patterns(source)]
        return [f for f in found if f.file == file]

    after = measure_file((ROOT / file).read_text(encoding="utf-8"))
    if not after:
        return []
    old = subprocess.run(["git", "show", f"HEAD:{file}"], cwd=ROOT, capture_output=True, text=True, check=False)
    return new_findings(measure_file(old.stdout) if old.returncode == 0 else [], after, {})


def report(under: str | None) -> int:
    found = measure_working_copy()
    if under:
        found = [f for f in found if f.file.startswith(under.rstrip("/"))]
        print(*sorted(found, key=lambda f: (f.file, f.line)), sep="\n")
    for title, counts in (("rule", Counter(f.rule for f in found)), ("file", Counter(f.file for f in found))):
        print(f"\nBy {title}:")
        for name, count in counts.most_common(25):
            print(f"{count:6}  {name}")
    print(f"\n{len(found)} findings.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Code checks that only let the numbers go down.")
    parser.add_argument("--base", default="origin/main", help="what to compare with")
    parser.add_argument("--report", nargs="?", const="", metavar="PATH", help="list what there is today and compare nothing")
    args = parser.parse_args()
    if shutil.which("ruff") is None and not Path(sys.executable).with_name("ruff").exists():
        parser.error("tools are missing: pip install -r tools/quality/requirements.txt")
    return compare(args.base) if args.report is None else report(args.report or None)


if __name__ == "__main__":
    sys.exit(main())
