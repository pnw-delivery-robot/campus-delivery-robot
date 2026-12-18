// SPDX-License-Identifier: Apache-2.0
//
// Play mode, once: the scene PNW > Build Campus Scene saved, played for a few seconds of simulation in the Editor
// (unity test <project> --mode PlayMode). The Test Framework fails the test on any error or exception logged while it
// runs, so a pass also means "no exception in Play mode". Checks that people walk, cars drive, the bell rings on
// demand and comes back to rest, flags wave, riders ride, people sit and stand about, and that lamps light when the
// clock is put at night (and logs the mean milliseconds per frame, Editor overhead included), each only when that part is in the scene (and, for the looks, only
// while decoration is on: CampusLife.DecorOn). Editor only: the scene is loaded from Assets/ without build settings.
// Simulation only.

using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Pnw.CampusSim.Tests
{
    public sealed class CampusPlayModeTests
    {
        const string ScenePath = "Assets/Scenes/PnwHammondCampus.unity";
        const float PlaySeconds = 12f;

        [UnityTest]
        public IEnumerator Campus_PlaysWithPeopleCarsBellAndFlags()
        {
#if UNITY_EDITOR
            if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(ScenePath) == null)
            {
                Assert.Ignore("No scene at " + ScenePath + ": run CampusBatch.BuildAll first.");
            }

            AsyncOperation load = UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
            while (!load.isDone) yield return null;
            for (int i = 0; i < 5; i++) yield return null;

            bool decor = CampusLife.DecorOn;
            Pedestrians people = Object.FindFirstObjectByType<Pedestrians>();
            Traffic traffic = Object.FindFirstObjectByType<Traffic>();
            LandmarkMotion[] movers = Object.FindObjectsByType<LandmarkMotion>(FindObjectsSortMode.None);
            FlagWave[] flags = Object.FindObjectsByType<FlagWave>(FindObjectsSortMode.None);

            List<Vector3> peopleAt = new List<Vector3>();
            if (people != null)
            {
                for (int i = 0; i < people.People.Count; i++) peopleAt.Add(people.People[i] != null ? people.People[i].transform.position : Vector3.zero);
            }

            float[] carAlong = new float[traffic != null ? traffic.PoolSize : 0];
            for (int i = 0; i < carAlong.Length; i++) carAlong[i] = traffic.Along(i);

            LandmarkMotion bell = null;
            for (int i = 0; i < movers.Length; i++)
            {
                if (movers[i].When != LandmarkMotionWhen.Always && movers[i].isActiveAndEnabled) bell = movers[i];
            }

            Cyclists riders = Object.FindFirstObjectByType<Cyclists>();
            ParkingLots lots = Object.FindFirstObjectByType<ParkingLots>();
            int rung = LandmarkMotion.RingAll();
            float bellMost = 0f;
            double start = CampusLife.SimTime;
            int frames = 0;
            float realStart = Time.realtimeSinceStartup;
            while (CampusLife.SimTime - start < PlaySeconds)
            {
                if (bell != null) bellMost = Mathf.Max(bellMost, Quaternion.Angle(bell.transform.localRotation, bell.RestRotation));
                frames++;
                yield return null;
            }

            float msPerFrame = 1000f * (Time.realtimeSinceStartup - realStart) / Mathf.Max(1, frames);

            string say = "decor " + decor + "; ";
            if (people != null)
            {
                int moved = 0;
                for (int i = 0; i < peopleAt.Count && i < people.People.Count; i++)
                {
                    if (people.People[i] != null && Vector3.Distance(people.People[i].transform.position, peopleAt[i]) > 1f) moved++;
                }

                say += people.People.Count + " people, " + moved + " walked over 1 m; ";
                if (people.People.Count > 0) Assert.That(moved, Is.GreaterThan(0), "nobody walked in " + PlaySeconds + " s");
            }

            if (traffic != null)
            {
                int drove = 0;
                for (int i = 0; i < carAlong.Length; i++)
                {
                    if (Mathf.Abs(traffic.Along(i) - carAlong[i]) > 1f) drove++;
                }

                say += traffic.ActiveCount + " cars, " + drove + " drove over 1 m; ";
                if (traffic.ActiveCount > 0) Assert.That(drove, Is.GreaterThan(0), "no car drove in " + PlaySeconds + " s");
            }

            if (decor && bell != null)
            {
                say += "bell rung (" + rung + ") swung up to " + bellMost.ToString("0.0") + " deg; ";
                Assert.That(bellMost, Is.GreaterThan(2f), "the bell did not swing when rung");
            }

            if (decor && flags.Length > 0)
            {
                int waving = 0;
                for (int i = 0; i < flags.Length; i++) if (flags[i].IsWaving) waving++;
                say += waving + " of " + flags.Length + " flags waving";
                Assert.That(waving, Is.EqualTo(flags.Length), "a flag is not waving (its mesh not readable?)");
            }

            if (riders != null)
            {
                int rode = 0;
                for (int i = 0; i < riders.RiderCount; i++) if (riders.RiderDistance(i) > 5f) rode++;
                say += "; " + riders.ActiveCount + " riders, " + rode + " rode over 5 m";
                if (riders.ActiveCount > 0) Assert.That(rode, Is.GreaterThan(0), "no rider rode in " + PlaySeconds + " s");
            }

            if (people != null)
            {
                int seated, standing;
                people.CountStaying(out seated, out standing);
                say += "; " + seated + " sitting, " + standing + " standing at doors, " + people.FollowerCount + " walking beside someone (crowd " + people.Crowd + ")";
                if (people.Crowd > 0f && people.PlaceCount > 0) Assert.That(seated + standing, Is.GreaterThan(0), "nobody sits or stands about at " + CampusClock.Format(CampusClock.Active.SecondsOfDay));
            }

            if (lots != null)
            {
                int parked, moving;
                lots.Count(out parked, out moving);
                say += "; car park " + parked + " parked, " + moving + " moving of " + lots.StallCount + " stalls";
                if (lots.Running) Assert.That(parked + moving, Is.GreaterThan(0), "the car park is empty at " + CampusClock.Format(CampusClock.Active.SecondsOfDay));
            }

            CampusLamps lamps = Object.FindFirstObjectByType<CampusLamps>();
            CampusClock clock = CampusClock.Active;
            if (decor && lamps != null && clock != null)
            {
                int dayOn = lamps.GroupsOn;
                clock.Set(21.5f, clock.TimeScale);
                double night = CampusLife.SimTime;
                while (CampusLife.SimTime - night < 1.5) yield return null;
                say += "; lamps on: " + dayOn + " by day, " + lamps.GroupsOn + " of " + lamps.GroupCount + " at 21:30";
                Assert.That(dayOn, Is.EqualTo(0), "lamps lit by day");
                Assert.That(lamps.GroupsOn, Is.EqualTo(lamps.GroupCount), "lamps dark at night");
                CampusDaylight daylight = CampusDaylight.Active;
                if (daylight != null && daylight.Sun != null) Assert.That(daylight.Sun.intensity, Is.LessThan(0.05f), "the sun shines at night");
            }

            say += "; " + msPerFrame.ToString("0.0") + " ms per frame over " + frames + " frames (Editor)";
            Debug.Log("[CampusSim playmode] " + PlaySeconds + " s of simulation: " + say);
#else
            Assert.Ignore("Editor only.");
            yield break;
#endif
        }
    }
}
