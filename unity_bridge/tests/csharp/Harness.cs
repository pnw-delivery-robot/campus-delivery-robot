// Runs CampusSideChannel.cs and DiffDrive.cs under Mono with ML-Agents' own side-channel sources and writes
// what they produce to a JSON "golden" file that the Python tests read (unity_bridge/tests/data/csharp_golden.json).
// Build and run with unity_bridge/tests/csharp/run.sh. Exits non-zero when a check here fails.
//
// What this proves: the bytes CampusSideChannel queues for Python and the way it reads Python's bytes are
// what ML-Agents' C# code (release/4.2.0 SideChannel.cs, SideChannelManager.cs, OutgoingMessage.cs,
// IncomingMessage.cs) does with them. Mono's System.IO.BinaryWriter stands in for Unity's; both are .NET
// class libraries that write little-endian. What this does not prove: anything about Unity itself.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Pnw.CampusSim;
using Unity.MLAgents;
using Unity.MLAgents.SideChannels;
using UnityEngine;

static class Harness
{
    static int s_Failures;

    static void Check(bool ok, string what)
    {
        Console.WriteLine((ok ? "ok    " : "FAIL  ") + what);
        if (!ok) s_Failures++;
    }

    static string Hex(byte[] bytes)
    {
        var sb = new StringBuilder(bytes.Length * 2);
        foreach (byte b in bytes) sb.Append(b.ToString("x2"));
        return sb.ToString();
    }

    static string Q(string s)
    {
        return "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
    }

    static string F(float f)
    {
        return f.ToString("R", CultureInfo.InvariantCulture);
    }

    static byte[] Frame(Guid id, params byte[][] messages)
    {
        // The layout SideChannelManager.GetSideChannelMessage writes and ProcessSideChannelData reads:
        // 16 bytes of Guid.ToByteArray(), int32 length, the message.
        using (var stream = new MemoryStream())
        using (var writer = new BinaryWriter(stream))
        {
            foreach (byte[] m in messages)
            {
                writer.Write(id.ToByteArray());
                writer.Write(m.Length);
                writer.Write(m);
            }
            return stream.ToArray();
        }
    }

    static byte[] Last(SideChannel channel)
    {
        return channel.MessageQueue[channel.MessageQueue.Count - 1];
    }

    static int Main(string[] args)
    {
        string outPath = args.Length > 0 ? args[0] : "csharp_golden.json";
        string source = args.Length > 1 ? args[1] : "unknown";
        string runtime = args.Length > 2 ? args[2] : "Mono";
        var json = new List<string>();

        Guid id = new Guid(CampusSideChannel.ChannelUuid);
        json.Add("\"channel_uuid\": " + Q(CampusSideChannel.ChannelUuid));
        json.Add("\"channel_guid_bytes_hex\": " + Q(Hex(id.ToByteArray())));

        // ---- Unity to Python
        CampusSideChannel channel = CampusSideChannel.Acquire();
        Check(channel.ChannelId == id, "ChannelId is the UUID string");

        const string statusText = "episode_begin x=12.500 y=0.170 z=-340.250 yaw_deg=-97.5 ai=1";
        channel.SendStatus(statusText);
        byte[] status = Last(channel);
        channel.SendSpawnAck(new Vector3(12.5f, 0.17f, -340.25f), -97.5f, true);
        byte[] spawnAck = Last(channel);
        channel.SendSpawnAck(new Vector3(-0.001f, 1e6f, 3.4028235e38f), 359.99f, false);
        byte[] spawnAck2 = Last(channel);
        channel.SendStatus("caf\u00e9 \u00b0");   // not ASCII: Encoding.ASCII writes '?' for each
        byte[] statusNonAscii = Last(channel);
        Check(Encoding.ASCII.GetString(statusNonAscii, 8, statusNonAscii.Length - 8) == "caf? ?",
            "non-ASCII status text becomes '?'");

        byte[] framed = SideChannelManager.GetSideChannelMessage();
        Check(framed.Length == 4 * 20 + status.Length + spawnAck.Length + spawnAck2.Length + statusNonAscii.Length,
            "GetSideChannelMessage frames four messages");
        Check(channel.MessageQueue.Count == 0, "queue emptied after GetSideChannelMessage");

        json.Add("\"unity_to_python\": {"
            + "\"status\": {\"text\": " + Q(statusText) + ", \"hex\": " + Q(Hex(status)) + "}, "
            + "\"spawn_ack\": {\"x\": " + F(12.5f) + ", \"y\": " + F(0.17f) + ", \"z\": " + F(-340.25f)
            + ", \"yaw_deg\": " + F(-97.5f) + ", \"ai_control\": true, \"hex\": " + Q(Hex(spawnAck)) + "}, "
            + "\"spawn_ack_2\": {\"x\": " + F(-0.001f) + ", \"y\": " + F(1e6f) + ", \"z\": " + F(3.4028235e38f)
            + ", \"yaw_deg\": " + F(359.99f) + ", \"ai_control\": false, \"hex\": " + Q(Hex(spawnAck2)) + "}, "
            + "\"status_non_ascii\": {\"text_sent\": \"caf\\u00e9 \\u00b0\", \"text_received\": \"caf? ?\", \"hex\": " + Q(Hex(statusNonAscii)) + "}, "
            + "\"framed_all_hex\": " + Q(Hex(framed)) + "}");

        // ---- Python to Unity, as ML-Agents' OutgoingMessage writes them
        byte[] reset;
        using (var m = new OutgoingMessage())
        {
            m.WriteInt32((int)CampusSideChannel.Message.ResetRequest);
            reset = m.ToByteArray();
        }
        const string pyText = "hello from python";
        byte[] text;
        using (var m = new OutgoingMessage())
        {
            m.WriteInt32((int)CampusSideChannel.Message.Text);
            m.WriteString(pyText);
            text = m.ToByteArray();
        }
        byte[] unknown;
        using (var m = new OutgoingMessage())
        {
            m.WriteInt32(99);
            unknown = m.ToByteArray();
        }

        Check(!channel.ConsumeResetRequest(), "no reset requested before Python asks");
        SideChannelManager.ProcessSideChannelData(Frame(id, text, unknown, reset));
        Check(channel.LastText == pyText, "Text message read: '" + channel.LastText + "'");
        Check(channel.ConsumeResetRequest(), "ResetRequest read");
        Check(!channel.ConsumeResetRequest(), "ResetRequest cleared once read");

        json.Add("\"python_to_unity\": {"
            + "\"reset_request_hex\": " + Q(Hex(reset)) + ", "
            + "\"text\": {\"text\": " + Q(pyText) + ", \"hex\": " + Q(Hex(text)) + "}}");

        // ---- Environment parameters: Python's EnvironmentParametersChannel.set_float_parameter writes
        // string key, int32 0 (float), float32 value. ML-Agents' own C# EnvironmentParametersChannel reads them
        // here, as Unity would, and EnvironmentParameters.GetWithDefault answers as CartAgent will see it.
        var parameters = new EnvironmentParameters();   // registers the real channel (internal constructor)
        // Python's struct.pack("<f", float("nan")) is 0x7FC00000; C#'s float.NaN is 0xFFC00000. Both are NaN, and
        // the harness sends Python's bit pattern so the bytes below are exactly what Python writes.
        float pyNaN = BitConverter.ToSingle(BitConverter.GetBytes(0x7FC00000), 0);
        Guid paramsId = new Guid("534c891e-810f-11ea-a9d0-822485860400");
        var sequence = new List<KeyValuePair<string, float>>
        {
            new KeyValuePair<string, float>("use_ai_control", 1f),
            new KeyValuePair<string, float>("move_scale", 1f),
            new KeyValuePair<string, float>("look_scale", 1f),
            new KeyValuePair<string, float>("spawn_x", pyNaN),
            new KeyValuePair<string, float>("spawn_y", pyNaN),
            new KeyValuePair<string, float>("spawn_z", pyNaN),
            new KeyValuePair<string, float>("spawn_rot", pyNaN),
            new KeyValuePair<string, float>("spawn_x", -60.5f),
            new KeyValuePair<string, float>("spawn_y", pyNaN),
            new KeyValuePair<string, float>("spawn_z", -140.25f),
            new KeyValuePair<string, float>("spawn_rot", 180f),
        };
        var paramMessages = new List<byte[]>();
        var paramJson = new List<string>();
        foreach (var kv in sequence)
        {
            using (var m = new OutgoingMessage())
            {
                m.WriteString(kv.Key);
                m.WriteInt32(0);
                m.WriteFloat32(kv.Value);
                byte[] b = m.ToByteArray();
                paramMessages.Add(b);
                paramJson.Add("{\"key\": " + Q(kv.Key) + ", \"value\": " + (float.IsNaN(kv.Value) ? "\"nan\"" : F(kv.Value))
                    + ", \"hex\": " + Q(Hex(b)) + "}");
            }
        }
        SideChannelManager.ProcessSideChannelData(Frame(paramsId, paramMessages.GetRange(0, 7).ToArray()));
        Check(parameters.GetWithDefault("use_ai_control", 0f) == 1f, "use_ai_control read as 1");
        Check(float.IsNaN(parameters.GetWithDefault("spawn_x", 5f)), "spawn_x sent as NaN reads back NaN, not the default");
        Check(parameters.GetWithDefault("never_sent", 7f) == 7f, "a parameter never sent reads back the default");
        SideChannelManager.ProcessSideChannelData(Frame(paramsId, paramMessages.GetRange(7, 4).ToArray()));
        Check(parameters.GetWithDefault("spawn_x", 0f) == -60.5f && parameters.GetWithDefault("spawn_z", 0f) == -140.25f
            && parameters.GetWithDefault("spawn_rot", 0f) == 180f, "the last value sent wins");
        Check(float.IsNaN(parameters.GetWithDefault("spawn_y", 0f)), "spawn_y NaN again");
        Check(parameters.GetWithDefault("move_scale", 0f) == 1f, "earlier keys keep their value across messages");
        json.Add("\"environment_parameters\": {\"channel_guid_bytes_hex\": " + Q(Hex(paramsId.ToByteArray()))
            + ", \"messages\": [" + string.Join(", ", paramJson) + "]}");

        json.Add("\"message_numbers\": {\"Status\": " + (int)CampusSideChannel.Message.Status
            + ", \"ResetRequest\": " + (int)CampusSideChannel.Message.ResetRequest
            + ", \"SpawnAck\": " + (int)CampusSideChannel.Message.SpawnAck
            + ", \"Text\": " + (int)CampusSideChannel.Message.Text + "}");

        // ---- Release and register again (a second Play in the Editor without domain reload)
        CampusSideChannel second = CampusSideChannel.Acquire();
        Check(ReferenceEquals(second, channel), "a second Acquire shares the channel");
        Academy.IsInitialized = true;
        CampusSideChannel.Release(second);
        CampusSideChannel.Release(channel);
        bool reRegistered = true;
        try
        {
            CampusSideChannel again = CampusSideChannel.Acquire();
            reRegistered = !ReferenceEquals(again, channel);
            CampusSideChannel.Release(again);
        }
        catch (Exception e)
        {
            Console.WriteLine(e);
            reRegistered = false;
        }
        Check(reRegistered, "after the last Release a new channel registers without an exception");

        // ---- DiffDrive, for a made-up cart (track 0.48 m, at most 0.85 m/s a wheel, accel 1.0, decel 2.5): its numbers need not follow the params
        var cases = new List<string>();
        float l, r, v, w;
        DiffDrive.Mix(0.5f, 0f, 0.48f, 0.85f, out l, out r);
        Check(l == 0.5f && r == 0.5f, "Mix straight: " + l + ", " + r);
        cases.Add("{\"fn\": \"Mix\", \"args\": [0.5, 0.0, 0.48, 0.85], \"out\": [" + F(l) + ", " + F(r) + "]}");

        DiffDrive.Mix(0.85f, 1.0f, 0.48f, 0.85f, out l, out r);
        // 0.85 +- 0.24 = 1.09 / 0.61, scaled by 0.85 / 1.09 so the faster wheel is at 0.85 and the curve is kept.
        Check(Math.Abs(l - 0.85f) < 1e-6 && Math.Abs(r - 0.61f * 0.85f / 1.09f) < 1e-6, "Mix turning right, clipped: " + l + ", " + r);
        DiffDrive.Body(l, r, 0.48f, out v, out w);
        Check(Math.Abs(w / v - 1.0f / 0.85f) < 1e-5, "Mix keeps the curvature: yaw/forward = " + (w / v));
        cases.Add("{\"fn\": \"Mix\", \"args\": [0.85, 1.0, 0.48, 0.85], \"out\": [" + F(l) + ", " + F(r) + "]}");

        DiffDrive.Mix(0f, -1.0f, 0.48f, 0.85f, out l, out r);
        Check(Math.Abs(l + 0.24f) < 1e-6 && Math.Abs(r - 0.24f) < 1e-6, "Mix turning left on the spot: " + l + ", " + r);
        cases.Add("{\"fn\": \"Mix\", \"args\": [0.0, -1.0, 0.48, 0.85], \"out\": [" + F(l) + ", " + F(r) + "]}");

        float x = DiffDrive.Ramp(0f, 0.8f, 1.0f, 2.5f, 0.02f);
        Check(Math.Abs(x - 0.02f) < 1e-7, "Ramp speeds up at max_accel: " + x);
        cases.Add("{\"fn\": \"Ramp\", \"args\": [0.0, 0.8, 1.0, 2.5, 0.02], \"out\": " + F(x) + "}");

        x = DiffDrive.Ramp(0.8f, 0f, 1.0f, 2.5f, 0.02f);
        Check(Math.Abs(x - 0.75f) < 1e-6, "Ramp brakes at max_decel: " + x);
        cases.Add("{\"fn\": \"Ramp\", \"args\": [0.8, 0.0, 1.0, 2.5, 0.02], \"out\": " + F(x) + "}");

        x = DiffDrive.Ramp(0.03f, -0.5f, 1.0f, 2.5f, 0.02f);
        // 0.03 m/s stops in 0.012 s at 2.5 m/s2; the other 0.008 s speed it up backwards at 1.0 m/s2.
        Check(Math.Abs(x + 0.008f) < 1e-6, "Ramp reverses: stop first, then speed up: " + x);
        cases.Add("{\"fn\": \"Ramp\", \"args\": [0.03, -0.5, 1.0, 2.5, 0.02], \"out\": " + F(x) + "}");

        DiffDrive.Body(0.6f, 0.4f, 0.48f, out v, out w);
        Check(Math.Abs(v - 0.5f) < 1e-6 && Math.Abs(w - 0.2f / 0.48f) < 1e-6, "Body: " + v + " m/s, " + w + " rad/s right");
        cases.Add("{\"fn\": \"Body\", \"args\": [0.6, 0.4, 0.48], \"out\": [" + F(v) + ", " + F(w) + "]}");
        json.Add("\"diffdrive_cases\": [" + string.Join(", ", cases) + "]");

        // ---- CartConfig against a real cart.json (parsed by a stand-in for JsonUtility, see UnityStubs.cs)
        string cartPath = args.Length > 3 ? args[3] : "";
        if (cartPath.Length > 0 && File.Exists(cartPath))
        {
            CartConfig config;
            string problem;
            Check(CartConfig.TryParse(File.ReadAllText(cartPath), out config, out problem), "cart.json parses: " + (problem ?? "ok"));
            Check(config.schema == 1, "schema 1");
            Check(config.HasDriveLimits, "drive limits: track " + config.drivetrain.track_width + ", max " + config.drivetrain.max_speed
                + ", accel " + config.drivetrain.max_accel + ", decel " + config.drivetrain.max_decel);
            Check(config.HasCameraPose && config.HasCameraFov && config.HasCameraSize, "camera: pose, hfov " + config.sensors.camera.hfov_deg
                + ", " + config.sensors.camera.width + " x " + config.sensors.camera.height);
            Check(config.envelope.length > 0f && config.envelope.width > 0f && config.envelope.height > 0f, "envelope");
            Check(config.footprint.x_max > config.footprint.x_min && config.footprint.half_width > 0f, "footprint");
            Check(config.wheel.radius > 0f && config.wheel.width > 0f && config.caster.radius > 0f && config.caster.width > 0f
                && config.caster.pin_x < 0f && config.caster.pin_y > 0f, "wheel and caster");
            Check(!config.HasBodyFrame, "body.frame is not exported in schema 1 (CartBuilder uses its stand-in)");
            float total;
            Vector3 com;
            bool ok = config.TryTotalMassAndCom(out total, out com, out problem);
            Check(ok && problem == null, "TryTotalMassAndCom: " + total + " kg at (" + com.x + ", " + com.y + ", " + com.z + ") " + (problem ?? ""));
            json.Add("\"cart_json\": {\"path\": " + Q(cartPath) + ", "
                + "\"inputs\": {\"body_mass\": " + F(config.mass.body) + ", \"body_com\": [" + F(config.mass.com[0]) + ", " + F(config.mass.com[1]) + ", " + F(config.mass.com[2]) + "], "
                + "\"wheel_mass\": " + F(config.wheel.mass) + ", \"wheel_radius\": " + F(config.wheel.radius) + ", \"track_width\": " + F(config.drivetrain.track_width) + ", "
                + "\"caster_pin_x\": " + F(config.caster.pin_x) + ", \"caster_pin_y\": " + F(config.caster.pin_y) + ", \"caster_radius\": " + F(config.caster.radius) + ", "
                + "\"caster_trail\": " + F(config.caster.trail) + ", \"caster_wheel_mass\": " + F(config.caster.wheel_mass) + ", \"caster_fork_mass\": " + F(config.caster.fork_mass) + "}, "
                + "\"total_mass\": " + F(total) + ", \"com_base_link\": [" + F(com.x) + ", " + F(com.y) + ", " + F(com.z) + "]}");
        }
        else
        {
            Console.WriteLine("skip  no cart.json at '" + cartPath + "': CartConfig not checked");
        }

        string header = "\"generated_by\": " + Q("unity_bridge/tests/csharp/run.sh, " + runtime)
            + ", \"mlagents_source\": " + Q(source)
            + ", \"note\": \"Bytes written by com.unity.ml-agents OutgoingMessage / SideChannelManager and "
            + "Runtime/Bridge/CampusSideChannel.cs, compiled with Mono outside Unity. Regenerate with run.sh; never edit by hand.\"";
        File.WriteAllText(outPath, "{\n  " + header + ",\n  " + string.Join(",\n  ", json) + "\n}\n");
        Console.WriteLine(s_Failures == 0 ? "all checks passed; wrote " + outPath : s_Failures + " check(s) FAILED");
        return s_Failures == 0 ? 0 : 1;
    }
}
