"""How much processor time a program has used: for the checks that say what a program costs."""
import os
from pathlib import Path


def cpu(pid: int) -> float:
    """s of processor time so far"""
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
