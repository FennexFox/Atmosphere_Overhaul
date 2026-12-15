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
        // Disposable v5 checkpoint only. Leave the current dispatch to
        // the stock save collector. Never start another worker to save.
        private bool pendingStockWrite;
        private const int PendingEnd = 900;
        private const string PendingPortsHeader = "end,sync,id,cell,q,opening\n";
        private StringBuilder pendingPorts;
        private string[] pendingResumeIdentity;
        private int pendingTarget, pendingStart;
        private DuctGasStep pendingResumeBatch;
        private const int PendingInsideA = 4829;
        private const int PendingVentCell = 29 * 250 + 72;
        private int pendingVentAfter;
        private StringBuilder pendingVentReceipts;

        private bool PausePendingCheckpoint(int tick)
        {
            var r = recovery;
            B07bNeed(tick <= 180 && completedSteps < 12 && !checkpointPending, "pending capture budget");
            if (!r.Active || r.Observed < 54 || tick == r.Observed ||
                r.Inputs.Count < 3 || !r.Inputs.Skip(1).Any(c => c.Cells.Count != 0) ||
                !r.Environment.Skip(1).Any(s => s.FanAtCut == 0f) || !r.Environment.Skip(1).Any(s => s.FanAtCut == 1f))
            {
                return false;
            }
            B07bNeed(terminalCheckpoint == null && PendingTrial && regressionOwner == this &&
                regressionRun?.Service?.Count == completedSteps && completedSteps > 0 && CoastReplay &&
                BoundedReceiversIntact() && boundedMapKind == MapKind.EndpointFan &&
                ductNetwork.Grilles.Single(g => g.Port == PendingInsideA).Id == boundedCloseGrilleId &&
                !masksDirty && simulationTask != null && boundedDuctCycle != null &&
                r.Committed == completedSteps * PartialInterval &&
                tick - r.Observed >= 0 && tick - r.Observed < PartialInterval && checkpointLoaded == null &&
                checkpointHistory == null && intervalSaved == null && !partialCapture && partialAnchor < 0,
                "pending capture boundary");
            CheckRecoveryDomain();
            // Change the actual live setting after the last observation.
            // No queued input, including the active one, may see this edit.
            var vent = GetFixtureVent(autoFixture);
            B07bNeed(!PendingVents && !vent.IsOpen && engine.ObstacleMask[PendingVentCell] == 0f &&
                FixtureIndex(autoFixture.InteriorVent) == PendingVentCell, "unexpected pre-save vent");
            vent.ApplySpeedLimit(10f);
            fixtureRequestedOpen = true;
            B07bNeed(vent.IsOpen && PendingVents && ventHistory.Changes.Single() ==
                (tick, r.Observed, vent.parent.thingIDNumber, PendingVentCell, true, 10f, (bool?)null),
                "missing live vent command at save");
            EnterTerminalCheckpoint();
            Find.TickManager.Pause();
            checkpointTick = tick;
            checkpointPending = true;
            return true;
        }

        // Derive the expected file independently from the paid live map.
        private void VerifyPendingSettlement()
        {
            RequireBoundedSaveSettled();
            CheckDeliveryOwner();
            var service = regressionRun.Service;
            var batch = service.Batch;
            B07bNeed(CurrentGameTick == checkpointTick && terminalCheckpoint == this &&
                boundedDeliveryLedger == null && service.Count + 1 == completedSteps &&
                batch != null && ductNetwork.GasAmountRef == batch.Amount && batch.Substeps > 0 &&
                Math.Abs(batch.Dt - .2) < 1e-7 && batch.GrilleQ.SequenceEqual(ductNetwork.GrilleQ) &&
                engine.LastSolveSweeps == 24 && engine.ActiveRegressionSolveTrace == null &&
                engine.LastIndependentSchedule == DynamicGuardedSolve.NumericalSchedule.BoundedInterior &&
                recovery.Committed == completedSteps * PartialInterval && regressionLastCycleSucceeded &&
                lastSimulationLaunchTick == recovery.Launch && lastSynchronizedSimulationTick == recovery.Launch,
                "unsettled pending map");
            checkpointGraph = ductNetwork;
            checkpointGrid = map.gasGrid;
            checkpointWords = new uint[map.cellIndices.NumGridCells];
            for (int i = 0; i < checkpointWords.Length; i++) checkpointWords[i] = map.gasGrid.GetDirect(i);
            checkpointPacked = checkpointWords[CheckpointCell];
            (checkpointPayload, checkpointHistory, intervalSaved) = CapturePendingWindow();
        }

        private (string Delivery, string History, string Interval) CapturePendingWindow()
        {
            B07bNeed(pendingCapture && terminalCheckpoint == this && regressionOwner == this &&
                PendingTrial && recovery != null && partialAnchor == -1 &&
                recovery.CompletedAt == checkpointTick && recovery.Inputs.Count > 0,
                "pending queue changed");
            return CaptureRecoverySnapshot(checkpointTick);
        }

        private (string Delivery, string History, string Interval) CaptureRecoverySnapshot(int tick)
        {
            RequireBoundedSaveSettled();
            CheckRecoveryDomain();
            if (!SettledPartialInputs(boundedMapKind == MapKind.GeneralDuct) || recovery == null || admittingSample != null ||
                recovery.Launch != lastSimulationLaunchTick || recovery.Launch != lastSynchronizedSimulationTick ||
                lastCompletedSimulationElapsedGameTicks != PartialInterval)
                throw new InvalidOperationException("Recovery save owner changed.");
            var snapshot = PreviewSettledRecovery(recovery, tick, lastPlantStatsRebuildTick, engine.CanopyShade,
                engine.WallLeak, ductNetwork, boundedMapKind, boundedCloseGrilleId, boundedDeliveryLedger);
            return (snapshot.Delivery, snapshot.History, WithVentHistory(snapshot.Interval, tick));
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

        private (string Delivery, string History) pendingRead;

        // The stock callback must have installed the map before the test
        // observes it. Do not give a failed load a second installation path.
        private void ResumePendingCheckpoint(string[] identity)
        {
            RefreshRuntimeSettings();
            B07bCheckPacingSettings();
            RequireBoundedSaveSettled();
            var next = ductNetwork;
            var grilles = ductGrilleComps;
            int closeId = next.Grilles.Single(g => g.Port == PendingInsideA).Id;
            B07bNeed(PendingTrial && B07bRequest("B10_RESUME") == "1" && B07bRequest("B10_SAVE") == "Restore" &&
                B07bRequest("B10_POWERED_SERVICE") == "" && !DebugSettings.fastEcology && regressionOwner == null &&
                regressionRun == null && engine.ActiveRegressionSolveTrace == null &&
                !recoveryLoadPending && recovery != null && checkpointTick == CurrentGameTick && completedSteps == 0 &&
                partialRestored && PartialOwnerReady() && coarseSimulationPending && BoundedHardwareMatches(next, grilles) &&
                boundedMapKind == MapKind.EndpointFan && boundedCloseGrilleId == closeId &&
                next.Grilles[1].Port == CheckpointCell && recovery.Inputs.Count > 0 &&
                recovery.CompletedAt == checkpointTick && recovery.Committed <= 12 * PartialInterval && checkpointTick <= 180 &&
                next.PreviewBoundedCheckpoint(map.uniqueID, checkpointTick, true, boundedDeliveryLedger) == pendingRead,
                "missing or inconsistent stock recovery load");
            fixtureFanSchedule = RegressionFanSchedule.Parse("0:0,8:100,40:0", 150);
            fixtureGrilleSchedule = RegressionVentSchedule.Parse("0:1,16:0,32:1", 150);
            int slot = recovery.Observed / PartialInterval - 1;
            B07bNeed(RecoveryInputsReady() &&
                ductFanComps[0].CanResumeRegressionSpeed(fixtureFanSchedule.PercentAt(slot) / 100f) &&
                grilles.All(g => g.EffectiveOpening ==
                (g.parent.thingIDNumber == closeId && !fixtureGrilleSchedule.OpenAt(slot) ? 0f : 1f)),
                "restored recovery sources or device command");
            int end = recovery.Committed;
            foreach (var s in recovery.Environment)
            {
                end += PartialInterval;
                int cut = end / PartialInterval - 1;
                B07bNeed(s.FanAtCut == fixtureFanSchedule.PercentAt(cut) / 100f &&
                    s.Layout.OpeningFor(closeId) == (fixtureGrilleSchedule.OpenAt(cut) ? 1f : 0f),
                    "saved command does not match elapsed schedule");
            }
            var vent = MapObstacleMaskBuilder.AllVentCandidates(map).Single(b =>
                map.cellIndices.CellToIndex(b.Position) == PendingVentCell).GetComp<CompAirVent>();
            pendingVentAfter = recovery.Observed;
            B07bNeed(vent.IsOpen && vent.SpeedLimit == 10f && engine.ObstacleMask[PendingVentCell] == 0f &&
                ServedLimit(PendingVentCell, true) == 0f && PendingVents && ventHistory.Changes.Single() ==
                (checkpointTick, pendingVentAfter, vent.parent.thingIDNumber, PendingVentCell, true, 10f, (bool?)null),
                "lost pending vent on cold map");
            pendingVentReceipts = new StringBuilder("end,sync,mask,limit,pending\n");
            pendingRead = default;
            ArmRecoveryObservers();
            pendingStart = recovery.Committed;
            pendingTarget = (PendingEnd - pendingStart) / PartialInterval;
            pendingPorts = new StringBuilder(PendingPortsHeader);
            pendingResumeIdentity = identity;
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
                for (int i = 0; i < batch.GrilleQ.Length; i++)
                    pendingPorts.AppendFormat(Inv, "{0},{1},{2},{3},{4:R},{5:R}\n",
                        recovery.Committed, CurrentGameTick, ductNetwork.Grilles[i].Id,
                        ductNetwork.Grilles[i].Port, batch.GrilleQ[i], ductNetwork.GrilleOpening[i]);
                bool open = recovery.Committed > pendingVentAfter;
                float mask = engine.ObstacleMask[PendingVentCell], limit = ServedLimit(PendingVentCell, true);
                B07bNeed(mask == (open ? 1f : 0f) && limit == (open ? 10f : 0f) && PendingVents != open,
                    "restored vent affected the wrong interval");
                pendingVentReceipts.AppendFormat(Inv, "{0},{1},{2:R},{3:R},{4}\n",
                    recovery.Committed, CurrentGameTick, mask, limit, PendingVents ? 1 : 0);
                pendingResumeBatch = null;
            }
            if (completedSteps < pendingTarget) return false;
            B07bNeed(completedSteps == pendingTarget && recovery.Committed == PendingEnd &&
                recovery.Observed == PendingEnd && recovery.Inputs.Count == 0 && recovery.Environment.Count == 0 &&
                CurrentGameTick >= PendingEnd && CurrentGameTick - PendingEnd < PartialInterval &&
                recovery.Committed == pendingStart + completedSteps * PartialInterval && !recovery.Active &&
                recovery.CompletedAt == CurrentGameTick && lastSynchronizedSimulationTick == recovery.Launch &&
                BoundedReceiversIntact() && regressionLastCycleSucceeded, "pending resume settlement");
            Find.TickManager.Pause();
            RequireBoundedSaveSettled();
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-steps.csv"), recovery.Rows.ToString());
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-ports.csv"), pendingPorts.ToString());
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-vent.csv"), pendingVentReceipts.ToString());
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-reset.csv"), recoveryVentRows.ToString());
            File.WriteAllText(Path.Combine(autoRegressionRoot, "b10-pending-door.csv"), recoveryDoorRows.ToString());
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-pending-resumed.txt"), pendingResumeIdentity);
            pendingResumeIdentity = null;
            return true;
        }
    }
}
#endif
