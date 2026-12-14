using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using AtmosphereOverhaul.RimWorld;
using HarmonyLib;
using Verse;

namespace AtmosphereOverhaul.Debugging
{
    // Runs once after startup long events, only for an isolated replay.
    // Do not depend on the game's implicit autostart.rws convention.
    [StaticConstructorOnStartup]
    internal static class RegressionAutoload
    {
        private const string BaseName = "ao-regression-base";
        private static bool attempted;
        private static string replayRoot;
        private static bool loadReturned;
        private static bool firstTickHeld;

#if AO_B10_BOUNDED && AO_B10_INTERVAL
        internal static bool LoadingVerifiedReplay => replayRoot != null && !loadReturned;
#endif
        internal static bool ReplayLoadReturned { get { return loadReturned; } }

        // Only a verified explicit replay can arm this barrier. Do not reset
        // game ticks or accept a different baseline after the world has advanced.
        internal static bool HoldGameplayTick(TickManager manager)
        {
            if (replayRoot == null || Current.ProgramState != ProgramState.Playing) return false;
            manager.Pause();
            if (!firstTickHeld)
            {
                firstTickHeld = true;
                Log.Message("[AtmosphereOverhaul] Replay tick held at " + manager.TicksGame);
            }
            return true;
        }

        internal static void OnGameLoaded()
        {
            if (replayRoot == null) return;
            try
            {
                var ticks = Find.TickManager;
                if (ticks == null) throw new InvalidOperationException("Replay loaded without a tick manager.");
                ticks.Pause();
                var loaded = Find.CurrentMap;
                File.WriteAllText(Path.Combine(replayRoot, "autoload-load-returned.txt"),
                    "gameTick=" + ticks.TicksGame + "\nmapId=" + (loaded == null ? "unavailable" : loaded.uniqueID.ToString())
                    + "\nprogramState=" + Current.ProgramState + "\ntimeSpeed=" + ticks.CurTimeSpeed, Encoding.UTF8);
                loadReturned = true;
            }
            catch (Exception ex)
            {
                Log.Error("[AtmosphereOverhaul] Replay load completion failed: " + ex);
                try { File.WriteAllText(Path.Combine(replayRoot, "bootstrap-error.txt"), ex.ToString(), Encoding.UTF8); }
                finally { ReleaseReplayTickHold(); }
            }
        }

        internal static void ReleaseReplayTickHold()
        {
            replayRoot = null;
        }

        static RegressionAutoload()
        {
            if (Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0"
                && !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT")))
                LongEventHandler.ExecuteWhenFinished(LoadBase);
        }

        private static string Normalize(string path)
        {
            return Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        }

        private static void LoadBase()
        {
            if (attempted) return;
            attempted = true;
            string verifiedRoot = null;
            try
            {
                string root = Normalize(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT"));
                string parent = Normalize(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "AO-DuctDiagnostics", "isolated-regression"));
                string actual = Normalize(GenFilePaths.SaveDataFolderPath);
                if (!root.StartsWith(parent + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
                    || !string.Equals(root, actual, StringComparison.OrdinalIgnoreCase)
                    || !File.Exists(Path.Combine(root, "ao-regression.marker"))
                    || File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() != "ao-regression-v1")
                    throw new InvalidOperationException("Isolated replay data path not confirmed.");
                verifiedRoot = root;
                string expected = Environment.GetEnvironmentVariable("AO_REGRESSION_MVID");
                string mvid = typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D");
                if (!string.Equals(expected, mvid, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Loaded assembly MVID differs from replay manifest.");
                var mods = LoadedModManager.RunningModsListForReading.Select(m => m.PackageIdPlayerFacing).ToArray();
                var required = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
                    { "ludeon.rimworld", "brrainz.harmony", "acutus.atmosphereoverhaul.release" };
                if (mods.Length != required.Count || !required.SetEquals(mods))
                    throw new InvalidOperationException("Unexpected replay mod list: " + string.Join(",", mods));
                if (Current.ProgramState != ProgramState.Entry)
                    throw new InvalidOperationException("Replay loading requires entry state; found " + Current.ProgramState);
                string path = Normalize(GenFilePaths.FilePathForSavedGame(BaseName));
                if (!string.Equals(path, Normalize(Path.Combine(root, "Saves", BaseName + ".rws")), StringComparison.OrdinalIgnoreCase)
                    || !File.Exists(path) || !File.Exists(Path.Combine(root, "baseline.txt")))
                    throw new IOException("Copied base save or baseline identity missing.");
                string expectedHash = Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256");
                string actualHash;
                using (var sha = SHA256.Create())
                using (var stream = File.OpenRead(path))
                    actualHash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
                if (string.IsNullOrEmpty(expectedHash) || !string.Equals(expectedHash, actualHash, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Copied base save SHA-256 differs from launcher manifest.");
                File.WriteAllText(Path.Combine(root, "autoload-requested.txt"), path + Environment.NewLine + actualHash, Encoding.UTF8);
                Log.Message("[AtmosphereOverhaul] Explicit isolated regression load requested: " + BaseName);
                replayRoot = root;
                GameDataSaveLoader.LoadGame(BaseName);
                File.WriteAllText(Path.Combine(root, "autoload-dispatched.txt"), mvid, Encoding.UTF8);
            }
            catch (Exception ex)
            {
                ReleaseReplayTickHold();
                Log.Error("[AtmosphereOverhaul] Isolated regression autoload failed: " + ex);
                if (verifiedRoot != null)
                    File.WriteAllText(Path.Combine(verifiedRoot, "bootstrap-error.txt"), ex.ToString(), Encoding.UTF8);
            }
        }
    }

    // Install these lifecycle hooks only in an explicitly requested replay
    // process. The barrier itself is armed only after all isolation checks.
    [HarmonyPatch(typeof(Game), nameof(Game.LoadGame))]
    internal static class RegressionReplayLoadPatch
    {
        private static bool Prepare()
        {
            return Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0"
                && !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT"));
        }

        private static void Postfix() { RegressionAutoload.OnGameLoaded(); }
    }

    [HarmonyPatch(typeof(TickManager), "DoSingleTick")]
    internal static class RegressionReplayTickPatch
    {
        private static bool Prepare()
        {
            return Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0"
                && !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT"));
        }

        [HarmonyPriority(Priority.First)]
        private static bool Prefix(TickManager __instance)
        {
            return !RegressionAutoload.HoldGameplayTick(__instance)
#if AO_B10_INTERVAL
                && !AtmosphereMapComponent.HoldIntervalTick(__instance)
#endif
                && !AtmosphereMapComponent.B07bHoldGameplayTick(__instance);
        }
    }
}
