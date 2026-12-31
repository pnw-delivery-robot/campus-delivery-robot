#!/usr/bin/env python3
"""Can every program of our ROS packages be loaded with the packages of environment.yml? Needs ROS 2 and the built workspace, no cart and no simulator.

    source install/setup.bash && python tests/ros_programs_import_check.py

Loading is not running: it finds a missing package, nothing else. The unit tests can't find one, because they put pretend ROS packages in its place."""
import sys
from importlib.metadata import distribution

LEAST = {"cart_perception": "safety_monitor", "cart_navigation": "route_feed", "cart_base": "wheels", "cart_sensors": "imu"}       # and one program each that has to be among them


def fault(program):
    """Why this program can't be loaded, or None."""
    try:
        program.load()
    except ImportError as error:
        return f"{program.name}: {error}"
    return None


def main():
    faults, good = [], []
    for package, one in LEAST.items():
        programs = [e for e in distribution(package).entry_points if e.group == "console_scripts"]
        if one not in {e.name for e in programs}:
            faults.append(f"{package} is installed without its program {one}")
        for e in sorted(programs):
            wrong = fault(e)
            (faults if wrong else good).append(wrong or e.name)
    print(f"{len(good)} programs load: {', '.join(good)}", *[f"FAIL {f}" for f in faults], sep="\n")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
