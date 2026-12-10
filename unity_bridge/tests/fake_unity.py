"""A stand-in for mlagents_envs.environment.UnityEnvironment, for tests that need no Unity.

It answers the calls CampusEnv makes (behavior_specs, reset, step, set_actions, get_steps, close) with the
real mlagents_envs machinery behind them wherever it can: observations are built as the protobuf messages that
com.unity.ml-agents' GrpcExtensions.GetObservationProto writes (PNG picture shape (3, H, W), dimension
properties [None, TranslationalEquivariance, TranslationalEquivariance]; vector shape (4,)) and turned into
DecisionSteps by the real rpc_utils.steps_from_proto; side-channel bytes go through the real SideChannelManager
in both directions; actions are checked by the real ActionSpec._validate_action.

The cart model inside is deliberately crude (speed and turn rate applied directly, no ramps). It checks the
plumbing, not the drive; DiffDrive.cs is checked by the Mono harness.
"""

from __future__ import annotations

import io
import math
import struct
import uuid
from typing import Dict, List, Optional, Tuple

import numpy as np
from mlagents_envs.base_env import BehaviorMapping
from mlagents_envs.communicator_objects.agent_info_pb2 import AgentInfoProto
from mlagents_envs.communicator_objects.brain_parameters_pb2 import ActionSpecProto, BrainParametersProto
from mlagents_envs.communicator_objects.observation_pb2 import NONE, PNG, ObservationProto
from mlagents_envs.rpc_utils import behavior_spec_from_proto, steps_from_proto
from mlagents_envs.side_channel.incoming_message import IncomingMessage
from mlagents_envs.side_channel.outgoing_message import OutgoingMessage
from mlagents_envs.side_channel.side_channel_manager import SideChannelManager
from PIL import Image

from unity_bridge import contract

PARAMS_ID = uuid.UUID(contract.ENVIRONMENT_PARAMETERS_CHANNEL_UUID)
CAMPUS_ID = uuid.UUID(contract.CHANNEL_UUID)


def png_bytes(rgb: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.asarray(rgb, dtype=np.uint8), mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


def ego_proto(rgb: np.ndarray) -> ObservationProto:
    h, w = rgb.shape[:2]
    obs = ObservationProto(compression_type=PNG, compressed_data=png_bytes(rgb), name=contract.EGO_SENSOR_NAME)
    obs.shape.extend([3, h, w])
    obs.dimension_properties.extend([1, 2, 2])
    return obs


def vector_proto(values) -> ObservationProto:
    obs = ObservationProto(compression_type=NONE, name=contract.VECTOR_SENSOR_NAME)
    obs.float_data.data.extend([float(v) for v in values])
    obs.shape.extend([len(values)])
    obs.dimension_properties.extend([1])
    return obs


def agent_info(rgb, vector, agent_id: int, done: bool = False, reward: float = 0.0) -> AgentInfoProto:
    info = AgentInfoProto(reward=reward, done=done, id=agent_id)
    # Sorted by name as ML-Agents does (InvariantCulture): "ego" before "VectorSensor_size4".
    info.observations.extend([ego_proto(rgb), vector_proto(vector)])
    return info


def brain(name: str = contract.BEHAVIOR_NAME, continuous: int = contract.ACTION_SIZE) -> BrainParametersProto:
    return BrainParametersProto(brain_name=name, is_training=True,
                                action_spec=ActionSpecProto(num_continuous_actions=continuous))


class FakeUnity:
    """Accepts the UnityEnvironment constructor's keyword arguments."""

    def __init__(self, *, side_channels, width: int = 64, height: int = 48, decision_period: int = 5,
                 dt: float = 0.02, scene_start=(10.0, 0.5, 20.0, 90.0), ground_y: float = 0.25,
                 behavior_name: str = contract.BEHAVIOR_NAME, continuous: int = contract.ACTION_SIZE,
                 sensor_names: Optional[Tuple[str, str]] = None, **kwargs) -> None:
        self.kwargs = kwargs
        self.manager = SideChannelManager(side_channels)
        self.width, self.height = width, height
        self.decision_period, self.dt = decision_period, dt
        self.scene_start = scene_start
        self.ground_y = ground_y
        self.name = behavior_name
        self.params: Dict[str, float] = {}
        self.param_log: List[Tuple[str, float]] = []
        self.texts: List[str] = []
        self.reset_requested = False
        self.pose = list(scene_start)  # x, y, z, unity yaw deg
        self.speed = 0.0
        self.episode = 0
        self.agent_id = 1
        self.step_count = 0
        self.actions: List[np.ndarray] = []
        self.closed = False
        self._pending_action: Optional[np.ndarray] = None
        b = brain(behavior_name, continuous)
        first = agent_info(self.frame(), self.vector(), self.agent_id)
        if sensor_names is not None:
            for obs, n in zip(first.observations, sensor_names):
                obs.name = n
        self._brain = b
        self._spec = behavior_spec_from_proto(b, first)
        self._state = None

    # ---- what Unity would draw and measure
    def frame(self) -> np.ndarray:
        """Red = steps since start mod 256, green = episode, blue = a ramp across the columns."""
        rgb = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        rgb[..., 0] = self.step_count % 256
        rgb[..., 1] = self.episode % 256
        rgb[..., 2] = np.linspace(0, 255, self.width).round().astype(np.uint8)[None, :]
        return rgb

    def vector(self) -> List[float]:
        x, _, z, yaw = self.pose
        heading = math.radians(90.0 - yaw)
        heading = math.atan2(math.sin(heading), math.cos(heading))
        return [x, z, heading, self.speed]

    # ---- UnityEnvironment's interface
    @property
    def behavior_specs(self):
        return BehaviorMapping({self.name: self._spec})

    def reset(self) -> None:
        self._deliver()
        self.reset_requested = False
        self._episode_begin()
        self._state = steps_from_proto([agent_info(self.frame(), self.vector(), self.agent_id)], self._spec)

    def set_actions(self, name, action) -> None:
        assert name == self.name
        n = len(self._state[0])
        self._pending_action = self._spec.action_spec._validate_action(action, n, name).continuous.copy()

    def get_steps(self, name):
        assert name == self.name
        return self._state

    def step(self) -> None:
        self._deliver()
        action = self._pending_action
        if action is None:
            action = np.zeros((1, contract.ACTION_SIZE), np.float32)
        self.actions.append(action)
        self._pending_action = None
        infos = []
        if self.reset_requested:
            # CartAgent.OnActionReceived: EndEpisode() -> a terminal step, then OnEpisodeBegin.
            self.reset_requested = False
            self.step_count += 1
            infos.append(agent_info(self.frame(), self.vector(), self.agent_id, done=True))
            self._episode_begin()
        else:
            move = float(action[0, contract.MOVE_INDEX]) * self.params.get(contract.MOVE_SCALE, 1.0)
            look = float(action[0, contract.LOOK_INDEX]) * self.params.get(contract.LOOK_SCALE, 1.0)
            for _ in range(self.decision_period):
                self.pose[3] = (self.pose[3] + look * self.dt) % 360.0
                yaw = math.radians(self.pose[3])
                self.pose[0] += move * self.dt * math.sin(yaw)  # Unity: yaw 0 faces +Z, 90 faces +X
                self.pose[2] += move * self.dt * math.cos(yaw)
                self.step_count += 1
            self.speed = move
        infos.append(agent_info(self.frame(), self.vector(), self.agent_id))
        self._state = steps_from_proto(infos, self._spec)

    def close(self) -> None:
        self.closed = True

    # ---- the Unity side of the side channels
    def _deliver(self) -> None:
        data = bytes(self.manager.generate_side_channel_messages())
        offset = 0
        while offset < len(data):
            cid = uuid.UUID(bytes_le=data[offset:offset + 16])
            (n,) = struct.unpack_from("<i", data, offset + 16)
            msg = IncomingMessage(data[offset + 20: offset + 20 + n])
            offset += 20 + n
            if cid == PARAMS_ID:  # C# EnvironmentParametersChannel: ReadString, ReadInt32 (0 = float), ReadFloat32
                key = msg.read_string()
                assert msg.read_int32() == 0
                value = msg.read_float32()
                self.params[key] = value
                self.param_log.append((key, value))
            elif cid == CAMPUS_ID:
                number = msg.read_int32()
                if number == contract.MSG_RESET_REQUEST:
                    self.reset_requested = True
                elif number == contract.MSG_TEXT:
                    self.texts.append(msg.read_string())

    def _param(self, key: str) -> float:
        return self.params.get(key, float("nan"))

    def _episode_begin(self) -> None:
        """CartAgent.OnEpisodeBegin, crudely: NaN or missing keeps the scene's value; x/z without y: ground."""
        self.episode += 1  # the agent id stays: Agent.cs (4.2.0) sets m_EpisodeId once, in LazyInitialize
        x, y, z, yaw = self.scene_start
        keys = (contract.SPAWN_X, contract.SPAWN_Y, contract.SPAWN_Z, contract.SPAWN_ROT)
        sx, sy, sz, srot = (self._param(k) for k in keys)
        moved = False
        if not math.isnan(sx):
            x, moved = sx, True
        if not math.isnan(sz):
            z, moved = sz, True
        if not math.isnan(sy):
            y = sy
        elif moved:
            y = self.ground_y + 0.02
        if not math.isnan(srot):
            yaw = srot
        self.pose = [x, y, z, yaw]
        self.speed = 0.0
        ai = self.params.get(contract.USE_AI_CONTROL, 1.0) > 0.5
        out = []
        m = OutgoingMessage()
        m.write_int32(contract.MSG_SPAWN_ACK)
        for v in (x, y, z, yaw):
            m.write_float32(v)
        m.write_bool(ai)
        out.append(bytes(m.buffer))
        m = OutgoingMessage()
        m.write_int32(contract.MSG_STATUS)
        m.write_string(f"episode_begin x={x:.3f} y={y:.3f} z={z:.3f} yaw_deg={yaw:.1f} ai={int(ai)}")
        out.append(bytes(m.buffer))
        framed = b"".join(CAMPUS_ID.bytes_le + struct.pack("<i", len(b)) + b for b in out)
        self.manager.process_side_channel_message(framed)
