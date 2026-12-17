#if RW17
using System;
using System.Globalization;
using System.IO;
using AtmosphereOverhaul.RimWorld;
using HarmonyLib;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.Debugging
{
    // Trial builds only (Recovery or PressureDiag), never the default build.
    // Unattended in-game trial with the player's own mod list:
    //   AO_TRIAL_AUTORUN="save=<name>;ticks=<n>[;saveas=<new name>][;timeout=<seconds>][;placecheck=1][;explode=<ticks>][;speed=1|2|3][;normalat=<ticks>]"
    // Loads <name> from the main menu, keeps the game at 1x until <n> game
    // ticks have passed, optionally saves under a NEW name (never overwrites),
    // and quits. Without the variable nothing is patched or scheduled.
    // placecheck=1 (Recovery build): once Recovery owns the ducts, asks the
    // placement check (GenConstruct.CanPlaceBlueprintAt) for every TR-0008a
    // device and two supported controls, and logs the first answer per def.
    // explode=<n> (Recovery build): <n> ticks after the start, once Recovery
    // runs, sets off one small explosion near the map centre to exercise the
    // TR-0008c handoff to Legacy and the later re-entry; logs the state.
    [StaticConstructorOnStartup]
    internal static class TrialAutorun
    {
        internal const string Variable = "AO_TRIAL_AUTORUN";
        private static string save, saveAs;
        private static int ticks;
        private static double timeoutSeconds = 900;
        private static bool active, finishing, placeCheck, placeChecked, exploded;
        private static int explodeAt = -1, lastFallbackLog = -1;
        private static TimeSpeed speed = TimeSpeed.Normal;
        private static int normalAt = -1;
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
                    if (eq <= 0) continue;
                    string key = part.Substring(0, eq).Trim().ToLowerInvariant(), value = part.Substring(eq + 1).Trim();
                    if (key == "save") save = value;
                    else if (key == "saveas") saveAs = value.Length == 0 ? null : value;
                    else if (key == "ticks") ticks = int.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "timeout") timeoutSeconds = double.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "normalat") normalAt = int.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "speed") speed = value == "3" ? TimeSpeed.Superfast : value == "2" ? TimeSpeed.Fast : TimeSpeed.Normal;
                    else if (key == "explode") explodeAt = int.Parse(value, CultureInfo.InvariantCulture);
                    else if (key == "recovery") recoverySetting = value != "0";
                    else if (key == "placecheck") placeCheck = value == "1" || value.Equals("true", StringComparison.OrdinalIgnoreCase);
                }
                if (string.IsNullOrEmpty(save) || ticks <= 0) throw new ArgumentException("save and ticks are required");
                active = true;
                LongEventHandler.ExecuteWhenFinished(Start);
            }
            catch (Exception e)
            {
                Log.Error("[AtmosphereOverhaul] Trial autorun not started: " + e.Message);
            }
        }

        private static bool recoverySetting = true;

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
                // In memory only: the settings file is not written.
                if (AtmosphereOverhaulMod.Settings != null) AtmosphereOverhaulMod.Settings.ductRecovery = recoverySetting;
                Log.Message($"[AtmosphereOverhaul] Trial autorun: Duct Recovery setting {(recoverySetting ? "on" : "off")} for this run");
                Log.Message($"[AtmosphereOverhaul] Trial autorun: loading {save}, {ticks} ticks at {speed}, saveas={saveAs ?? "none"}, timeout {timeoutSeconds:0} s");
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
                Log.Message($"[AtmosphereOverhaul] Trial autorun: running from tick {startTick}");
            }
            var atmosphere = Find.CurrentMap?.GetComponent<AtmosphereMapComponent>();
            if (atmosphere != null && atmosphere.TrialQuarantined)
            {
                // Never run on past a quarantine: log it and quit without saving.
                finishing = true;
                manager.Pause();
                Log.Warning($"[AtmosphereOverhaul] Trial autorun: quarantine at tick {manager.TicksGame} ({manager.TicksGame - startTick} ticks run); quitting without saving");
                LongEventHandler.ExecuteWhenFinished(Quit);
                return;
            }
#if RW17
            if (placeCheck && !placeChecked && atmosphere != null && atmosphere.RecoveryOwnsDucts &&
                manager.TicksGame - startTick >= 120)
            {
                placeChecked = true;
                ProbePlacement(Find.CurrentMap);
            }
            if (normalAt >= 0 && speed != TimeSpeed.Normal && manager.TicksGame - startTick >= normalAt)
            {
                speed = TimeSpeed.Normal;
                Log.Message($"[AtmosphereOverhaul] Trial speed probe: back to Normal at {manager.TicksGame}; {atmosphere?.TrialFallbackSummary}");
            }
            if ((explodeAt >= 0 || normalAt >= 0) && atmosphere != null)
            {
                int run = manager.TicksGame - startTick;
                if (explodeAt >= 0 && !exploded && run >= explodeAt && atmosphere.TrialRecoveryRunning)
                {
                    exploded = true;
                    var map = Find.CurrentMap;
                    IntVec3 cell = CellFinder.StandableCellNear(map.Center, map, 30f);
                    Log.Message($"[AtmosphereOverhaul] Trial explosion probe: bomb radius 2.9 at {cell}, tick {manager.TicksGame}; {atmosphere.TrialFallbackSummary}");
                    GenExplosion.DoExplosion(cell, map, 2.9f, DamageDefOf.Bomb, null);
                }
                if ((exploded || normalAt >= 0) && run - lastFallbackLog >= 300)
                {
                    lastFallbackLog = run;
                    Log.Message($"[AtmosphereOverhaul] Trial explosion probe at {manager.TicksGame}: {atmosphere.TrialFallbackSummary}");
                }
            }
#endif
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
            if (manager.CurTimeSpeed != speed) manager.CurTimeSpeed = speed;
        }

#if RW17
        // Read-only: asks the placement check, places nothing. For each def
        // scans the map until a cell is accepted or refused by TR-0008a.
        private static void ProbePlacement(Map map)
        {
            var names = new System.Collections.Generic.List<string>(RecoveryUnsupportedDevices.DefNames);
            foreach (var def in DefDatabase<ThingDef>.AllDefs)
                if (RecoveryUnsupportedDevices.Unsupported(def) && !names.Contains(def.defName)) names.Add(def.defName);
            var controls = new[] { "AO_FloorVentGrille", "AO_VentDuct" };
            names.AddRange(controls);
            bool pass = true;
            foreach (string name in names)
            {
                var def = DefDatabase<ThingDef>.GetNamedSilentFail(name);
                if (def == null) { Log.Warning("[AtmosphereOverhaul] Trial placement probe: " + name + " not loaded"); continue; }
                string refusal = "AO_RecoveryUnsupportedDevice".Translate(def.LabelCap).Resolve();
                bool control = Array.IndexOf(controls, name) >= 0;
                string outcome = "no candidate cell";
                bool ok = false;
                foreach (var cell in map.AllCells)
                {
                    var report = GenConstruct.CanPlaceBlueprintAt(def, cell, def.defaultPlacingRot, map);
                    if (report.Accepted) { outcome = "accepted at " + cell; ok = control; break; }
                    if (report.Reason == refusal) { outcome = "refused at " + cell + ": " + report.Reason; ok = !control; break; }
                }
                pass &= ok;
                Log.Message($"[AtmosphereOverhaul] Trial placement probe: {name} ({(control ? "supported" : "TR-0008a")}) {outcome} -> {(ok ? "as expected" : "UNEXPECTED")}");
            }
            Log.Message("[AtmosphereOverhaul] Trial placement probe: " + (pass ? "PASS" : "FAIL"));
        }
#endif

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

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        internal bool TrialQuarantined => ordinaryCycleFailure != null;
#if RW17
        internal bool TrialRecoveryRunning => recovery != null && boundedMapKind == Simulation.AffineCycleAdmission.MapKind.GeneralDuct;
        internal string TrialFallbackSummary =>
            $"recovery={TrialRecoveryRunning}, requested={requestedRecovery.HasValue}, fallback={RecoveryFallbackState()}, auto={AutoRecoveryState()}";
#endif
    }
}
#endif
