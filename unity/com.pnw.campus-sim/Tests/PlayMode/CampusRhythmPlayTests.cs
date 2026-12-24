// SPDX-License-Identifier: Apache-2.0
//
// Play mode: the day's rhythm in the scene PNW > Build Campus Scene saved (docs/unity/life.md, "The day's rhythm",
// "Through the doors", "Inside"). The clock is put at 10:49:30 on a weekday and run ten times faster: at 10:50 the
// 10:00 classes end and people come out of building doors (a door opens for them), and some walk in for 11:00. Then
// the clock is put at 21:30: no class change, fewer people about, and, with the private interiors layer, fewer lights
// inside than in the day. Logs the mean milliseconds per frame (Editor overhead included) during the change. Only
// while decoration is on (CampusLife.DecorOn) and the walkway graph has doors. Every number is chosen. Simulation
// only.

using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Pnw.CampusSim.Tests
{
    public sealed class CampusRhythmPlayTests
    {
        const string ScenePath = "Assets/Scenes/PnwHammondCampus.unity";

        [UnityTest]
        public IEnumerator ClassChange_PeopleComeOutOfDoors_AndNightIsQuiet()
        {
#if UNITY_EDITOR
            if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(ScenePath) == null)
            {
                Assert.Ignore("No scene at " + ScenePath + ": run CampusBatch.BuildAll first.");
            }

            AsyncOperation load = UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
            while (!load.isDone) yield return null;
            for (int i = 0; i < 5; i++) yield return null;

            Pedestrians people = Object.FindFirstObjectByType<Pedestrians>();
            CampusClock clock = CampusClock.Active;
            if (!CampusLife.DecorOn || people == null || clock == null || !people.OnGraph || people.PortalCount == 0)
            {
                Assert.Ignore("No decoration, people, clock or doors on the walkway graph in this scene.");
            }

            Assert.IsTrue(people.FollowsTheDay, "people do not follow the day");
            Assert.IsFalse(clock.Weekend, "the scene is saved at a weekend");
            for (int p = 0; p < people.PortalCount; p++)
            {
                Assert.That(Vector3.Distance(people.PortalInside(p), people.PortalDoor(p)), Is.InRange(0.9f, 6f), "portal " + p + ": inside point");
            }

            CampusInteriorLife inside = Object.FindFirstObjectByType<CampusInteriorLife>();

            clock.SetNow(10f + 49.5f / 60f, 10f);
            int framesAtChange = 0, mostOpen = 0;
            float realStart = Time.realtimeSinceStartup;
            double secondsOfDay;
            float scale;
            while (CampusClock.TryGetSecondsOfDay(out secondsOfDay, out scale) && secondsOfDay < 10.0 * 3600.0 + 52.0 * 60.0)
            {
                int open = 0;
                for (int p = 0; p < people.PortalCount; p++)
                {
                    DoorController door = people.PortalController(p);
                    if (door != null && door.Openness > 0.5f) open++;
                }

                mostOpen = Mathf.Max(mostOpen, open);
                framesAtChange++;
                yield return null;
            }

            float msPerFrame = 1000f * (Time.realtimeSinceStartup - realStart) / Mathf.Max(1, framesAtChange);
            string say = "10:52: " + people.WaveSent + " of " + people.WaveOut + " out of doors, " + people.WaveArrived + " arrived, "
                + people.People.Count + " people, most doors open at once " + mostOpen;
            Assert.That(people.WaveOut, Is.GreaterThan(0), "no class change at 10:50");
            Assert.That(people.WaveSent, Is.GreaterThanOrEqualTo(Mathf.Min(people.WaveOut, 3)), say);
            Assert.That(mostOpen, Is.GreaterThan(0), "no door opened for the people coming out: " + say);
            int peopleAtChange = people.People.Count;
            int insideByDay = 0, lightsByDay = 0;
            if (inside != null && inside.Running)
            {
                int seated, standing;
                inside.CountPeople(out seated, out standing);
                insideByDay = seated + standing;
                lightsByDay = inside.LightsOn;
                say += "; inside " + seated + " seated, " + standing + " standing, lights " + lightsByDay + " of " + inside.LightGroupCount;
                Assert.That(insideByDay, Is.GreaterThan(0), "nobody inside at 10:50");
            }

            clock.SetNow(21.5f, 10f);
            double night = CampusLife.SimTime;
            while (CampusLife.SimTime - night < 12.0) yield return null;
            say += "; 21:32: " + people.WandererCount + " about, " + people.People.Count + " people";
            Assert.That(people.WaveOut, Is.EqualTo(0), "a class change at 21:30");
            Assert.That(people.WandererCount, Is.LessThan(Mathf.Max(4, peopleAtChange)), "as busy at night as at the change: " + say);
            if (inside != null && inside.Running)
            {
                int seated, standing;
                inside.CountPeople(out seated, out standing);
                say += "; inside " + (seated + standing) + ", lights " + inside.LightsOn + " of " + inside.LightGroupCount;
                Assert.That(inside.LightsOn, Is.LessThan(lightsByDay), "as many lights inside at night as by day: " + say);
                Assert.That(inside.LightsOn, Is.GreaterThan(0), "every light out at night (stairs and corridors stay lit)");
                Assert.That(seated + standing, Is.LessThan(insideByDay), "as many inside at night: " + say);
            }

            say += "; " + msPerFrame.ToString("0.0") + " ms per frame over " + framesAtChange + " frames of the change (Editor)";
            Debug.Log("[CampusSim rhythm] " + say);
#else
            Assert.Ignore("Editor only.");
            yield break;
#endif
        }
    }
}
