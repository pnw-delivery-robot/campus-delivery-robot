"""unity_bridge: Python side of the Unity campus simulator (ML-Agents). Simulation only.

CampusEnv (env.py) connects to the Unity Editor or a built player, sends spawn and drive commands and returns the
cart's camera picture and pose. run_vision.py drives it with any frame -> (forward, turn) function.
The C# side is unity/com.pnw.campus-sim/Runtime/Bridge/; docs/unity/python-bridge.md explains both.
"""

__version__ = "0.1.0"

__all__ = ["CampusEnv", "Spawn", "StepResult"]


def __getattr__(name):  # keep `import unity_bridge` free of the mlagents_envs import until it is needed
    if name in __all__:
        from . import env

        return getattr(env, name)
    raise AttributeError(name)
