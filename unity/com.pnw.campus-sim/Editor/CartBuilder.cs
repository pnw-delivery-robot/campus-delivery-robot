// PNW > Add Cart To Scene: builds a simple cart from cart.json in the open scene, ready for Python
// (unity_bridge) to see through its camera and drive it through ML-Agents.
//
// Where: at the root object "CartSpawn" (CampusSceneBuilder.CartSpawnName: the first route waypoint, facing
// along the route) when the scene has one, else at the world origin facing +Z. An existing cart (any object
// with a CartAgent) is removed first: unity_bridge drives one cart.
//
// What (all from cart.json, metres and kilograms; written by tools/unity_export.py from params/cart.yaml):
//   CampusCart                 Rigidbody (the body: body.mass at body.com; CartAgent sets mass, centre and the Gazebo
//                              cart's box inertia again at start),
//                              CartAgent, BehaviorParameters ("CampusCart", 4 vector observations, 3 continuous
//                              actions), DecisionRequester (every 5 physics steps, acting in between),
//                              CartCameraRig + CameraSensorComponent "ego"
//     Body                     the Gazebo cart's body boxes (tools/gen_model.py at gazebo-final) from cart.json body:
//       Frame, Bucket, Mast,   BoxColliders of the frame, the bucket, the mast and the post that carries the 3D LiDAR
//       FrontPost              and the camera, each with a cube primitive for looks. An older cart.json without body:
//                              one BoxCollider of the envelope (length x width, from the underside to envelope.height)
//     WheelLeft, WheelRight    SphereCollider of wheel.radius at (0, +-track_width/2, wheel.radius)
//       Tyre                   a cylinder primitive wheel.width wide, no collider
//     CasterLeft, CasterRight  SphereCollider of caster.radius at (pin_x - trail, +-pin_y, caster.radius)
//       Tyre                   a cylinder primitive caster.width wide, no collider
//                              In Play mode CartAgent takes these four off the body and makes them the running gear
//                              (Runtime/Bridge/CartRunningGear.cs): Rigidbodies on hinges, motors on the driven wheels,
//                              forks that swivel on the casters.
//     EgoCamera                Camera at sensors.camera.pose (made by CartCameraRig.Configure)
//   and on CampusCart also     LawnDrag (Runtime/Life/LawnDrag.cs: the lawn's rolling resistance on all four wheels,
//                              motor cap drivetrain.motor.continuous_torque) and a NavMeshObstacle the size of the
//                              envelope, not carving, so walking people (Pedestrians) steer round the cart
// Every cart-frame position goes through CartFrame (Runtime/Bridge/CartFrame.cs): cart x forward, y left, z up
// becomes Unity (-y, z, x); Unity is left-handed, x right, y up, z forward.
//
// Simplifications, all simulation only: a sphere of wheel.radius is wider than the tyre (the same circle in the
// wheel's plane); the body is the Gazebo cart's four boxes; no part is compared with the real cart.
//
// NEVER COMPILED OR RUN IN UNITY when written (10 Dec 2026). Unity Editor API checked against UnityCsReference
// 6000.0.86f1 (df94b56, which has the Editor sources); runtime API against 6000.3.30f1 (1f5017e) too;
// ML-Agents API against com.unity.ml-agents release/4.2.0 (82ce499). docs/unity/python-bridge.md has the list.

using System.Globalization;
using Unity.MLAgents;
using Unity.MLAgents.Actuators;
using Unity.MLAgents.Policies;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Pnw.CampusSim.Editor
{
    public static class CartBuilder
    {
        public const string MenuPath = "PNW/Add Cart To Scene";
        public const string CartJsonPath = CampusSceneBuilder.PackageRoot + "/Campus/cart.json";
        public const string CartObjectName = "CampusCart";
        public const int DecisionPeriod = 5;

        [MenuItem(MenuPath)]
        public static void AddCartToScene()
        {
            try
            {
                GameObject cart = Build();
                // Selection.bindings.cs: activeGameObject.
                Selection.activeGameObject = cart;
            }
            catch (CampusBuildException e)
            {
                Debug.LogError("[CartBuilder] " + e.Message);
                // EditorUtility.bindings.cs: DisplayDialog(string title, string message, string ok).
                EditorUtility.DisplayDialog("Add Cart To Scene", e.Message, "OK");
            }
        }

        /// <summary>Builds the cart and returns its root. Throws CampusBuildException with what to do.</summary>
        public static GameObject Build()
        {
            // Modules/AssetDatabase/Editor/ScriptBindings/AssetDatabase.bindings.cs: LoadAssetAtPath<T>(string).
            TextAsset json = AssetDatabase.LoadAssetAtPath<TextAsset>(CartJsonPath);
            if (json == null)
            {
                throw new CampusBuildException("No " + CartJsonPath + ". Run `python tools/unity_export.py` in the repo: it "
                    + "writes cart.json (and the campus) into unity/" + CampusSceneBuilder.PackageName + "/Campus/.");
            }
            CartConfig config;
            string problem;
            if (!CartConfig.TryParse(json, out config, out problem))
            {
                throw new CampusBuildException(problem);
            }
            CheckGeometry(config);

            float totalMass;
            Vector3 comCart;
            if (!config.TryTotalMassAndCom(out totalMass, out comCart, out problem))
            {
                throw new CampusBuildException(problem);
            }
            if (problem != null) Debug.LogWarning("[CartBuilder] " + problem);

            // Runtime/Export/SceneManager/SceneManager.bindings.cs: GetActiveScene(); Scene.cs: GetRootGameObjects().
            Scene scene = SceneManager.GetActiveScene();
            Undo.SetCurrentGroupName("Add Cart To Scene");
            int undoGroup = Undo.GetCurrentGroup();
            RemoveExistingCarts(scene);

            Transform spawn = FindRoot(scene, CampusSceneBuilder.CartSpawnName);
            Vector3 position = spawn != null ? spawn.position : Vector3.zero;
            Quaternion rotation = spawn != null ? spawn.rotation : Quaternion.identity;
            position += Vector3.up * CartAgent.GroundClearanceAtSpawn;   // wheels just above the ground, not in it

            var root = new GameObject(CartObjectName);
            // Editor/Mono/Undo/Undo.bindings.cs: RegisterCreatedObjectUndo(Object, string). Undoing it removes the
            // root and everything built under it below.
            Undo.RegisterCreatedObjectUndo(root, "Add Cart To Scene");
            root.transform.SetPositionAndRotation(position, rotation);

            // ---- body
            float bottom = BodyUnderside(config);
            float height = config.envelope.height - bottom;
            float centreX = 0.5f * (config.footprint.x_min + config.footprint.x_max);
            Vector3 envelopeCentre = CartFrame.ToUnityPosition(centreX, 0f, bottom + 0.5f * height);
            Vector3 envelopeSize = CartFrame.ToUnitySize(config.envelope.length, config.envelope.width, height);
            var body = Child(root.transform, "Body", Vector3.zero);
            string bodyShape = BodyBoxes(body.transform, config, envelopeCentre, envelopeSize);
            // ---- wheels and casters
            float half = 0.5f * config.drivetrain.track_width;
            Collider[] wheels =
            {
                Wheel(root.transform, "WheelLeft", 0f, half, config.wheel.radius, config.wheel.width),
                Wheel(root.transform, "WheelRight", 0f, -half, config.wheel.radius, config.wheel.width),
                Wheel(root.transform, "CasterLeft", config.caster.pin_x - config.caster.trail, config.caster.pin_y,
                    config.caster.radius, config.caster.width),
                Wheel(root.transform, "CasterRight", config.caster.pin_x - config.caster.trail, -config.caster.pin_y,
                    config.caster.radius, config.caster.width),
            };

            // ---- rigid body. Modules/Physics/ScriptBindings/Rigidbody.bindings.cs: mass, automaticCenterOfMass,
            // centerOfMass, interpolation, isKinematic, useGravity. CartAgent sets mass and centre again at start
            // from the same cart.json, so the two cannot drift apart.
            Rigidbody rigidbody = Undo.AddComponent<Rigidbody>(root);
            bool runningGear = config.HasRunningGear;
            rigidbody.mass = runningGear ? config.mass.body : totalMass;
            rigidbody.automaticCenterOfMass = false;
            rigidbody.centerOfMass = runningGear
                ? CartFrame.ToUnityPosition(config.mass.com[0], config.mass.com[1], config.mass.com[2])
                : CartFrame.ToUnityPosition(comCart.x, comCart.y, comCart.z);
            rigidbody.interpolation = RigidbodyInterpolation.None;   // see CartAgent.ConfigureBody
            rigidbody.isKinematic = false;
            rigidbody.useGravity = true;

            // ---- ML-Agents. Undo.AddComponent<T>(GameObject) also adds what [RequireComponent] asks for:
            // CartAgent needs a Rigidbody (there) and Agent needs BehaviorParameters (com.unity.ml-agents
            // Runtime/Agent.cs). In Edit mode no Awake runs: Agent and DecisionRequester are not [ExecuteAlways].
            CartAgent agent = Undo.AddComponent<CartAgent>(root);
            agent.CartJson = json;
            agent.WheelColliders = wheels;

            // Runtime/Policies/BehaviorParameters.cs: BehaviorName, TeamId, BehaviorType, BrainParameters;
            // BrainParameters.cs: VectorObservationSize, NumStackedVectorObservations, ActionSpec;
            // Actuators/ActionSpec.cs: MakeContinuous. CartAgent.Awake sets the same values again at runtime.
            BehaviorParameters behavior = root.GetComponent<BehaviorParameters>();
            behavior.BehaviorName = CartAgent.CampusBehaviorName;
            behavior.TeamId = 0;
            behavior.BehaviorType = BehaviorType.Default;   // Python when connected, else the keyboard (Heuristic)
            behavior.BrainParameters.VectorObservationSize = CartAgent.VectorObservationSize;
            behavior.BrainParameters.NumStackedVectorObservations = 1;
            behavior.BrainParameters.ActionSpec = ActionSpec.MakeContinuous(CartAgent.ActionSize);

            // Runtime/DecisionRequester.cs: public fields DecisionPeriod, TakeActionsBetweenDecisions; added after
            // the Agent (com.unity.ml-agents.tests RuntimeAPITest.cs: "DecisionRequester has to be added after Agent").
            DecisionRequester requester = Undo.AddComponent<DecisionRequester>(root);
            requester.DecisionPeriod = DecisionPeriod;
            requester.TakeActionsBetweenDecisions = true;

            // Camera child and the "ego" CameraSensorComponent, saved with the scene; Play mode finds them again.
            CartCameraRig rig = Undo.AddComponent<CartCameraRig>(root);
            rig.Configure(config);

            // ---- the lawn holds it back (Runtime/Life/LawnDrag.cs). Wheels in the order built above: two driven
            // wheels, then the casters; left is the cart's +y (CartFrame).
            LawnDrag lawn = Undo.AddComponent<LawnDrag>(root);
            float torque = config.drivetrain.motor != null ? config.drivetrain.motor.continuous_torque : 0f;
            lawn.Configure(
                new[] { wheels[0].transform, wheels[1].transform, wheels[2].transform, wheels[3].transform },
                new[] { config.wheel.radius, config.wheel.radius, config.caster.radius, config.caster.radius },
                new[] { LawnDrag.Left, LawnDrag.Right, LawnDrag.Left, LawnDrag.Right },
                new[] { true, true, false, false },
                torque, config.wheel.radius);
            if (torque <= 0f)
            {
                Debug.LogWarning("[CartBuilder] cart.json has no drivetrain.motor.continuous_torque: LawnDrag has no motor cap and the "
                    + "lawn will not slow the cart. Re-run tools/unity_export.py.");
            }

            // ---- people steer round it (Modules/AI/Components/NavMeshObstacle.bindings.cs: shape, size, center,
            // carving). Not carving: the cart moves, and a moving carved hole would be rebuilt all the time.
            NavMeshObstacle obstacle = Undo.AddComponent<NavMeshObstacle>(root);
            obstacle.shape = NavMeshObstacleShape.Box;
            obstacle.center = envelopeCentre;
            obstacle.size = envelopeSize;
            obstacle.carving = false;

            // Editor/Mono/EditorSceneManager.bindings.cs: MarkSceneDirty(Scene).
            EditorSceneManager.MarkSceneDirty(scene);
            Undo.CollapseUndoOperations(undoGroup);

            CultureInfo c = CultureInfo.InvariantCulture;
            Debug.Log(string.Format(c,
                "[CartBuilder] {0} at ({1:F3}, {2:F3}, {3:F3}) yaw {4:F1} deg ({5}); {6:F2} kg, centre of mass "
                + "(x {7:F3}, y {8:F3}, z {9:F3}) m in the cart frame; body {10:F2} x {11:F2} m from {12:F3} to {13:F3} m "
                + "({14}; {22}); camera {15} x {16}; behaviour {17}?team=0, {18} vector observations, {19} continuous "
                + "actions, a decision every {20} physics steps of {21:F3} s; {23}. Simulation only.",
                CartObjectName, position.x, position.y, position.z, rotation.eulerAngles.y,
                spawn != null ? "at " + CampusSceneBuilder.CartSpawnName : "no " + CampusSceneBuilder.CartSpawnName + " in the scene: world origin",
                totalMass, comCart.x, comCart.y, comCart.z, config.envelope.length, config.envelope.width, bottom,
                config.envelope.height, config.HasBodyFrame ? "underside from body.frame.z_min" : "underside = caster diameter, a stand-in: cart.json has no body.frame",
                rig.Width, rig.Height, CartAgent.CampusBehaviorName, CartAgent.VectorObservationSize, CartAgent.ActionSize,
                DecisionPeriod, Time.fixedDeltaTime, bodyShape,
                runningGear ? "physical running gear at start (CartRunningGear)" : "no running gear: cart.json lacks a number it needs, the first speed-set model drives"));
            return root;
        }

        /// <summary>
        /// Height of the body box's underside above the ground. cart.json schema 1 does not carry params/cart.yaml
        /// body.frame, so until it does the caster wheel's diameter stands in: the casters swivel under the frame,
        /// so the frame cannot be lower than their top (0.15 m against the YAML's 0.185 m frame z_min).
        /// </summary>
        static float BodyUnderside(CartConfig config)
        {
            if (config.HasBodyFrame) return config.body.frame.z_min;
            return 2f * config.caster.radius;
        }

        /// <summary>
        /// The body's colliders under body: the Gazebo cart's boxes (tools/gen_model.py at gazebo-final: frame, bucket, mast
        /// from the frame's top to mast.z_max, and the 2 cm post at the 3D LiDAR's x - 0.03 up to its height) when cart.json
        /// has body.frame and body.bucket, else one box of the envelope. Says which.
        /// </summary>
        static string BodyBoxes(Transform body, CartConfig config, Vector3 envelopeCentre, Vector3 envelopeSize)
        {
            if (!config.HasBodyBoxes)
            {
                BodyBox(body, "Envelope", envelopeCentre, envelopeSize);
                return "one envelope box: cart.json has no body.frame and body.bucket";
            }

            CartConfig.Box f = config.body.frame, b = config.body.bucket;
            BodyBox(body, "Frame", CartFrame.ToUnityPosition(0.5f * (f.x_min + f.x_max), 0f, 0.5f * (f.z_min + f.z_max)),
                CartFrame.ToUnitySize(f.x_max - f.x_min, f.y, f.z_max - f.z_min));
            BodyBox(body, "Bucket", CartFrame.ToUnityPosition(0.5f * (b.x_min + b.x_max), 0f, 0.5f * (b.z_min + b.z_max)),
                CartFrame.ToUnitySize(b.x_max - b.x_min, b.y, b.z_max - b.z_min));
            string say = "the Gazebo cart's frame and bucket";
            CartConfig.Mast m = config.body.mast;
            if (m != null && m.z_max > f.z_max)
            {
                BodyBox(body, "Mast", CartFrame.ToUnityPosition(m.x, m.y, 0.5f * (m.z_max + f.z_max)), CartFrame.ToUnitySize(0.02f, 0.02f, m.z_max - f.z_max));
                say += ", mast";
            }

            float[] lidar3d = config.sensors != null && config.sensors.lidar3d != null ? config.sensors.lidar3d.pose : null;
            if (lidar3d != null && lidar3d.Length == 6 && lidar3d[2] > f.z_max)
            {
                BodyBox(body, "FrontPost", CartFrame.ToUnityPosition(lidar3d[0] - 0.03f, lidar3d[1], 0.5f * (lidar3d[2] + f.z_max)),
                    CartFrame.ToUnitySize(0.02f, 0.02f, lidar3d[2] - f.z_max));
                say += ", front post";
            }

            return say + " boxes";
        }

        static void BodyBox(Transform body, string name, Vector3 centre, Vector3 size)
        {
            GameObject part = Child(body, name, centre);
            part.AddComponent<BoxCollider>().size = size;
            Visual(part.transform, name + "Visual", PrimitiveType.Cube, size, Quaternion.identity);
        }

        static void CheckGeometry(CartConfig config)
        {
            string missing = "";
            if (config.envelope.length <= 0f || config.envelope.width <= 0f || config.envelope.height <= 0f) missing += " envelope";
            if (config.footprint.x_max <= config.footprint.x_min) missing += " footprint";
            if (config.wheel.radius <= 0f || config.wheel.width <= 0f) missing += " wheel.radius/width";
            if (config.caster.radius <= 0f || config.caster.width <= 0f || config.caster.pin_y <= 0f) missing += " caster";
            if (!config.HasDriveLimits) missing += " drivetrain";
            if (!config.HasCameraPose || !config.HasCameraFov) missing += " sensors.camera";
            if (missing.Length > 0)
            {
                throw new CampusBuildException("cart.json lacks or has zero:" + missing + ". Re-run tools/unity_export.py.");
            }
            if (2f * config.caster.radius >= config.envelope.height)
            {
                throw new CampusBuildException("cart.json: the casters are taller than the envelope.");
            }
        }

        static void RemoveExistingCarts(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                // GameObject.bindings.cs: GetComponentsInChildren<T>(bool includeInactive).
                CartAgent[] agents = roots[i].GetComponentsInChildren<CartAgent>(true);
                for (int j = 0; j < agents.Length; j++)
                {
                    if (agents[j] == null) continue;
                    Debug.Log("[CartBuilder] removing the existing cart \"" + agents[j].gameObject.name + "\".");
                    // Undo.bindings.cs: DestroyObjectImmediate(Object).
                    Undo.DestroyObjectImmediate(agents[j].gameObject);
                }
            }
        }

        static Transform FindRoot(Scene scene, string name)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == name) return roots[i].transform;
            }
            return null;
        }

        static GameObject Child(Transform parent, string name, Vector3 localPosition)
        {
            var child = new GameObject(name);
            child.transform.SetParent(parent, false);
            child.transform.localPosition = localPosition;
            child.transform.localRotation = Quaternion.identity;
            return child;
        }

        /// <summary>A primitive for looks only: scaled to size, its own collider removed.</summary>
        static void Visual(Transform parent, string name, PrimitiveType type, Vector3 scale, Quaternion localRotation)
        {
            // Runtime/Export/Scripting/GameObject.bindings.cs: CreatePrimitive(PrimitiveType). A cube is 1 m on a
            // side; a cylinder is 1 m across and 2 m tall along its local +Y, which is why its Y scale is half
            // the width below. Each comes with a collider (Box, Capsule) that is removed here.
            GameObject visual = GameObject.CreatePrimitive(type);
            visual.name = name;
            Collider collider = visual.GetComponent<Collider>();
            if (collider != null) Object.DestroyImmediate(collider);
            visual.transform.SetParent(parent, false);
            visual.transform.localPosition = Vector3.zero;
            visual.transform.localRotation = localRotation;
            visual.transform.localScale = scale;
        }

        /// <summary>A wheel centred at (x, y, radius) in the cart frame: an unscaled sphere collider and a tyre.</summary>
        static Collider Wheel(Transform root, string name, float x, float y, float radius, float width)
        {
            GameObject wheel = Child(root, name, CartFrame.ToUnityPosition(x, y, radius));
            // SphereCollider.bindings.cs: radius. On an unscaled object, so the radius is metres.
            var sphere = wheel.AddComponent<SphereCollider>();
            sphere.radius = radius;
            // Math.bindings.cs: Quaternion.FromToRotation. The cylinder's axis (+Y) turned onto the axle.
            Quaternion axle = Quaternion.FromToRotation(Vector3.up, CartFrame.AxleDirection);
            Visual(wheel.transform, "Tyre", PrimitiveType.Cylinder, new Vector3(2f * radius, 0.5f * width, 2f * radius), axle);
            return sphere;
        }
    }
}
