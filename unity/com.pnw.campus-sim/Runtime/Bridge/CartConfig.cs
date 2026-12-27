// The part of cart.json that the Unity bridge reads.
//
// cart.json is written by tools/unity_export.py (function cart_json) from params/cart.yaml, with the YAML's
// field names; its key names below were checked against a real export (/tmp/ue_try/cart.json, schema 1,
// source commit 279700c, 10 Dec 2026). The cart's numbers live in params/cart.yaml and nowhere else
// (CLAUDE.md, rule 2): this file holds no fallback values. A missing field is reported and the feature that
// needs it stays off. The one formula copied from elsewhere is TryTotalMassAndCom, which repeats
// tools/gen_model.py mass_and_com so the Unity cart weighs what the Gazebo cart weighed.
//
// Units: metres, kilograms, seconds, radians; degrees only where a key ends in _deg.
// Frame: base_link, x forward, y left, z up (CartFrame.cs converts to Unity).
//
// Compiles in Unity since 10 Dec 2026 (log/LOG.md). JsonUtility's handling of missing keys is engine code that is not in the C#
// reference source, so every field is checked after parsing instead of trusted.

using System;
using UnityEngine;

namespace Pnw.CampusSim
{
    /// <summary>cart.json, fields named exactly as tools/unity_export.py writes them.</summary>
    [Serializable]
    public class CartConfig
    {
        public int schema;
        public bool simulation_only;
        public Meta meta = new Meta();
        public Envelope envelope = new Envelope();
        public MassSpec mass = new MassSpec();
        public WheelSpec wheel = new WheelSpec();
        public CasterSpec caster = new CasterSpec();
        public Drivetrain drivetrain = new Drivetrain();
        public Footprint footprint = new Footprint();
        public Sensors sensors = new Sensors();

        // params/cart.yaml "body", exported by tools/unity_export.py since 18 Dec 2026 (still schema 1: an older
        // cart.json simply lacks it, and CartBuilder then says which stand-in it used for the body's underside).
        public BodySpec body = new BodySpec();

        [Serializable]
        public class Meta
        {
            public string name;
            public string version;
        }

        [Serializable]
        public class Envelope
        {
            public float length;  // outer limits the whole cart must fit inside
            public float width;
            public float height;  // to the top of the GPS mast
        }

        [Serializable]
        public class MassSpec
        {
            public float body;            // everything except the wheels and casters
            public float wheel;           // one driven wheel with hub
            public float caster_wheel;    // one caster wheel
            public float caster_fork;     // one caster fork
            public float total_computed;  // written by the exporter: body + 2 wheel + 2 (caster_wheel + caster_fork)
            public float[] com;           // the BODY's centre of mass [x, y, z] (params/cart.yaml body.com)
        }

        [Serializable]
        public class WheelSpec
        {
            public float radius;
            public float width;
            public float mass;
            public float friction;
        }

        [Serializable]
        public class CasterSpec
        {
            public float pin_x;   // swivel pin, behind the axle (negative)
            public float pin_y;   // swivel pins at +pin_y and -pin_y
            public float radius;
            public float width;
            public float trail;   // wheel axle behind the pin
            public float wheel_mass;
            public float fork_mass;
            public float friction;
        }

        [Serializable]
        public class Drivetrain
        {
            public string layout;
            public float track_width;    // left wheel centre to right wheel centre
            public float max_speed;      // m/s, the fastest a wheel is driven
            public float service_speed;  // m/s, the normal driving speed
            public float max_accel;      // m/s2
            public float max_decel;      // m/s2, braking
            public Motor motor = new Motor();
        }

        /// <summary>drivetrain.motor: one wheel's gearmotor (params/cart.yaml). The physical drive's torque law (WheelMotor).</summary>
        [Serializable]
        public class Motor
        {
            public float mass;
            public float stall_torque;       // N.m at the wheel (gearbox output), from the datasheet
            public float continuous_torque;  // N.m the motor sustains; LawnDrag's cap in the old speed model
            public float no_load_rpm;        // at the wheel
            public float sim_torque_limit;   // N.m, the current limit of the simulated drive (Gazebo's default cap)
        }

        [Serializable]
        public class Footprint
        {
            public float x_min;       // rearmost point
            public float x_max;       // frontmost point
            public float half_width;
        }

        [Serializable]
        public class Sensors
        {
            public CameraSpec camera = new CameraSpec();
            public PoseSpec lidar3d = new PoseSpec();   // only its pose: CartBuilder's post for it (the Gazebo cart's front_post)
        }

        [Serializable]
        public class PoseSpec
        {
            public float[] pose;   // [x, y, z, roll, pitch, yaw] in base_link
        }

        [Serializable]
        public class CameraSpec
        {
            public float[] pose;   // [x, y, z, roll, pitch, yaw] in base_link
            public float rate;     // Hz
            public int width;      // pixels
            public int height;
            public float hfov_deg; // horizontal field of view, degrees
        }

        [Serializable]
        public class BodySpec
        {
            public Box frame = new Box();     // the 2020 extrusion frame
            public Box bucket = new Box();    // the cargo bucket on the top rails
            public Mast mast = new Mast();    // the rear post
            public float mass;                // repeats mass.body
            public float[] com;               // repeats mass.com
        }

        [Serializable]
        public class Mast
        {
            public float x;
            public float y;
            public float z_max;
        }

        [Serializable]
        public class Box
        {
            public float x_min;
            public float x_max;
            public float y;      // full width
            public float z_min;
            public float z_max;
        }

        /// <summary>tools/gen_model.py mass_and_com puts each caster fork's mass this far above its wheel's axle.</summary>
        public const float GenModelForkAboveCasterAxle = 0.05f;

        /// <summary>True when the four numbers the drive model needs are present and positive.</summary>
        public bool HasDriveLimits
        {
            get
            {
                return drivetrain != null && drivetrain.track_width > 0f && drivetrain.max_speed > 0f
                    && drivetrain.max_accel > 0f && drivetrain.max_decel > 0f;
            }
        }

        /// <summary>True when sensors.camera.pose has its six numbers.</summary>
        public bool HasCameraPose
        {
            get { return sensors != null && sensors.camera != null && sensors.camera.pose != null && sensors.camera.pose.Length == 6; }
        }

        /// <summary>True when sensors.camera.hfov_deg is a usable angle.</summary>
        public bool HasCameraFov
        {
            get { return sensors != null && sensors.camera != null && sensors.camera.hfov_deg > 0f && sensors.camera.hfov_deg < 180f; }
        }

        /// <summary>True when sensors.camera.width and height are both positive.</summary>
        public bool HasCameraSize
        {
            get { return sensors != null && sensors.camera != null && sensors.camera.width > 0 && sensors.camera.height > 0; }
        }

        /// <summary>True when params/cart.yaml body.frame was exported (not in schema 1).</summary>
        public bool HasBodyFrame
        {
            get { return body != null && body.frame != null && body.frame.z_max > body.frame.z_min && body.frame.y > 0f; }
        }

        /// <summary>True when params/cart.yaml body.bucket was exported too (the Gazebo body's second box and its inertia).</summary>
        public bool HasBodyBoxes
        {
            get { return HasBodyFrame && body.bucket != null && body.bucket.z_max > body.bucket.z_min && body.bucket.y > 0f; }
        }

        /// <summary>
        /// True when cart.json has every number the physical drive needs (CartRunningGear): the masses, the wheel and
        /// caster sizes, the track and the motor's stall torque, no-load speed and simulator torque cap.
        /// </summary>
        public bool HasRunningGear
        {
            get
            {
                return HasDriveLimits && mass != null && mass.body > 0f && mass.com != null && mass.com.Length == 3
                    && wheel != null && wheel.radius > 0f && wheel.mass > 0f && wheel.friction > 0f
                    && caster != null && caster.radius > 0f && caster.wheel_mass > 0f && caster.fork_mass > 0f && caster.friction > 0f
                    && caster.pin_y > 0f && drivetrain.motor != null && drivetrain.motor.stall_torque > 0f
                    && drivetrain.motor.no_load_rpm > 0f && drivetrain.motor.sim_torque_limit > 0f;
            }
        }

        /// <summary>
        /// The body's principal moments of inertia about its centre of mass in base_link axes (about x, y, z), as
        /// tools/gen_model.py gave the Gazebo cart: a solid box frame.x by frame.y by (bucket.z_max - frame.z_min) of
        /// bodyMass (the payload, when there is one, lumped in). False when cart.json has no body boxes.
        /// </summary>
        public bool TryBodyInertia(float bodyMass, out Vector3 inertiaBaseLink)
        {
            inertiaBaseLink = Vector3.zero;
            if (!HasBodyBoxes || bodyMass <= 0f) return false;
            float x = body.frame.x_max - body.frame.x_min;
            float y = body.frame.y;
            float z = body.bucket.z_max - body.frame.z_min;
            inertiaBaseLink = new Vector3(bodyMass * (y * y + z * z) / 12f, bodyMass * (x * x + z * z) / 12f, bodyMass * (x * x + y * y) / 12f);
            return true;
        }

        /// <summary>The speed used for keyboard driving: service_speed, or max_speed when that is missing.</summary>
        public float ServiceSpeed
        {
            get
            {
                if (drivetrain == null) return 0f;
                return drivetrain.service_speed > 0f ? drivetrain.service_speed : drivetrain.max_speed;
            }
        }

        /// <summary>
        /// Total mass and its centre in base_link, the way tools/gen_model.py mass_and_com works them out with
        /// no payload: the body at body.com, each driven wheel at (0, +-track/2, wheel.radius), each caster fork
        /// at (pin_x, +-pin_y, caster.radius + 0.05), each caster wheel at (pin_x - trail, +-pin_y, caster.radius).
        /// Returns false and says what is missing when cart.json lacks a number it needs.
        /// </summary>
        public bool TryTotalMassAndCom(out float total, out Vector3 comBaseLink, out string problem)
        {
            total = 0f;
            comBaseLink = Vector3.zero;
            problem = null;
            if (mass == null || mass.body <= 0f || mass.com == null || mass.com.Length != 3)
            {
                problem = "cart.json lacks mass.body or mass.com";
                return false;
            }
            if (wheel == null || wheel.mass <= 0f || wheel.radius <= 0f || drivetrain == null || drivetrain.track_width <= 0f)
            {
                problem = "cart.json lacks wheel.mass, wheel.radius or drivetrain.track_width";
                return false;
            }
            if (caster == null || caster.radius <= 0f || caster.wheel_mass <= 0f || caster.fork_mass <= 0f)
            {
                problem = "cart.json lacks caster.radius, caster.wheel_mass or caster.fork_mass";
                return false;
            }

            float half = 0.5f * drivetrain.track_width;
            float m = 0f;
            Vector3 moment = Vector3.zero;
            Add(ref m, ref moment, mass.body, new Vector3(mass.com[0], mass.com[1], mass.com[2]));
            for (int side = -1; side <= 1; side += 2)
            {
                Add(ref m, ref moment, wheel.mass, new Vector3(0f, side * half, wheel.radius));
                Add(ref m, ref moment, caster.fork_mass, new Vector3(caster.pin_x, side * caster.pin_y, caster.radius + GenModelForkAboveCasterAxle));
                Add(ref m, ref moment, caster.wheel_mass, new Vector3(caster.pin_x - caster.trail, side * caster.pin_y, caster.radius));
            }
            total = m;
            comBaseLink = moment / m;
            if (mass.total_computed > 0f && Mathf.Abs(mass.total_computed - total) > 0.01f)
            {
                problem = "the parts add up to " + total + " kg but cart.json says mass.total_computed = " + mass.total_computed;
            }
            return true;
        }

        static void Add(ref float m, ref Vector3 moment, float partMass, Vector3 at)
        {
            m += partMass;
            moment += partMass * at;
        }

        /// <summary>
        /// Parses cart.json. Returns false and says why when the asset is missing or is not JSON.
        /// A parsed config can still lack fields: check HasDriveLimits, HasCameraPose, HasCameraFov, HasCameraSize.
        /// </summary>
        public static bool TryParse(TextAsset asset, out CartConfig config, out string problem)
        {
            config = null;
            problem = null;
            if (asset == null)
            {
                problem = "no cart.json TextAsset is assigned";
                return false;
            }
            return TryParse(asset.text, out config, out problem);
        }

        /// <summary>Parses cart.json text. See TryParse(TextAsset, ...).</summary>
        public static bool TryParse(string json, out CartConfig config, out string problem)
        {
            config = null;
            problem = null;
            if (string.IsNullOrEmpty(json))
            {
                problem = "cart.json is empty";
                return false;
            }
            try
            {
                // UnityCsReference 6000.3 Modules/JSONSerialize/Public/JsonUtility.bindings.cs: FromJson<T>(string json).
                // Keys with no field here (lidar, most of lidar3d, the notes) are skipped by JsonUtility.
                config = JsonUtility.FromJson<CartConfig>(json);
            }
            catch (Exception e)
            {
                problem = "cart.json is not valid JSON: " + e.Message;
                return false;
            }
            if (config == null)
            {
                problem = "cart.json parsed to nothing";
                return false;
            }
            if (config.meta == null) config.meta = new Meta();
            if (config.envelope == null) config.envelope = new Envelope();
            if (config.mass == null) config.mass = new MassSpec();
            if (config.wheel == null) config.wheel = new WheelSpec();
            if (config.caster == null) config.caster = new CasterSpec();
            if (config.drivetrain == null) config.drivetrain = new Drivetrain();
            if (config.footprint == null) config.footprint = new Footprint();
            if (config.sensors == null) config.sensors = new Sensors();
            if (config.sensors.camera == null) config.sensors.camera = new CameraSpec();
            if (config.sensors.lidar3d == null) config.sensors.lidar3d = new PoseSpec();
            if (config.body == null) config.body = new BodySpec();
            if (config.body.frame == null) config.body.frame = new Box();
            if (config.body.bucket == null) config.body.bucket = new Box();
            if (config.body.mast == null) config.body.mast = new Mast();
            if (config.schema != 1)
            {
                Debug.LogWarning("[CartConfig] cart.json schema " + config.schema + "; this code was written for schema 1.");
            }
            return true;
        }
    }
}
