#if AO_B10_INTERVAL
using System;
using System.Globalization;
using System.Diagnostics;
using AtmosphereOverhaul.Simulation;
using HarmonyLib;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // Disposable partitioned B replays only. This is not an ordinary-play scheduler.
    public sealed partial class AtmosphereMapComponent
    {
        private void CheckIntervalOwner(TickManager clock, RegressionRun r, bool paused = false)
        {
            B07bNeed(regressionOwner == this && r == regressionRun && r.InteriorMic && !b07bPaced &&
                RegressionConditions(r) && !ductTopologyDirty && fixtureFanNetwork != null &&
                ReferenceEquals(ductNetwork,fixtureFanNetwork) &&
                B10OrdinaryFaultOwned && OrdinaryScheduler && b10OrdinaryFault == "None" &&
                clock == Find.TickManager && clock.CurTimeSpeed == (paused ? TimeSpeed.Paused : r.FrameSpeed) && !DebugSettings.fastEcology &&
                Find.Maps != null && Find.Maps.Count == 1 && Find.CurrentMap == map &&
                AtmosphereOverhaulSettings.SimulationIntervalTicks == 6 && settings.TimeStep == .2f &&
                settings.PressureIterations == 24 && patchSimulationTask == null &&
                !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
                !coarseSimulationPending && !explosionSimulationRequested &&
                B07bRequest("B10_MIC_INTERVAL") == "1", "interval trial changed owner, settings or clock");
        }

        private void BeginIntervalLaunch(RegressionRun r)
        {
            var clock = Find.TickManager;
            CheckIntervalOwner(clock,r);
            B07bNeed(clock.TicksGame == 6*(r.Window.MeasuredCompleted+1) &&
                map.IsHashIntervalTick(6) && !gasManager.HasPendingDuctGas &&
                (r.Gate.LaunchTick < 0 || r.Gate.LaunchTick == lastSynchronizedSimulationTick),
                "interval launch not aligned or not drained");
            if (r.Gate.LaunchTick < 0)
            {
                var hooks = Harmony.GetPatchInfo(AccessTools.Method(typeof(TickManager),"DoSingleTick"));
                bool replay = false;
                foreach (var hook in hooks.Prefixes)
                {
                    var owner = hook.PatchMethod.DeclaringType;
                    if (owner == typeof(Debugging.RegressionReplayTickPatch)) replay = true;
                    else B07bNeed(owner == typeof(Patches.GlobalWeatherClockPatch), "unverified interval tick prefix");
                }
                var save = Harmony.GetPatchInfo(AccessTools.Method(typeof(GameDataSaveLoader),"SaveGame",new Type[] { typeof(string) }));
                B07bNeed(replay && save != null && System.Linq.Enumerable.Any(save.Prefixes,
                    p => p.PatchMethod.DeclaringType == typeof(IntervalSaveGuard)), "isolated clock or save guard missing");
            }
            r.Gate.BeforeLaunch(clock.TicksGame,simulationTask,gasManager.B07bPendingTask);
        }

        // Read-only with respect to simulation state. Do not acquire a worker
        // lock, execute producers, collect, drain or change game speed here.
        internal static bool HoldIntervalTick(TickManager clock)
        {
            var owner = regressionOwner;
            var r = owner?.regressionRun;
#if AO_B10_BOUNDED
            if (pausedCollector != null || partialPauseOwner != null) return true;
            if (terminalCheckpoint != null) return terminalCheckpoint.HoldCheckpointTick(clock);
            int attempt = r?.Cadence?.Observe(owner, clock) ?? -1;
#endif
            if (r?.Gate == null) return false;
            if (owner.ordinaryCycleFailure != null) return true;
            try
            {
                owner.CheckIntervalOwner(clock,r);
                bool veto = r.Gate.ShouldVeto(clock.TicksGame,owner.simulationTask,owner.gasManager.B07bPendingTask,
                    Stopwatch.GetTimestamp(),owner.simulationException);
#if AO_B10_BOUNDED
                if (veto) r.Cadence?.Veto(attempt);
#endif
                return veto;
            }
            catch (Exception ex)
            {
                owner.LatchOrdinaryCycleFailure(ex);
                return true;
            }
        }

        private void ObserveIntervalFrame(RegressionRun r)
        {
            if (r.Gate.LaunchTick < 0) return;
            try
            {
                CheckIntervalOwner(Find.TickManager,r,
                    Global.GlobalAtmosphereWorldComponent.Current?.WaitingForForecast == true);
                long now = Stopwatch.GetTimestamp();
                if (r.LastFrame != 0) r.FrameTimes.Add(now - r.LastFrame);
                r.LastFrame = now;
                B07bNeed(r.FrameTimes.Count <= 65536 && (simulationTask == null ||
                    now - r.LegacyTrace.MicLaunch < Stopwatch.Frequency*16L), "interval frame watchdog");
            }
            catch (Exception ex) { LatchOrdinaryCycleFailure(ex); }
        }

        private string CommitIntervalSample(RegressionRun r,string sample,int cycle)
        {
            var gate = r.Gate;
            B07bNeed(lastCompletedSimulationElapsedGameTicks == 6 && gate.LaunchTick == 6*cycle &&
                gate.LaunchTick == lastSynchronizedSimulationTick && !gasManager.HasPendingDuctGas &&
                b10OrdinaryNominalCollections == cycle && r.LegacyTrace.MicSolverDt == .2f,
                "interval completion mismatch");
            gate.AfterCollection(Find.TickManager.TicksGame,simulationTask,gasManager.B07bPendingTask,
                cycle == r.Window.MeasureTarget);
            return sample.Substring(0,sample.Length-2) + string.Format(CultureInfo.InvariantCulture,
                ",\"intervalGate\":{{\"polls\":{0},\"held\":{1},\"rechecks\":{3},\"holdTicks\":{2}}}}}}}",
                gate.Polls,gate.Held,gate.HoldTicks,gate.Rechecks);
        }

        internal static bool RejectIntervalSave(string name)
        {
            var owner = regressionOwner;
#if AO_B10_BOUNDED
            // Both Harmony prefixes must permit this exact call, in either
            // order. The checkpoint prefix still owns the single-use latch.
            var terminal = terminalCheckpoint;
            if (owner == null && terminal?.checkpointAttempt != null &&
                terminal.checkpointStage != null && terminal.regressionRun == null &&
                terminal.ordinaryCycleFailure == null && name == CheckpointName && BranchGasCheckpoint &&
                terminal.CaptureIntact() &&
                Find.TickManager.Paused && Find.TickManager.TicksGame == terminal.checkpointTick)
                return false;
#endif
            // The prefix is installed only for this disposable process.
            // Keep the veto through terminal pause and client shutdown.
            if (owner?.regressionRun?.Gate == null) return true;
            owner.LatchOrdinaryCycleFailure(new InvalidOperationException("Save requested during isolated interval trial."));
            return true;
        }
    }

    // Refuse entry before the game starts serialization. No save-and-exit
    // experiment or production compatibility claim is made by this guard.
    [HarmonyPatch(typeof(GameDataSaveLoader), "SaveGame", new Type[] { typeof(string) })]
    internal static class IntervalSaveGuard
    {
        private static bool Prepare() =>
            Environment.GetEnvironmentVariable("AO_REGRESSION_B10_MIC_INTERVAL") == "1" &&
            Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0" &&
            !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT"));

        [HarmonyPriority(Priority.First)]
        private static bool Prefix(string __0) => !AtmosphereMapComponent.RejectIntervalSave(__0);
    }
}
#endif
