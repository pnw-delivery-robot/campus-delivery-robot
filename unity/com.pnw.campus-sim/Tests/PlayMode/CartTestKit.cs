// SPDX-License-Identifier: Apache-2.0
//
// What the cart tests in Play mode share (CartDriveTests.cs, CartCampusTests.cs): load the campus scene that
// CampusBatch.BuildAll saved, take its cart (PNW > Add Cart To Scene: CartAgent, LawnDrag, sphere wheels), cut it
// loose from ML-Agents' decisions and drive it from the test through the same entry point Python uses,
// CartAgent.OnActionReceived (move m/s, strafe ignored, look deg/s to the right). The campus's walking people,
// cars, riders and car park are switched off: the Gazebo tests these replace had none.
//
// The cart drives on its physical running gear (Runtime/Bridge/CartRunningGear.cs, docs/unity/python-bridge.md):
// motored wheels with the params' torque law and tyre friction, casters that swivel and roll; the command goes in as
// two ramped wheel speeds, as the Gazebo diff-drive plugin took it. What a test cannot show is said by each test.
// Simulation only.

using System;
using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using Unity.MLAgents;
using Unity.MLAgents.Actuators;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Tests
{
    /// <summary>Drives a CartAgent every physics step with a forward speed and a turn rate, as Python would.</summary>
    public sealed class CartTestDriver : MonoBehaviour
    {
        /// <summary>Forward speed asked for, m/s.</summary>
        public float Forward;

        /// <summary>Turn rate asked for, rad/s, LEFT positive (ROS, the Gazebo tests); converted for CartAgent.</summary>
        public float TurnLeft;

        /// <summary>Called at the start of every physics step, before the command is sent: read the pose, steer.</summary>
        public Action Step;

        public CartAgent Agent;
        readonly float[] m_Continuous = new float[CartAgent.ActionSize];
        readonly int[] m_Discrete = new int[0];

        void FixedUpdate()
        {
            if (Agent == null) return;
            if (Step != null) Step();
            m_Continuous[CartAgent.MoveIndex] = Forward;
            m_Continuous[CartAgent.StrafeIndex] = 0f;
            m_Continuous[CartAgent.LookIndex] = -TurnLeft * Mathf.Rad2Deg;   // CartAgent: deg/s, right positive
            Agent.OnActionReceived(new ActionBuffers(m_Continuous, m_Discrete));
        }
    }

    /// <summary>The loaded campus and its cart.</summary>
    public sealed class CartRig
    {
        public CartAgent Agent;
        public Rigidbody Body;
        public CartTestDriver Driver;
        public LawnDrag Lawn;
        public CartConfig Config;
        public string LifeOff = "";

        /// <summary>Base link (on the ground under the middle of the drive axle) in Unity world coordinates.</summary>
        public Vector3 Position { get { return Agent.transform.position; } }

        /// <summary>Heading on the ground plan, radians, 0 east, growing to the left (ROS).</summary>
        public float Heading { get { return Agent.HeadingRadians(); } }

        /// <summary>Nose-down pitch in radians (the sense of the Gazebo brake test).</summary>
        public float PitchNoseDown { get { return Mathf.Asin(Mathf.Clamp(-Agent.transform.forward.y, -1f, 1f)); } }

        /// <summary>Roll in radians, left side up positive.</summary>
        public float Roll { get { return Mathf.Asin(Mathf.Clamp(-Agent.transform.right.y, -1f, 1f)); } }

        /// <summary>How upright the body is: 1 level, 0 on its side, negative upside down.</summary>
        public float Upright { get { return Agent.transform.up.y; } }

        public float ForwardSpeed { get { return Agent.ForwardSpeed(); } }

        /// <summary>Stops the cart's own drive state (its two wheel speeds) and puts it, with its wheels, on the ground at base.</summary>
        public void Place(Vector3 groundPoint, float unityYawDegrees)
        {
            Driver.Forward = 0f;
            Driver.TurnLeft = 0f;
            // CartAgent.OnEpisodeBegin teleports the cart to the scene's start as Python's reset does; PlaceAt then puts
            // the body and its running gear at the test's pose, still, with the two wheel speeds zeroed.
            Agent.OnEpisodeBegin();
            Vector3 at = groundPoint + Vector3.up * CartAgent.GroundClearanceAtSpawn;
            Quaternion rotation = Quaternion.AngleAxis(unityYawDegrees, Vector3.up);
            Agent.PlaceAt(at, rotation);
        }
    }

    public static class CartTestKit
    {
        public const string ScenePath = "Assets/Scenes/PnwHammondCampus.unity";
        public const string ManifestPath = "Packages/com.pnw.campus-sim/Campus/campus_manifest.json";

        /// <summary>Simulation runs this many times faster than real time; the physics step (0.02 s) is unchanged.</summary>
        public const float TimeScale = 40f;

        static readonly RaycastHit[] s_Hits = new RaycastHit[64];

        /// <summary>
        /// Loads the campus scene and hands back its cart, ready to be driven from the test. Ignores the test when the
        /// scene or the cart is missing (run CampusBatch.BuildAll first).
        /// </summary>
        public static IEnumerator Load(CartRig rig)
        {
#if UNITY_EDITOR
            if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(ScenePath) == null)
            {
                Assert.Ignore("No scene at " + ScenePath + ": run CampusBatch.BuildAll first.");
            }

            AsyncOperation load = UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath,
                new LoadSceneParameters(LoadSceneMode.Single));
            while (!load.isDone) yield return null;
            for (int i = 0; i < 3; i++) yield return null;
#else
            Assert.Ignore("Editor only.");
            yield break;
#endif
            rig.Agent = UnityEngine.Object.FindFirstObjectByType<CartAgent>();
            if (rig.Agent == null) Assert.Ignore("The campus scene has no cart: run CampusBatch.BuildAll (it adds one).");
            rig.Body = rig.Agent.GetComponent<Rigidbody>();
            rig.Lawn = rig.Agent.GetComponent<LawnDrag>();
            rig.Config = rig.Agent.Config;
            Assert.That(rig.Config, Is.Not.Null, "the cart has no cart.json");
            Assert.That(rig.Config.HasDriveLimits, "cart.json has no drive limits");
            Assert.That(rig.Agent.UsesRunningGear, "the cart has no physical running gear (see the CartAgent warning in the log)");

            // No decisions: ML-Agents would otherwise act every step with the keyboard's (zero) action.
            DecisionRequester requester = rig.Agent.GetComponent<DecisionRequester>();
            if (requester != null) UnityEngine.Object.DestroyImmediate(requester);
            rig.Driver = rig.Agent.gameObject.AddComponent<CartTestDriver>();
            rig.Driver.Agent = rig.Agent;
            rig.LifeOff = LifeOff();

            Time.timeScale = TimeScale;
            // The Academy's first step resets every agent (OnEpisodeBegin): let it happen before the test moves the cart.
            yield return WaitSim(0.2f);
        }

        /// <summary>Puts time back to normal. Call at the end of every test (also on failure: [TearDown]).</summary>
        public static void Restore()
        {
            Time.timeScale = 1f;
        }

        static string LifeOff()
        {
            int off = 0;
            List<GameObject> roots = new List<GameObject>();
            foreach (Pedestrians p in UnityEngine.Object.FindObjectsByType<Pedestrians>(FindObjectsSortMode.None)) roots.Add(p.gameObject);
            foreach (Traffic t in UnityEngine.Object.FindObjectsByType<Traffic>(FindObjectsSortMode.None)) roots.Add(t.gameObject);
            foreach (Cyclists c in UnityEngine.Object.FindObjectsByType<Cyclists>(FindObjectsSortMode.None)) roots.Add(c.gameObject);
            foreach (ParkingLots l in UnityEngine.Object.FindObjectsByType<ParkingLots>(FindObjectsSortMode.None)) roots.Add(l.gameObject);
            foreach (GameObject g in roots)
            {
                if (g.GetComponentInChildren<CartAgent>(true) != null) continue;
                if (g.activeSelf)
                {
                    g.SetActive(false);
                    off++;
                }
            }

            return off + " life object(s) off (people, cars, riders, car park)";
        }

        /// <summary>Waits until this much simulated time has passed (physics steps, not frames).</summary>
        public static IEnumerator WaitSim(float seconds)
        {
            float until = Time.fixedTime + seconds - 1e-4f;
            while (Time.fixedTime < until) yield return null;
        }

        /// <summary>
        /// The nearest surface straight below (x, from, z) that is not the cart (body or wheels): its height and what the campus says it
        /// is (None for test-track boxes). False when nothing is there.
        /// </summary>
        public static bool Ground(float x, float z, float from, Rigidbody ignore, out float height, out CampusSurfaceKind kind)
        {
            height = 0f;
            kind = CampusSurfaceKind.None;
            int count = Physics.RaycastNonAlloc(new Vector3(x, from, z), Vector3.down, s_Hits, 20f, Physics.DefaultRaycastLayers,
                QueryTriggerInteraction.Ignore);
            float nearest = float.MaxValue;
            bool found = false;
            CartAgent cart = ignore != null ? ignore.GetComponent<CartAgent>() : null;
            CartRunningGear gear = cart != null ? cart.RunningGear : null;
            for (int i = 0; i < count; i++)
            {
                Collider c = s_Hits[i].collider;
                if (c == null || (ignore != null && c.attachedRigidbody == ignore)) continue;
                if (gear != null && gear.Owns(c.attachedRigidbody)) continue;   // the cart's own wheels
                if (s_Hits[i].distance < nearest)
                {
                    nearest = s_Hits[i].distance;
                    height = s_Hits[i].point.y;
                    kind = CampusSurface.KindOf(s_Hits[i]);
                    found = true;
                }
            }

            return found;
        }

        /// <summary>A static box collider (no picture) under root, centre and size in Unity metres.</summary>
        public static GameObject Box(Transform root, string name, Vector3 centre, Vector3 size, Quaternion rotation)
        {
            GameObject box = new GameObject(name);
            box.transform.SetParent(root, false);
            box.transform.SetPositionAndRotation(centre, rotation);
            box.AddComponent<BoxCollider>().size = size;
            box.isStatic = true;
            return box;
        }

        /// <summary>campus_manifest.json as the scene was built from it.</summary>
        public static CampusManifest Manifest()
        {
#if UNITY_EDITOR
            TextAsset text = UnityEditor.AssetDatabase.LoadAssetAtPath<TextAsset>(ManifestPath);
            Assert.That(text, Is.Not.Null, "no " + ManifestPath);
            string error;
            CampusManifest manifest = CampusManifest.FromJson(text.text, out error);
            Assert.That(manifest, Is.Not.Null, error);
            return manifest;
#else
            return null;
#endif
        }

        public static string F(float v, int decimals = 2)
        {
            return v.ToString("F" + decimals, System.Globalization.CultureInfo.InvariantCulture);
        }
    }
}
