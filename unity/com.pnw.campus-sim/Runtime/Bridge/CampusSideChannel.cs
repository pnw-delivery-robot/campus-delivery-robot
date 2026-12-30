// One ML-Agents side channel for the campus simulator: small typed messages between Unity and Python that
// are not observations or actions. The Python twin is unity_bridge/side_channel.py; the channel id and the
// message numbers below must stay equal on both sides (unity_bridge/tests/test_contract_matches_csharp.py
// compares them).
//
// Every message starts with an int32 message number, then its fields in the order listed in Message.
// IndustryNav frames its TargetSideChannel the same way (nav/harness/side_channels.py, opcodes 1001, 1002).
// Encoding (Runtime/SideChannels/OutgoingMessage.cs, a BinaryWriter): int32 and float32 little-endian, bool
// one byte, string = int32 byte count then ASCII bytes (a character outside ASCII becomes '?').
//
// Compiles in Unity since 10 Dec 2026 (log/LOG.md). Checked against com.unity.ml-agents release/4.2.0 (82ce499); the files named in
// the comments are the same in 4.1.0 (4cd1bad) and develop (4649106). This file, with ML-Agents' own
// SideChannel.cs, SideChannelManager.cs, IncomingMessage.cs, OutgoingMessage.cs and UnityAgentsException.cs
// and a few UnityEngine stand-ins, IS compiled and run under Mono by unity_bridge/tests/csharp/run.sh: the
// bytes it queues are the golden file the Python tests compare against, byte for byte.

using System;
using Unity.MLAgents;
using Unity.MLAgents.SideChannels;
using UnityEngine;

namespace Pnw.CampusSim
{
    public sealed class CampusSideChannel : SideChannel
    {
        /// <summary>The same string as CHANNEL_UUID in unity_bridge/contract.py.</summary>
        public const string ChannelUuid = "6a53b62b-31f3-46bd-8463-32dea0e24cf0";

        /// <summary>The first int32 of every message.</summary>
        public enum Message
        {
            Status = 1,        // Unity to Python: string text (ASCII)
            ResetRequest = 2,  // Python to Unity: no fields. The cart ends its episode and respawns.
            SpawnAck = 3,      // Unity to Python: float32 x, y, z (Unity world), float32 yaw in degrees, bool aiControl
            Text = 4,          // Python to Unity: string text (ASCII), written to the Unity console
        }

        static CampusSideChannel s_Shared;
        static int s_Users;

        bool m_ResetRequested;

        /// <summary>The last text Python sent, or null.</summary>
        public string LastText { get; private set; }

        CampusSideChannel()
        {
            // SideChannels/SideChannel.cs: ChannelId has a protected setter and is set in the constructor
            // (Documentation~/Custom-SideChannels.md). Guid.ToByteArray() on this side and uuid.bytes_le
            // in Python (side_channel_manager.py) give the same 16 bytes for the same string.
            ChannelId = new Guid(ChannelUuid);
        }

#if UNITY_EDITOR
        // With "Reload Domain" off, statics survive from one Play to the next. ML-Agents clears its own
        // channel table the same way (SideChannels/SideChannelManager.cs, ResetStaticsOnLoad, 4.0.3 and later).
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStaticsOnLoad()
        {
            s_Shared = null;
            s_Users = 0;
        }
#endif

        /// <summary>
        /// The one registered channel, created and registered on first use. Every caller must call
        /// Release once. Two carts in a scene share the channel: ML-Agents allows one channel per id.
        /// </summary>
        public static CampusSideChannel Acquire()
        {
            if (s_Shared == null)
            {
                s_Shared = new CampusSideChannel();
                try
                {
                    // SideChannels/SideChannelManager.cs: RegisterSideChannel(SideChannel) throws
                    // UnityAgentsException when a channel with the same id is already registered, and
                    // hands over messages for this id that arrived before registration.
                    SideChannelManager.RegisterSideChannel(s_Shared);
                }
                catch (UnityAgentsException e)
                {
                    Debug.LogError("[CampusSideChannel] not registered, messages will not flow: " + e.Message);
                }
            }
            s_Users++;
            return s_Shared;
        }

        /// <summary>Gives the channel back. The last user unregisters it.</summary>
        public static void Release(CampusSideChannel channel)
        {
            if (channel == null || !ReferenceEquals(channel, s_Shared)) return;
            s_Users--;
            if (s_Users > 0) return;
            // Documentation~/Custom-SideChannels.md: unregister only while the Academy exists.
            // Academy.cs Dispose() has already dropped every channel (UnregisterAllSideChannels), and
            // reading Academy.Instance here would create a new Academy while the scene is closing.
            if (Academy.IsInitialized)
            {
                SideChannelManager.UnregisterSideChannel(s_Shared);
            }
            s_Shared = null;
            s_Users = 0;
        }

        // SideChannels/SideChannel.cs: protected abstract void OnMessageReceived(IncomingMessage msg).
        // It is called from inside the exchange with Python (Communicator/RpcCommunicator.cs,
        // UpdateEnvironmentWithInput), in the middle of an Academy step, so nothing is moved here: a
        // request is remembered and the agent acts on it in OnActionReceived.
        protected override void OnMessageReceived(IncomingMessage msg)
        {
            // SideChannels/IncomingMessage.cs: ReadInt32, ReadString (ASCII), ReadFloat32, ReadBoolean,
            // read in the order they were written.
            int number = msg.ReadInt32();
            switch ((Message)number)
            {
                case Message.ResetRequest:
                    m_ResetRequested = true;
                    break;
                case Message.Text:
                    LastText = msg.ReadString(string.Empty);
                    Debug.Log("[CampusSideChannel] Python: " + LastText);
                    break;
                default:
                    Debug.LogWarning("[CampusSideChannel] unknown message number " + number
                        + " from Python: is unity_bridge newer than this Unity package?");
                    break;
            }
        }

        /// <summary>True once after Python asked for a reset; the request is cleared by reading it.</summary>
        public bool ConsumeResetRequest()
        {
            bool requested = m_ResetRequested;
            m_ResetRequested = false;
            return requested;
        }

        /// <summary>Queues a line of text for Python. Sent with the next observations.</summary>
        public void SendStatus(string text)
        {
            // SideChannels/OutgoingMessage.cs: WriteInt32, WriteString (length then ASCII bytes).
            // SideChannels/SideChannel.cs: QueueMessageToSend copies the bytes, so the message can be
            // disposed straight after (the pattern of Documentation~/Custom-SideChannels.md).
            using (var msg = new OutgoingMessage())
            {
                msg.WriteInt32((int)Message.Status);
                msg.WriteString(text ?? string.Empty);
                QueueMessageToSend(msg);
            }
        }

        /// <summary>Tells Python where the cart was put at the start of an episode.</summary>
        public void SendSpawnAck(Vector3 position, float yawDegrees, bool aiControl)
        {
            using (var msg = new OutgoingMessage())
            {
                msg.WriteInt32((int)Message.SpawnAck);
                msg.WriteFloat32(position.x);
                msg.WriteFloat32(position.y);
                msg.WriteFloat32(position.z);
                msg.WriteFloat32(yawDegrees);
                msg.WriteBoolean(aiControl);
                QueueMessageToSend(msg);
            }
        }
    }
}
