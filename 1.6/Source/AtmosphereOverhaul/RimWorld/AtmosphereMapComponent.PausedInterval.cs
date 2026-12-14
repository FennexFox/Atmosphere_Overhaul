#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Diagnostics;
using System.IO;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // One owned launch, stopped B v4 only. Keep the tick fence up through
        // callbacks and one more frame. The normal interval save veto remains.
        private static AtmosphereMapComponent pausedCollector;
        private int pauseFrame, collectFrame, pauseSteps, pausedTick, queuedAtCollection;
        private bool liveAtPause;
        private long pauseStamp, collectStamp;
        private bool pauseCollected, servicingPause;

        private void BeginCollectorProbe(RegressionRun r)
        {
            B07bNeed(r.Gate.LaunchTick == 6 && r.Window.MeasuredCompleted == 0 &&
                r.ObservedSteps == completedSteps && pausedCollector == null && !pauseCollected,
                "invalid pause entry");
            pausedCollector = this;
            Find.TickManager.Pause();
            pauseStamp = Stopwatch.GetTimestamp();
            pauseFrame = UnityEngine.Time.frameCount;
            pauseSteps = completedSteps;
            pausedTick = Find.TickManager.TicksGame;
            liveAtPause = simulationTask != null && !simulationTask.IsCompleted;
            B07bNeed(Find.TickManager.Paused && pausedTick == 6 && liveAtPause,
                "no live task at pause");
        }

        private void RequirePauseBoundary(RegressionRun r, bool collected)
        {
            CheckIntervalOwner(Find.TickManager, r, paused: true);
            int delta = collected ? 1 : 0;
            B07bNeed(r.PauseProbe && regressionRun == r && pausedCollector == this && Find.TickManager.Paused
                && Find.TickManager.TicksGame == 6 && r.Gate.LaunchTick == 6 && r.Gate.Polls == 0
                && lastSimulationLaunchTick == 6 && r.Window.MeasuredCompleted == delta
                && completedSteps == pauseSteps + delta && r.ObservedSteps == completedSteps
                && b10OrdinaryNominalCollections == delta && !masksDirty && !ductTopologyDirty
                && gasManager.Ducts == ductNetwork && gasManager.B07bPendingTask == null
                && !gasManager.PauseHasMoverTransfers && completedAirMoverTransfers.Count == 0
                && !fixtureDoorOpen && !fixtureVentOpen && fixtureGrilleOpen && fixtureDuctConnected
                && fixtureFanCommand == 0 && ductFanComps[0].EffectiveSpeed == 0 && ductNetwork.FanSpeed[0] == 0
                && !ductNetwork.Prepared && ductNetwork.PendingGas.Count == (collected ? 0 : 1)
                && (!collected || (simulationTask == null && lastSynchronizedSimulationTick == 6
                    && regressionLastCycleSucceeded && lastCompletedSimulationElapsedGameTicks == 6)),
                "paused ownership, edit, queue or completion changed");
            ValidateFixtureTopology();
        }

        private void ServiceCollectorProbe()
        {
            if (servicingPause) { LatchOrdinaryCycleFailure(new InvalidOperationException("Reentrant pause.")); return; }
            servicingPause = true;
            try
            {
                var r = regressionRun;
                long now = Stopwatch.GetTimestamp();
                B07bNeed(r != null && r.PauseProbe && Find.TickManager.Paused && Find.TickManager.TicksGame == 6
                    && now - pauseStamp < 15L * Stopwatch.Frequency && patchSimulationTask == null, "pause clock or owner");
                if (!pauseCollected)
                {
                    if (!r.Gate.TryBeginPausedCollection(6, simulationTask, gasManager.B07bPendingTask, now - pauseStamp))
                        return;
                    // Only now can we inspect worker-owned graph and transfers.
                    RequireOrdinaryWorkersHealthy();
                    RequirePauseBoundary(r, false);
                    queuedAtCollection = ductNetwork.PendingGas.Count;
                    collectFrame = UnityEngine.Time.frameCount;
                    collectStamp = Stopwatch.GetTimestamp();
                    CompleteFinishedSimulation();
                    B07bNeed(!RegressionAfterSynchronization() && regressionRun == r, "pause synchronization");
                    RequirePauseBoundary(r, true);
                    pauseCollected = true;
                    return;
                }
                int frame = UnityEngine.Time.frameCount;
                if (frame == collectFrame) return;
                RequireOrdinaryWorkersHealthy();
                RequirePauseBoundary(r, true);
                B07bNeed(frame > collectFrame && collectFrame >= pauseFrame && ordinaryCycleFailure == null, "pause recheck");
                File.WriteAllText(Path.Combine(r.Directory, "b10-paused.csv"),
                    "cycle,launchTick,syncTick,resumeTick,pauseFrame,collectFrame,resumeFrame,pauseStamp,collectStamp,resumeStamp,liveAtPause,queuedBefore,queuedAfter,collections,sourceTicks\n"
                    + string.Format(Inv, "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13},{14}\n",
                        r.Window.MeasuredCompleted, pausedTick, r.LegacyTrace.MicSyncTick, Find.TickManager.TicksGame,
                        pauseFrame, collectFrame, frame, pauseStamp, collectStamp, Stopwatch.GetTimestamp(),
                        liveAtPause ? 1 : 0, queuedAtCollection, ductNetwork.PendingGas.Count,
                        b10OrdinaryNominalCollections, lastCompletedSimulationElapsedGameTicks));
                Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
                pausedCollector = null;
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); }
            finally { servicingPause = false; }
        }
    }
}
#endif
