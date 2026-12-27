"""Runs after Claude Code edits a file here (.claude/settings.json) and hands new findings straight back to it.

Says nothing when the edit is clean, when the file is not our Python or C#, or when the tools are not installed: CI runs the
whole check either way.
"""

import json
import sys
from pathlib import Path


def main() -> int:
    edited = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    root = Path(__file__).resolve().parents[2]
    path = Path(edited).resolve()
    if path.suffix not in (".py", ".cs") or not path.is_file() or not path.is_relative_to(root):
        return 0
    try:
        import lizard  # noqa: F401 - only asks whether the tools are installed
        import ruff  # noqa: F401 - the same
    except ImportError:
        return 0
    import check

    file = path.relative_to(root).as_posix()
    if check.NOT_JUDGED.search(file):
        return 0
    found = check.check_edit(file)
    if not found:
        return 0
    print("New in this edit (tools/quality/README.md says what each means):", *found, sep="\n", file=sys.stderr)
    return 2                # Claude Code shows this text to the agent, which can fix it while it still has the file in mind


if __name__ == "__main__":
    sys.exit(main())
