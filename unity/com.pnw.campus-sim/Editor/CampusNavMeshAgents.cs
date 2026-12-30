// SPDX-License-Identifier: Apache-2.0
//
// The second NavMesh agent type, for the cart, and the per-agent marks on the campus.
//
// WHY: the walk NavMesh is baked for Humanoid (a walking person) on walk surfaces only; roads are left out, so the
// route's stretch on the service drive west of the Student Union is off it (D-019, "Not decided"). The cart may
// drive on a road where its route crosses one. So the scene has two NavMeshSurfaces:
//   CampusNavMesh       Humanoid (agent type 0): walks; lawns, buildings, structures, furniture, trees and cars
//                       cut out. For people.
//   CampusNavMeshCart   "PNW Cart": walks AND roads; the same cut-outs, and curbs too. For the cart's planning.
// Roads and curbs carry a NavMeshModifier that affects only the cart's agent type (its m_AffectedAgents list), so
// the people's bake, which collects only marked objects, never sees them.
//
// HOW the agent type is made: as the AI Navigation package's own Navigation window does it (com.unity.ai.navigation
// 2.0.17 Editor/NavigationWindow.cs, AddAgentType and AgentTypeSettings): NavMesh.CreateSettings() adds an entry,
// then the project's NavMeshProjectSettings singleton (Unsupported.GetSerializedAssetInterfaceSingleton) is edited
// as a SerializedObject: m_Settings[i] (agentTypeID, agentRadius, agentHeight, agentClimb, agentSlope) and
// m_SettingNames[i]. It lands in ProjectSettings/NavMeshAreas.asset: commit that file. An existing type named
// "PNW Cart" is reused and its numbers rewritten.
//
// THE NUMBERS: radius = half the envelope's width + 2 cm (0.30 m for cart.json's 0.56 m); height = envelope height
// (0.875 m); step height 0.05 m, a third of a curb, so curbs stay walls but the bake can follow the 1:12 ramps; max
// slope 10 deg (a 1:12 ramp is 4.8 deg). Chosen from cart.json, not measured. The cart is not a NavMeshAgent:
// this mesh is for planning and for checking that the route lies on drivable ground.
//
// Runs in Unity 6000.3.30f1 since 10 Dec 2026 (log/LOG.md). Checked in UnityCsReference 6000.3.30f1: Modules/AI/NavMesh/NavMesh.bindings.cs
// (CreateSettings, GetSettingsCount, GetSettingsByIndex, GetSettingsNameFromID), Public/NavMeshBuildSettings.bindings.cs
// (agentTypeID); Editor/Mono/Unsupported.bindings.cs (GetSerializedAssetInterfaceSingleton(string));
// SerializedObject.bindings.cs (SerializedObject(Object), Update, FindProperty, ApplyModifiedPropertiesWithoutUndo);
// SerializedProperty.bindings.cs (arraySize, GetArrayElementAtIndex, FindPropertyRelative, intValue, floatValue,
// stringValue); com.unity.ai.navigation 2.0.17 Runtime/NavMeshModifier.cs (m_AffectedAgents, a List<int>; -1 first
// means all agent types; AffectsAgentType).

using UnityEditor;
using UnityEngine;
using UnityEngine.AI;
using Unity.AI.Navigation;

namespace Pnw.CampusSim.Editor
{
    public static class CampusNavMeshAgents
    {
        public const string CartAgentName = "PNW Cart";
        public const float DefaultCartRadius = 0.30f;
        public const float DefaultCartHeight = 0.9f;
        public const float CartStepHeight = 0.05f;
        public const float CartMaxSlopeDegrees = 10f;

        /// <summary>Radius and height for the cart's agent type from cart.json, or the defaults.</summary>
        public static void CartSize(CartConfig config, out float radius, out float height)
        {
            radius = DefaultCartRadius;
            height = DefaultCartHeight;
            if (config != null && config.envelope != null && config.envelope.width > 0f && config.envelope.height > 0f)
            {
                radius = 0.5f * config.envelope.width + 0.02f;
                height = config.envelope.height;
            }
        }

        /// <summary>The id of the "PNW Cart" agent type, made or updated with these numbers.</summary>
        public static int EnsureCartAgentType(float radius, float height, out bool created)
        {
            created = false;
            int id = 0;
            bool found = false;   // agent type ids can be negative (Unity 6000.3.30f1 made -1372625422), so no sentinel id
            int count = NavMesh.GetSettingsCount();
            for (int i = 0; i < count; i++)
            {
                NavMeshBuildSettings settings = NavMesh.GetSettingsByIndex(i);
                if (NavMesh.GetSettingsNameFromID(settings.agentTypeID) == CartAgentName)
                {
                    id = settings.agentTypeID;
                    found = true;
                    break;
                }
            }

            if (!found)
            {
                id = NavMesh.CreateSettings().agentTypeID;
                created = true;
            }

            Object projectSettings = Unsupported.GetSerializedAssetInterfaceSingleton("NavMeshProjectSettings");
            if (projectSettings == null)
            {
                throw new CampusBuildException("Unity returned no NavMeshProjectSettings, so the cart's agent type cannot be named. "
                    + "Add an agent type called \"" + CartAgentName + "\" by hand (Window > AI > Navigation, Agents) and build again.");
            }

            SerializedObject so = new SerializedObject(projectSettings);
            so.Update();
            SerializedProperty all = so.FindProperty("m_Settings");
            SerializedProperty names = so.FindProperty("m_SettingNames");
            if (all == null || names == null)
            {
                throw new CampusBuildException("NavMeshProjectSettings has no m_Settings or m_SettingNames (the fields the AI Navigation "
                    + "package's Navigation window edits). Add an agent type called \"" + CartAgentName + "\" by hand and build again.");
            }

            int index = -1;
            for (int i = 0; i < all.arraySize; i++)
            {
                SerializedProperty idProperty = all.GetArrayElementAtIndex(i).FindPropertyRelative("agentTypeID");
                if (idProperty != null && idProperty.intValue == id)
                {
                    index = i;
                    break;
                }
            }

            if (index < 0)
            {
                throw new CampusBuildException("The new NavMesh agent type " + id + " is not in NavMeshProjectSettings. Add an agent type "
                    + "called \"" + CartAgentName + "\" by hand (Window > AI > Navigation, Agents) and build again.");
            }

            if (names.arraySize < all.arraySize)
            {
                names.arraySize = all.arraySize;
            }

            // Builds before 10 Dec 2026 read a negative id as "none yet" and added a "PNW Cart" every time: keep this
            // one, remove the others (both arrays, from the end, so the indices below stay right).
            for (int i = all.arraySize - 1; i >= 0; i--)
            {
                if (i != index && names.GetArrayElementAtIndex(i).stringValue == CartAgentName)
                {
                    all.DeleteArrayElementAtIndex(i);
                    names.DeleteArrayElementAtIndex(i);
                    if (i < index) index--;
                }
            }

            SerializedProperty entry = all.GetArrayElementAtIndex(index);
            names.GetArrayElementAtIndex(index).stringValue = CartAgentName;
            SetFloat(entry, "agentRadius", radius);
            SetFloat(entry, "agentHeight", height);
            SetFloat(entry, "agentClimb", CartStepHeight);
            SetFloat(entry, "agentSlope", CartMaxSlopeDegrees);
            so.ApplyModifiedPropertiesWithoutUndo();
            return id;
        }

        static void SetFloat(SerializedProperty entry, string name, float value)
        {
            SerializedProperty p = entry.FindPropertyRelative(name);
            if (p != null)
            {
                p.floatValue = value;
            }
        }

        /// <summary>
        /// Makes a NavMeshModifier count for one agent type only (agentTypeId), or for all (-1). Its list of
        /// affected agents has no public setter in AI Navigation 2.0.17, so the serialized list is written.
        /// </summary>
        public static void SetAffectedAgent(NavMeshModifier modifier, int agentTypeId)
        {
            SerializedObject so = new SerializedObject(modifier);
            so.Update();
            SerializedProperty list = so.FindProperty("m_AffectedAgents");
            if (list == null)
            {
                throw new CampusBuildException("NavMeshModifier has no m_AffectedAgents field: this AI Navigation version differs from 2.0.17.");
            }

            list.arraySize = 1;
            list.GetArrayElementAtIndex(0).intValue = agentTypeId;
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
