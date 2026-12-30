"""An index of every function in the repository, Python and C#: to search it, and to find copies.

    python tools/quality/functions.py "distance from a point to a segment"      # does it already exist?

Needs nothing installed for Python; C# functions need `lizard` (tools/quality/requirements.txt).
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

try:
    import lizard
except ImportError:
    lizard = None

SHINGLE = 5            # tokens in a row that are compared at a time
TWIN_MIN_TOKENS = 60   # shorter functions look alike by chance, unless they also share a name
COPY_MIN_TOKENS = 20   # with the same name, an identical body this long is a copy
TWIN_SIMILARITY = 0.8

TOKEN = re.compile(
    r"""(?P<skip>\s+|\#[^\n]*|//[^\n]*|/\*.*?\*/)
      |(?P<text>[rbfuRBFU$@]*(?:\"\"\".*?\"\"\"|'''.*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))
      |(?P<number>\d[\w.]*)
      |(?P<name>[^\W\d]\w*)
      |(?P<other>.)""",
    re.VERBOSE | re.DOTALL,
)
WORD = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")
KEYWORDS = frozenset(
    "and as assert await break case catch class continue def del do elif else except finally for foreach from if import in "
    "is lambda new not or out pass raise ref return switch throw try using var while with yield None True False null".split()
)
ON_PURPOSE = re.compile(r"(?:#|//)\s*copy on purpose:\s*\w")       # without a reason it does not count
COMMON_WORDS = frozenset("a an and are at by for from get in is it of on or that the this to with".split())


@dataclass(frozen=True)
class Function:
    file: str
    name: str
    line: int
    end: int
    params: tuple[str, ...]
    summary: str
    tokens: tuple[str, ...] = field(repr=False)
    on_purpose: bool = False           # its line says why it is a copy

    def overlaps(self, other: Function) -> bool:
        return self.file == other.file and self.line <= other.end and other.line <= self.end


def normalise(source: str) -> tuple[str, ...]:
    """Tokens with local names, numbers and texts blanked out: a renamed copy gives the same tokens.
    Called names and attributes are kept, since they say what the code does."""
    raw = [(m.lastgroup, m.group()) for m in TOKEN.finditer(source) if m.lastgroup != "skip"]
    tokens = []
    for i, (kind, text) in enumerate(raw):
        after_dot = i > 0 and raw[i - 1][1] == "."
        called = i + 1 < len(raw) and raw[i + 1][1] == "("
        if kind == "name" and not (text in KEYWORDS or after_dot or called):
            text = "ID"
        elif kind in ("number", "text"):
            text = kind.upper()
        tokens.append(text)
    return tuple(tokens)


def python_functions(file: str, source: str) -> Iterator[Function]:
    lines = source.splitlines(keepends=True)
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = node.body[1:] if ast.get_docstring(node) else node.body
        code = "".join(lines[body[0].lineno - 1 : node.end_lineno]) if body else ""
        args = node.args
        params = tuple(a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs) if a.arg not in ("self", "cls"))
        summary = " ".join((ast.get_docstring(node) or comment_above(lines, node.lineno)).split())
        yield Function(file, node.name, node.lineno, node.end_lineno or node.lineno, params, summary, normalise(code),
                       bool(ON_PURPOSE.search(lines[node.lineno - 1])))


def csharp_functions(file: str, source: str) -> Iterator[Function]:
    if lizard is None:
        return
    lines = source.splitlines(keepends=True)
    for f in lizard.analyze_file.analyze_source_code(file, source).function_list:
        code = "".join(lines[f.start_line - 1 : f.end_line])
        body = code[code.find("{") :] if "{" in code else code[code.find("=>") :]
        name = f.name.rpartition("::")[2]
        yield Function(file, name, f.start_line, f.end_line, tuple(f.parameters), comment_above(lines, f.start_line), normalise(body),
                       bool(ON_PURPOSE.search(lines[f.start_line - 1])))


def comment_above(lines: list[str], line: int) -> str:
    out = []
    for text in reversed(lines[: line - 1]):
        text = text.strip()
        if text.startswith(("//", "#")):
            out.append(re.sub(r"<[^>]+>", "", text.lstrip("/#")).strip())
        elif not text.startswith(("[", "@")):
            break
    return " ".join(reversed(out))


def index(files: Iterable[tuple[str, str]]) -> list[Function]:
    """All functions of (path, source) pairs. A Python file that does not parse is left to the linter."""
    found: list[Function] = []
    for file, source in files:
        if file.endswith(".cs"):
            found.extend(csharp_functions(file, source))
        elif file.endswith(".py"):
            try:
                found.extend(python_functions(file, source))
            except SyntaxError:
                continue
    return found


def twins(functions: list[Function]) -> Iterator[tuple[Function, Function, float]]:
    """Pairs that do the same thing in the same way: near-identical code, or a small helper copied with its name."""
    shingles = {}
    by_shingle: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for i, f in enumerate(functions):
        if len(f.tokens) >= COPY_MIN_TOKENS:
            shingles[i] = {f.tokens[k : k + SHINGLE] for k in range(len(f.tokens) - SHINGLE + 1)}
            for s in shingles[i]:
                by_shingle[s].append(i)
    shared: dict[tuple[int, int], int] = defaultdict(int)
    telling = [0] * len(functions)     # how many of a function's pieces of code say something
    for owners in by_shingle.values():
        if len(owners) > 40:           # says nothing: `self.x = x`, `for i in range(n)`
            continue
        for n, i in enumerate(owners):
            telling[i] += 1
            for j in owners[n + 1 :]:
                shared[i, j] += 1
    for (i, j), count in shared.items():
        a, b = functions[i], functions[j]
        if a.overlaps(b) or a.on_purpose or b.on_purpose or count < 0.5 * min(telling[i], telling[j]):
            continue
        similarity = len(shingles[i] & shingles[j]) / len(shingles[i] | shingles[j])
        long_enough = min(len(a.tokens), len(b.tokens)) >= TWIN_MIN_TOKENS
        if (long_enough and similarity >= TWIN_SIMILARITY) or (a.name == b.name and a.tokens == b.tokens):
            yield a, b, similarity


def words(text: str) -> set[str]:
    found = {w.lower() for w in WORD.findall(text)}
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in found} - COMMON_WORDS


def search(functions: list[Function], query: str, limit: int = 10) -> list[Function]:
    """The functions whose name, arguments and description share the most words with the query. Rare words count more."""
    wanted = words(query)
    texts = [(words(f.name), words(" ".join(f.params)) | words(f.summary) | words(Path(f.file).stem)) for f in functions]
    weight = {w: 1 / (1 + sum(w in name or w in rest for name, rest in texts)) ** 0.5 for w in wanted}
    scored = []
    for f, (name, rest) in zip(functions, texts, strict=True):
        score = sum(weight[w] * (3 if w in name else 1) for w in wanted & (name | rest))
        if score:
            scored.append((-score, len(f.summary), f.file, f.line, f))
    return [f for *_, f in sorted(scored, key=lambda s: s[:4])[:limit]]


def repo_sources(root: Path) -> Iterator[tuple[str, str]]:
    listed = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "*.py", "*.cs"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    for file in listed:
        if not file.startswith((".claude/", "docs/")) and "/planted/" not in file and (root / file).is_file():
            yield file, (root / file).read_text(encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Search the repository's functions before writing a new one.")
    parser.add_argument("query", nargs="+", help="what the function should do, in plain words")
    parser.add_argument("-n", type=int, default=10, help="how many to show")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if lizard is None:
        print("note: C# is left out; pip install -r tools/quality/requirements.txt", file=sys.stderr)
    hits = search(index(repo_sources(root)), " ".join(args.query), args.n)
    for f in hits:
        print(f"{f.file}:{f.line}  {f.name}({', '.join(f.params)})\n    {f.summary[:160] or '(no description)'}")
    if not hits:
        print("nothing found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
