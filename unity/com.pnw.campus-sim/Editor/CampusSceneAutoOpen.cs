// Opens the campus scene when the Editor starts on an empty, untitled scene, so that `unity open unity/CampusSim`
// shows the campus. Why: a project whose scene was built only in batch mode (CampusBatch through the Unity CLI)
// opens on an empty scene, because the Editor reopens the scenes of its last session (Library/
// LastSceneManagerSetup.txt) and batch runs leave that empty; on 10 Dec 2026 Jih opened the project and saw nothing.
//
// Never in batch mode, never over a scene someone has open or changed, at most once per Editor session
// (SessionState survives script reloads), and only when PNW > Build Campus Scene has made the scene.
// Unity API: InitializeOnLoadAttribute, EditorApplication.delayCall, SessionState.GetBool/SetBool,
// EditorSceneManager.OpenScene(string, OpenSceneMode), SceneManager.sceneCount, Scene.path, Scene.isDirty.
// Run in Unity 6000.3.30f1 on 10 Dec 2026. Simulation only.

using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Editor
{
    [InitializeOnLoad]
    static class CampusSceneAutoOpen
    {
        const string SessionKey = "Pnw.CampusSim.CampusSceneAutoOpenDone";

        static CampusSceneAutoOpen()
        {
            if (Application.isBatchMode || SessionState.GetBool(SessionKey, false)) return;
            EditorApplication.delayCall += OpenIfEmpty;
        }

        static void OpenIfEmpty()
        {
            SessionState.SetBool(SessionKey, true);
            if (Application.isBatchMode || EditorApplication.isPlayingOrWillChangePlaymode) return;
            if (SceneManager.sceneCount != 1) return;

            Scene active = SceneManager.GetActiveScene();
            if (!string.IsNullOrEmpty(active.path) || active.isDirty) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(CampusSceneBuilder.ScenePath) == null) return;

            EditorSceneManager.OpenScene(CampusSceneBuilder.ScenePath, OpenSceneMode.Single);
            Debug.Log("[CampusSim] opened " + CampusSceneBuilder.ScenePath
                + " because the Editor started on an empty scene. Simulation only.");
        }
    }
}
