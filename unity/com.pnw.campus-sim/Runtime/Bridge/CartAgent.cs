// The cart as an ML-Agents Agent: Python sees through its camera and drives it.
//
// BEHAVIOUR NAME  "CampusCart". Python sees "CampusCart?team=0": ML-Agents appends the team id
//                 (Runtime/Policies/BehaviorParameters.cs, FullyQualifiedBehaviorName: m_BehaviorName + "?team=" + TeamId).
//
// ACTIONS         3 continuous numbers, laid out as IndustryNav's signal [move, strafe, look]
//                 (IndustryNav nav/utils.py action2signal: "[move, strafe, look]", a float32 array of shape
//                 (1, 3), move at index 0, strafe at 1, look at 2; nav/config.py ACTION_SPACE_AGENTS: "turn right"
//                 is +22.5 and "turn left" is -22.5, so look is positive to the right).
//                   [0] move    forward speed, metres per second, forward positive
//                   [1] strafe  read and ignored: two driven wheels cannot move sideways
//                   [2] look    turn rate, degrees per second, positive to the RIGHT
//                 The layout and the signs are IndustryNav's. The sizes are not: IndustryNav's numbers are a
//                 distance and an angle per step for a walking character, ours are rates for a cart that tops
//                 out at drivetrain.max_speed. moveScale and lookScale (or the environment parameters
//                 move_scale and look_scale) rescale incoming numbers without rebuilding.
//                 unity_bridge/env.py takes (forward m/s, turn rad/s LEFT positive, as ROS) and converts.
//
// OBSERVATIONS    Two, sorted by name by ML-Agents (Runtime/Sensors/ISensor.cs SensorUtils.SortSensors,
//                 InvariantCulture), so Python gets them in this order; unity_bridge finds them by name anyway:
//                   "ego"                  the colour picture from CartCameraRig, (3, height, width)
//                   "VectorSensor_size4"   east (m), north (m), heading (rad), forward speed (m/s)
//                 (Runtime/Sensors/VectorSensor.cs names an unnamed VectorSensor "VectorSensor_size{n}".)
//                 East is Unity's +X, north is Unity's +Z (Runtime/Campus/CampusManifest.cs, CampusFrame),
//                 heading is 0 facing east and grows turning left (as ROS and the route tools).
//                 These four are the simulator's ground truth, not something the real cart can measure.
//
// REWARD          None is given: Python always reads 0. Episodes end only when Python asks (env.reset() or
//                 the side channel's ResetRequest); MaxStep is left at 0, no limit.
//
// PARAMETERS      read at the start of every episode, names as in IndustryNav
//                 (docs/scene_files_and_interfaces.md, "Environment Parameters"):
//                   spawn_x, spawn_y, spawn_z   Unity world position of the cart's origin. NaN or never sent:
//                                               keep the scene's own start position for that axis. spawn_x
//                                               and spawn_z without spawn_y: put the cart on the ground there.
//                   spawn_rot                   yaw in degrees, Unity's sense (0 faces +Z north, 90 faces +X east)
//                   use_ai_control              1 (default): the actions drive the cart. 0: the keyboard does
//                                               and the actions are ignored (Python can still watch).
//                 Ours, not IndustryNav's: move_scale, look_scale (default 1).
//                 ML-Agents keeps the last value Python sent for each name for the rest of the run
//                 (Runtime/SideChannels/EnvironmentParametersChannel.cs stores it in a dictionary).
//
// THE DRIVE       Physical, since 18 Dec 2026 (CartRunningGear.cs): the two driven wheels and the two swivel casters
//                 are Rigidbodies on hinges that roll on the ground with the tyres' friction (cart.json wheel.friction,
//                 caster.friction). Each driven wheel has a motor: a speed loop whose torque is held to what the
//                 gearmotor can give at the wheel's speed (WheelMotor.cs: params stall torque and no-load speed, with
//                 drivetrain.motor.sim_torque_limit as the current limit; WheelTorqueLimitNm changes it, as the Gazebo
//                 tests' --torque did). The command (forward m/s, turn rate) becomes two wheel speeds (DiffDrive.Mix)
//                 ramped with drivetrain.max_accel and max_decel (DiffDrive.Ramp: 1.0 and 2.5 m/s2), every physics
//                 step (every Academy step runs in FixedUpdate: Runtime/Academy.cs, AcademyFixedUpdateStepper), as
//                 the Gazebo cart's diff-drive plugin did. So a lip, a curb, a slope, grip or the lawn (LawnDrag, as
//                 forces at the wheels) decide how fast the cart really goes, and braking acts at the tyres. Body:
//                 body.mass at body.com with the Gazebo cart's box inertia (cart.json body). Not compared with the
//                 real cart; simulation only.
//                 When cart.json lacks a number the running gear needs, or the cart has no four wheel colliders, the
//                 first model is used instead and a warning says so: the body's forward speed and yaw rate SET every
//                 step from the ramped wheel speeds, frictionless wheels, LawnDrag's capped motor on the lawn.
//
// KEYBOARD        W A S D drive the cart when Python is not connected, unless a WalkAroundCamera in the scene has
//                 the keyboard (Runtime/Life/WalkAroundCamera.cs; C hands it to the cart and back).
//
// Compiles in Unity since 10 Dec 2026 (log/LOG.md). Checked against com.unity.ml-agents release/4.2.0 (82ce499, the package version
// pinned for this bridge; 4.1.0 at 4cd1bad and develop at 4649106 compared for every file named below) and
// UnityCsReference 6000.3.30f1 (1f5017e) and 6000.0.86f1 (df94b56); the comment above each call names the
// file. docs/unity/python-bridge.md lists what is and is not verified.

using System.Globalization;
using Unity.MLAgents;
using Unity.MLAgents.Actuators;
using Unity.MLAgents.Policies;
using Unity.MLAgents.Sensors;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM && PNW_CAMPUS_SIM_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Cart Agent")]
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody))]
    public class CartAgent : Agent
    {
        public const string CampusBehaviorName = "CampusCart";

        public const int ActionSize = 3;
        public const int MoveIndex = 0;
        public const int StrafeIndex = 1;
        public const int LookIndex = 2;

        public const int VectorObservationSize = 4;

        public const string SpawnXParameter = "spawn_x";
        public const string SpawnYParameter = "spawn_y";
        public const string SpawnZParameter = "spawn_z";
        public const string SpawnRotParameter = "spawn_rot";
        public const string UseAiControlParameter = "use_ai_control";
        public const string MoveScaleParameter = "move_scale";
        public const string LookScaleParameter = "look_scale";

        /// <summary>A cart put on the ground by spawn_x/spawn_z starts this far above it, so no wheel starts inside it.</summary>
        public const float GroundClearanceAtSpawn = 0.02f;

        /// <summary>The ground under a spawn point is looked for from this far above the scene's start height.</summary>
        public const float GroundSearchFrom = 200f;

        [Header("Cart")]
        [Tooltip("cart.json: params/cart.yaml as JSON (tools/unity_export.py). Without it the cart does not move.")]
        [SerializeField] TextAsset cartJson;

        [Tooltip("The wheel and caster sphere colliders, in this order: left wheel, right wheel, left caster, right caster. "
            + "At start they become the running gear's wheels (CartRunningGear). CartBuilder fills this in.")]
        [SerializeField] Collider[] wheelColliders = new Collider[0];

        [Header("Motors")]
        [Tooltip("Current limit of each driven wheel's motor, N.m at the wheel. 0: cart.json drivetrain.motor.sim_torque_limit "
            + "(4.59, half of stall). The Gazebo tests' --torque.")]
        [SerializeField] float wheelTorqueLimit;

        [Header("Stepping")]
        [Tooltip("Python is asked for a new action every this many physics steps. 5 steps of 0.02 s is 10 times a second. Used only when this component has to add the Decision Requester itself.")]
        [Range(1, 20)]
        [SerializeField] int decisionPeriod = 5;

        [Header("Action units")]
        [Tooltip("Metres per second for 1.0 of action[0] (move).")]
        [SerializeField] float moveScale = 1f;
        [Tooltip("Degrees per second for 1.0 of action[2] (look, positive to the right).")]
        [SerializeField] float lookScale = 1f;

        [Header("Keyboard (W A S D)")]
        [Tooltip("Turn rate for A and D, degrees per second. 57.3 is 1 rad/s, the default of tools/wasd_teleop.py.")]
        [SerializeField] float keyboardTurnRate = 57.3f;
        [Tooltip("S drives backwards at this share of the forward speed, as tools/wasd_teleop.py does.")]
        [Range(0f, 1f)]
        [SerializeField] float keyboardReverseShare = 0.5f;

        Rigidbody m_Body;
        CartConfig m_Config;
        CartCameraRig m_Rig;
        CampusSideChannel m_Channel;
        LawnDrag m_Lawn;

        bool m_SceneStartCaptured;
        Vector3 m_ScenePosition;
        Quaternion m_SceneRotation;

        bool m_AiControl = true;
        float m_MoveScale = 1f;
        float m_LookScale = 1f;

        float m_LeftSpeed;
        float m_RightSpeed;
        float m_ModelSpeed;
        float m_DrivenAt = -1f;
        CartRunningGear m_Gear;
        float m_PayloadMass;
        Vector3 m_PayloadAt;
        bool m_WarnedNoLimits;
        bool m_WarnedNoKeyboard;
        PhysicsMaterial m_WheelMaterial;

        /// <summary>The parsed cart.json, or null when it could not be read.</summary>
        public CartConfig Config { get { return m_Config; } }

        /// <summary>cart.json as a TextAsset. CartBuilder sets it; change it only in Edit mode.</summary>
        public TextAsset CartJson
        {
            get { return cartJson; }
            set { cartJson = value; }
        }

        /// <summary>The four wheel colliders (left, right, left caster, right caster). CartBuilder sets them.</summary>
        public Collider[] WheelColliders
        {
            get { return wheelColliders; }
            set { wheelColliders = value ?? new Collider[0]; }
        }

        /// <summary>True when the cart drives on its physical running gear (the normal case); false: the first, speed-set model.</summary>
        public bool UsesRunningGear { get { return m_Gear != null; } }

        /// <summary>The running gear, or null (UsesRunningGear).</summary>
        public CartRunningGear RunningGear { get { return m_Gear; } }

        /// <summary>
        /// Current limit of each driven wheel's motor, N.m at the wheel. Default cart.json drivetrain.motor.sim_torque_limit;
        /// the inspector's wheelTorqueLimit when set. Setting it at runtime acts from the next physics step.
        /// </summary>
        public float WheelTorqueLimitNm
        {
            get
            {
                if (m_Gear != null) return m_Gear.TorqueLimit;
                if (wheelTorqueLimit > 0f) return wheelTorqueLimit;
                return m_Config != null && m_Config.drivetrain != null && m_Config.drivetrain.motor != null ? m_Config.drivetrain.motor.sim_torque_limit : 0f;
            }
            set
            {
                wheelTorqueLimit = value;
                if (m_Gear != null) m_Gear.TorqueLimit = value;
            }
        }

        /// <summary>The payload in the bucket, kg (0: none).</summary>
        public float PayloadMass { get { return m_PayloadMass; } }

        // Runtime/Agent.cs: "protected internal virtual void Awake()", and its remarks: always call the base
        // version. From another assembly the override has to be written "protected override".
        // Unity calls Awake before OnEnable on the same component, and Agent.OnEnable() starts LazyInitialize(),
        // which makes the policy from the behaviour name and the action spec (BehaviorParameters.GeneratePolicy)
        // before it calls Initialize(). So the name and the spec are set here, not in Initialize().
        protected override void Awake()
        {
            base.Awake();
            ConfigureBehavior();
            EnsureDecisionRequester();
        }

        void ConfigureBehavior()
        {
            // Runtime/Agent.cs: [RequireComponent(typeof(BehaviorParameters))], so the component is there.
            BehaviorParameters behavior = GetComponent<BehaviorParameters>();

            // Runtime/Policies/BehaviorParameters.cs: the BehaviorName setter calls UpdateAgentPolicy(), which
            // calls Agent.ReloadPolicy(); that returns at once before the agent is initialised
            // (Agent.cs: "if (!m_Initialized) return").
            if (behavior.BehaviorName != CampusBehaviorName)
            {
                behavior.BehaviorName = CampusBehaviorName;
            }

            // Runtime/Policies/BrainParameters.cs: ActionSpec { get; set; }, public fields VectorObservationSize
            // and NumStackedVectorObservations. Runtime/Actuators/ActionSpec.cs: MakeContinuous(int).
            // Agent.cs reads the action spec in InitializeActuators(), before Initialize(), and the vector size
            // in InitializeSensors(), after it. ML-Agents' own test sets them from code the same way
            // (com.unity.ml-agents.tests/Tests/Runtime/RuntimeAPITest.cs).
            BrainParameters brain = behavior.BrainParameters;
            brain.ActionSpec = ActionSpec.MakeContinuous(ActionSize);
            brain.VectorObservationSize = VectorObservationSize;
            brain.NumStackedVectorObservations = 1;
        }

        void EnsureDecisionRequester()
        {
            DecisionRequester requester;
            if (TryGetComponent(out requester)) return;
            // Runtime/DecisionRequester.cs: [RequireComponent(typeof(Agent))], public fields DecisionPeriod and
            // TakeActionsBetweenDecisions; its Awake finds the Agent on the same GameObject, so it is added after
            // the agent exists (RuntimeAPITest.cs: "DecisionRequester has to be added after Agent").
            requester = gameObject.AddComponent<DecisionRequester>();
            requester.DecisionPeriod = decisionPeriod;
            // True: OnActionReceived runs on every physics step with the last action, which is what lets the
            // wheel speeds ramp between decisions.
            requester.TakeActionsBetweenDecisions = true;
        }

        // Runtime/Agent.cs: "public virtual void Initialize()", called from LazyInitialize() after the policy
        // is made and before InitializeSensors(). LazyInitialize runs again after the agent is disabled and
        // enabled (OnDisable sets m_Initialized = false), so everything here may run twice.
        public override void Initialize()
        {
            m_Body = GetComponent<Rigidbody>();
            if (!m_SceneStartCaptured)
            {
                m_SceneStartCaptured = true;
                m_ScenePosition = transform.position;
                m_SceneRotation = transform.rotation;
            }
            m_MoveScale = moveScale;
            m_LookScale = lookScale;

            string problem;
            if (!CartConfig.TryParse(cartJson, out m_Config, out problem))
            {
                m_Config = null;
                Debug.LogError("[CartAgent] " + problem + ". The cart will not move and the camera stays at the cart's origin.");
            }
            else if (!m_Config.HasDriveLimits)
            {
                Debug.LogError("[CartAgent] cart.json lacks drivetrain.track_width, max_speed, max_accel or max_decel. The cart will not move.");
            }

            ConfigureBody();
            BuildRunningGear();

            // Runtime/Life/LawnDrag.cs; null when the cart has none.
            m_Lawn = GetComponent<LawnDrag>();

            if (m_Channel == null)
            {
                m_Channel = CampusSideChannel.Acquire();
            }

            // The camera sensor has to exist before Agent.InitializeSensors() looks for SensorComponents
            // (GetComponentsInChildren<SensorComponent>() when BehaviorParameters.UseChildSensors, the default).
            if (!TryGetComponent(out m_Rig))
            {
                m_Rig = gameObject.AddComponent<CartCameraRig>();
            }
            m_Rig.Configure(m_Config);
        }

        void ConfigureBody()
        {
            // With interpolation on, Unity moves the Transform between physics steps towards the body's pose, so
            // during FixedUpdate, where the camera renders and the observations are read, the Transform lags
            // the body. Off, the Transform is the body's pose after every physics step.
            // UnityCsReference 6000.3 Modules/Physics/ScriptBindings/Rigidbody.bindings.cs: interpolation,
            // mass, automaticCenterOfMass, centerOfMass, isKinematic.
            if (m_Body.interpolation != RigidbodyInterpolation.None)
            {
                Debug.LogWarning("[CartAgent] Rigidbody interpolation turned off: the camera and the observations must see the physics pose.");
                m_Body.interpolation = RigidbodyInterpolation.None;
            }

            ApplyMass();
        }

        /// <summary>
        /// The body's mass, centre of mass and inertia from cart.json and the payload. With the running gear the body is
        /// body.mass (plus the payload) at body.com with the Gazebo cart's box inertia (tools/gen_model.py, the payload
        /// lumped in); the wheels and casters carry their own. Without it (the first model) the body carries all of it.
        /// </summary>
        void ApplyMass()
        {
            if (m_Config == null || m_Body == null) return;
            string problem;
            if (m_Gear != null)
            {
                float body = m_Config.mass.body + m_PayloadMass;
                Vector3 com = new Vector3(m_Config.mass.com[0], m_Config.mass.com[1], m_Config.mass.com[2]);
                com = (m_Config.mass.body * com + m_PayloadMass * m_PayloadAt) / body;
                m_Body.mass = body;
                m_Body.automaticCenterOfMass = false;
                m_Body.centerOfMass = CartFrame.ToUnityPosition(com.x, com.y, com.z);
                Vector3 inertia;
                if (m_Config.TryBodyInertia(body, out inertia))
                {
                    // Rigidbody.bindings.cs: inertiaTensor (setting it turns automaticInertiaTensor off), inertiaTensorRotation.
                    m_Body.inertiaTensor = CartRunningGear.InertiaToUnity(inertia);
                    m_Body.inertiaTensorRotation = Quaternion.identity;
                }
                else
                {
                    m_Body.automaticInertiaTensor = true;
                    Debug.LogWarning("[CartAgent] cart.json has no body.frame and body.bucket: the body's inertia comes from its colliders. Re-run tools/unity_export.py.");
                }
                return;
            }

            float total;
            Vector3 comCart;
            if (m_Config.TryTotalMassAndCom(out total, out comCart, out problem))
            {
                if (m_PayloadMass > 0f) comCart = (total * comCart + m_PayloadMass * m_PayloadAt) / (total + m_PayloadMass);
                m_Body.mass = total + m_PayloadMass;
                m_Body.automaticCenterOfMass = false;
                m_Body.centerOfMass = CartFrame.ToUnityPosition(comCart.x, comCart.y, comCart.z);
                if (problem != null) Debug.LogWarning("[CartAgent] " + problem);
            }
            else
            {
                Debug.LogError("[CartAgent] " + problem + ": the Rigidbody keeps the mass and centre of mass the scene gave it.");
            }
        }

        /// <summary>Makes the wheels physical (CartRunningGear), once; else the first model's frictionless wheels.</summary>
        void BuildRunningGear()
        {
            if (m_Gear != null || m_Body == null) return;
            string problem = "no cart.json";
            if (m_Config != null)
            {
                m_Gear = CartRunningGear.TryBuild(m_Body, m_Config, wheelColliders, out problem);
            }

            if (m_Gear != null)
            {
                if (wheelTorqueLimit > 0f) m_Gear.TorqueLimit = wheelTorqueLimit;
                // The body joins the parts' solver settings and never sleeps (one cart; a sleeping body ignores its motors).
                m_Body.solverIterations = CartRunningGear.SolverIterations;
                m_Body.solverVelocityIterations = CartRunningGear.SolverVelocityIterations;
                m_Body.sleepThreshold = 0f;
                ApplyMass();
                return;
            }

            Debug.LogWarning("[CartAgent] no running gear (" + problem + "): the first model drives the cart, its speed set every "
                + "step on frictionless wheels (docs/unity/python-bridge.md).");
            if (wheelColliders != null && wheelColliders.Length > 0)
            {
                if (m_WheelMaterial == null)
                {
                    // PhysicsMaterial.bindings.cs (Unity 6 name; PhysicMaterial before): PhysicsMaterial(string),
                    // dynamicFriction, staticFriction, frictionCombine. Minimum makes the contact frictionless
                    // whatever the ground's material says.
                    m_WheelMaterial = new PhysicsMaterial("CartWheelNoFriction");
                    m_WheelMaterial.dynamicFriction = 0f;
                    m_WheelMaterial.staticFriction = 0f;
                    m_WheelMaterial.frictionCombine = PhysicsMaterialCombine.Minimum;
                }
                for (int i = 0; i < wheelColliders.Length; i++)
                {
                    // Collider.bindings.cs: sharedMaterial.
                    if (wheelColliders[i] != null) wheelColliders[i].sharedMaterial = m_WheelMaterial;
                }
            }
        }

        /// <summary>
        /// Puts kg in the bucket at atBaseLink (base_link metres), lumped into the body as tools/gen_model.py did; 0 takes it
        /// out. LawnDrag's standing loads follow (its Prepare).
        /// </summary>
        public void SetPayload(float kg, Vector3 atBaseLink)
        {
            m_PayloadMass = Mathf.Max(0f, kg);
            m_PayloadAt = atBaseLink;
            ApplyMass();
            if (m_Lawn != null) m_Lawn.Prepare();
        }

        /// <summary>
        /// The whole cart's mass (body, payload, wheels, casters) and its centre in the body's frame (Unity axes, the frame
        /// of Rigidbody.centerOfMass), with the casters trailing straight back. False before the cart is set up.
        /// </summary>
        public bool TryWholeMassAndCom(out float mass, out Vector3 comLocal)
        {
            mass = 0f;
            comLocal = Vector3.zero;
            if (m_Body == null) return false;
            mass = m_Body.mass;
            Vector3 moment = m_Body.mass * m_Body.centerOfMass;
            if (m_Gear != null) m_Gear.AddMasses(ref mass, ref moment);
            if (mass <= 0f) return false;
            comLocal = moment / mass;
            return true;
        }

        void OnDestroy()
        {
            CampusSideChannel.Release(m_Channel);
            m_Channel = null;
            if (m_Gear != null)
            {
                m_Gear.Destroy();
                m_Gear = null;
            }
            if (m_WheelMaterial != null)
            {
                Destroy(m_WheelMaterial);
                m_WheelMaterial = null;
            }
        }

        // Runtime/Agent.cs: "public virtual void OnEpisodeBegin()". It runs when Python calls env.reset()
        // (Academy.cs OnResetCommand -> ForcedFullReset -> AgentForceReset -> Agent._AgentReset), at the first
        // Academy step, and after EndEpisode(). Python's parameters are already in: the communicator hands the
        // side-channel data over before the reset command (Communicator/RpcCommunicator.cs,
        // UpdateEnvironmentWithInput: ProcessSideChannelData, then SendCommandEvent).
        public override void OnEpisodeBegin()
        {
            // Academy.cs: Academy.Instance.EnvironmentParameters. EnvironmentParameters.cs:
            // GetWithDefault(string key, float defaultValue) returns the last value Python sent with
            // EnvironmentParametersChannel.set_float_parameter, or the default when it sent none.
            EnvironmentParameters parameters = Academy.Instance.EnvironmentParameters;
            float x = parameters.GetWithDefault(SpawnXParameter, float.NaN);
            float y = parameters.GetWithDefault(SpawnYParameter, float.NaN);
            float z = parameters.GetWithDefault(SpawnZParameter, float.NaN);
            float yaw = parameters.GetWithDefault(SpawnRotParameter, float.NaN);
            m_AiControl = parameters.GetWithDefault(UseAiControlParameter, 1f) > 0.5f;
            m_MoveScale = parameters.GetWithDefault(MoveScaleParameter, moveScale);
            m_LookScale = parameters.GetWithDefault(LookScaleParameter, lookScale);

            // A parameter Python never sent, or sent as NaN, leaves that part of the scene's own start pose.
            Vector3 position = m_ScenePosition;
            Quaternion rotation = m_SceneRotation;
            bool movedOnGround = false;
            if (!float.IsNaN(x)) { position.x = x; movedOnGround = true; }
            if (!float.IsNaN(z)) { position.z = z; movedOnGround = true; }
            if (!float.IsNaN(y))
            {
                position.y = y;
            }
            else if (movedOnGround)
            {
                float ground;
                if (TryGroundHeight(position.x, position.z, out ground))
                {
                    position.y = ground + GroundClearanceAtSpawn;
                }
                else
                {
                    Debug.LogWarning("[CartAgent] no ground under spawn x=" + position.x + " z=" + position.z
                        + "; keeping the scene's start height " + position.y + ".");
                }
            }
            if (!float.IsNaN(yaw)) rotation = Quaternion.AngleAxis(yaw, Vector3.up);
            Teleport(position, rotation);

            if (m_Channel != null)
            {
                float yawNow = UnityYawDegrees();
                m_Channel.SendSpawnAck(position, yawNow, m_AiControl);
                m_Channel.SendStatus(string.Format(CultureInfo.InvariantCulture,
                    "episode_begin x={0:F3} y={1:F3} z={2:F3} yaw_deg={3:F1} ai={4}",
                    position.x, position.y, position.z, yawNow, m_AiControl ? 1 : 0));
            }
        }

        /// <summary>
        /// The height of the lowest collider straight below (x, z), not counting this cart and triggers. The
        /// lowest, not the first: from above, a roof or a tree crown would be hit before the walk under it.
        /// </summary>
        bool TryGroundHeight(float x, float z, out float height)
        {
            height = 0f;
            Vector3 from = new Vector3(x, m_ScenePosition.y + GroundSearchFrom, z);
            // UnityCsReference 6000.3 Modules/Physics/ScriptBindings/Physics.bindings.cs:
            // RaycastAll(Vector3 origin, Vector3 direction, float maxDistance, int layerMask, QueryTriggerInteraction);
            // RaycastHit.bindings.cs: point, rigidbody (the hit collider's attachedRigidbody).
            RaycastHit[] hits = Physics.RaycastAll(from, Vector3.down, 2f * GroundSearchFrom, Physics.DefaultRaycastLayers,
                QueryTriggerInteraction.Ignore);
            bool found = false;
            for (int i = 0; i < hits.Length; i++)
            {
                if (m_Body != null && hits[i].rigidbody == m_Body) continue;
                if (m_Gear != null && m_Gear.Owns(hits[i].rigidbody)) continue;
                if (!found || hits[i].point.y < height)
                {
                    height = hits[i].point.y;
                    found = true;
                }
            }
            return found;
        }

        /// <summary>
        /// Puts the cart, standing still with its wheels and casters, at position (its base link) and rotation, and
        /// forgets the speeds the drive was ramping. For tests and tools; Python uses spawn_* and env.reset().
        /// </summary>
        public void PlaceAt(Vector3 position, Quaternion rotation)
        {
            Teleport(position, rotation);
        }

        void Teleport(Vector3 position, Quaternion rotation)
        {
            m_LeftSpeed = 0f;
            m_RightSpeed = 0f;
            m_ModelSpeed = 0f;
            // The Transform is set so the camera and the observations see the new pose in this step, the
            // Rigidbody so physics starts from it (UnityCsReference 6000.3 Runtime/Transform/ScriptBindings/
            // Transform.bindings.cs: SetPositionAndRotation; Modules/Physics/ScriptBindings/Rigidbody.bindings.cs:
            // position, rotation, linearVelocity, angularVelocity, isKinematic).
            // Unity 6 names: linearVelocity, not velocity (Rigidbody.deprecated.cs keeps velocity only as an alias).
            transform.SetPositionAndRotation(position, rotation);
            if (m_Body == null) return;
            m_Body.position = position;
            m_Body.rotation = rotation;
            if (!m_Body.isKinematic)
            {
                m_Body.linearVelocity = Vector3.zero;
                m_Body.angularVelocity = Vector3.zero;
            }
            if (m_Gear != null) m_Gear.Place(position, rotation);
        }

        // Runtime/Agent.cs: "public virtual void CollectObservations(VectorSensor sensor)". The number of values
        // must equal BrainParameters.VectorObservationSize (4, set in Awake). Sensors/VectorSensor.cs:
        // AddObservation(float).
        public override void CollectObservations(VectorSensor sensor)
        {
            Vector3 position = transform.position;
            sensor.AddObservation(position.x);          // [0] east, metres
            sensor.AddObservation(position.z);          // [1] north, metres
            sensor.AddObservation(HeadingRadians());    // [2] heading, radians, 0 = east, grows turning left
            sensor.AddObservation(ForwardSpeed());      // [3] metres per second, forward positive
        }

        // Runtime/Agent.cs: "public virtual void OnActionReceived(ActionBuffers actions)". With the Decision
        // Requester's TakeActionsBetweenDecisions on, it runs on every Academy step, which is every FixedUpdate
        // (Academy.cs, AcademyFixedUpdateStepper), so the time step is Time.fixedDeltaTime.
        public override void OnActionReceived(ActionBuffers actions)
        {
            if (m_Channel != null && m_Channel.ConsumeResetRequest())
            {
                // Agent.cs: EndEpisode() marks the episode done (Python sees this agent in TerminalSteps at the
                // next exchange) and calls OnEpisodeBegin().
                EndEpisode();
                return;
            }

            float forward;       // metres per second
            float turnRight;     // degrees per second
            if (m_AiControl)
            {
                // Actuators/IActionReceiver.cs: ActionBuffers.ContinuousActions is an ActionSegment<float>;
                // Actuators/ActionSegment.cs: Length and the indexer. The length is checked because the indexer
                // on an empty segment throws.
                ActionSegment<float> continuous = actions.ContinuousActions;
                forward = (continuous.Length > MoveIndex ? continuous[MoveIndex] : 0f) * m_MoveScale;
                turnRight = (continuous.Length > LookIndex ? continuous[LookIndex] : 0f) * m_LookScale;
            }
            else
            {
                float keyForward, keyRight;
                ReadKeyboard(out keyForward, out keyRight);
                forward = keyForward * KeyboardSpeed();
                turnRight = keyRight * keyboardTurnRate;
            }
            Drive(forward, turnRight * Mathf.Deg2Rad, Time.fixedDeltaTime);
        }

        void Drive(float forward, float yawRateRight, float dt)
        {
            if (m_Config == null || !m_Config.HasDriveLimits || m_Body == null)
            {
                if (!m_WarnedNoLimits)
                {
                    m_WarnedNoLimits = true;
                    Debug.LogWarning("[CartAgent] no drive limits from cart.json: actions are ignored.");
                }
                return;
            }
            if (float.IsNaN(forward) || float.IsInfinity(forward)) forward = 0f;
            if (float.IsNaN(yawRateRight) || float.IsInfinity(yawRateRight)) yawRateRight = 0f;

            CartConfig.Drivetrain limits = m_Config.drivetrain;
            float leftTarget, rightTarget;
            DiffDrive.Mix(forward, yawRateRight, limits.track_width, limits.max_speed, out leftTarget, out rightTarget);
            float leftBefore = m_LeftSpeed;
            float rightBefore = m_RightSpeed;
            m_LeftSpeed = DiffDrive.Ramp(m_LeftSpeed, leftTarget, limits.max_accel, limits.max_decel, dt);
            m_RightSpeed = DiffDrive.Ramp(m_RightSpeed, rightTarget, limits.max_accel, limits.max_decel, dt);
            if (m_Lawn != null && m_Gear == null)
            {
                // The first model only: a side on grass gets less than the ramp asked for when its motor cannot beat the
                // drag. With the running gear the lawn pushes on the wheels (LawnDrag) and the motors answer.
                m_Lawn.LimitWheelSpeeds(leftBefore, rightBefore, ref m_LeftSpeed, ref m_RightSpeed, dt);
            }

            float speed, yawRate;
            DiffDrive.Body(m_LeftSpeed, m_RightSpeed, limits.track_width, out speed, out yawRate);
            m_ModelSpeed = speed;
            m_DrivenAt = Time.fixedTime;

            Vector3 up = Vector3.up;
            Vector3 ahead = LevelForward();
            if (m_Body.isKinematic)
            {
                // A kinematic body is placed, not pushed: it goes through walls and does not fall.
                // Rigidbody.bindings.cs: MovePosition(Vector3), MoveRotation(Quaternion).
                // Positive yawRate is to the right: a positive angle about +Y in Unity.
                Quaternion nextRotation = Quaternion.AngleAxis(yawRate * Mathf.Rad2Deg * dt, up) * m_Body.rotation;
                Vector3 nextPosition = m_Body.position + ahead * (speed * dt);
                m_Body.MoveRotation(nextRotation);
                m_Body.MovePosition(nextPosition);
                if (m_Gear != null) m_Gear.Follow(nextPosition, nextRotation);
            }
            else if (m_Gear != null)
            {
                // The physical drive: the motors aim at the two ramped wheel speeds, with the torque they have.
                m_Gear.Follow(m_Body.position, m_Body.rotation);
                m_Gear.Drive(m_LeftSpeed, m_RightSpeed);
            }
            else
            {
                // The first model: the body keeps what physics gave it along the vertical (falling, being lifted by a
                // ramp) and about the other two axes; the forward speed and the yaw rate are ours, and the sideways speed
                // is zeroed every step (no slip). Vector3.cs: Dot, Project, ProjectOnPlane.
                Vector3 velocity = m_Body.linearVelocity;
                m_Body.linearVelocity = ahead * speed + up * Vector3.Dot(velocity, up);
                Vector3 spin = m_Body.angularVelocity;
                m_Body.angularVelocity = spin - Vector3.Project(spin, up) + up * yawRate;
            }
        }

        // Physics steps in which no action arrived (no Decision Requester, a paused trainer): the motors keep aiming at
        // the last wheel speeds, and the joints' damping still acts.
        void FixedUpdate()
        {
            if (m_Gear == null || m_Body == null || m_Body.isKinematic || m_DrivenAt == Time.fixedTime) return;
            m_Gear.Drive(m_LeftSpeed, m_RightSpeed);
        }

        // Runtime/Agent.cs: "public virtual void Heuristic(in ActionBuffers actionsOut)". ML-Agents calls it
        // instead of asking Python when no Python process is connected and no model is assigned, or when Behavior
        // Type is "Heuristic Only" (Policies/BehaviorParameters.cs, GeneratePolicy). Its remarks: write into the
        // segment that is passed in, do not make a new array.
        public override void Heuristic(in ActionBuffers actionsOut)
        {
            float keyForward, keyRight;
            ReadKeyboard(out keyForward, out keyRight);

            // The values go through OnActionReceived like Python's, so they are written in action units.
            ActionSegment<float> continuous = actionsOut.ContinuousActions;
            if (continuous.Length > MoveIndex)
            {
                continuous[MoveIndex] = m_MoveScale != 0f ? keyForward * KeyboardSpeed() / m_MoveScale : 0f;
            }
            if (continuous.Length > StrafeIndex)
            {
                continuous[StrafeIndex] = 0f;
            }
            if (continuous.Length > LookIndex)
            {
                continuous[LookIndex] = m_LookScale != 0f ? keyRight * keyboardTurnRate / m_LookScale : 0f;
            }
        }

        float KeyboardSpeed()
        {
            return m_Config != null ? m_Config.ServiceSpeed : 0f;
        }

        /// <summary>W and S as forward (+1, or minus the reverse share), D and A as right (+1) and left (-1).</summary>
        void ReadKeyboard(out float forward, out float right)
        {
            forward = 0f;
            right = 0f;
            bool w = false, a = false, s = false, d = false;

            // A walk-around camera in the scene uses the same keys; while it has them the cart stands still.
            if (WalkAroundCamera.OwnsKeyboard) return;

            // Unity defines ENABLE_INPUT_SYSTEM and ENABLE_LEGACY_INPUT_MANAGER from Player Settings, Active Input
            // Handling; both can be set at once (Input System manual, Installation; checked on the web, 1.11).
            // The new system's types are in another assembly, so its branch also needs PNW_CAMPUS_SIM_INPUT_SYSTEM,
            // a define the package's .asmdef sets through versionDefines when com.unity.inputsystem is installed
            // (the pattern of com.unity.ml-agents Runtime/Input/Unity.ML-Agents.Input.asmdef, MLA_INPUT_SYSTEM).
            // Without it this file still compiles and uses the old manager, or reads no keys.
#if ENABLE_INPUT_SYSTEM && PNW_CAMPUS_SIM_INPUT_SYSTEM
            // com.unity.inputsystem 1.20.1 InputSystem/Runtime/Devices/Keyboard.cs: Keyboard.current (null when no
            // keyboard is attached), wKey, aKey, sKey, dKey; Controls/ButtonControl.cs: isPressed.
            Keyboard keyboard = Keyboard.current;
            if (keyboard != null)
            {
                w = keyboard.wKey.isPressed;
                a = keyboard.aKey.isPressed;
                s = keyboard.sKey.isPressed;
                d = keyboard.dKey.isPressed;
            }
#elif ENABLE_LEGACY_INPUT_MANAGER
            // UnityCsReference 6000.3 Modules/InputLegacy/Input.bindings.cs: Input.GetKey(KeyCode).
            w = Input.GetKey(KeyCode.W);
            a = Input.GetKey(KeyCode.A);
            s = Input.GetKey(KeyCode.S);
            d = Input.GetKey(KeyCode.D);
#else
            if (!m_WarnedNoKeyboard)
            {
                m_WarnedNoKeyboard = true;
                Debug.LogWarning("[CartAgent] no keyboard: the project uses the Input System package and the "
                    + "assembly was built without PNW_CAMPUS_SIM_INPUT_SYSTEM (see docs/unity/python-bridge.md).");
            }
#endif
            if (w) forward += 1f;
            if (s) forward -= keyboardReverseShare;
            if (d) right += 1f;
            if (a) right -= 1f;
        }

        /// <summary>The cart's forward direction with any slope taken out, length 1.</summary>
        Vector3 LevelForward()
        {
            Vector3 ahead = Vector3.ProjectOnPlane(transform.forward, Vector3.up);
            return ahead.sqrMagnitude > 1e-8f ? ahead.normalized : Vector3.forward;
        }

        /// <summary>Heading in radians: 0 facing east (+X), pi/2 facing north (+Z), growing to the left.</summary>
        public float HeadingRadians()
        {
            Vector3 ahead = LevelForward();
            return Mathf.Atan2(ahead.z, ahead.x);
        }

        /// <summary>Yaw in degrees in Unity's sense: 0 facing +Z, positive to the right. The unit of spawn_rot.</summary>
        public float UnityYawDegrees()
        {
            Vector3 ahead = LevelForward();
            return Mathf.Atan2(ahead.x, ahead.z) * Mathf.Rad2Deg;
        }

        /// <summary>The forward speed the drive is aiming at now (the ramped command), metres per second.</summary>
        public float CommandedSpeed { get { return m_ModelSpeed; } }

        /// <summary>Speed along the cart's forward direction, metres per second.</summary>
        public float ForwardSpeed()
        {
            // A kinematic body is moved by MovePosition; what its velocity reads back is not in the C# source,
            // so the drive model's own speed is reported for it.
            if (m_Body == null || m_Body.isKinematic) return m_ModelSpeed;
            return Vector3.Dot(m_Body.linearVelocity, LevelForward());
        }
    }
}
