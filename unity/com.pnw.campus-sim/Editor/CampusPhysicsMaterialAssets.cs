// SPDX-License-Identifier: Apache-2.0
//
// One PhysicsMaterial asset per row of CampusPhysicsMaterials.Table (Runtime/Campus/CampusPhysicsMaterials.cs), in
// Assets/Settings/CampusPhysics/Campus_<Name>.asset, rewritten from the table on every PNW > Build Campus Scene so
// the table stays the only source of the numbers. Every number is chosen, not measured.
//
// Runs in Unity 6000.3.30f1 since 10 Dec 2026 (log/LOG.md). Checked in UnityCsReference 6000.3.30f1: Modules/Physics/ScriptBindings/
// PhysicsMaterial.bindings.cs (PhysicsMaterial(string), dynamicFriction, staticFriction, bounciness,
// frictionCombine, bounceCombine), Collider.bindings.cs (sharedMaterial); Modules/AssetDatabase/Editor/
// ScriptBindings/AssetDatabase.bindings.cs (LoadAssetAtPath<T>, CreateAsset). A PhysicsMaterial is saved with the
// ".asset" extension: the AssetDatabase.CreateAsset manual page (6000.x) asks for a native extension, ".asset"
// for "arbitrary other assets".

using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Pnw.CampusSim.Editor
{
    public static class CampusPhysicsMaterialAssets
    {
        public const string Folder = "Assets/Settings/CampusPhysics";

        public static string PathFor(CampusFriction row)
        {
            return Folder + "/Campus_" + row.name + ".asset";
        }

        /// <summary>Loads or makes every material of the table and writes the table's numbers into it.</summary>
        public static Dictionary<CampusSurfaceKind, PhysicsMaterial> Ensure()
        {
            CampusSceneBuilder.EnsureFolder(Folder);
            Dictionary<CampusSurfaceKind, PhysicsMaterial> made = new Dictionary<CampusSurfaceKind, PhysicsMaterial>();
            for (int i = 0; i < CampusPhysicsMaterials.Table.Length; i++)
            {
                CampusFriction row = CampusPhysicsMaterials.Table[i];
                string path = PathFor(row);
                PhysicsMaterial material = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(path);
                if (material == null)
                {
                    material = new PhysicsMaterial("Campus_" + row.name);
                    Write(material, row);
                    AssetDatabase.CreateAsset(material, path);
                }
                else
                {
                    Write(material, row);
                    EditorUtility.SetDirty(material);
                }

                made[row.kind] = material;
            }

            return made;
        }

        static void Write(PhysicsMaterial material, CampusFriction row)
        {
            material.dynamicFriction = row.dynamicFriction;
            material.staticFriction = row.staticFriction;
            material.bounciness = row.bounciness;
            material.frictionCombine = PhysicsMaterialCombine.Average;
            material.bounceCombine = PhysicsMaterialCombine.Average;
        }

        /// <summary>Puts the material for this surface kind on a collider. False when the kind has none.</summary>
        public static bool Apply(Collider collider, CampusSurfaceKind kind, Dictionary<CampusSurfaceKind, PhysicsMaterial> materials)
        {
            if (collider == null || materials == null)
            {
                return false;
            }

            CampusFriction row;
            PhysicsMaterial material;
            if (!CampusPhysicsMaterials.TryGet(kind, out row) || !materials.TryGetValue(row.kind, out material))
            {
                return false;
            }

            collider.sharedMaterial = material;
            return true;
        }
    }
}
