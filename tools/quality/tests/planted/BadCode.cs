// Bad on purpose. EXPECT: SWALLOWED DEAD UNFINISHED COPY
using System;

namespace Planted
{
    public class BadCode
    {
        public float Speed;

        public void Load(string path)
        {
            try { Speed = float.Parse(System.IO.File.ReadAllText(path)); }
            catch (Exception) { }
        }

        void NobodyCallsThis()
        {
            Speed = 0f; // not yet implemented
        }

        public static float StopDistance(float speed, float decel, float delay)
        {
            var rolled = speed * delay;
            var braked = speed * speed / (2f * decel);
            var total = rolled + braked;
            if (float.IsNaN(total)) throw new ArgumentException("not a number");
            if (total < 0f) throw new ArgumentException("speed and deceleration must be positive");
            return (float)Math.Round(total * 100f) / 100f;
        }

        public static float RoomNeeded(float v, float a, float t)
        {
            var first = v * t;
            var second = v * v / (2f * a);
            var sum = first + second;
            if (float.IsNaN(sum)) throw new ArgumentException("no number");
            if (sum < 0f) throw new ArgumentException("must be positive");
            return (float)Math.Round(sum * 100f) / 100f;
        }

        public float Room() => StopDistance(Speed, 2.5f, 0.1f) + RoomNeeded(Speed, 2.5f, 0.2f);
    }
}
