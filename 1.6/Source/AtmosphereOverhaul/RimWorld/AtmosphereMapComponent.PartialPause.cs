#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Diagnostics;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // The isolated terminal capture holds the tick at launch+1. Only
        // already launched work may be collected at this boundary.
        private static AtmosphereMapComponent partialPauseOwner;
        private RegressionRun partialPauseRun;
        private Task partialPauseLocal, partialPauseGas;
        private DuctNetwork partialPauseGraph;
        private BoundedDuctCycle partialPauseCycle;
        private int partialPauseTick, partialPauseLaunchTick, partialPausePreviousLaunchTick;
        private long partialPauseStarted;
        private bool partialCollected, servicingPartialPause;

        private bool PartialPauseRequest(RegressionRun run) =>
            run != null && regressionOwner == this && run.InteriorMic && run.DirectAffine &&
            !run.MicTimingOnly && !run.PauseProbe && b10Delivery != null && b10DeliveryMode == run.Delivery &&
            partialCapture && B07bRequest("B10_SAVE") == "Capture" && B07bRequest("B10_PARTIAL") == "1" &&
            run.Window.MeasuredCompleted == run.Window.MeasureTarget - 1 && b07bSynced == run.Window.MeasuredCompleted &&
            (run.Coast
                ? run.FrameClock && run.Gate != null && run.Gate.LaunchTick == 900 && run.Gate.Polls == 0 &&
                  run.Window.MeasureTarget == 150 && run.Delivery == "CoastCheckpoint" && BranchGasCheckpoint &&
                  run.MapOwner == "EndpointFan" && HeldCoastReplay && CoastDeliveryCapture && autoFixture.GeometryVersion == 5
                : !run.FrameClock && run.Gate == null && run.Window.MeasureTarget == 40 &&
                  run.Delivery == "R07Bridge" && autoFixture?.Name == "B" && autoFixture.GeometryVersion == 4);

        // Only the terminal collection owns this exception to the cadence observer's speed check.
        private bool PausedCoastSync(PlaybackClock cadence) =>
            servicingPartialPause && partialCollected && partialPauseOwner == this && partialPauseRun == regressionRun &&
            partialPauseRun?.Cadence == cadence && partialPauseRun.Coast && PartialPauseRequest(partialPauseRun) &&
            Find.TickManager.Paused && Find.TickManager.TicksGame == partialPauseTick && partialPauseTick == 901 &&
            lastSynchronizedSimulationTick == partialPauseLaunchTick && partialPauseLaunchTick == 900 &&
            simulationTask == null && gasManager.B07bPendingTask == null && boundedDuctCycle == null;

        private void TryBeginPartialPause(int currentTick)
        {
            var run = regressionRun;
            var local = simulationTask;
            if (!PartialPauseRequest(run) || lastSimulationLaunchTick < 0 ||
                currentTick - lastSimulationLaunchTick != 1 || local == null || local.IsCompleted) return;

            try
            {
                var clock = Find.TickManager;
                B07bNeed(partialPauseOwner == null && !partialCollected && terminalCheckpoint == null &&
                    pausedCollector == null && clock != null && clock.CurTimeSpeed == TimeSpeed.Normal &&
                    map.uniqueID == 0 && AtmosphereOverhaulSettings.SimulationIntervalTicks == 6 &&
                    lastSimulationLaunchTick % 6 == 0 && !coarseSimulationPending && !explosionSimulationRequested &&
                    clock.TicksGame == currentTick && ordinaryCycleFailure == null && OrdinaryScheduler &&
                    patchSimulationTask == null && boundedDuctCycle != null && ductNetwork != null &&
                    lastSimulationLaunchTick == b07bLaunchTick && lastSynchronizedSimulationTick >= 0 &&
                    lastSynchronizedSimulationTick < lastSimulationLaunchTick &&
                    (!run.Coast || (currentTick == 901 && lastSynchronizedSimulationTick == 894)),
                    "partial pause entry");
                partialPauseRun = run;
                partialPauseLocal = local;
                partialPauseGas = gasManager.B07bPendingTask;
                partialPauseGraph = ductNetwork;
                partialPauseCycle = boundedDuctCycle;
                partialPauseLaunchTick = lastSimulationLaunchTick;
                partialPausePreviousLaunchTick = lastSynchronizedSimulationTick;
                partialPauseTick = currentTick;
                partialPauseStarted = Stopwatch.GetTimestamp();
                partialPauseOwner = this;
                clock.Pause();
                B07bNeed(clock.Paused && clock.TicksGame == partialPauseTick && !local.IsCompleted,
                    "partial pause clock or local task no longer live");
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); }
        }

        private void RequirePartialPauseBoundary(RegressionRun run, bool collected)
        {
            var clock = Find.TickManager;
            if (run?.Coast == true) CheckIntervalOwner(clock,run,paused:true);
            B07bNeed(partialPauseOwner == this && partialPauseRun == run && regressionRun == run &&
                PartialPauseRequest(run) && ordinaryCycleFailure == null && !partialCollected &&
                B10OrdinaryFaultOwned && b10OrdinaryFault == "None" && OrdinaryScheduler && !b07bPaced &&
                clock != null && clock.Paused && clock.TicksGame == partialPauseTick &&
                partialPauseTick - partialPauseLaunchTick == 1 && !DebugSettings.fastEcology &&
                Find.Maps != null && Find.Maps.Count == 1 && Find.CurrentMap == map &&
                patchSimulationTask == null && !coarseSimulationPending && !explosionSimulationRequested &&
                lastSimulationLaunchTick == partialPauseLaunchTick && b07bLaunchTick == partialPauseLaunchTick &&
                (collected ? simulationTask == null && gasManager.B07bPendingTask == null
                    : simulationTask == partialPauseLocal && gasManager.B07bPendingTask == partialPauseGas),
                "partial pause owner, tasks or tick changed");
        }

        private bool PartialPauseMoversAbsent() => !gasManager.PauseHasMoverTransfers &&
            completedAirMoverTransfers.Count == 0 && installedJets.Count == 0 &&
            airMovers.Count == 0 && pendingAirMovers.Count == 0 && preparedAirMovers.Length == 0;

        private void ServicePartialPause()
        {
            if (servicingPartialPause)
            {
                LatchOrdinaryCycleFailure(new InvalidOperationException("Reentrant partial pause collection."));
                return;
            }
            servicingPartialPause = true;
            try
            {
                var run = regressionRun;
                RequirePartialPauseBoundary(run, false);
                B07bNeed(Stopwatch.GetTimestamp() - partialPauseStarted < 15L * Stopwatch.Frequency,
                    "partial pause collection timed out");
                if (!partialPauseLocal.IsCompleted || (partialPauseGas != null && !partialPauseGas.IsCompleted)) return;

                // Worker-owned graph state and exception fields are safe to read now.
                RequireOrdinaryWorkersHealthy();
                B07bCheckPacingSettings();
                B07bNeed(RegressionConditions(run) && completedSteps == run.ObservedSteps &&
                    b10OrdinaryNominalCollections == run.Window.MeasuredCompleted && lastSynchronizedSimulationTick == partialPausePreviousLaunchTick &&
                    !masksDirty && !ductTopologyDirty && ductNetwork == partialPauseGraph && fixtureFanNetwork == partialPauseGraph &&
                    gasManager.Ducts == partialPauseGraph && boundedDuctCycle == partialPauseCycle &&
                    !partialPauseGraph.Prepared && partialPauseGraph.Recorded && partialPauseGraph.PendingGas.Count == 1 &&
                    !fixtureDoorOpen && !fixtureVentOpen && fixtureGrilleOpen && fixtureDuctConnected &&
                    ductFanComps.Length == 1 && fixtureFanCommand == (run.Coast ? 0 : 100) &&
                    ductFanComps[0].EffectiveSpeed == (run.Coast ? 0f : 1f) &&
                    partialPauseGraph.FanSpeed[0] == (run.Coast ? 0f : 1f) &&
                    (!run.Coast || (BoundedReceiversIntact() && StoppedFanCommandsIntact())) && PartialPauseMoversAbsent(),
                    "partial pause graph, edit or drain changed");
                ValidateFixtureTopology();
                if (partialPauseGas != null)
                    gasManager.CompleteScheduledBatchIfReady(true, allowDuctDrain: false);
                B07bNeed(gasManager.B07bPendingTask == null && partialPauseGraph.PendingGas.Count == 1,
                    "partial pause scheduled gas collection changed duct queue");
                CompleteFinishedSimulation();
                RequirePartialPauseBoundary(run, true);
                B07bNeed(regressionLastCycleSucceeded && completedSteps == run.ObservedSteps + 1 &&
                    b10OrdinaryNominalCollections == run.Window.MeasureTarget && lastSynchronizedSimulationTick == partialPauseLaunchTick &&
                    lastCompletedSimulationElapsedGameTicks == partialPauseLaunchTick - partialPausePreviousLaunchTick &&
                    !masksDirty && !ductTopologyDirty && ductNetwork == partialPauseGraph &&
                    gasManager.Ducts == partialPauseGraph && boundedDuctCycle == null && !gasManager.HasPendingDuctGas &&
                    PartialPauseMoversAbsent(),
                    "partial pause local collection did not complete once");
                partialCollected = true;
                B07bNeed(RegressionAfterSynchronization() && run.Window.MeasuredCompleted == run.Window.MeasureTarget &&
                    regressionRun == null && ordinaryCycleFailure == null && terminalCheckpoint == this &&
                    checkpointPending && checkpointTick == partialPauseTick,
                    "partial pause did not reach the terminal checkpoint");
                partialPauseOwner = null;
                partialPauseRun = null;
                partialPauseLocal = partialPauseGas = null;
                partialPauseGraph = null;
                partialPauseCycle = null;
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); }
            finally { servicingPartialPause = false; }
        }
    }
}
#endif
