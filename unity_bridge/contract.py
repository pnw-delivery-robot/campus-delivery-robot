"""The names and numbers Python and the Unity package must agree on.

Each constant mirrors one in unity/com.pnw.campus-sim/Runtime/Bridge/*.cs; tests/test_contract_matches_csharp.py
reads the C# files and fails when the two drift apart. Change both sides in the same pull request.
"""

from __future__ import annotations

# --- ML-Agents behaviour (CartAgent.cs: CampusBehaviorName; BehaviorParameters.FullyQualifiedBehaviorName
# appends "?team=" + TeamId, and TeamId is 0).
BEHAVIOR_BASE_NAME = "CampusCart"
TEAM_ID = 0
BEHAVIOR_NAME = f"{BEHAVIOR_BASE_NAME}?team={TEAM_ID}"

# --- Actions (CartAgent.cs: ActionSize, MoveIndex, StrafeIndex, LookIndex). IndustryNav's [move, strafe, look].
ACTION_SIZE = 3
MOVE_INDEX = 0  # forward speed, m/s, forward positive (times move_scale)
STRAFE_INDEX = 1  # ignored by the cart
LOOK_INDEX = 2  # turn rate, deg/s, positive to the RIGHT (times look_scale)

# --- Observations (CartCameraRig.cs: DefaultSensorName; CartAgent.cs: VectorObservationSize).
EGO_SENSOR_NAME = "ego"
VECTOR_OBSERVATION_SIZE = 4
# com.unity.ml-agents Runtime/Sensors/VectorSensor.cs names the CollectObservations sensor "VectorSensor_size{n}".
VECTOR_SENSOR_NAME = f"VectorSensor_size{VECTOR_OBSERVATION_SIZE}"
VECTOR_FIELDS = ("east_m", "north_m", "heading_rad", "speed_mps")

# --- Environment parameters (CartAgent.cs: *Parameter constants). Python sends them with
# EnvironmentParametersChannel.set_float_parameter; Unity reads them at the start of every episode.
SPAWN_X = "spawn_x"
SPAWN_Y = "spawn_y"
SPAWN_Z = "spawn_z"
SPAWN_ROT = "spawn_rot"
USE_AI_CONTROL = "use_ai_control"
MOVE_SCALE = "move_scale"
LOOK_SCALE = "look_scale"

# --- Our side channel (CampusSideChannel.cs: ChannelUuid and enum Message).
CHANNEL_UUID = "6a53b62b-31f3-46bd-8463-32dea0e24cf0"
MSG_STATUS = 1  # Unity -> Python: string
MSG_RESET_REQUEST = 2  # Python -> Unity: no fields
MSG_SPAWN_ACK = 3  # Unity -> Python: float32 x, y, z, float32 yaw_deg, bool ai_control
MSG_TEXT = 4  # Python -> Unity: string

# --- Launch arguments read by CartCameraRig.cs (IndustryNav's names).
EGO_WIDTH_ARG = "--ego-width"
EGO_HEIGHT_ARG = "--ego-height"

# --- ML-Agents' own channel ids, for reference (com.unity.ml-agents Runtime/SideChannels/*.cs).
ENVIRONMENT_PARAMETERS_CHANNEL_UUID = "534c891e-810f-11ea-a9d0-822485860400"
