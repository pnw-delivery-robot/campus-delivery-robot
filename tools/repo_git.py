"""Ask git a question from a script."""
import subprocess
from pathlib import Path


def git(*args: str, cwd: Path) -> str:
    """What the command prints; raises when git fails."""
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout
