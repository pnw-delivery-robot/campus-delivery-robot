// SPDX-License-Identifier: Apache-2.0
//
// Walk around the campus in Play mode, the way a person would see it: eyes 1.7 m above the ground, W A S D to
// walk, the mouse to look, Shift to run, F to fly freely over everything and F again to land where you are.
// Added by PNW > Add Walk-Around Camera. This is how Jih looks at the campus in Unity.
//
//   click in the Game view   capture the mouse (Esc lets it go)
//   W A S D                  walk (1.4 m/s; Shift: 4 m/s)          in flight: fly where you look (10 m/s; Shift: 30)
//   F                        fly / land                            Space or E up, Q or Left Ctrl down (in flight)
//   C                        give W A S D to the cart and back (CartAgent drives from the keyboard when Python is
//                            not connected; while the walker has the keys, the cart stands still)
//
// WALKING: a CharacterController (0.3 m radius, 1.8 m tall) keeps you out of walls and up steps up to 0.35 m (a
// curb is 0.15 m); gravity pulls you down, and when you step off a curb a short ray down puts your feet on the
// ground below at once instead of letting you float off it. Your eyes are eyeHeight above your feet. Doors open
// for you (DoorController). FLYING: no collisions at all.
//
// INPUT: the Input System package when the project uses it, the old Input Manager otherwise; the same define
// pattern as CartAgent (ENABLE_INPUT_SYSTEM plus PNW_CAMPUS_SIM_INPUT_SYSTEM, which the package's asmdef sets
// through versionDefines when com.unity.inputsystem is installed; ENABLE_LEGACY_INPUT_MANAGER otherwise).
// Mouse: the Input System's delta is in pixels; the old manager's "Mouse X" / "Mouse Y" axes are pixels x 0.1 by
// default (Edit > Project Settings > Input Manager), so they are multiplied by 10 to feel the same.
//
// Compiles in Unity 6000.3.30f1, and CampusBatch puts it in the scene. Checked: com.unity.inputsystem 1.20.1 InputSystem/Runtime/Devices/Keyboard.cs (current, wKey,
// aKey, sKey, dKey, fKey, cKey, qKey, eKey, spaceKey, leftShiftKey, rightShiftKey, leftCtrlKey, escapeKey),
// Devices/Mouse.cs (current, leftButton), Devices/Pointer.cs (delta, a DeltaControl : Vector2Control),
// Controls/ButtonControl.cs (isPressed, wasPressedThisFrame), Controls/InputControl.cs (ReadValue());
// UnityCsReference 6000.3.30f1 Modules/InputLegacy/Input.bindings.cs (GetKey, GetKeyDown, GetAxisRaw,
// GetMouseButtonDown), Runtime/Export/Input/Cursor.bindings.cs (lockState, visible), Modules/IMGUI/GUI.cs
// (Label(Rect, string)), Runtime/Transform/ScriptBindings/Transform.bindings.cs (IsChildOf), Modules/Physics/
// ScriptBindings/CharacterController.bindings.cs (Move, isGrounded, radius, height, center, stepOffset,
// slopeLimit, skinWidth), Physics.bindings.cs (Raycast(Vector3, Vector3, out RaycastHit, float, int,
// QueryTriggerInteraction)).

using UnityEngine;
#if ENABLE_INPUT_SYSTEM && PNW_CAMPUS_SIM_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Pnw.CampusSim
{
    [AddComponentMenu("PNW Campus Sim/Walk-Around Camera")]
    [DisallowMultipleComponent]
    [RequireComponent(typeof(CharacterController))]
    public sealed class WalkAroundCamera : MonoBehaviour
    {
        public const float DefaultEyeHeight = 1.7f;

        [Tooltip("The camera, a child at eye height. PNW > Add Walk-Around Camera makes it.")]
        [SerializeField] Camera eye;
        [Tooltip("Eyes above the feet, metres.")]
        [SerializeField] float eyeHeight = DefaultEyeHeight;

        [Header("Speeds, m/s")]
        [SerializeField] float walkSpeed = 1.4f;
        [SerializeField] float runSpeed = 4.0f;
        [SerializeField] float flySpeed = 10f;
        [SerializeField] float flyFastSpeed = 30f;

        [Header("Mouse")]
        [Tooltip("Degrees of turn per pixel the mouse moves.")]
        [SerializeField] float degreesPerPixel = 0.12f;
        [SerializeField] bool invertY;

        [Header("Ground")]
        [Tooltip("When walking off a step, the feet go down to ground at most this far below, metres.")]
        [SerializeField] float snapDown = 0.4f;
        [SerializeField] float gravity = 9.81f;

        [Header("Start")]
        [Tooltip("Start flying instead of walking.")]
        [SerializeField] bool startFlying;
        [SerializeField] bool showHelp = true;

        static WalkAroundCamera s_Active;

        CharacterController m_Controller;
        float m_Yaw;
        float m_Pitch;
        float m_FallSpeed;
        bool m_Flying;
        bool m_CartHasKeys;
        bool m_WasGrounded;
        bool m_WarnedNoInput;

        /// <summary>
        /// True while an enabled walk-around camera has the keyboard: CartAgent then reads no W A S D. C hands the
        /// keys to the cart and back.
        /// </summary>
        public static bool OwnsKeyboard
        {
            get { return s_Active != null && s_Active.isActiveAndEnabled && !s_Active.m_CartHasKeys; }
        }

        /// <summary>The enabled walk-around camera, or null.</summary>
        public static WalkAroundCamera Current
        {
            get { return s_Active != null && s_Active.isActiveAndEnabled ? s_Active : null; }
        }

        public bool Flying { get { return m_Flying; } }
        public Camera Eye { get { return eye; } }
        public float EyeHeight { get { return eyeHeight; } }

        /// <summary>Called by PNW &gt; Add Walk-Around Camera.</summary>
        public void Configure(Camera eyeCamera, float height)
        {
            eye = eyeCamera;
            eyeHeight = height > 0f ? height : DefaultEyeHeight;
            if (eye != null) eye.transform.localPosition = new Vector3(0f, eyeHeight, 0f);
        }

        void Awake()
        {
            m_Controller = GetComponent<CharacterController>();
            if (eye == null) eye = GetComponentInChildren<Camera>();
            if (eye != null) eye.transform.localPosition = new Vector3(0f, eyeHeight, 0f);
            m_Yaw = transform.eulerAngles.y;
            m_Pitch = eye != null ? NormalisePitch(eye.transform.localEulerAngles.x) : 0f;
        }

        void OnEnable()
        {
            s_Active = this;
        }

        void OnDisable()
        {
            if (s_Active == this) s_Active = null;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
        }

        void Start()
        {
            SetFlying(startFlying);   // walking: drops the feet onto the ground below
        }

        static float NormalisePitch(float degrees)
        {
            return degrees > 180f ? degrees - 360f : degrees;
        }

        void Update()
        {
            InputFrame input = ReadInput();
            if (input.toggleCartKeys) m_CartHasKeys = !m_CartHasKeys;
            if (input.ringBell) LandmarkMotion.RingAll();
            if (input.toggleFly) SetFlying(!m_Flying);
            if (input.capture)
            {
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }

            if (input.release)
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }

            if (Cursor.lockState == CursorLockMode.Locked)
            {
                m_Yaw += input.look.x * degreesPerPixel;
                m_Pitch += (invertY ? 1f : -1f) * input.look.y * degreesPerPixel;
                m_Pitch = Mathf.Clamp(m_Pitch, -85f, 85f);
            }

            transform.rotation = Quaternion.Euler(0f, m_Yaw, 0f);
            if (eye != null) eye.transform.localRotation = Quaternion.Euler(m_Pitch, 0f, 0f);

            if (m_CartHasKeys)
            {
                input.move = Vector2.zero;
                input.vertical = 0f;
            }

            float dt = Time.deltaTime;
            if (m_Flying) Fly(input, dt);
            else Walk(input, dt);
        }

        void Walk(InputFrame input, float dt)
        {
            Vector3 wish = transform.right * input.move.x + transform.forward * input.move.y;
            if (wish.sqrMagnitude > 1f) wish.Normalize();
            float speed = input.fast ? runSpeed : walkSpeed;

            bool grounded = m_Controller.isGrounded;
            if (grounded && m_FallSpeed < 0f) m_FallSpeed = -1f;   // a small push keeps isGrounded true on slopes
            m_FallSpeed -= gravity * dt;

            m_Controller.Move((wish * speed + Vector3.up * m_FallSpeed) * dt);

            // Off a curb: put the feet on the ground just below instead of floating off it.
            if (m_WasGrounded && !m_Controller.isGrounded && m_FallSpeed <= 0f)
            {
                RaycastHit hit;
                Vector3 feet = transform.position + Vector3.up * 0.05f;
                if (Physics.Raycast(feet, Vector3.down, out hit, snapDown + 0.05f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                    && !IsMine(hit.collider))
                {
                    m_Controller.Move(Vector3.down * (hit.distance - 0.05f + m_Controller.skinWidth));
                }
            }

            m_WasGrounded = m_Controller.isGrounded;
        }

        void Fly(InputFrame input, float dt)
        {
            Transform look = eye != null ? eye.transform : transform;
            Vector3 wish = look.right * input.move.x + look.forward * input.move.y + Vector3.up * input.vertical;
            if (wish.sqrMagnitude > 1f) wish.Normalize();
            transform.position += wish * ((input.fast ? flyFastSpeed : flySpeed) * dt);
        }

        void SetFlying(bool flying)
        {
            m_Flying = flying;
            m_FallSpeed = 0f;

            // A disabled CharacterController collides with nothing, and Move does nothing.
            m_Controller.enabled = !flying;
            if (!flying) DropToGround(500f);
        }

        /// <summary>Puts the feet on the first ground straight below (within reach metres).</summary>
        public bool DropToGround(float reach)
        {
            RaycastHit hit;
            Vector3 from = transform.position + Vector3.up * 0.5f;
            if (!Physics.Raycast(from, Vector3.down, out hit, reach + 0.5f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            {
                return false;
            }

            bool was = m_Controller.enabled;
            m_Controller.enabled = false;   // a CharacterController overrides a Transform moved under it
            transform.position = hit.point + Vector3.up * m_Controller.skinWidth;
            m_Controller.enabled = was;
            m_WasGrounded = true;
            return true;
        }

        bool IsMine(Collider c)
        {
            return c != null && c.transform.IsChildOf(transform);
        }

        struct InputFrame
        {
            public Vector2 move;
            public Vector2 look;
            public float vertical;
            public bool fast;
            public bool toggleFly;
            public bool toggleCartKeys;
            public bool ringBell;
            public bool capture;
            public bool release;
        }

        InputFrame ReadInput()
        {
            InputFrame f = new InputFrame();
#if ENABLE_INPUT_SYSTEM && PNW_CAMPUS_SIM_INPUT_SYSTEM
            Keyboard keyboard = Keyboard.current;
            if (keyboard != null)
            {
                if (keyboard.wKey.isPressed) f.move.y += 1f;
                if (keyboard.sKey.isPressed) f.move.y -= 1f;
                if (keyboard.dKey.isPressed) f.move.x += 1f;
                if (keyboard.aKey.isPressed) f.move.x -= 1f;
                if (keyboard.spaceKey.isPressed || keyboard.eKey.isPressed) f.vertical += 1f;
                if (keyboard.qKey.isPressed || keyboard.leftCtrlKey.isPressed) f.vertical -= 1f;
                f.fast = keyboard.leftShiftKey.isPressed || keyboard.rightShiftKey.isPressed;
                f.toggleFly = keyboard.fKey.wasPressedThisFrame;
                f.toggleCartKeys = keyboard.cKey.wasPressedThisFrame;
                f.ringBell = keyboard.bKey.wasPressedThisFrame;
                f.release = keyboard.escapeKey.wasPressedThisFrame;
            }

            Mouse mouse = Mouse.current;
            if (mouse != null)
            {
                f.look = mouse.delta.ReadValue();
                f.capture = mouse.leftButton.wasPressedThisFrame;
            }
#elif ENABLE_LEGACY_INPUT_MANAGER
            if (Input.GetKey(KeyCode.W)) f.move.y += 1f;
            if (Input.GetKey(KeyCode.S)) f.move.y -= 1f;
            if (Input.GetKey(KeyCode.D)) f.move.x += 1f;
            if (Input.GetKey(KeyCode.A)) f.move.x -= 1f;
            if (Input.GetKey(KeyCode.Space) || Input.GetKey(KeyCode.E)) f.vertical += 1f;
            if (Input.GetKey(KeyCode.Q) || Input.GetKey(KeyCode.LeftControl)) f.vertical -= 1f;
            f.fast = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);
            f.toggleFly = Input.GetKeyDown(KeyCode.F);
            f.toggleCartKeys = Input.GetKeyDown(KeyCode.C);
            f.ringBell = Input.GetKeyDown(KeyCode.B);
            f.release = Input.GetKeyDown(KeyCode.Escape);
            f.capture = Input.GetMouseButtonDown(0);
            // The default "Mouse X" / "Mouse Y" axes are pixels x 0.1 (Input Manager sensitivity 0.1).
            f.look = new Vector2(Input.GetAxisRaw("Mouse X"), Input.GetAxisRaw("Mouse Y")) * 10f;
#else
            if (!m_WarnedNoInput)
            {
                m_WarnedNoInput = true;
                Debug.LogWarning("[WalkAroundCamera] no input: the project uses the Input System package and this assembly was "
                    + "built without PNW_CAMPUS_SIM_INPUT_SYSTEM (docs/unity/life.md, Walk-around camera).");
            }
#endif
            return f;
        }

        void OnGUI()
        {
            if (!showHelp) return;
            string keys = m_CartHasKeys
                ? "C: keys back to the walker (the cart has W A S D now)"
                : (Cursor.lockState == CursorLockMode.Locked ? "Esc: free the mouse" : "click: capture the mouse")
                  + "   W A S D: " + (m_Flying ? "fly" : "walk") + "   Shift: faster   F: " + (m_Flying ? "land" : "fly")
                  + (m_Flying ? "   Space/E up, Q/Ctrl down" : "") + "   C: give the keys to the cart";
            GUI.Label(new Rect(10f, 10f, 900f, 22f), keys + "   (simulation only)");
        }
    }
}
