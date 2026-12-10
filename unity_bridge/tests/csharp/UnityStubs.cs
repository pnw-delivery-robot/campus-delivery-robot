// Stand-ins for the few UnityEngine and ML-Agents names that the compiled files use, so that ML-Agents' own
// side-channel sources and our CampusSideChannel.cs and DiffDrive.cs build under Mono, outside Unity.
//
// Nothing here is Unity. What the harness checks is only what does not depend on these stand-ins: the bytes
// that ML-Agents' OutgoingMessage/SideChannelManager write (System.IO.BinaryWriter) and DiffDrive's arithmetic.
// The four Mathf functions are copied from UnityCsReference 6000.3.30f1 Runtime/Export/Math/Mathf.cs, so
// DiffDrive runs the engine's own versions of them.

using System;
using System.IO;
using System.Text;

namespace UnityEngine
{
    public class TextAsset
    {
        public string text;
    }

    // NOT Unity's JsonUtility: a few lines of reflection over Mono's System.Json that copy what JsonUtility is
    // documented to do for these types (public fields, matched by name; a key with no field is skipped; a field
    // with no key keeps its initial value). It is here only so the harness can feed the real cart.json into
    // CartConfig and catch a field name that does not match a key (the value would stay 0).
    public static class JsonUtility
    {
        public static T FromJson<T>(string json)
        {
            return (T)Fill(typeof(T), System.Json.JsonValue.Parse(json));
        }

        static object Fill(Type type, System.Json.JsonValue value)
        {
            if (value == null) return null;
            if (type == typeof(float)) return (float)(double)value;
            if (type == typeof(int)) return (int)(double)value;
            if (type == typeof(bool)) return (bool)value;
            if (type == typeof(string)) return (string)value;
            if (type.IsArray)
            {
                var items = (System.Json.JsonArray)value;
                Array array = Array.CreateInstance(type.GetElementType(), items.Count);
                for (int i = 0; i < items.Count; i++) array.SetValue(Fill(type.GetElementType(), items[i]), i);
                return array;
            }
            object result = Activator.CreateInstance(type);
            var obj = (System.Json.JsonObject)value;
            foreach (var field in type.GetFields(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance))
            {
                if (obj.ContainsKey(field.Name)) field.SetValue(result, Fill(field.FieldType, obj[field.Name]));
            }
            return result;
        }
    }

    public static class Debug
    {
        public static void Log(object message) { Console.WriteLine("[Debug.Log] " + message); }
        public static void LogWarning(object message) { Console.WriteLine("[Debug.LogWarning] " + message); }
        public static void LogError(object message) { Console.WriteLine("[Debug.LogError] " + message); }
    }

    public struct Vector3
    {
        public float x;
        public float y;
        public float z;

        public Vector3(float x, float y, float z)
        {
            this.x = x;
            this.y = y;
            this.z = z;
        }

        public static Vector3 zero { get { return new Vector3(0f, 0f, 0f); } }
        public static Vector3 operator +(Vector3 a, Vector3 b) { return new Vector3(a.x + b.x, a.y + b.y, a.z + b.z); }
        public static Vector3 operator *(float d, Vector3 a) { return new Vector3(a.x * d, a.y * d, a.z * d); }
        public static Vector3 operator /(Vector3 a, float d) { return new Vector3(a.x / d, a.y / d, a.z / d); }
    }

    public static class Mathf
    {
        // UnityCsReference 6000.3.30f1 Runtime/Export/Math/Mathf.cs, verbatim apart from layout.
        public static float Abs(float f) { return Math.Abs(f); }
        public static float Max(float a, float b) { return a > b ? a : b; }
        public static float Sign(float f) { return f >= 0F ? 1F : -1F; }

        public static float MoveTowards(float current, float target, float maxDelta)
        {
            if (Mathf.Abs(target - current) <= maxDelta)
                return target;
            return current + Mathf.Sign(target - current) * maxDelta;
        }
    }

    public enum RuntimeInitializeLoadType
    {
        AfterSceneLoad = 0,
        BeforeSceneLoad = 1,
        AfterAssembliesLoaded = 2,
        BeforeSplashScreen = 3,
        SubsystemRegistration = 4,
    }

    [AttributeUsage(AttributeTargets.Method, AllowMultiple = false)]
    public class RuntimeInitializeOnLoadMethodAttribute : Attribute
    {
        public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType loadType) { }
    }
}

namespace Unity.MLAgents
{
    // Runtime/Academy.cs has "public static bool IsInitialized"; CampusSideChannel.Release reads it.
    public class Academy
    {
        public static bool IsInitialized { get; set; }
    }
}
