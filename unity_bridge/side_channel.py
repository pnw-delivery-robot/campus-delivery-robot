"""Python twin of unity/com.pnw.campus-sim/Runtime/Bridge/CampusSideChannel.cs.

Every message is an int32 message number followed by its fields (contract.MSG_*). Encoding is ML-Agents':
little-endian int32 and float32, one byte for a bool, strings as an int32 byte count and ASCII bytes.
tests/test_side_channel_golden.py checks this class against bytes that the C# class wrote (Mono harness).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import List, Optional

from mlagents_envs.side_channel.side_channel import IncomingMessage, OutgoingMessage, SideChannel

from . import contract

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class SpawnAck:
    """Where Unity put the cart at the start of an episode (Unity world coordinates)."""

    x: float
    y: float
    z: float
    yaw_deg: float  # Unity yaw: 0 faces +Z (north), positive to the right
    ai_control: bool


def to_ascii(text: str) -> str:
    """What C#'s Encoding.ASCII makes of a string: every character outside ASCII becomes '?'."""
    return text.encode("ascii", errors="replace").decode("ascii")


class CampusSideChannel(SideChannel):
    """Receives Status and SpawnAck from Unity; sends ResetRequest and Text."""

    def __init__(self) -> None:
        super().__init__(uuid.UUID(contract.CHANNEL_UUID))
        self.statuses: List[str] = []
        self.last_spawn_ack: Optional[SpawnAck] = None
        self.unknown_numbers: List[int] = []

    # Unity -> Python
    def on_message_received(self, msg: IncomingMessage) -> None:
        number = msg.read_int32()
        if number == contract.MSG_STATUS:
            text = msg.read_string()
            self.statuses.append(text)
            log.debug("unity status: %s", text)
        elif number == contract.MSG_SPAWN_ACK:
            x = msg.read_float32()
            y = msg.read_float32()
            z = msg.read_float32()
            yaw = msg.read_float32()
            ai = msg.read_bool()
            self.last_spawn_ack = SpawnAck(x, y, z, yaw, ai)
        else:
            self.unknown_numbers.append(number)
            log.warning("unknown campus side-channel message %d from Unity: is the Unity package newer?", number)

    def take_statuses(self) -> List[str]:
        """The Status lines received since the last call."""
        out, self.statuses = self.statuses, []
        return out

    # Python -> Unity (sent with the next env.step() or env.reset())
    def request_reset(self) -> None:
        """Ask the cart to end its episode and start a new one at the spawn parameters."""
        msg = OutgoingMessage()
        msg.write_int32(contract.MSG_RESET_REQUEST)
        self.queue_message_to_send(msg)

    def send_text(self, text: str) -> None:
        """A line for the Unity console. Non-ASCII characters become '?', as C# would make them."""
        msg = OutgoingMessage()
        msg.write_int32(contract.MSG_TEXT)
        msg.write_string(to_ascii(text))
        self.queue_message_to_send(msg)
