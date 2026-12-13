#:property PublishAot=false
using System.Collections;
using System.Reflection;

// dotnet run --file CheckCompletedMist.cs -- <opt-in AO DLL> <isolated RW1.7 directory>
if (args.Length != 2) throw new ArgumentException("Expected AO DLL and game directory");
AppDomain.CurrentDomain.AssemblyResolve += (_, request) =>
{
    string file = Path.Combine(args[1], new AssemblyName(request.Name).Name + ".dll");
    return File.Exists(file) ? Assembly.LoadFrom(file) : null;
};
var assembly = Assembly.LoadFrom(args[0]);
const BindingFlags flags = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Static | BindingFlags.Instance;
Type Ao(string name) => assembly.GetType("AtmosphereOverhaul." + name, true)!;
void Require(bool ok) { if (!ok) throw new Exception("Mist publication mismatch"); }
var type = Ao("Simulation.CompletedMistView");
var view = Activator.CreateInstance(type, true);
object Get(string name) => type.GetProperty(name, flags)!.GetValue(view)!;
void Publish(float[] data, object? patch, int tick) =>
    type.GetMethod("Publish", flags)!.Invoke(view, [data, patch, tick, 35f, 26.25f]);
var topology = Ao("Simulation.Patches.TemporalPatchTopology").GetConstructors(flags).Single(c => !c.IsStatic)
    .Invoke([2, 1, new BitArray(2), new BitArray(2), new BitArray(2), new BitArray(2),
             new byte[2], new float[] { .5f, 0 }, new int[] { 0 }, new int[] { 0, -1 }, new int[1], 1]);
var patch = Ao("Simulation.Patches.TemporalPatchSnapshot").GetConstructors().Single()
    .Invoke([6, topology, null, null, null, null, null, new float[] { 50f }, null, null, null]);
var lookup = Ao("Simulation.Patches.TemporalPatchManager").GetMethods(flags)
    .Single(m => m.Name == "TryGetMist" && m.IsStatic);
void Check(int cell, bool hit, float expected)
{
    object[] input = [Get("Patch"), cell, ((float[])Get("Mist"))[cell], 0f];
    Require((bool)lookup.Invoke(null, input)! == hit && (float)input[3] == expected);
}
float[] live = [20f, 80f];
Publish(live, patch, 6);
var owned = (float[])Get("Mist");
Require(!ReferenceEquals(live, owned));
Array.Fill(live, 100f); // An uncollected worker must not change the view.
Check(0, true, 35f);
Check(1, false, 0f);
Publish(live, null, 55);
Check(0, false, 0f);
Publish([30f, 20f], patch, 115);
Check(0, true, 40f);
try { Publish([0f], null, 116); throw new Exception("Accepted resize"); }
catch (TargetInvocationException e) when (e.InnerException is InvalidOperationException) { }
Require((int)Get("Tick") == 115 && ReferenceEquals(Get("Mist"), owned));
Check(0, true, 40f);
var hysteresis = Ao("RimWorld.AtmosphereMapComponent").GetMethod("UpdateHysteresis", flags)!;
bool Dense(bool was, float value) => (bool)hysteresis.Invoke(null, [was, value, Get("Threshold"), Get("Release")])!;
Require(Dense(false, 35) && !Dense(false, 34) && Dense(true, 27) && !Dense(true, 26.25f));
Console.WriteLine("PASS completed mist view, temporal blend/miss, retirement, ownership and hysteresis");
