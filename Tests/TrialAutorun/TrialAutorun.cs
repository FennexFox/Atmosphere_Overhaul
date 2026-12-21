using AtmosphereOverhaul.Simulation;
using System;
using System.Globalization;
using System.IO;
using AtmosphereOverhaul.RimWorld;
using HarmonyLib;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.Debugging
{
    [StaticConstructorOnStartup]
    internal static class TrialAutorun
    {
        internal const string Variable = "AO_TRIAL_AUTORUN";
        private static string save, saveAs;
        private static int ticks;
        private static double timeoutSeconds = 900;
        private static bool active, finishing, summary;
        private static int summaryTicks = 2500;
        private static int nextSample;
        private static int startTick = -1;
        private static DateTime deadline = DateTime.MaxValue;

        internal static bool Requested =>
            !string.IsNullOrEmpty(Environment.GetEnvironmentVariable(Variable))
            && string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT"));

        static TrialAutorun()
        {
            if (!Requested) return;
            try
            {
                foreach (string part in Environment.GetEnvironmentVariable(Variable).Split(';'))
                {
                    int eq = part.IndexOf('=');
                    if (string.IsNullOrWhiteSpace(part)) continue;
                    if (eq <= 0) throw new ArgumentException("Malformed trial option");
                    string key = part.Substring(0, eq).Trim().ToLowerInvariant(), value = part.Substring(eq + 1).Trim();
                    if (key == "save") save = value;
                    else if (key == "saveas") saveAs = value.Length == 0 ? null : value;
                    else if (key == "ticks") ticks = int.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "timeout") timeoutSeconds = double.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "summary" && (value == "0" || value == "1")) summary = value == "1";
                    else if (key == "summaryticks") summaryTicks = int.Parse(value, CultureInfo.InvariantCulture);
                    else if (key != "speed" || value != "1")
                        throw new ArgumentException("Unsupported trial option: " + part);
                }
                if (!double.IsFinite(timeoutSeconds) || timeoutSeconds <= 0)
                    throw new ArgumentException("Invalid timeout");
                if (summaryTicks < 60 || summaryTicks > 2500) throw new ArgumentException("summaryticks must be 60 to 2500");
                if (string.IsNullOrEmpty(save) || ticks <= 0) throw new ArgumentException("save and ticks are required");
                foreach (string name in new[] { save, saveAs })
                    if (name != null && (name == "." || name == ".." || name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0))
                        throw new ArgumentException("Expected a save name without a path");
                new Harmony("FennexFox.AO.TrialAutorun").PatchAll(typeof(TrialAutorun).Assembly);
                active = true;
                LongEventHandler.ExecuteWhenFinished(Start);
            }
            catch (Exception e)
            {
                Log.Error("[AtmosphereOverhaul] Trial autorun not started: " + e.Message);
            }
        }

        private static void Start()
        {
            try
            {
                if (Current.ProgramState != ProgramState.Entry)
                    throw new InvalidOperationException("expected the main menu, found " + Current.ProgramState);
                if (!File.Exists(GenFilePaths.FilePathForSavedGame(save)))
                    throw new FileNotFoundException("save not found: " + save);
                if (saveAs != null && File.Exists(GenFilePaths.FilePathForSavedGame(saveAs)))
                    throw new IOException("refusing to overwrite existing save: " + saveAs);
                deadline = DateTime.Now.AddSeconds(timeoutSeconds);
                // For this process only; the settings file is not written.
                if (summary)
                {
                    AtmosphereOverhaulMod.Settings.recoverySummaryLog = true;
                    AtmosphereOverhaulMod.Settings.recoverySummaryTicks = summaryTicks;
                }
                Log.Message($"[AtmosphereOverhaul] Trial autorun: loading {save}, {ticks} ticks at Normal, saveas={saveAs ?? "none"}, timeout {timeoutSeconds:0} s, summary {(summary ? summaryTicks : 0)}");
                GameDataSaveLoader.LoadGame(save);
            }
            catch (Exception e)
            {
                active = false;
                Log.Error("[AtmosphereOverhaul] Trial autorun failed to start: " + e.Message);
            }
        }

        // Every Play UI frame.
        internal static void OnFrame()
        {
            if (!active || finishing) return;
            try { Advance(); }
            catch (Exception error)
            {
                finishing = true;
                Log.Error("[AtmosphereOverhaul] Trial autorun failed: " + error);
                LongEventHandler.ExecuteWhenFinished(Quit);
            }
        }

        private static void Advance()
        {
            if (DateTime.Now > deadline)
            {
                finishing = true;
                Log.Warning($"[AtmosphereOverhaul] Trial autorun: wall-clock timeout {timeoutSeconds:0} s; quitting without saving");
                Quit();
                return;
            }
            if (Current.ProgramState != ProgramState.Playing || LongEventHandler.AnyEventNowOrWaiting) return;
            var manager = Find.TickManager;
            if (manager == null) return;
            if (startTick < 0)
            {
                startTick = manager.TicksGame;
                nextSample = (startTick / 300 + 1) * 300;
                Log.Message($"[AtmosphereOverhaul] Trial autorun: running from tick {startTick}");
            }
            var map = Find.CurrentMap;
            var atmosphere = map?.GetComponent<AtmosphereMapComponent>();
            if (atmosphere == null) throw new InvalidOperationException("Missing map component");
            if (Read(atmosphere, "ordinaryCycleFailure") != null)
            {
                // Never run on past a quarantine: log it and quit without saving.
                finishing = true;
                manager.Pause();
                Log.Warning($"[AtmosphereOverhaul] Trial autorun: quarantine at tick {manager.TicksGame} ({manager.TicksGame - startTick} ticks run); quitting without saving");
                LongEventHandler.ExecuteWhenFinished(Quit);
                return;
            }
            if (manager.TicksGame >= nextSample)
            {
                Sample(map, atmosphere, manager.TicksGame);
                nextSample = (manager.TicksGame / 300 + 1) * 300;
            }
            if (manager.TicksGame - startTick >= ticks)
            {
                finishing = true;
                manager.Pause();
                Log.Message($"[AtmosphereOverhaul] Trial autorun: reached tick {manager.TicksGame} ({manager.TicksGame - startTick} ticks)");
                if (saveAs != null)
                {
                    if (File.Exists(GenFilePaths.FilePathForSavedGame(saveAs)))
                        Log.Warning("[AtmosphereOverhaul] Trial autorun: " + saveAs + " appeared meanwhile; not saving");
                    else
                    {
                        GameDataSaveLoader.SaveGame(saveAs);
                        Log.Message("[AtmosphereOverhaul] Trial autorun: saved " + saveAs);
                    }
                }
                LongEventHandler.ExecuteWhenFinished(Quit);
                return;
            }
            if (manager.CurTimeSpeed != TimeSpeed.Normal) manager.CurTimeSpeed = TimeSpeed.Normal;
        }

        private static object Read(object target, string name)
        {
            var field = AccessTools.Field(target.GetType(), name);
            if (field == null) throw new MissingFieldException(target.GetType().Name, name);
            return field.GetValue(target);
        }

        private static void Sample(Map map, AtmosphereMapComponent component, int tick)
        {
            var engine = (LocalAtmosphereEngine)Read(component, "engine");
            if (engine == null) throw new InvalidOperationException("No atmosphere engine");
            var rooms = new System.Text.StringBuilder();
            var culture = CultureInfo.InvariantCulture;
            foreach (var room in map.regionGrid.AllRooms)
            {
                if (room == null || room.TouchesMapEdge || room.OpenRoofCount != 0 ||
                    room.CellCount < 4 || room.CellCount > 400) continue;
                int first = int.MaxValue, count = 0;
                double sum = 0;
                float low = float.MaxValue, high = float.MinValue;
                foreach (var cell in room.Cells)
                {
                    int index = cell.z * engine.Width + cell.x;
                    if (engine.ObstacleMask[index] <= 0) continue;
                    first = Math.Min(first, index);
                    sum += engine.Temperature.Read[index];
                    count++;
                    float pressure = engine.StoredPressureAt(index);
                    low = Math.Min(low, pressure);
                    high = Math.Max(high, pressure);
                }
                if (count > 0)
                    rooms.AppendFormat(culture, " ({0},{1}) n{2} T{3:0.0} p{4:0}/{5:0};",
                        first % engine.Width, first / engine.Width, count, sum / count, low, high);
            }
            string prefix = $"[AtmosphereOverhaul] Recovery map {map.uniqueID}";
            Log.Message($"{prefix} rooms at {tick}:{rooms}");
            var network = Read(component, "ductNetwork");
            if (network == null) return;
            var ports = (DuctNetwork.GrilleSpec[])Read(network, "Grilles");
            var flow = (double[])Read(network, "GrilleQ");
            var line = new System.Text.StringBuilder();
            for (int i = 0; i < ports.Length; i++)
                line.AppendFormat(culture, " g{0} Q={1:+0.000;-0.000;0.000}", ports[i].Id, flow[i]);
            Log.Message($"{prefix} flow sample at {tick}:{line}");
        }

        private static void Quit()
        {
            Log.Message("[AtmosphereOverhaul] Trial autorun: quitting");
            Root.Shutdown();
        }
    }

    [HarmonyPatch(typeof(UIRoot_Play), nameof(UIRoot_Play.UIRootOnGUI))]
    internal static class TrialAutorunFramePatch
    {
        private static bool Prepare() => TrialAutorun.Requested;
        private static void Postfix() => TrialAutorun.OnFrame();
    }
}
