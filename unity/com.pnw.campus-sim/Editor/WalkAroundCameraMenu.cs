// SPDX-License-Identifier: Apache-2.0
//
// PNW > Add Walk-Around Camera: puts a WalkAroundCamera (Runtime/Life/WalkAroundCamera.cs) in the open scene so a
// person can walk the campus in Play mode. It stands 3 m behind CartSpawn (the route's start) looking the way the
// route goes, feet on the ground below, eyes 1.7 m up; without a CartSpawn, at the world origin. An existing
// walk-around camera is replaced. The camera is tagged MainCamera, sees 1.5 km (the campus is about 600 m
// across), gets an AudioListener when the scene has none, and URP post-processing when URP is active.
//
// Compiles in Unity 6000.3.30f1, and CampusBatch puts it in the scene. Checked in UnityCsReference 6000.3.30f1: Runtime/Export/Camera/Camera.bindings.cs
// (nearClipPlane, farClipPlane, fieldOfView, depth), Modules/Physics/ScriptBindings/CharacterController.bindings.cs
// (radius, height, center, stepOffset, slopeLimit, skinWidth), Physics.bindings.cs (Raycast), Editor/Mono/Undo/
// Undo.bindings.cs (RegisterCreatedObjectUndo, DestroyObjectImmediate), Selection.bindings.cs (activeGameObject),
// EditorSceneManager.bindings.cs (MarkSceneDirty).

using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Editor
{
    public static class WalkAroundCameraMenu
    {
        public const string MenuPath = "PNW/Add Walk-Around Camera";
        public const string ObjectName = "WalkAroundCamera";
        public const float BehindSpawnMetres = 3f;

        [MenuItem(MenuPath, false, 21)]
        static void AddFromMenu()
        {
            GameObject walker = Add();
            Selection.activeGameObject = walker;
            Debug.Log("[CampusSim] " + ObjectName + " at " + walker.transform.position + ". Press Play, click in the Game view, "
                + "then W A S D and the mouse; Shift runs, F flies, C gives the keys to the cart. Simulation only.");
        }

        /// <summary>Adds the walker to the active scene and returns it.</summary>
        public static GameObject Add()
        {
            Scene scene = SceneManager.GetActiveScene();
            Undo.SetCurrentGroupName("Add Walk-Around Camera");
            int undoGroup = Undo.GetCurrentGroup();

            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                WalkAroundCamera[] old = roots[i].GetComponentsInChildren<WalkAroundCamera>(true);
                for (int k = 0; k < old.Length; k++)
                {
                    if (old[k] != null) Undo.DestroyObjectImmediate(old[k].gameObject);
                }
            }

            Vector3 position = Vector3.zero;
            Quaternion facing = Quaternion.identity;
            roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == CampusSceneBuilder.CartSpawnName)
                {
                    Transform spawn = roots[i].transform;
                    Vector3 ahead = Vector3.ProjectOnPlane(spawn.forward, Vector3.up);
                    if (ahead.sqrMagnitude < 1e-6f) ahead = Vector3.forward;
                    ahead.Normalize();
                    position = spawn.position - ahead * BehindSpawnMetres;
                    facing = Quaternion.LookRotation(ahead, Vector3.up);
                }
            }

            // Feet on the ground: the first collider below a point 2 m up (the walk at the route's start).
            Physics.SyncTransforms();
            RaycastHit hit;
            if (Physics.Raycast(position + Vector3.up * 2f, Vector3.down, out hit, 10f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            {
                position = hit.point + Vector3.up * 0.02f;
            }

            GameObject walker = new GameObject(ObjectName);
            Undo.RegisterCreatedObjectUndo(walker, "Add Walk-Around Camera");
            walker.transform.SetPositionAndRotation(position, facing);

            CharacterController controller = walker.AddComponent<CharacterController>();
            controller.radius = 0.3f;
            controller.height = 1.8f;
            controller.center = new Vector3(0f, 0.9f + controller.skinWidth, 0f);
            controller.stepOffset = 0.35f;
            controller.slopeLimit = 45f;

            GameObject eyeObject = new GameObject("Eye");
            eyeObject.transform.SetParent(walker.transform, false);
            Camera eye = eyeObject.AddComponent<Camera>();
            eye.nearClipPlane = 0.05f;
            eye.farClipPlane = 1500f;
            eye.fieldOfView = 60f;
            eye.depth = 10f;
            eyeObject.tag = "MainCamera";
            if (Object.FindFirstObjectByType<AudioListener>() == null)
            {
                eyeObject.AddComponent<AudioListener>();
            }

            WalkAroundCamera walk = walker.AddComponent<WalkAroundCamera>();
            walk.Configure(eye, WalkAroundCamera.DefaultEyeHeight);
            CampusUrpSetup.EnablePostProcessing(eye);

            EditorSceneManager.MarkSceneDirty(scene);
            Undo.CollapseUndoOperations(undoGroup);
            return walker;
        }
    }
}
