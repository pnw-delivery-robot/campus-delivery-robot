// SPDX-License-Identifier: Apache-2.0
//
// The cart's wheels as physics: two driven wheels on motors and two swivel casters, each its own Rigidbody on a
// hinge, rolling on the ground with tyre friction. CartAgent makes one at start from cart.json (when it has every
// number needed, CartConfig.HasRunningGear) and drives it every physics step. This replaces the first model, in
// which the body's speed was set every step and the wheels were frictionless spheres (docs/unity/python-bridge.md).
//
// WHAT IS BUILT (cart frame: x forward, y left, z up; CartFrame converts to Unity), after tools/gen_model.py's
// Gazebo cart at the tag gazebo-final, which the Gazebo tests drove:
//   driven wheel   at (0, +-track_width/2, wheel.radius): wheel.mass, a solid cylinder's inertia (radius, width),
//                  a hinge about the axle to the body, a motor on it (below); axle damping 0.01 N.m.s/rad
//   caster fork    at the swivel pin (pin_x, +-pin_y, caster.radius + 0.05): caster.fork_mass, inertia 3e-4, 3e-4,
//                  2e-4 kg.m2, a hinge about the body's vertical, swivel damping 0.005 N.m.s/rad
//   caster wheel   trail behind the pin (pin_x - trail, +-pin_y, caster.radius): caster.wheel_mass, a solid
//                  cylinder's inertia, a hinge about its axle to the fork, axle damping 0.002 N.m.s/rad
// The masses, sizes and positions are cart.json's (params/cart.yaml); the three dampings, the fork's inertia and the
// fork's height above the caster axle are CHOSEN, FROM THE GAZEBO MODEL (no params value; log/BLOCKERS.md asks Adrian,
// Ian and Hunter to confirm them). The tyres are the spheres CartBuilder made (a sphere of the wheel's radius: the same
// circle as the tyre in the wheel's own plane, so it meets a lip, a curb and a ramp as the tyre does; wider and round
// sideways, where Gazebo's were cylinders). Convex-mesh cylinders were tried (18 Dec, 48 and 16 flats) and dropped:
// coasting from 0.6 m/s with the motors off they slowed the cart at 0.6 m/s2 or more on the walk and on the lawn,
// where the spheres slow it at 0.085 m/s2 (the joints' damping): PhysX's convex-on-mesh rolling, not a tyre.
// The wheels and the casters roll; a caster swivels because the ground pushes its wheel sideways, behind the pin.
//
// TYRES: friction wheel.friction and caster.friction (0.9, "rubber on dry concrete, estimate", params), static and
// dynamic alike, combined with the ground by Maximum: the params' number is the contact's, whatever the campus
// table (CampusPhysicsMaterials) gives the ground. That is what the Gazebo cart had: in its DART build only the
// wheels' own friction counted (tools/campus_ground.py, "No grip number"). No rolling resistance (rigid tyres, as
// Gazebo); the lawn's is LawnDrag's.
//
// THE MOTORS: each driven wheel's hinge motor is a speed loop that pushes with at most the torque WheelMotor.Available
// gives at the wheel's present speed (the params' stall torque, no-load speed and simulator current limit, 4.59 N.m
// unless TorqueLimit is set otherwise). CartAgent ramps the two wheel speeds it asks for with drivetrain.max_accel
// and max_decel (DiffDrive), as the Gazebo diff-drive plugin did; whether the wheel gets there is up to the torque,
// the grip and what is in the way.
//
// The parts are not children of the cart's Transform (Unity moves no Rigidbody inside another one well): they live
// under their own root object, "<cart> running gear", in the cart's scene. Place() moves them with the body.
//
// Unity API (UnityCsReference 6000.3.30f1): Rigidbody.bindings.cs mass, centerOfMass, inertiaTensor,
// inertiaTensorRotation, solverIterations, solverVelocityIterations, maxAngularVelocity, sleepThreshold,
// angularVelocity, AddTorque, MovePosition, MoveRotation; HingeJoint (Modules/Physics/ScriptBindings/
// HingeJoint.bindings.cs) axis, anchor, connectedBody, autoConfigureConnectedAnchor, useMotor, motor, velocity;
// JointMotor targetVelocity (deg/s), force, freeSpin. Checked in Unity 6000.3.30f1 with a probe: a hinge motor's
// force is a torque in N.m (0.01 N.m on 0.005 kg.m2 for 0.2 s gave 0.398 rad/s), velocity is deg/s relative to the
// connected body, and a positive targetVelocity about +X turns the wheel about +X (forward, for a wheel whose +X is
// the cart's right). Simulation only.

using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim
{
    public sealed class CartRunningGear
    {
        /// <summary>Damping of a driven wheel's axle, N.m.s/rad. Chosen, from the Gazebo model (tools/gen_model.py).</summary>
        public const float DriveAxleDamping = 0.01f;

        /// <summary>Damping of a caster's swivel pin, N.m.s/rad. Chosen, from the Gazebo model.</summary>
        public const float SwivelDamping = 0.005f;

        /// <summary>Damping of a caster wheel's axle, N.m.s/rad. Chosen, from the Gazebo model.</summary>
        public const float CasterAxleDamping = 0.002f;

        /// <summary>A caster fork's moments of inertia about base_link x, y, z, kg.m2. Chosen, from the Gazebo model.</summary>
        public static readonly Vector3 ForkInertiaBaseLink = new Vector3(3e-4f, 3e-4f, 2e-4f);

        /// <summary>
        /// Solver iterations (position and velocity) for every part and the body. Ours, for Unity's default PGS solver:
        /// with fewer the joints and the tyres do not settle in a step, and a cart braked to a stop on a 1:12 ramp creeps
        /// down it (measured in 6000.3.30f1, still for 3 s then 2 s: 6/1 iterations 0.078 m/s, 30/10 0.039, 30/30 0.025,
        /// 100/100 0.017 falling to 0.005 by the end, 255/255 0.014 falling to 0.001). One cart, so the cost is small.
        /// </summary>
        public const int SolverIterations = 100;

        public const int SolverVelocityIterations = 100;

        /// <summary>Spin limit of a part, rad/s. Unity's default (50 in this project) is too low for nothing, but a caster at the top speed, 0.60 m/s, turns 8 rad/s.</summary>
        public const float MaxSpin = 200f;

        /// <summary>Contacts are made this far out, metres: at 0.60 m/s and 0.02 s a step the cart moves 1.2 cm.</summary>
        public const float TyreContactOffset = 0.02f;

        sealed class Part
        {
            public string name;
            public Rigidbody body;
            public HingeJoint joint;
            public Rigidbody parent;
            public Vector3 localAxis;     // the hinge's axis in the part's own frame
            public float damping;
            public Vector3 restPosition;  // in the cart body's frame (Unity axes)
            public Quaternion restRotation;
        }

        readonly Rigidbody m_Body;
        readonly GameObject m_Root;
        readonly List<Part> m_Parts = new List<Part>();
        readonly List<Collider> m_Colliders = new List<Collider>();
        PhysicsMaterial m_Tyre;
        PhysicsMaterial m_CasterTyre;
        Part m_Left;
        Part m_Right;
        float m_Radius;
        float m_Stall;
        float m_NoLoad;
        float m_DampedAt = -1f;
        bool m_Kinematic;

        /// <summary>The current limit of each driven wheel's motor, N.m (default: cart.json drivetrain.motor.sim_torque_limit).</summary>
        public float TorqueLimit { get; set; }

        /// <summary>The torque each motor was allowed in the last step, N.m (left, right).</summary>
        public float LeftTorqueCap { get; private set; }

        public float RightTorqueCap { get; private set; }

        /// <summary>The wheels' own speed at their tyres, m/s, forward positive (left, right), at the last Drive.</summary>
        public float LeftWheelSpeed { get; private set; }

        public float RightWheelSpeed { get; private set; }

        /// <summary>The mass of everything but the body: two wheels, two forks, two caster wheels, kg.</summary>
        public float PartsMass { get; private set; }

        /// <summary>The object that holds the parts.</summary>
        public GameObject Root { get { return m_Root; } }

        CartRunningGear(Rigidbody body, GameObject root)
        {
            m_Body = body;
            m_Root = root;
        }

        /// <summary>
        /// Builds the running gear for body from cart.json. wheels are CartBuilder's four sphere colliders in its order:
        /// left wheel, right wheel, left caster, right caster. They are taken off the body. Returns null and says why when
        /// it cannot be built; nothing is changed then.
        /// </summary>
        public static CartRunningGear TryBuild(Rigidbody body, CartConfig config, Collider[] wheels, out string problem)
        {
            problem = null;
            if (body == null || config == null || !config.HasRunningGear)
            {
                problem = "cart.json lacks a number the running gear needs (masses, wheel and caster sizes and friction, motor stall torque, no-load rpm, sim_torque_limit)";
                return null;
            }

            if (wheels == null || wheels.Length != 4)
            {
                problem = "the cart has " + (wheels == null ? 0 : wheels.Length) + " wheel colliders, not 4 (left, right, left caster, right caster)";
                return null;
            }

            for (int i = 0; i < 4; i++)
            {
                if (!(wheels[i] is SphereCollider))
                {
                    problem = "wheel collider " + i + " is missing or not a sphere";
                    return null;
                }
            }

            // Runtime/Export/Scripting/GameObject.bindings.cs, SceneManager.bindings.cs: MoveGameObjectToScene.
            GameObject root = new GameObject(body.name + " running gear");
            if (body.gameObject.scene.IsValid()) SceneManager.MoveGameObjectToScene(root, body.gameObject.scene);
            CartRunningGear gear = new CartRunningGear(body, root);
            gear.Build(config, wheels);
            return gear;
        }

        void Build(CartConfig c, Collider[] wheels)
        {
            m_Radius = c.wheel.radius;
            m_Stall = c.drivetrain.motor.stall_torque;
            m_NoLoad = WheelMotor.NoLoadRadPerSec(c.drivetrain.motor.no_load_rpm);
            TorqueLimit = c.drivetrain.motor.sim_torque_limit;

            m_Tyre = Tyre("CartTyre", c.wheel.friction);
            m_CasterTyre = Tyre("CartCasterTyre", c.caster.friction);

            Transform cart = m_Body.transform;
            float half = 0.5f * c.drivetrain.track_width;
            Vector3 wheelInertia = CylinderInertiaUnity(c.wheel.mass, c.wheel.radius, c.wheel.width);
            m_Left = Wheel("WheelLeft", wheels[0], cart, new Vector3(0f, half, c.wheel.radius), c.wheel.mass, wheelInertia, m_Tyre);
            m_Right = Wheel("WheelRight", wheels[1], cart, new Vector3(0f, -half, c.wheel.radius), c.wheel.mass, wheelInertia, m_Tyre);
            m_Left.damping = DriveAxleDamping;
            m_Right.damping = DriveAxleDamping;
            m_Left.joint.useMotor = true;
            m_Right.joint.useMotor = true;

            Vector3 casterInertia = CylinderInertiaUnity(c.caster.wheel_mass, c.caster.radius, c.caster.width);
            Vector3 forkInertia = InertiaToUnity(ForkInertiaBaseLink);
            for (int side = 1; side >= -1; side -= 2)
            {
                string name = side > 0 ? "Left" : "Right";
                Vector3 pin = new Vector3(c.caster.pin_x, side * c.caster.pin_y, c.caster.radius + CartConfig.GenModelForkAboveCasterAxle);
                GameObject forkObject = new GameObject("CasterFork" + name);
                Part fork = Attach(forkObject, cart, pin, c.caster.fork_mass, forkInertia, m_Body, Vector3.up);
                fork.name = forkObject.name;
                fork.damping = SwivelDamping;
                Collider caster = wheels[side > 0 ? 2 : 3];
                Part wheel = Attach(caster.gameObject, cart, new Vector3(c.caster.pin_x - c.caster.trail, side * c.caster.pin_y, c.caster.radius),
                    c.caster.wheel_mass, casterInertia, fork.body, Vector3.right);
                wheel.name = "Caster" + name;
                wheel.damping = CasterAxleDamping;
                Tread(caster, m_CasterTyre);
            }

            // The parts never touch the body or each other: their joints hold them where the real hubs are.
            // Physics.bindings.cs: IgnoreCollision(Collider, Collider, bool).
            Collider[] own = m_Body.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < m_Colliders.Count; i++)
            {
                for (int j = 0; j < own.Length; j++) Physics.IgnoreCollision(m_Colliders[i], own[j], true);
                for (int j = i + 1; j < m_Colliders.Count; j++) Physics.IgnoreCollision(m_Colliders[i], m_Colliders[j], true);
            }

            m_Kinematic = m_Body.isKinematic;
            SetKinematic(m_Kinematic);
        }

        Part Wheel(string name, Collider collider, Transform cart, Vector3 atBaseLink, float mass, Vector3 inertia, PhysicsMaterial tyre)
        {
            Part part = Attach(collider.gameObject, cart, atBaseLink, mass, inertia, m_Body, Vector3.right);
            part.name = name;
            Tread(collider, tyre);
            return part;
        }

        void Tread(Collider collider, PhysicsMaterial tyre)
        {
            // Collider.bindings.cs: sharedMaterial, contactOffset.
            collider.sharedMaterial = tyre;
            collider.contactOffset = TyreContactOffset;
            m_Colliders.Add(collider);
        }

        /// <summary>
        /// Moves go to atBaseLink on the cart, under the running gear's root, with a Rigidbody and a hinge about localAxis
        /// (its own frame, which starts lined up with the cart's) to parent.
        /// </summary>
        Part Attach(GameObject go, Transform cart, Vector3 atBaseLink, float mass, Vector3 inertia, Rigidbody parent, Vector3 localAxis)
        {
            Vector3 local = CartFrame.ToUnityPosition(atBaseLink.x, atBaseLink.y, atBaseLink.z);
            go.transform.SetParent(m_Root.transform, false);
            go.transform.SetPositionAndRotation(cart.position + cart.rotation * local, cart.rotation);
            go.transform.localScale = Vector3.one;

            Rigidbody rb = go.GetComponent<Rigidbody>();
            if (rb == null) rb = go.AddComponent<Rigidbody>();
            rb.mass = mass;
            rb.automaticCenterOfMass = false;
            rb.centerOfMass = Vector3.zero;
            rb.automaticInertiaTensor = false;
            rb.inertiaTensor = inertia;
            rb.inertiaTensorRotation = Quaternion.identity;
            rb.useGravity = true;
            rb.interpolation = RigidbodyInterpolation.None;
            rb.collisionDetectionMode = CollisionDetectionMode.Discrete;
            rb.solverIterations = SolverIterations;
            rb.solverVelocityIterations = SolverVelocityIterations;
            rb.maxAngularVelocity = MaxSpin;
            rb.sleepThreshold = 0f;

            HingeJoint hinge = go.AddComponent<HingeJoint>();
            hinge.autoConfigureConnectedAnchor = true;
            hinge.anchor = Vector3.zero;
            hinge.axis = localAxis;
            hinge.connectedBody = parent;
            hinge.enableCollision = false;

            Part part = new Part
            {
                body = rb,
                joint = hinge,
                parent = parent,
                localAxis = localAxis,
                restPosition = local,
                restRotation = Quaternion.identity,
            };
            m_Parts.Add(part);
            PartsMass += mass;
            return part;
        }

        static PhysicsMaterial Tyre(string name, float friction)
        {
            // PhysicsMaterial.bindings.cs: dynamicFriction, staticFriction, bounciness, frictionCombine, bounceCombine.
            // Maximum outranks the campus materials' Average, so the contact's friction is the tyre's.
            PhysicsMaterial m = new PhysicsMaterial(name);
            m.dynamicFriction = friction;
            m.staticFriction = friction;
            m.bounciness = 0f;
            m.frictionCombine = PhysicsMaterialCombine.Maximum;
            m.bounceCombine = PhysicsMaterialCombine.Minimum;
            return m;
        }

        /// <summary>A solid cylinder about its axle (tools/gen_model.py cyl_inertia_y), in a wheel's Unity axes (X is the axle).</summary>
        static Vector3 CylinderInertiaUnity(float mass, float radius, float width)
        {
            float side = mass * (3f * radius * radius + width * width) / 12f;
            float axle = 0.5f * mass * radius * radius;
            return new Vector3(axle, side, side);
        }

        /// <summary>Moments about base_link x, y, z to Unity's X (= -y), Y (= z), Z (= x).</summary>
        public static Vector3 InertiaToUnity(Vector3 baseLink)
        {
            return new Vector3(baseLink.y, baseLink.z, baseLink.x);
        }

        /// <summary>True for any Rigidbody of the running gear.</summary>
        public bool Owns(Rigidbody rb)
        {
            if (rb == null) return false;
            for (int i = 0; i < m_Parts.Count; i++)
            {
                if (m_Parts[i].body == rb) return true;
            }

            return false;
        }

        /// <summary>Adds every part's mass and moment (at its place on the cart, body frame, Unity axes) to m and moment.</summary>
        public void AddMasses(ref float m, ref Vector3 moment)
        {
            for (int i = 0; i < m_Parts.Count; i++)
            {
                m += m_Parts[i].body.mass;
                moment += m_Parts[i].body.mass * m_Parts[i].restPosition;
            }
        }

        /// <summary>
        /// One physics step: each driven wheel's motor aims at its speed at the tyre (m/s, forward positive) with the
        /// torque WheelMotor allows at the wheel's present speed; then the joints' damping.
        /// </summary>
        public void Drive(float leftSpeed, float rightSpeed)
        {
            if (m_Kinematic) return;
            LeftTorqueCap = Motor(m_Left, leftSpeed);
            RightTorqueCap = Motor(m_Right, rightSpeed);
            LeftWheelSpeed = m_Left.joint.velocity * Mathf.Deg2Rad * m_Radius;
            RightWheelSpeed = m_Right.joint.velocity * Mathf.Deg2Rad * m_Radius;
            Damp();
        }

        float Motor(Part wheel, float speed)
        {
            float target = m_Radius > 0f ? speed / m_Radius : 0f;            // rad/s, forward positive (about the wheel's +X)
            float omega = wheel.joint.velocity * Mathf.Deg2Rad;             // HingeJoint.velocity: deg/s, relative to the body
            float need = target - omega;
            float sign = Mathf.Abs(need) > 1e-4f ? Mathf.Sign(need) : (omega != 0f ? Mathf.Sign(omega) : 0f);
            float torque = WheelMotor.Available(omega, sign, m_Stall, m_NoLoad, TorqueLimit);
            // HingeJoint.bindings.cs: motor (JointMotor: targetVelocity in deg/s, force in N.m, freeSpin).
            wheel.joint.motor = new JointMotor { targetVelocity = target * Mathf.Rad2Deg, force = torque, freeSpin = false };
            return torque;
        }

        /// <summary>Viscous damping on every hinge, once per physics step, as a torque pair on the part and its parent.</summary>
        void Damp()
        {
            if (m_DampedAt == Time.fixedTime) return;
            m_DampedAt = Time.fixedTime;
            for (int i = 0; i < m_Parts.Count; i++)
            {
                Part p = m_Parts[i];
                if (p.damping <= 0f) continue;
                Vector3 axis = p.body.transform.TransformDirection(p.localAxis);
                float spin = Vector3.Dot(p.body.angularVelocity - p.parent.angularVelocity, axis);
                Vector3 torque = -p.damping * spin * axis;
                p.body.AddTorque(torque);
                p.parent.AddTorque(-torque);
            }
        }

        /// <summary>Puts every part where it belongs on a body at position, rotation; still, the motors asked for nothing.</summary>
        public void Place(Vector3 position, Quaternion rotation)
        {
            for (int i = 0; i < m_Parts.Count; i++)
            {
                Part p = m_Parts[i];
                Vector3 at = position + rotation * p.restPosition;
                Quaternion turn = rotation * p.restRotation;
                p.body.transform.SetPositionAndRotation(at, turn);
                p.body.position = at;
                p.body.rotation = turn;
                if (!p.body.isKinematic)
                {
                    p.body.linearVelocity = Vector3.zero;
                    p.body.angularVelocity = Vector3.zero;
                }
            }

            if (m_Left != null) m_Left.joint.motor = new JointMotor { targetVelocity = 0f, force = TorqueLimit, freeSpin = false };
            if (m_Right != null) m_Right.joint.motor = new JointMotor { targetVelocity = 0f, force = TorqueLimit, freeSpin = false };
        }

        /// <summary>A kinematic body carries kinematic parts (moved with it by Follow); a dynamic one, dynamic parts.</summary>
        public void SetKinematic(bool kinematic)
        {
            m_Kinematic = kinematic;
            for (int i = 0; i < m_Parts.Count; i++) m_Parts[i].body.isKinematic = kinematic;
        }

        /// <summary>For a kinematic body: moves the parts to where they belong on it at its next pose.</summary>
        public void Follow(Vector3 position, Quaternion rotation)
        {
            if (m_Body.isKinematic != m_Kinematic) SetKinematic(m_Body.isKinematic);
            if (!m_Kinematic) return;
            for (int i = 0; i < m_Parts.Count; i++)
            {
                Part p = m_Parts[i];
                p.body.MovePosition(position + rotation * p.restPosition);
                p.body.MoveRotation(rotation * p.restRotation);
            }
        }

        /// <summary>Removes the parts (and the wheels' colliders with them) and the tyre materials.</summary>
        public void Destroy()
        {
            if (m_Root != null) Object.Destroy(m_Root);
            if (m_Tyre != null) Object.Destroy(m_Tyre);
            if (m_CasterTyre != null) Object.Destroy(m_CasterTyre);
        }
    }
}
