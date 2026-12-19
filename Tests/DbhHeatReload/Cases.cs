// Drives the built RW1.7 DBH compatibility assembly against the real game types.
// Usage: dotnet run --project Tests/DbhHeatReload -c Release -- <folder>...
// The folders hold the game, the DBH 1.7 assemblies, AtmosphereOverhaul.dll and
// AtmosphereOverhaul.DBH.dll. Nothing is copied and the game is not started.
using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;

static class Cases
{
    static object game, ticks, def;
    static Type heat, building;
    static MethodInfo controllerFor, unload;
    static IDictionary table;

    static void Check(bool ok, string reason) { if (!ok) throw new Exception("FAIL " + reason); }
    static object Bare(Type t) => RuntimeHelpers.GetUninitializedObject(t);
    static void Set(object o, string field, object value) => AccessTools.Field(o.GetType(), field).SetValue(o, value);

    // One save's radiator. Every load creates a new object with the same id and def.
    static object Device(int id)
    {
        object d = Bare(building);
        Set(d, "thingIDNumber", id);
        Set(d, "def", def);
        return d;
    }

    static int Interval(object device, int tick)
    {
        Set(ticks, "ticksGameInt", tick);
        object c = controllerFor.Invoke(null, new[] { device });
        return (int)AccessTools.Field(c.GetType(), "interval").GetValue(c);
    }

    static int Main(string[] folders)
    {
        Check(folders.Length > 0, "usage: pass the assembly folders");
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string file = folders.Select(f => Path.Combine(f, new AssemblyName(e.Name).Name + ".dll")).FirstOrDefault(File.Exists);
            return file == null ? null : Assembly.LoadFrom(Path.GetFullPath(file));
        };
        var compat = Assembly.Load("AtmosphereOverhaul.DBH");
        var verse = Assembly.Load("Assembly-CSharp");
        heat = compat.GetType("AtmosphereOverhaul.DBH.DbhHeat", true);
        building = verse.GetType("Verse.Building", true);
        controllerFor = AccessTools.Method(heat, "ControllerFor");
        table = (IDictionary)AccessTools.Field(heat, "controllers").GetValue(null);
        def = Bare(verse.GetType("Verse.ThingDef", true));
        ticks = Bare(verse.GetType("Verse.TickManager", true));
        game = Bare(verse.GetType("Verse.Game", true));
        Set(game, "tickManager", ticks);
        AccessTools.Field(verse.GetType("Verse.Current", true), "gameInt").SetValue(null, game);

        Ordinary();
        EarlierTick();
        Unload(compat, verse);
        Console.WriteLine("DbhHeatReload PASS");
        return 0;
    }

    static void Ordinary()
    {
        object d = Device(1);
        Check(Interval(d, 5000) == 250, "first run uses the default");
        Check(Interval(d, 5250) == 250, "regular run");
        Check(Interval(d, 5750) == 500, "late run keeps its elapsed ticks");
        Check(Interval(d, 99750) == 2500, "long gap stays capped at one hour");
    }

    // The controller outlived its game. Its last tick is in the future or is now.
    static void EarlierTick()
    {
        Interval(Device(2), 9000);
        object reloaded = Device(2);
        Check(table.Contains(reloaded), "a reloaded device equals its unloaded self");
        Check(Interval(reloaded, 5000) == 250, "negative elapsed time uses the default");
        Check(Interval(reloaded, 5250) == 250, "next run after the fallback");
        Check(Interval(Device(2), 5250) == 250, "zero elapsed time uses the default");
    }

    // The real game method with the real patch, on a game that holds no maps or world.
    static void Unload(Assembly compat, Assembly verse)
    {
        unload = AccessTools.Method(verse.GetType("Verse.Profile.MemoryUtility", true), "ClearAllMapsAndWorld");
        var patches = compat.GetTypes().Where(t => t.GetCustomAttributes<HarmonyPatch>()
            .Any(a => a.info.declaringType == unload.DeclaringType && a.info.methodName == unload.Name)).ToArray();
        Check(patches.Length == 1, "one unload patch");
        AccessTools.Field(verse.GetType("Verse.Prefs", true), "data").SetValue(null, Bare(verse.GetType("Verse.PrefsData", true)));
        new Harmony("AO.Tests.DbhHeatReload").CreateClassProcessor(patches[0]).Patch();
        Interval(Device(3), 9000);
        Check(table.Count > 0, "controllers before unload");
        unload.Invoke(null, null);
        Check(table.Count == 0, "unload clears the controllers");
        // A later save would otherwise reach the one-hour cap.
        Check(Interval(Device(3), 99000) == 250, "first run in a later save uses the default");
    }
}
