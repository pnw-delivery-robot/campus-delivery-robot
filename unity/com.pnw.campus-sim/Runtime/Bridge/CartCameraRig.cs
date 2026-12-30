// The cart's forward colour camera as an ML-Agents observation named "ego".
//
// Put this on the same GameObject as CartAgent (CartAgent adds it when it is missing). CartAgent calls
// Configure(config) from Agent.Initialize(), which ML-Agents runs before it collects the sensors
// (com.unity.ml-agents 4.2.0 Runtime/Agent.cs, LazyInitialize: GeneratePolicy, Initialize(), then
// InitializeSensors()). The Editor's CartBuilder calls Configure too, so the camera and the sensor are saved
// in the scene; a second Configure in Play mode finds them again by name. Configure:
//   1. finds or creates a child Camera "EgoCamera" and puts it at sensors.camera.pose from cart.json,
//   2. takes the picture size from sensors.camera.width x height (640 x 360 in schema 1), unless the
//      Inspector or IndustryNav's --ego-width / --ego-height launch arguments say otherwise,
//   3. sets the vertical field of view that gives sensors.camera.hfov_deg across that picture,
//   4. adds or reuses a CameraSensorComponent named "ego" on this GameObject.
//
// WHAT PYTHON RECEIVES (checked in the source, both ends):
//   Sensors/CameraSensor.cs: ObservationSpec.Visual(channels, height, width), so the shape is
//   (3, height, width), channels first. The picture is rendered into a width x height RenderTexture and read
//   into a Texture2D in TextureFormat.RGB24, 8 bits a channel, then EncodeToPNG().
//   ml-agents-envs mlagents_envs/rpc_utils.py process_pixels: PIL decodes the PNG, divides by 255.0 and moves
//   the channel axis first, so Python gets float32 in [0, 1], shape (agents, 3, height, width).
//   unity_bridge/observations.py turns that back into (height, width, 3) uint8 exactly (tested).
//
// PNG or uncompressed? PNG (SensorCompressionType.PNG), chosen from the source:
//   - It is CameraSensorComponent's own default (Sensors/CameraSensorComponent.cs, m_Compression).
//   - PNG loses nothing: the sensor's texture is 8 bits a channel either way (TextureFormat.RGB24), and
//     Python gets the same float picture from both paths (rpc_utils.py divides the PNG's bytes by 255;
//     Sensors/ObservationWriter.cs WriteTexture divides the same bytes by 255).
//   - Uncompressed sends one float per channel per pixel: 640 x 360 x 3 = 691,200 floats, 2.8 MB a frame.
//   - IndustryNav's client sends PNG too (nav/utils.py: "the PNG-compressed ML-Agents observation").
// Not measured: which of the two is faster on our machines.
//
// ML-Agents has no depth mode in CameraSensor: its observation is 1 channel (grayscale) or 3 (colour) and
// nothing else ("var channels = grayscale ? 1 : 3" in 4.1.0, 4.2.0 and develop). IndustryNav's depth is its
// own shader drawn into a colour target. docs/unity/python-bridge.md says what building ours needs.
//
// Compiles in Unity since 10 Dec 2026 (log/LOG.md). Unity API checked against UnityCsReference 6000.3.30f1 (1f5017e) and
// 6000.0.86f1 (df94b56); ML-Agents API against com.unity.ml-agents release/4.2.0 (82ce499), with 4.1.0
// (4cd1bad) and develop (4649106) compared file by file.

using System;
using Unity.MLAgents.Sensors;
using UnityEngine;

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Cart Camera Rig")]
    [DisallowMultipleComponent]
    public class CartCameraRig : MonoBehaviour
    {
        public const string DefaultSensorName = "ego";
        public const string CameraObjectName = "EgoCamera";

        // IndustryNav passes the camera size to its player with these two arguments
        // (docs/scene_files_and_interfaces.md, "Camera Sensor Resolution"). Ours reads the same ones.
        public const string WidthArgument = "--ego-width";
        public const string HeightArgument = "--ego-height";

        [Tooltip("The camera to use. Leave empty and a child named EgoCamera is created.")]
        [SerializeField] Camera egoCamera;

        [Tooltip("The observation's name on the Python side.")]
        [SerializeField] string sensorName = DefaultSensorName;

        [Tooltip("Width of the picture Python receives, in pixels. 0: cart.json's sensors.camera.width.")]
        [SerializeField] int width;

        [Tooltip("Height of the picture Python receives, in pixels. 0: cart.json's sensors.camera.height.")]
        [SerializeField] int height;

        [Tooltip("PNG is lossless and much smaller on the wire than None. See the top of CartCameraRig.cs.")]
        [SerializeField] SensorCompressionType compression = SensorCompressionType.PNG;

        [Tooltip("Also draw this camera to the Game view. Off: it renders only when Python asks for a frame.")]
        [SerializeField] bool showInGameView;

        [Tooltip("Near and far clip distances in metres, used only for a camera this rig creates.")]
        [SerializeField] float nearClip = 0.05f;
        [SerializeField] float farClip = 500f;

        bool m_Configured;
        int m_Width;
        int m_Height;

        public Camera EgoCamera { get { return egoCamera; } }
        public CameraSensorComponent Sensor { get; private set; }

        /// <summary>The picture width Python receives, once Configure has run.</summary>
        public int Width { get { return m_Width; } }

        /// <summary>The picture height Python receives, once Configure has run.</summary>
        public int Height { get { return m_Height; } }

        /// <summary>
        /// Places the camera and sets up the "ego" sensor. Must run before the Agent collects its
        /// sensors. A second call on the same object does nothing: the picture size cannot change once the
        /// sensor exists (Sensors/CameraSensorComponent.cs: "changing this after the sensor is created has no
        /// effect"). Works in Edit mode too (CartBuilder); the launch arguments are read only in Play mode.
        /// </summary>
        public void Configure(CartConfig config)
        {
            if (m_Configured) return;
            m_Configured = true;

            // Picture size: the Inspector if set, else cart.json, then the launch arguments win (Play mode only).
            // The serialized fields are not overwritten, so a scene keeps following cart.json.
            m_Width = width;
            m_Height = height;
            if ((m_Width <= 0 || m_Height <= 0) && config != null && config.HasCameraSize)
            {
                m_Width = config.sensors.camera.width;
                m_Height = config.sensors.camera.height;
            }
            if (Application.isPlaying)
            {
                ApplyCommandLineSize(Environment.GetCommandLineArgs());
            }
            if (m_Width <= 0 || m_Height <= 0)
            {
                // IndustryNav's default picture size (docs/scene_files_and_interfaces.md, "Camera Sensor Resolution").
                Debug.LogError("[CartCameraRig] no picture size in the Inspector, on the command line or in cart.json; using 512 x 512.");
                m_Width = 512;
                m_Height = 512;
            }

            bool created = false;
            if (egoCamera == null)
            {
                Transform existing = transform.Find(CameraObjectName);
                if (existing != null) egoCamera = existing.GetComponent<Camera>();
            }
            if (egoCamera == null)
            {
                var cameraObject = new GameObject(CameraObjectName);
                cameraObject.transform.SetParent(transform, false);
                egoCamera = cameraObject.AddComponent<Camera>();
                egoCamera.nearClipPlane = nearClip;
                egoCamera.farClipPlane = farClip;
                created = true;
            }
            // Disabled unless it should draw to the Game view; ML-Agents renders it by hand either way
            // (CameraSensor.ObservationToTexture calls Camera.Render()), and in Play mode
            // CameraSensorComponent.Start() sets enabled from RuntimeCameraEnable again.
            egoCamera.enabled = showInGameView;

            if (config != null && config.HasCameraPose)
            {
                egoCamera.transform.SetParent(transform, false);
                // The one cart-to-Unity conversion: CartFrame.cs.
                CartFrame.ApplyPose(egoCamera.transform, config.sensors.camera.pose);
            }
            else
            {
                Debug.LogError("[CartCameraRig] cart.json has no sensors.camera.pose: the camera stays where "
                    + (created ? "the cart's origin is" : "the scene has it") + ".");
            }

            if (config != null && config.HasCameraFov)
            {
                // Camera.fieldOfView is the vertical angle (UnityCsReference 6000.3 Runtime/Export/Camera/
                // Camera.bindings.cs: [NativeProperty("VerticalFieldOfView")]). cart.yaml gives the
                // horizontal one, so the vertical one follows from the picture's shape.
                egoCamera.fieldOfView = VerticalFovDegrees(config.sensors.camera.hfov_deg, m_Width, m_Height);
            }
            else
            {
                Debug.LogError("[CartCameraRig] cart.json has no sensors.camera.hfov_deg: the camera keeps its own field of view.");
            }
            // The sensor renders into a width x height texture (Sensors/CameraSensor.cs, ObservationToTexture
            // sets Camera.targetTexture); an aspect set by hand on the camera would stretch that picture.
            // Camera.bindings.cs: ResetAspect().
            egoCamera.ResetAspect();

            Sensor = FindSensor(sensorName);
            if (Sensor == null)
            {
                // The way ML-Agents' own public-API test builds one:
                // com.unity.ml-agents.tests/Tests/Editor/PublicAPI/PublicApiValidation.cs, CheckSetupCameraSensorComponent.
                Sensor = gameObject.AddComponent<CameraSensorComponent>();
            }
            // Sensors/CameraSensorComponent.cs (4.2.0): Camera, SensorName, Width, Height, Grayscale,
            // CompressionType, ObservationStacks and RuntimeCameraEnable are public properties. Camera goes
            // first: the Camera, CompressionType and RuntimeCameraEnable setters call UpdateSensor(), which sets
            // "sensor.Camera.enabled" on every sensor already made from this component. Width, Height,
            // Grayscale and ObservationStacks are read only by CreateSensors(), which the Agent calls after
            // Initialize(). ObservationStacks stays 1: more would wrap the camera in a StackingSensor, renamed
            // "StackingSensor_size{n}_ego", and Python would find no observation called "ego".
            Sensor.Camera = egoCamera;
            Sensor.SensorName = sensorName;
            Sensor.Width = m_Width;
            Sensor.Height = m_Height;
            Sensor.Grayscale = false;
            Sensor.ObservationStacks = 1;
            Sensor.CompressionType = compression;
            // Off: ML-Agents disables the Camera component and renders it by hand for each observation
            // (CameraSensorComponent.UpdateSensor sets Camera.enabled; CameraSensor.ObservationToTexture
            // calls Camera.Render()). On: the camera also draws to the Game view every frame.
            Sensor.RuntimeCameraEnable = showInGameView;
        }

        CameraSensorComponent FindSensor(string name)
        {
            CameraSensorComponent[] sensors = GetComponents<CameraSensorComponent>();
            for (int i = 0; i < sensors.Length; i++)
            {
                if (sensors[i].SensorName == name) return sensors[i];
            }
            return null;
        }

        void ApplyCommandLineSize(string[] args)
        {
            if (args == null) return;
            for (int i = 0; i < args.Length - 1; i++)
            {
                int value;
                if (args[i] == WidthArgument && int.TryParse(args[i + 1], out value) && value > 0) m_Width = value;
                if (args[i] == HeightArgument && int.TryParse(args[i + 1], out value) && value > 0) m_Height = value;
            }
        }

        /// <summary>The vertical field of view that gives horizontalDegrees across a width x height picture.</summary>
        public static float VerticalFovDegrees(float horizontalDegrees, int width, int height)
        {
            float halfHorizontal = 0.5f * horizontalDegrees * Mathf.Deg2Rad;
            float halfVertical = Mathf.Atan(Mathf.Tan(halfHorizontal) * height / width);
            return 2f * halfVertical * Mathf.Rad2Deg;
        }
    }
}
