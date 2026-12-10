"""CampusEnv: see through the simulated cart's camera in Unity and drive it, through Unity ML-Agents.

    from unity_bridge.env import CampusEnv, Spawn
    with CampusEnv() as env:                 # file_name=None: the Unity Editor, press Play after this line
        r = env.reset()                      # or env.reset(spawn=Spawn(x=-60.0, z=-140.0, yaw_deg=180.0))
        while not r.done:
            r = env.step(forward=0.5, turn=0.0)   # m/s, rad/s (turn: left positive, as ROS)
            r.rgb                            # (H, W, 3) uint8, the cart's forward camera
            r.vector                         # east m, north m, heading rad (0 east, left positive), speed m/s

One step() is one ML-Agents decision: Unity runs DecisionPeriod physics steps (5 x 0.02 s = 0.1 s by default)
with the action, then sends the next picture. Everything here is simulation only.

The transport is ML-Agents' own (mlagents_envs.environment.UnityEnvironment): gRPC on localhost, Python is the
server, Unity connects to it. Port 5004 for the Editor (file_name=None), 5005 + worker_id for a built player.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Callable, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
from mlagents_envs.base_env import ActionTuple
from mlagents_envs.side_channel.engine_configuration_channel import EngineConfigurationChannel
from mlagents_envs.side_channel.environment_parameters_channel import EnvironmentParametersChannel

from . import contract
from .observations import observation_indices, visual_to_rgb
from .side_channel import CampusSideChannel, SpawnAck

log = logging.getLogger(__name__)

NAN = float("nan")


def unity_yaw_from_heading(heading_rad: float) -> float:
    """Campus heading (radians, 0 = east, counter-clockwise: ROS and the route tools) to Unity yaw in degrees
    (0 = north, clockwise). The same formula as CampusFrame.YawToUnityDegrees in Runtime/Campus/CampusManifest.cs."""
    return (90.0 - math.degrees(heading_rad)) % 360.0


def heading_from_unity_yaw(yaw_deg: float) -> float:
    """Unity yaw in degrees to campus heading in radians, in (-pi, pi]."""
    h = math.radians(90.0 - yaw_deg)
    return math.atan2(math.sin(h), math.cos(h))


@dataclass(frozen=True)
class Spawn:
    """Where to put the cart at reset, in Unity world coordinates (metres; X east, Z north, Y up).

    yaw_deg is Unity's yaw (0 faces north, 90 east). None for yaw_deg keeps the scene's start heading;
    None for y lets Unity put the cart on the ground below (x, z) (CartAgent.cs, TryGroundHeight).
    """

    x: float
    z: float
    yaw_deg: Optional[float] = None
    y: Optional[float] = None

    @classmethod
    def from_campus(cls, east: float, north: float, heading_rad: Optional[float] = None,
                    up: Optional[float] = None) -> "Spawn":
        """From campus coordinates (east, north, heading in radians counter-clockwise from east)."""
        yaw = None if heading_rad is None else unity_yaw_from_heading(heading_rad)
        return cls(x=float(east), z=float(north), yaw_deg=yaw, y=up)

    @classmethod
    def coerce(cls, value: Union["Spawn", Mapping[str, float], Sequence[float]]) -> "Spawn":
        """A Spawn from a Spawn, a dict with x, z[, yaw_deg, y], or a tuple (x, z[, yaw_deg[, y]])."""
        if isinstance(value, Spawn):
            return value
        if isinstance(value, Mapping):
            return cls(x=float(value["x"]), z=float(value["z"]),
                       yaw_deg=None if value.get("yaw_deg") is None else float(value["yaw_deg"]),
                       y=None if value.get("y") is None else float(value["y"]))
        seq = list(value)
        if not 2 <= len(seq) <= 4:
            raise ValueError(f"spawn needs (x, z[, yaw_deg[, y]]), got {value!r}")
        seq += [None] * (4 - len(seq))
        return cls(x=float(seq[0]), z=float(seq[1]),
                   yaw_deg=None if seq[2] is None else float(seq[2]),
                   y=None if seq[3] is None else float(seq[3]))


@dataclass
class StepResult:
    """What the cart saw and where it was after a reset or a step."""

    rgb: np.ndarray  # (height, width, 3) uint8, the forward camera ("ego")
    vector: np.ndarray  # (4,) float32: east m, north m, heading rad, forward speed m/s (ground truth)
    reward: float  # always 0 today: CartAgent gives no reward
    done: bool  # the episode ended during this step (Python's request, or Unity's)
    agent_id: int  # ML-Agents' id of the cart (com.unity.ml-agents 4.2.0 Agent.cs: set once, kept across episodes)
    statuses: List[str] = field(default_factory=list)  # Status lines Unity sent since the last result

    @property
    def east(self) -> float:
        return float(self.vector[0])

    @property
    def north(self) -> float:
        return float(self.vector[1])

    @property
    def heading(self) -> float:
        return float(self.vector[2])

    @property
    def speed(self) -> float:
        return float(self.vector[3])


def to_action(forward: float, turn: float, move_scale: float = 1.0, look_scale: float = 1.0) -> np.ndarray:
    """(forward m/s, turn rad/s left positive) as CartAgent's action row [move, strafe, look], shape (1, 3).

    look is degrees per second, positive to the RIGHT (IndustryNav's sign), hence the minus sign.
    """
    forward = float(forward)
    turn = float(turn)
    if not (math.isfinite(forward) and math.isfinite(turn)):
        raise ValueError(f"forward and turn must be finite numbers, got {forward!r}, {turn!r}")
    action = np.zeros((1, contract.ACTION_SIZE), dtype=np.float32)
    action[0, contract.MOVE_INDEX] = forward / move_scale
    action[0, contract.STRAFE_INDEX] = 0.0
    action[0, contract.LOOK_INDEX] = -math.degrees(turn) / look_scale
    return action


class CampusEnv:
    """One Unity process (or the Editor in Play mode) with one cart."""

    def __init__(
        self,
        file_name: Optional[str] = None,
        *,
        worker_id: int = 0,
        base_port: Optional[int] = None,
        seed: int = 0,
        no_graphics: bool = False,
        timeout_wait: int = 60,
        ego_size: Optional[Tuple[int, int]] = None,
        additional_args: Optional[Sequence[str]] = None,
        time_scale: Optional[float] = None,
        log_folder: Optional[str] = None,
        max_wait_steps: int = 100,
        env_factory: Optional[Callable[..., Any]] = None,
    ) -> None:
        """Connect to Unity.

        file_name None waits for the Editor: start this, then press Play (Unity connects to port 5004).
        A path launches that built player on port 5005 + worker_id. no_graphics must stay False for a player
        whose camera Python reads: ML-Agents' -nographics gives the camera no renderer.
        ego_size=(width, height) is passed to a built player as --ego-width/--ego-height (CartCameraRig.cs);
        the Editor ignores it: set the size on the cart's Cart Camera Rig there.
        env_factory replaces mlagents_envs.environment.UnityEnvironment (the tests pass a fake).
        """
        self.params = EnvironmentParametersChannel()
        self.channel = CampusSideChannel()
        self.engine = EngineConfigurationChannel()
        self.max_wait_steps = int(max_wait_steps)

        args = list(additional_args or [])
        if ego_size is not None:
            width, height = (int(v) for v in ego_size)
            if width <= 0 or height <= 0:
                raise ValueError(f"ego_size must be positive, got {ego_size!r}")
            if file_name is None:
                log.warning("ego_size is a launch argument; the Editor ignores it (set it on Cart Camera Rig).")
            args += [contract.EGO_WIDTH_ARG, str(width), contract.EGO_HEIGHT_ARG, str(height)]

        if env_factory is None:
            from mlagents_envs.environment import UnityEnvironment

            env_factory = UnityEnvironment
        if file_name is None:
            log.info("waiting for the Unity Editor: press Play now (port %s)", 5004 if base_port is None else base_port)
        self._env = env_factory(
            file_name=file_name,
            worker_id=worker_id,
            base_port=base_port,
            seed=seed,
            no_graphics=no_graphics,
            timeout_wait=timeout_wait,
            additional_args=args,
            side_channels=[self.engine, self.params, self.channel],
            log_folder=log_folder,
        )
        if time_scale is not None:
            self.engine.set_configuration_parameters(time_scale=float(time_scale))
        # Sent with the first reset. The action units below assume both scales are 1.
        self.params.set_float_parameter(contract.USE_AI_CONTROL, 1.0)
        self.params.set_float_parameter(contract.MOVE_SCALE, 1.0)
        self.params.set_float_parameter(contract.LOOK_SCALE, 1.0)

        self.behavior_name: Optional[str] = None
        self._ego_index = 0
        self._vector_index = 1
        self.last: Optional[StepResult] = None

    # ------------------------------------------------------------------ public

    def reset(self, spawn: Union[Spawn, Mapping[str, float], Sequence[float], None] = None) -> StepResult:
        """Start a new episode. spawn None puts the cart at the scene's CartSpawn (its start pose)."""
        self._send_spawn(None if spawn is None else Spawn.coerce(spawn))
        self._env.reset()
        self._bind_behavior()
        self.last = self._wait_for_decision(count_terminal=False)
        return self.last

    def step(self, forward: float, turn: float) -> StepResult:
        """Drive for one decision: forward in m/s, turn in rad/s (left positive). Unity limits both to the
        cart's drivetrain (cart.json: max_speed, max_accel, max_decel) and ramps the wheel speeds."""
        if self.behavior_name is None:
            raise RuntimeError("call reset() before step()")
        action = to_action(forward, turn)
        decision, _ = self._env.get_steps(self.behavior_name)
        if len(decision) > 0:
            # One row per agent that asked; every cart in the scene gets the same command.
            self._env.set_actions(self.behavior_name, ActionTuple(continuous=np.repeat(action, len(decision), axis=0)))
        self._env.step()
        self.last = self._wait_for_decision(count_terminal=True)
        return self.last

    def request_episode_end(self) -> None:
        """Ask Unity to end the episode at the next step (side channel ResetRequest); the cart goes back to the
        last spawn parameters. That step's result has done=True."""
        self.channel.request_reset()

    @property
    def spawn_ack(self) -> Optional[SpawnAck]:
        """Where Unity says it put the cart at the start of the current episode."""
        return self.channel.last_spawn_ack

    def close(self) -> None:
        """Disconnect. In the Editor this also ends Play mode (ML-Agents' Academy quits on a closed connection)."""
        self._env.close()

    def __enter__(self) -> "CampusEnv":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    # ------------------------------------------------------------------ inside

    def _send_spawn(self, spawn: Optional[Spawn]) -> None:
        # ML-Agents keeps the last value of every parameter, so each one is always sent: NaN means "the scene's
        # own value" to CartAgent.OnEpisodeBegin.
        if spawn is None:
            values = (NAN, NAN, NAN, NAN)
        else:
            values = (
                spawn.x,
                NAN if spawn.y is None else spawn.y,
                spawn.z,
                NAN if spawn.yaw_deg is None else spawn.yaw_deg,
            )
        for key, value in zip((contract.SPAWN_X, contract.SPAWN_Y, contract.SPAWN_Z, contract.SPAWN_ROT), values):
            self.params.set_float_parameter(key, float(value))

    def _bind_behavior(self) -> None:
        specs = self._env.behavior_specs
        if contract.BEHAVIOR_NAME not in specs:
            raise RuntimeError(
                f"Unity has no behaviour {contract.BEHAVIOR_NAME!r}; it has {list(specs)}. Is the cart in the "
                "scene (PNW > Add Cart To Scene) and its Behavior Parameters' name CampusCart, team 0?"
            )
        spec = specs[contract.BEHAVIOR_NAME]
        if spec.action_spec.continuous_size != contract.ACTION_SIZE or spec.action_spec.discrete_size != 0:
            raise RuntimeError(
                f"{contract.BEHAVIOR_NAME} has {spec.action_spec.continuous_size} continuous and "
                f"{spec.action_spec.discrete_size} discrete actions; "
                f"the bridge sends {contract.ACTION_SIZE} continuous."
            )
        self._ego_index, self._vector_index = observation_indices(spec.observation_specs)
        self.behavior_name = contract.BEHAVIOR_NAME

    def _wait_for_decision(self, count_terminal: bool) -> StepResult:
        done = False
        reward = 0.0
        for _ in range(self.max_wait_steps):
            decision, terminal = self._env.get_steps(self.behavior_name)
            if count_terminal and len(terminal) > 0:
                done = True
                reward += float(np.sum(terminal.reward))
            if len(decision) > 0:
                i = 0  # one cart; with several, the first one's view is returned
                rgb = visual_to_rgb(decision.obs[self._ego_index][i])
                vector = np.asarray(decision.obs[self._vector_index][i], dtype=np.float32).copy()
                reward += float(decision.reward[i])
                return StepResult(rgb=rgb, vector=vector, reward=reward, done=done,
                                  agent_id=int(decision.agent_id[i]), statuses=self.channel.take_statuses())
            # Only a finished episode came back, or nothing: let Unity run on until the cart asks again.
            self._env.step()
        raise TimeoutError(
            f"the cart did not ask for an action in {self.max_wait_steps} exchanges: "
            "is a Decision Requester on it?"
        )
