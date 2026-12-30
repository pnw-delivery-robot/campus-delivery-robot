"""Where did somebody stand still with the receiver? For measuring the map's offset on campus (docs/gps.md). ROS-free.

    python3 -m cart_sensors.gps_stands walk.nmea

In: a recording of the receiver's bytes. Out: a line for each time that the antenna stood for 20 s with a fixed place: when (UTC), for how long, where on
the campus map on average (m, without any measured offset), and how far the single fixes lay from that (m, one standard deviation).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from statistics import fmean, pstdev

from cart_sensors.gps_fix import Fix, Receiver
from cart_sensors.gps_replay import Replay

STILL = 0.15                                           # m from the stand's middle: more is walking
LONG = 20.0                                            # s


def stands(path: str, corrections_in: str = "nad83") -> list[tuple[float, float, float, float, float]]:
    """-> (UTC in s of the day, seconds, x, y, spread) of each stand"""
    receiver, out = Receiver(corrections_in), []
    here: list[Fix] = []

    def close() -> None:
        if here and here[-1].raw.clock - here[0].raw.clock >= LONG:
            x, y = [f.x for f in here], [f.y for f in here]
            out.append((here[0].raw.clock, here[-1].raw.clock - here[0].raw.clock, fmean(x), fmean(y), math.hypot(pstdev(x), pstdev(y))))

    for when, data in Replay(path).parts:
        for f in receiver.hear(data, when, 0.0):
            if f.raw.quality != 4:
                continue
            if here and math.hypot(fmean(q.x for q in here[-50:]) - f.x, fmean(q.y for q in here[-50:]) - f.y) > STILL:
                close()
                here.clear()
            here.append(f)
    close()
    return out


def main() -> None:
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).is_file():
        sys.exit("python3 -m cart_sensors.gps_stands RECORDING [nad83|itrf]")
    found = stands(*sys.argv[1:])
    print("\n".join(f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d} UTC, {s:4.0f} s: east {x:9.3f}, north {y:9.3f}, spread {d:.3f} m" for t, s, x, y, d in found)
          or "nobody stood still for 20 s with a fixed place")


if __name__ == "__main__":
    main()
