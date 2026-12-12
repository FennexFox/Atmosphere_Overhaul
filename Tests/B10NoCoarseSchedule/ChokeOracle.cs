using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;

// Standalone component check for the authenticated B06 transcript only.
// Each process owns one engine. The seventh update is a disposable probe.
internal static class ChokeOracle
{
    internal static int Run(string assembly, string game)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (_, request) => {
            var path = Path.Combine(game, new AssemblyName(request.Name).Name + ".dll");
            return File.Exists(path) ? Assembly.LoadFrom(path) : null;
        };
        var type = Assembly.LoadFrom(assembly).GetType("AtmosphereOverhaul.Simulation.LocalAtmosphereEngine", true);
        const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
        static object Get(object obj, string key) => obj.GetType().GetField(key, flags)?.GetValue(obj)
            ?? obj.GetType().GetProperty(key, flags).GetValue(obj);
        using var input = new BinaryReader(Console.OpenStandardInput());
        int width = input.ReadInt32(), height = input.ReadInt32();
        int n = checked(width * height);
        if (width < 3 || height < 3 || n > 131072) throw new InvalidDataException("Oracle dimensions");
        var engine = Activator.CreateInstance(type, width, height);
        void Set(string key, object value) => type.GetField(key, flags).SetValue(engine, value);
        object Call(string method, params object[] values) => type.GetMethod(method, flags).Invoke(engine, values);
        byte[] Read(int count) { var bytes = new byte[count]; input.BaseStream.ReadExactly(bytes); return bytes; }
        float[] Field() => MemoryMarshal.Cast<byte,float>(Read(4*n)).ToArray();
        Set("enclosureStamp", input.ReadInt32());
        Set("AmbientSurfacePressurePa", input.ReadSingle());
        if ((float)Get(engine, "OpeningDischargeCoefficient") != input.ReadSingle())
            throw new InvalidDataException("Discharge coefficient mismatch");
        float h = input.ReadSingle(), dt = input.ReadSingle(), pa = input.ReadSingle(), k = input.ReadSingle();
        foreach (string key in new[]{"ObstacleMask","RoofMask","FaceOpenX","FaceOpenZ"})
            Field().CopyTo((float[])Get(engine, key), 0);
        var beta = Field();
        var rhs = Field();
        foreach (string key in new[]{"VelocityX","VelocityZ","Temperature"})
            Field().CopyTo((float[])Get(Get(engine, key), "Read"), 0);
        Set("enclosureOf", MemoryMarshal.Cast<byte,int>(Read(4*n)).ToArray());
        Set("enclosureHole", Read(n).Select(v => v != 0).ToArray());
        Call("BeginChoke");
        Call("ApplySkyChoke", beta);
        for (int i = 0; i < 7; i++)
        {
            float delta = (float)Call("UpdateChoke", Field(), rhs, beta, h, dt, pa, k);
            if (delta != input.ReadSingle()) throw new InvalidDataException($"Change at {i}");
            foreach (string key in new[]{"FaceOpenX","FaceOpenZ","beta","rhs","chokeX","chokeZ","chokeSky"})
            {
                var actual = key == "beta" ? beta : key == "rhs" ? rhs : (float[])Get(engine, key);
                if (!MemoryMarshal.AsBytes(actual.AsSpan()).SequenceEqual(Read(n*4)))
                    throw new InvalidDataException($"{key} at {i}");
            }
        }
        if (input.BaseStream.ReadByte() != -1) throw new InvalidDataException("Trailing oracle data");
        return 0;
    }
}
