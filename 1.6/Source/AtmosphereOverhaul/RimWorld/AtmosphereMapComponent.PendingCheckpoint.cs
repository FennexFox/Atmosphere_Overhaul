#if AO_B10_RECOVERY
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;
using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Disposable v5 checkpoint only. Stop at an actual synchronization
        // after this tick's producers, before the next catch-up dispatch.
        private bool pendingPaused;
        private string[] pendingResumeIdentity;
        private int pendingTarget, pendingStart, pendingThrough;
        private DuctGasStep pendingResumeBatch;
        private const int PendingInsideA = 4829;

        private bool PausePendingCheckpoint(int tick)
        {
            var r = recovery;
            B07bNeed(tick <= 180 && completedSteps <= 12 && !pendingPaused, "pending capture budget");
            if (r.Active || r.CompletedAt != tick || r.Observed < 54 ||
                r.Inputs.Count == 0 || !r.Inputs.Any(c => c.Cells.Count != 0) ||
                !r.Environment.Any(s => s.FanAtCut == 0f) || !r.Environment.Any(s => s.FanAtCut == 1f))
            {
                B07bNeed(completedSteps < 12, "no mixed pending capture within budget");
                return false;
            }
            B07bNeed(terminalCheckpoint == null && PendingTrial && regressionOwner == this &&
                regressionRun?.Service?.Count == completedSteps && completedSteps > 0 && CoastReplay &&
                BoundedReceiversIntact() && boundedMapKind == MapKind.EndpointFan &&
                ductNetwork.Grilles.Single(g => g.Port == PendingInsideA).Id == boundedCloseGrilleId &&
                !masksDirty && coarseSimulationPending && r.Committed == completedSteps * PartialInterval &&
                tick - r.Observed >= 0 && tick - r.Observed < PartialInterval && checkpointLoaded == null &&
                checkpointHistory == null && intervalSaved == null && !partialCapture && partialAnchor < 0,
                "pending capture boundary");
            CheckRecoveryDomain();
            EnterTerminalCheckpoint();
            Find.TickManager.Pause();
            checkpointTick = tick;
            pendingPaused = true;
            return true;
        }

        // The map update runs after all components of the saving tick.
        // No admission, collection, payment or additional step during Scribe.
        private void PreparePendingSave()
        {
            RequireBoundedSaveSettled();
            CheckDeliveryOwner();
            B07bNeed(CurrentGameTick == checkpointTick && terminalCheckpoint == this &&
                boundedDeliveryLedger == null && regressionRun.Service.Count == completedSteps &&
                lastSimulationLaunchTick == recovery.Launch && lastSynchronizedSimulationTick == recovery.Launch,
                "unsettled pending map");
            checkpointGraph = ductNetwork;
            checkpointGrid = map.gasGrid;
            checkpointWords = new uint[map.cellIndices.NumGridCells];
            for (int i = 0; i < checkpointWords.Length; i++) checkpointWords[i] = map.gasGrid.GetDirect(i);
            checkpointPacked = checkpointWords[CheckpointCell];
            boundedDeliveryLedger = new DuctDeliveries(map.uniqueID, engine.Width, engine.Height);
            (checkpointPayload, checkpointHistory) = ductNetwork.PreviewBoundedCheckpoint(
                map.uniqueID, checkpointTick, true, boundedDeliveryLedger);
            partialAnchor = recovery.Observed;
            intervalSaved = CapturePendingWindow();
            B07bNeed(intervalSaved != null, "invalid pending environment, graph or input window");
            checkpointPending = true;
        }

        private string CapturePendingWindow()
        {
            CheckRecoveryDomain();
            B07bNeed(pendingCapture && terminalCheckpoint == this && regressionOwner == this &&
                PendingTrial && recovery != null && !recovery.Active && partialAnchor == recovery.Observed &&
                recovery.CompletedAt == checkpointTick && recovery.Inputs.Count > 0 && admittingSample == null,
                "pending queue changed");
            var tail = CapturePartialWindow(checkpointTick, true, true, true, includeBoundary: true);
            if (tail == null) throw new InvalidOperationException("Pending tail: " +
                (PartialRefusal(checkpointTick, true, true) ?? "residual or capacity"));
            return PreviewRecoveryInterval(recovery, checkpointTick, lastPlantStatsRebuildTick,
                engine.CanopyShade, engine.WallLeak, ductNetwork, boundedMapKind, boundedCloseGrilleId,
                tail, checkpointPayload, checkpointHistory);
        }

        private void PublishPendingCapture(string root)
        {
            var r = recovery;
            File.WriteAllText(Path.Combine(root, "b10-pending-before.csv"), r.Rows.ToString());
            PublishDeliveryReceipt(Path.Combine(root, "b10-pending.txt"), new[] {
                "schema=ao.b10.pending.v1", "tick=" + checkpointTick, "committed=" + r.Committed,
                "observed=" + r.Observed, "launch=" + r.Launch, "completedAt=" + r.CompletedAt,
                "waiting=" + r.Inputs.Count, "generation=" + r.Generation, "closeId=" + boundedCloseGrilleId,
                "intervalSha256=" + Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(intervalSaved)))
            });
        }

        private void ResumePendingCheckpoint(DuctNetwork next, CompVentGrille[] grilles,
            DuctDeliveries ledger, string[] identity)
        {
            RefreshRuntimeSettings();
            B07bCheckPacingSettings();
            RequireBoundedSaveSettled();
            B07bNeed(PendingTrial && B07bRequest("B10_RESUME") == "1" && B07bRequest("B10_SAVE") == "Restore" &&
                B07bRequest("B10_POWERED_SERVICE") == "" && !DebugSettings.fastEcology && regressionOwner == null &&
                regressionRun == null && engine.ActiveRegressionSolveTrace == null &&
                recovery == null && checkpointTick == CurrentGameTick && completedSteps == 0 &&
                lastSimulationLaunchTick == -1 && lastSynchronizedSimulationTick == -1 && !coarseSimulationPending &&
                restoredOxygenHash != null && partialAnchor == -1 && !partialRestored && PartialOwnerReady() &&
                engine.ProductionAffineScheduleEligible(settings) && BoundedHardwareMatches(next, grilles) &&
                boundedMapGraph == null && ductGrilles.Count == grilles.Length && grilles.All(g => ductGrilles.Contains(g)) &&
                engine.CanopyShade?.Length == engine.Size && engine.TranspirationRate?.Length == engine.Size,
                "pending resume preflight");
            int closeId = next.Grilles.Single(g => g.Port == PendingInsideA).Id;
            var record = PreviewRestoredInterval(intervalSaved, checkpointTick, next, MapKind.EndpointFan,
                closeId, checkpointLoaded, checkpointHistory);
            B07bNeed(record != null && record.State.Inputs.Count > 0 && record.State.CompletedAt == checkpointTick &&
                record.State.Committed <= 12 * PartialInterval && checkpointTick <= 180, "pending resume record");
            engine.RequireBoundedSupportBudget(next, MapKind.EndpointFan);
            fixtureFanSchedule = RegressionFanSchedule.Parse("0:0,8:100,40:0", 150);
            fixtureGrilleSchedule = RegressionVentSchedule.Parse("0:1,16:0,32:1", 150);
            int slot = record.State.Observed / PartialInterval - 1;
            B07bNeed(RecoveryInputsReady() &&
                ductFanComps[0].CanResumeRegressionSpeed(fixtureFanSchedule.PercentAt(slot) / 100f) &&
                grilles.All(g => g.EffectiveOpening ==
                (g.parent.thingIDNumber == closeId && !fixtureGrilleSchedule.OpenAt(slot) ? 0f : 1f)),
                "restored recovery sources or device command");
            int end = record.State.Committed;
            foreach (var s in record.State.Environment)
            {
                end += PartialInterval;
                int cut = end / PartialInterval - 1;
                B07bNeed(s.FanAtCut == fixtureFanSchedule.PercentAt(cut) / 100f &&
                    s.Layout.OpeningFor(closeId) == (fixtureGrilleSchedule.OpenAt(cut) ? 1f : 0f),
                    "saved command does not match elapsed schedule");
            }
            partialAnchor = record.State.Observed;
            if (!RestorePendingInputs(record, checkpointTick, next, ledger, checkpointLoaded, checkpointHistory))
                throw new InvalidOperationException($"Pending restore refused, projectionReady={engine.CanReceiveProjection()}, " +
                    $"heat={incomingTemperatureDeltas?.Length}, water={incomingMoistureDeltas?.Length}, " +
                    $"sources={continuousSources.Count}, ledger={ledger.Capture() == checkpointLoaded}, " +
                    DescribeIntervalRefusal(record.Tail));

            ductGrilleComps = grilles;
            for (int i = 0; i < grilles.Length; i++) ductGrilles[i] = grilles[i];
            gasManager.Ducts = ductNetwork = next;
            boundedDeliveryLedger = ledger;
            OptInBoundedMap(MapKind.EndpointFan, closeId);
            record.Canopy.CopyTo(engine.CanopyShade, 0);
            Array.Clear(engine.TranspirationRate, 0, engine.Size);
            lastPlantStatsRebuildTick = record.CanopyTick;
            engine.WallLeak = record.Wall;
            recovery = record.State;
            ArmRecoveryObservers();
            pendingStart = recovery.Committed;
            pendingThrough = recovery.Observed;
            pendingTarget = recovery.Inputs.Count + 1;
            lastSimulationLaunchTick = lastSynchronizedSimulationTick = lastStepPreparingTick = recovery.Launch;
            coarseSimulationPending = true;
            pendingResumeIdentity = identity;
            CheckRecoveryDomain();
            RegressionAutoload.ReleaseReplayTickHold();
            Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
        }

        // Same ideal electrical driver as the unheld source fixture. Never
        // replace the sealed controls on any previously captured interval.
        private void IssueResumedDevices(int end)
        {
            int slot = end / PartialInterval - 1;
            ductFanComps[0].SetRegressionSpeed(fixtureFanSchedule.PercentAt(slot) / 100f);
            bool open = fixtureGrilleSchedule.OpenAt(slot);
            foreach (var grille in ductGrilleComps)
                if (grille.parent.thingIDNumber == boundedCloseGrilleId && grille.EffectiveOpening != (open ? 1f : 0f))
                    grille.SetRegressionOpening(open);
        }

        private bool FinishPendingResume()
        {
            if (pendingResumeBatch != null)
            {
                var batch = pendingResumeBatch;
                B07bNeed(engine.LastSolveSweeps == 24 && engine.ActiveRegressionSolveTrace == null &&
                    engine.LastIndependentSchedule == DynamicGuardedSolve.NumericalSchedule.BoundedInterior &&
                    simulationTask == null && boundedDuctCycle == null && BoundedReceiversIntact() &&
                    gasManager.B07bPendingTask == null && !gasManager.HasPendingDuctGas &&
                    ductNetwork.PendingGas.Count == 0 && ductNetwork.GasAmountRef == batch.Amount &&
                    batch.Substeps > 0 && Math.Abs(batch.Dt - .2) < 1e-7 &&
                    batch.GrilleQ.SequenceEqual(ductNetwork.GrilleQ) &&
                    recovery.Committed == pendingStart + completedSteps * PartialInterval &&
                    lastCompletedSimulationElapsedGameTicks == PartialInterval && recovery.CompletedAt == CurrentGameTick, "pending resume batch receipt");
                pendingResumeBatch = null;
            }
            if (completedSteps < pendingTarget) return false;
            B07bNeed(completedSteps == pendingTarget && recovery.Committed == pendingThrough + PartialInterval &&
                recovery.Committed == pendingStart + completedSteps * PartialInterval && !recovery.Active &&
                recovery.CompletedAt == CurrentGameTick && lastSynchronizedSimulationTick == recovery.Launch &&
                BoundedReceiversIntact() && regressionLastCycleSucceeded, "pending resume settlement");
            Find.TickManager.Pause();
            RequireBoundedSaveSettled();
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-steps.csv"), recovery.Rows.ToString());
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-pending-resumed.txt"), pendingResumeIdentity);
            pendingResumeIdentity = null;
            return true;
        }
    }
}
#endif
