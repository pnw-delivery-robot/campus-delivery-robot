"""Once a second: processor time of every program under test and of its busiest thread, memory, heat. Linux only.

    python meter.py ROOT_PID OUT        # run.py starts it. Writes OUT/meter.jsonl
"""
from __future__ import annotations

import contextlib
import functools
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HZ = os.sysconf("SC_CLK_TCK")
PROC = Path("/proc")
OURS = ("python", "python3", "python3.12", "bash", "ros2")                           # say nothing by themselves: the script's name does


def stat(path: Path) -> tuple[int, int]:
    """parent, clock ticks used"""
    q = path.read_text(encoding="utf-8").rsplit(")", 1)[1].split()
    return int(q[1]), int(q[11]) + int(q[12])


def name(pid: int) -> str:
    words = [w for w in (PROC / str(pid) / "cmdline").read_bytes().decode(errors="replace").split("\0") if w]
    short = [Path(w).name for w in words[:3]]
    return next((w for w in short if w not in OURS and not w.startswith("-")), short[0] if short else "?")


def family(root: int) -> dict[int, int]:
    """Every process under `root`, itself too, with its clock ticks"""
    seen = {}
    for p in PROC.iterdir():
        if p.name.isdigit():
            with contextlib.suppress(OSError, IndexError):
                seen[int(p.name)] = stat(p / "stat")
    ours, grew = {root}, True
    while grew:
        more = {pid for pid, (parent, _) in seen.items() if parent in ours} - ours
        ours, grew = ours | more, bool(more)
    return {pid: seen[pid][1] for pid in ours if pid in seen}


def threads(pid: int) -> dict[str, int]:
    out = {}
    with contextlib.suppress(OSError):
        for q in (PROC / str(pid) / "task").iterdir():
            with contextlib.suppress(OSError, IndexError):
                out[q.name] = stat(q / "stat")[1]
    return out


def own_memory(pid: int) -> int:
    """kB of this process, with shared pages split among those who share them"""
    with contextlib.suppress(OSError):
        for line in (PROC / str(pid) / "smaps_rollup").read_text(encoding="utf-8").splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1])
    return 0


@functools.cache
def throttle_files() -> list[Path]:
    """The firmware's own file, without Raspberry Pi's tools. Looked for once: the tree is large"""
    return list(PROC.parent.glob("sys/devices/platform/soc*/**/get_throttled"))


def throttled() -> str | None:
    """The firmware's word, 0x0 when all is well: the low 4 bits are now, bits 16 to 19 are since the board was switched on"""
    for file in throttle_files():
        with contextlib.suppress(OSError):
            return "0x" + file.read_text(encoding="utf-8").strip().removeprefix("0x")
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        return subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, check=True, timeout=2).stdout.strip().split("=")[-1]
    return None


def board() -> dict:
    """What only the Pi can say"""
    out = {}
    with contextlib.suppress(OSError, ValueError):
        out["celsius"] = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text(encoding="utf-8")) / 1000
    with contextlib.suppress(OSError, ValueError):
        out["mhz"] = int(Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq").read_text(encoding="utf-8")) // 1000
    word = throttled()
    if word is not None:
        out["throttled"] = word
    return out


def cores() -> list[tuple[int, int]]:
    """busy and all ticks of each core"""
    out = []
    for line in (PROC / "stat").read_text(encoding="utf-8").splitlines():
        if line.startswith("cpu") and line[3].isdigit():
            q = [int(v) for v in line.split()[1:9]]
            out.append((sum(q) - q[3] - q[4], sum(q)))
    return out


def main() -> None:
    root, out = int(sys.argv[1]), Path(sys.argv[2]) / "meter.jsonl"
    was, was_core, was_at, names, count = {}, cores(), time.monotonic(), {}, 0
    with out.open("w", encoding="utf-8") as f:
        while True:
            time.sleep(1.0)
            now, ours = time.monotonic(), family(root)
            row, seconds, spent = {"t": round(now, 2)}, now - was_at, {}
            is_now = {pid: threads(pid) for pid in ours}
            for pid, each in is_now.items():
                with contextlib.suppress(OSError):
                    names[pid] = name(pid)             # each time: a program just started still has its parent's name
                old = was.get(pid, {})
                used = [(n - old.get(tid, 0)) / HZ / seconds for tid, n in each.items()] if old else []
                if used:
                    a, b = spent.get(names.get(pid, "?"), (0.0, 0.0))
                    spent[names.get(pid, "?")] = (round(a + sum(used), 3), round(max(b, *used), 3))
            row["programs"] = spent
            core = cores()
            row["cores"] = [round((b - a) / max(1, n - m), 2) for (a, m), (b, n) in zip(was_core, core)]
            memory = {k: int(v.split()[0]) for k, v in (q.split(":") for q in (PROC / "meminfo").read_text(encoding="utf-8").splitlines())}
            row["used_mb"], row["swap_mb"] = (memory["MemTotal"] - memory["MemAvailable"]) // 1024, (memory["SwapTotal"] - memory["SwapFree"]) // 1024
            if count % 10 == 0:
                each = {}
                for pid in ours:
                    each[names.get(pid, "?")] = each.get(names.get(pid, "?"), 0) + own_memory(pid)
                row["memory_mb"] = {k: round(v / 1024, 1) for k, v in each.items()}
                row.update(board())
            f.write(json.dumps(row) + "\n")
            f.flush()
            was, was_core, was_at, count = is_now, core, now, count + 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--can-you"]:                  # run.sh asks before it begins: a run without these can never pass
        have = board()
        sys.exit(None if {"celsius", "throttled"} <= have.keys() else f"This board does not say how hot it is or whether it is throttled ({have}). It needs vcgencmd: Raspberry Pi OS has it; on Ubuntu try: sudo apt install libraspberrypi-bin")
    with contextlib.suppress(KeyboardInterrupt):       # run.py ends it this way
        main()
