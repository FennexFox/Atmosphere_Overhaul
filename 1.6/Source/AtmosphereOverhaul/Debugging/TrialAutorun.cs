#if AO_B10_RECOVERY || AO_PRESSURE_DIAG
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
    //   AO_TRIAL_AUTORUN="save=<name>;ticks=<n>[;saveas=<new name>][;timeout=<seconds>]"
    // Loads <name> from the main menu, keeps the game at 1x until <n> game
    // ticks have passed, optionally saves under a NEW name (never overwrites),
    // and quits. Without the variable nothing is patched or scheduled.
    [StaticConstructorOnStartup]
    internal static class TrialAutorun
    {
        internal const string Variable = "AO_TRIAL_AUTORUN";
        private static string save, saveAs;
        private static int ticks;
        private static double timeoutSeconds = 900;
        private static bool active, finishing;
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
                Log.Message($"[AtmosphereOverhaul] Trial autorun: loading {save}, {ticks} ticks at 1x, saveas={saveAs ?? "none"}, timeout {timeoutSeconds:0} s");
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
    }
}
#endif
