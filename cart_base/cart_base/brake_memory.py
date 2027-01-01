"""What the last test of the brakes found, kept in a small file: a program that starts again must not forget a brake that does not hold. No ROS. NEVER ON HARDWARE.

Only a passed test makes it good again. No file, half a file, one that can't be read or not written again: then nothing says that the brakes hold, and that counts as
"does not hold". So the first start on a new computer, or with an empty card, needs one passed test before anything drives.
Written by a thread of its own: a slow card must not hold up the pulses that keep relay K8 in. First beside it, then renamed, so a power cut leaves the old file or the new one.
NOT SEEN: brakes that somebody changed or broke since. A file that says "hold" only says that nobody has found a bad one; Start still asks for a fresh test.
"""
from __future__ import annotations

import json
import os
import time
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path


class BrakeMemory:
    def __init__(self, path: str | Path):
        self.path, self.failed = Path(path).expanduser(), ""        # failed: why the last result is not in the file
        self.pool, self.last = ThreadPoolExecutor(1, "brake_memory"), Future()
        self.last.set_result(None)

    def read(self) -> tuple[bool, str]:
        """At the start of the program. -> (a test found a brake that does not hold, words); ("" when the last test passed)"""
        try:
            found = json.loads(self.path.read_text())
            kind, words = found["brakes"], str(found["words"])
            if kind not in ("hold", "dead"):
                raise ValueError(f"it says {kind!r}")
        except FileNotFoundError:
            return False, f"no test has shown yet that the brakes hold: there is no {self.path}"
        except (OSError, ValueError, TypeError, KeyError) as e:
            return False, f"no test shows that the brakes hold: {self.path} can't be read ({type(e).__name__})"
        if kind == "dead":
            return True, f"found before the program started again: {words}"
        self._write(kind, words)                        # the same again: a card that takes nothing would also lose a dead brake
        return False, f"no test shows that the brakes hold: {self.failed}" if self.failed else ""

    def keep(self, bad: str) -> None:
        """A test has ended. bad: which brake does not hold, "" when both do"""
        self.last = self.pool.submit(self._write, "dead" if bad else "hold", bad)

    def wait(self) -> None:
        """Until the file is written: for a program that ends"""
        self.last.result()

    def _write(self, kind: str, words: str) -> None:
        beside = self.path.with_name(self.path.name + ".new")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(beside, "w") as f:
                json.dump({"brakes": kind, "words": words, "at": time.strftime("%Y-%m-%d %H:%M:%S")}, f)
                f.flush()
                os.fsync(f.fileno())
            beside.replace(self.path)
            folder = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(folder)
            finally:
                os.close(folder)
            self.failed = ""
        except OSError as e:
            if kind == "dead":                          # an old "hold" must not outlive it. Without a file the next start asks for a test
                with suppress(OSError):
                    self.path.unlink(missing_ok=True)
            self.failed = f"{self.path} can't be written ({e.strerror or e})"
