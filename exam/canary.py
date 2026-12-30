"""Says when the computer kept an ordinary program waiting: the drives need a computer that has time for every program under test.

    python exam/canary.py FILE        # writes a line "when seconds-late" (steady clock) for every wait over 0.05 s, until it is stopped
"""
import sys
import time

NAP, WORTH_TELLING = 0.02, 0.05


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        woke = time.monotonic()
        while True:
            time.sleep(NAP)
            now = time.monotonic()
            if now - woke - NAP > WORTH_TELLING:
                f.write(f"{now:.3f} {now - woke - NAP:.3f}\n")
                f.flush()
            woke = now


if __name__ == "__main__":
    main()
