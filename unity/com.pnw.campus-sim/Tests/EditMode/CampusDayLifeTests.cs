// SPDX-License-Identifier: Apache-2.0
//
// EditMode tests for the campus's day (docs/unity/life.md, "Daylight and lamps", "People who stop", "Cyclists",
// "Parking"): the daylight curve, when lamps switch, the seat and door schedule, the seats' geometry, a rider's leg
// reach, the parking schedule and paths, and, on the saved scene, that lamps, seats, the car park and riders are
// there and add no collider a wheel or ray of the campus would meet. No Play mode. Simulation only.

using System.Collections.Generic;
using NUnit.Framework;
using Pnw.CampusSim.Editor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Pnw.CampusSim.Tests
{
    [TestFixture]
    public sealed class CampusDayLawTests
    {
        [Test]
        public void Daylight_AtTheBuiltHourIsTheBuiltScene()
        {
            DaylightState s = CampusDaylight.Evaluate(CampusDaylight.BuiltHour);
            float bearing, elevation;
            CampusSun.AtClockHour(CampusDaylight.BuiltHour, out bearing, out elevation);
            Assert.That(s.sunElevation, Is.EqualTo(elevation).Within(0.01f));
            Assert.That(s.sunIntensity, Is.EqualTo(1.2f).Within(0.01f), "the built sun's intensity");
            Assert.That(s.night, Is.LessThan(0.01f));
            Assert.That(s.fogColour.r, Is.EqualTo(CampusDaylight.DayHaze.r).Within(0.02f));
        }

        [Test]
        public void Daylight_NightIsDarkAndHasNoSun()
        {
            DaylightState s = CampusDaylight.Evaluate(1.5f);
            Assert.That(s.sunElevation, Is.LessThan(-10f));
            Assert.That(s.sunIntensity, Is.LessThan(0.02f));
            Assert.That(s.night, Is.GreaterThan(0.99f));
            Assert.That(s.ambientSky.grayscale, Is.LessThan(0.2f * CampusDaylight.DayAmbientSky.grayscale + 0.05f));
        }

        [Test]
        public void Daylight_DarkensSteadilyThroughDusk()
        {
            float last = float.MaxValue;
            for (float h = 17f; h <= 21f; h += 0.25f)
            {
                DaylightState s = CampusDaylight.Evaluate(h);
                Assert.That(s.ambientSky.grayscale, Is.LessThanOrEqualTo(last + 1e-4f), "ambient light went up at " + h);
                last = s.ambientSky.grayscale;
            }
        }

        [Test]
        public void Lamps_SwitchBetweenTheirElevations()
        {
            for (int g = 0; g < 40; g++)
            {
                float at = CampusLamps.SwitchElevation(g);
                Assert.That(at, Is.InRange(CampusLamps.SwitchLowest, CampusLamps.SwitchHighest));
                Assert.That(CampusLamps.SwitchElevation(g), Is.EqualTo(at), "the same every time");
                Assert.That(CampusLamps.IsLit(10f, g), Is.False, "lit in daylight");
                Assert.That(CampusLamps.IsLit(-6f, g), Is.True, "dark after civil dusk");
            }
        }

        [Test]
        public void Lamps_AreOnAtNightAndOffAtNoonByTheClock()
        {
            float bearing, noon, night;
            CampusSun.AtClockHour(13f, out bearing, out noon);
            CampusSun.AtClockHour(22f, out bearing, out night);
            Assert.That(CampusLamps.IsLit(noon, 0), Is.False);
            Assert.That(CampusLamps.IsLit(night, 0), Is.True);
        }

        [Test]
        public void Activities_BusyFollowsTheDay()
        {
            Assert.That(CampusActivities.Busy(3f), Is.EqualTo(0f));
            Assert.That(CampusActivities.Busy(12f), Is.EqualTo(1f));
            Assert.That(CampusActivities.Busy(8f), Is.InRange(0.1f, 0.9f));
            Assert.That(CampusActivities.Busy(23f), Is.EqualTo(0f));
        }

        [Test]
        public void Activities_ScheduleIsDeterministicAndScalesWithTheCrowd()
        {
            long noon = CampusActivities.Slot(12.0 * 3600.0);
            int taken = 0, again = 0, none = 0;
            for (int seat = 0; seat < 400; seat++)
            {
                if (CampusActivities.SeatTaken(seat, noon, 1f)) taken++;
                if (CampusActivities.SeatTaken(seat, noon, 1f)) again++;
                if (CampusActivities.SeatTaken(seat, noon, 0f)) none++;
            }

            Assert.That(again, Is.EqualTo(taken), "same answer every time");
            Assert.That(none, Is.EqualTo(0), "crowd 0: nobody sits");
            Assert.That(taken, Is.InRange(80, 160), "about 30 % at noon (" + taken + " of 400)");
            long night = CampusActivities.Slot(3.0 * 3600.0);
            for (int seat = 0; seat < 100; seat++) Assert.That(CampusActivities.SeatTaken(seat, night, 3f), Is.False, "someone sits at 03:00");
            for (int door = 0; door < 100; door++)
            {
                int n = CampusActivities.DoorGroup(door, noon, 1f);
                Assert.That(n == 0 || n == 2 || n == 3, "a group is 2 or 3");
            }
        }

        [Test]
        public void Activities_DecideCrowd()
        {
            Assert.That(CampusActivities.DecideCrowd(true, float.NaN), Is.EqualTo(1f));
            Assert.That(CampusActivities.DecideCrowd(false, float.NaN), Is.EqualTo(0f), "off in training");
            Assert.That(CampusActivities.DecideCrowd(false, 2f), Is.EqualTo(2f), "what Python sends wins");
            Assert.That(CampusActivities.DecideCrowd(true, 0f), Is.EqualTo(0f));
        }

        [Test]
        public void Seats_SitOnTheFurnitureFacingTheRightWay()
        {
            List<CampusSeat> seats = new List<CampusSeat>();
            // A round table at (10, 20), yawed 30 deg: four seats 0.84 m out, each facing the middle.
            CampusActivities.SeatsOf("round_table", 10f, 20f, 0.2f, 30f, 7, seats);
            Assert.That(seats.Count, Is.EqualTo(4));
            Vector3 middle = CampusFrame.ToUnity(10f, 20f, 0.2f);
            for (int i = 0; i < seats.Count; i++)
            {
                Vector3 toMiddle = middle - seats[i].at;
                toMiddle.y = 0f;
                Assert.That(toMiddle.magnitude, Is.EqualTo(0.84f).Within(1e-3f));
                Vector3 facing = Quaternion.Euler(0f, seats[i].yaw, 0f) * Vector3.forward;
                Assert.That(Vector3.Angle(facing, toMiddle), Is.LessThan(0.5f), "seat " + i + " faces away from the table");
                Assert.That(seats[i].seatY, Is.EqualTo(0.2f + 0.465f).Within(1e-4f));
                Assert.That(seats[i].place, Is.EqualTo(7));
            }

            seats.Clear();
            // A bench along east (yaw 0), back on its south (-y): everyone faces north.
            CampusActivities.SeatsOf("bench", 0f, 0f, 0f, 0f, 0, seats);
            Assert.That(seats.Count, Is.EqualTo(3));
            for (int i = 0; i < seats.Count; i++) Assert.That(Mathf.DeltaAngle(seats[i].yaw, 0f), Is.EqualTo(0f).Within(0.01f));
            seats.Clear();
            CampusActivities.SeatsOf("lamp_post", 0f, 0f, 0f, 0f, 0, seats);
            Assert.That(seats.Count, Is.EqualTo(0), "no seats on a lamp");
        }

        [Test]
        public void SeatedPose_FeetReachTheGround()
        {
            // The hip 0.45 m over the ground: the shank hangs to the ground and the foot lies flat.
            float legDrop = 0.45f - PedestrianBody.AnkleY;
            GaitPose p = PedestrianFigure.SeatedPose(legDrop, 0f);
            float shankFromVertical = p.hipLeft - 0.5f * (p.kneeLeft + p.kneeRight);    // the two legs differ a little
            float reach = PedestrianGait.ShankMetres * Mathf.Cos(shankFromVertical * Mathf.Deg2Rad);
            Assert.That(reach, Is.EqualTo(Mathf.Min(legDrop, PedestrianGait.ShankMetres)).Within(0.015f));
            Assert.That(p.ankleLeft, Is.EqualTo(Mathf.Max(0f, shankFromVertical)).Within(3f), "foot flat");
        }

        [Test]
        public void RiderLegs_ReachThePedalsAllRoundTheCrank()
        {
            float l1 = PedestrianGait.ThighMetres, l2 = PedestrianGait.ShankMetres;
            for (int k = 0; k < 24; k++)
            {
                float a = 2f * Mathf.PI * k / 24f;
                float forward = 0.16f + 0.17f * Mathf.Sin(a), down = 0.58f + 0.17f * Mathf.Cos(a);
                float hip, knee;
                Cyclists.LegIk(forward, down, out hip, out knee);
                float h = hip * Mathf.Deg2Rad, s = (hip - knee) * Mathf.Deg2Rad;
                float fx = l1 * Mathf.Sin(h) + l2 * Mathf.Sin(s), fy = l1 * Mathf.Cos(h) + l2 * Mathf.Cos(s);
                Assert.That(fx, Is.EqualTo(forward).Within(0.005f), "ankle forward at crank " + k);
                Assert.That(fy, Is.EqualTo(down).Within(0.005f), "ankle down at crank " + k);
                Assert.That(knee, Is.GreaterThan(0f), "the knee bends forward");
            }
        }

        [Test]
        public void Cyclists_DecideCount()
        {
            Assert.That(Cyclists.DecideCount(6, true, float.NaN), Is.EqualTo(6));
            Assert.That(Cyclists.DecideCount(6, false, float.NaN), Is.EqualTo(0), "off in training");
            Assert.That(Cyclists.DecideCount(6, false, 3f), Is.EqualTo(3), "what Python sends wins");
        }

        [Test]
        public void Parking_ScheduleIsDeterministicAndFollowsTheDay()
        {
            int morning = 0, night = 0;
            for (int stall = 0; stall < 200; stall++)
            {
                float a1, l1, a2, l2;
                ParkingLots.Visits(stall, 0, out a1, out l1, out a2, out l2);
                if (!float.IsNaN(a1))
                {
                    Assert.That(a1, Is.InRange(7.2f, 11.5f));
                    Assert.That(l1, Is.GreaterThan(a1));
                }

                if (!float.IsNaN(a2)) Assert.That(a2, Is.GreaterThan(float.IsNaN(l1) ? 0f : l1 - 0.31f), "the evening visit overlaps the morning one");
                if (ParkingLots.Wanted(stall, 12.0 * 3600.0)) morning++;
                if (ParkingLots.Wanted(stall, 3.0 * 3600.0)) night++;
                Assert.That(ParkingLots.Wanted(stall, 12.0 * 3600.0), Is.EqualTo(ParkingLots.Wanted(stall, 12.0 * 3600.0)));
            }

            Assert.That(night, Is.EqualTo(0), "cars in the lot at 03:00");
            Assert.That(morning, Is.GreaterThan(80), "few cars at noon: " + morning + " of 200");
            Assert.That(ParkingLots.DecideOn(false, float.NaN), Is.False, "off in training");
            Assert.That(ParkingLots.DecideOn(false, 1f), Is.True);
            Assert.That(ParkingLots.DecideOn(true, 0f), Is.False);
        }

        [Test]
        public void Parking_PathsAreJoinedAndEndInTheStall()
        {
            ParkingStall st = new ParkingStall { id = "t", centre = new Vector3(5f, 0f, 7f), nose = Vector3.right, entry = Vector3.forward, aisleBack = 6.3f, run = 20f };
            CampusPolyline pathIn = ParkingLots.PathIn(st), back = ParkingLots.PathBack(st), pathOut = ParkingLots.PathOut(st);
            Assert.That(Vector3.Distance(pathIn[pathIn.Count - 1], st.centre), Is.LessThan(1e-3f), "the way in ends in the stall");
            Assert.That(Vector3.Distance(back[0], st.centre), Is.LessThan(1e-3f), "backing out starts in the stall");
            Assert.That(Vector3.Distance(back[back.Count - 1], pathOut[0]), Is.LessThan(1e-3f), "backing out ends where driving off starts");
            int hint = 0;
            Vector3 direction;
            pathIn.Evaluate(pathIn.Length, ref hint, out direction);
            Assert.That(Vector3.Angle(direction, st.nose), Is.LessThan(1f), "parked nose first");
            for (int i = 1; i < pathIn.Count; i++) Assert.That(Vector3.Distance(pathIn[i], pathIn[i - 1]), Is.LessThan(st.run + ParkingLots.TurnRadius + 1f));
            // No corner sharper than the turning circle allows: points of the arc 4.5 m from its middle.
            Vector3 arcMiddle = st.centre - st.nose * st.aisleBack - st.entry * ParkingLots.TurnRadius + st.nose * ParkingLots.TurnRadius;
            for (int i = 2; i < pathIn.Count - 1; i++) Assert.That(Vector3.Distance(pathIn[i], arcMiddle), Is.EqualTo(ParkingLots.TurnRadius).Within(1e-3f));
        }
    }

    public sealed partial class CampusLayerSceneTests
    {
        [Test]
        public void DayLife_LampsAreThereAndOffInTheSavedScene()
        {
            CampusLamps lamps = Object.FindFirstObjectByType<CampusLamps>();
            Assert.IsNotNull(lamps, "no CampusLamps: rebuild the scene");
            Assert.That(lamps.LightCount, Is.GreaterThan(20), "lamp lights");
            Assert.That(lamps.GetComponent<CampusDecor>(), Is.Not.Null, "lamps are decoration (off in training)");
            for (int i = 0; i < lamps.LightCount; i++)
            {
                Light l = lamps.LampLight(i);
                Assert.IsNotNull(l);
                Assert.That(l.enabled, Is.False, l.name + " is on in the saved scene");
                Assert.That(l.shadows, Is.EqualTo(LightShadows.None), l.name + " casts shadows");
                Assert.That(lamps.LightGroup(i), Is.InRange(0, lamps.GroupCount - 1));
            }

            for (int g = 0; g < lamps.GroupCount; g++) Assert.IsNotNull(lamps.Glass(g), "group " + g + " has no glass");
        }

        [Test]
        public void DayLife_SeatsAreOnTheGround()
        {
            CampusLifeSpots spots = Object.FindFirstObjectByType<CampusLifeSpots>();
            Assert.IsNotNull(spots, "no CampusLifeSpots: rebuild the scene");
            Assert.That(spots.SeatCount, Is.GreaterThan(20));
            for (int i = 0; i < spots.SeatCount; i++)
            {
                CampusSeat s = spots.Seat(i);
                Assert.That(s.seatY - s.at.y, Is.InRange(0.40f, 0.50f), "seat " + i + " height over its ground");
                Assert.That(Physics.Raycast(s.at + Vector3.up * 2f, Vector3.down, 2.6f), Is.True, "seat " + i + " stands over nothing");
            }
        }

        [Test]
        public void DayLife_ParkingCarsAreSeenLikeParkedCars()
        {
            ParkingLots lots = Object.FindFirstObjectByType<ParkingLots>();
            if (lots == null) Assert.Ignore("no car park in this build (no stalls in the props layer)");
            Assert.That(lots.StallCount, Is.GreaterThan(0));
            for (int i = 0; i < lots.PoolSize; i++)
            {
                Transform car = lots.Car(i);
                Assert.IsNotNull(car);
                Assert.That(car.gameObject.activeSelf, Is.False, "parking cars wait in the pool in the saved scene");
                Assert.That(car.GetComponent<BoxCollider>(), Is.Not.Null, "the cart's rays see a car by its box");
                Rigidbody body = car.GetComponent<Rigidbody>();
                Assert.That(body != null && body.isKinematic, "kinematic, so it never pushes the cart by physics");
                CampusSurface mark = car.GetComponent<CampusSurface>();
                Assert.That(mark != null && mark.Category == CampusLifeBuilder.CarCategory, "marked a car like the parked ones");
            }

            for (int i = 0; i < lots.StallCount; i++)
            {
                ParkingStall st = lots.Stall(i);
                Assert.That(Vector3.Dot(st.nose, st.entry), Is.EqualTo(0f).Within(1e-3f), "the aisle runs across the stall");
            }
        }

        [Test]
        public void DayLife_DaylightAndRidersAreThere()
        {
            CampusDaylight daylight = Object.FindFirstObjectByType<CampusDaylight>();
            Assert.IsNotNull(daylight, "no CampusDaylight");
            Assert.IsNotNull(daylight.Sun, "CampusDaylight has no sun");
            Assert.IsNotNull(Object.FindFirstObjectByType<Cyclists>(), "no Cyclists");
            Assert.That(Object.FindFirstObjectByType<Cyclists>().GetComponentsInChildren<Collider>(true).Length, Is.EqualTo(0), "riders are made in Play mode only");
            Assert.That(RenderSettings.fogDensity, Is.EqualTo(CampusLifeBuilder.FogDensity).Within(1e-6f));
        }
    }
}
