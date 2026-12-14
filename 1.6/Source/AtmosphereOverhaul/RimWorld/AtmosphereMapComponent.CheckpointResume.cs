#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.IO;
using System.Linq;
using System.Text;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;
using RimWorld;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Explicit ordinary continuation after a verified paused load.
        // The save veto remains armed. Never enter a fixture or attach a solve trace.
        private string[] resumeIdentity;
        private uint[] resumeGrid;
        private double[] resumeTakes, resumeGives;
        private double resumeSpin;
        private bool resumeReportedFailure;

        private void BeginCheckpointResume(string[] identity)
        {
            EnsureEngine();
            RefreshRuntimeSettings();
            B07bCheckPacingSettings();
            B07bNeed(terminalCheckpoint == this && Find.TickManager.Paused && !DebugSettings.fastEcology
                && checkpointTick == Find.TickManager.TicksGame && completedSteps == 0
                && lastSimulationLaunchTick == -1 && lastSynchronizedSimulationTick == -1
                && regressionOwner == null && regressionRun == null && engine.ActiveRegressionSolveTrace == null
                && engine.ProductionAffineScheduleEligible(settings) && !coarseSimulationPending
                && !explosionSimulationRequested && !ductTopologyDirty && OrdinaryScheduler
                && ductGrilles.Count == 4 && ductGrilleComps.All(g => ductGrilles.Contains(g))
                && ductGrilleComps.All(g => g.EffectiveOpening == 1f), "resume preflight");

            // The registry and graph checks require the same order. The
            // detached restore has already joined every survivor by identity.
            for (int i = 0; i < ductGrilleComps.Length; i++) ductGrilles[i] = ductGrilleComps[i];
            OptInBoundedMap(AffineCycleAdmission.MapKind.OpenFan);
            var dispatch = engine.CaptureAffineDispatch();
            B07bNeed(SelectBoundedMap(ref dispatch, out bool inactive, out _, out _, out _)
                && !inactive && dispatch.MapOwner == AffineCycleAdmission.MapKind.OpenFan,
                "resume graph or command");
            if (IndependentCheckpoint)
                B07bNeed(dispatch.Powered.Target == 0, "running coast restore");
            string series = B07bRequest("B10_RESUME_SERIES");
            if (partialRestored) CheckIntervalSnapshot();
            if (!string.IsNullOrEmpty(series))
            {
                bool coast = IndependentCheckpoint && BranchGasCheckpoint && partialAnchor==900 &&
                    checkpointTick==901 && restoredOxygenHash!=null;
                bool powered = !IndependentCheckpoint && B07bRequest("FIXTURE")=="B" &&
                    B07bRequest("B10_DELIVERY")=="" && partialAnchor>0 && partialAnchor%6==0 &&
                    checkpointTick==partialAnchor+1 && restoredOxygenHash==null;
                B07bNeed(series=="40" && (coast || powered) && partialRestored && inputStage==0 &&
                    resumeSeries==null && dispatch.Powered.Target==SeriesTarget, "unsupported continuation");
            }
            if (IndependentCheckpoint && !BranchGasCheckpoint)
                B07bNeed(boundedDeliveryLedger.Capture() == EmptyIndependentLedger &&
                    ductNetwork.GasGiveCarry.Count == 0, "nonempty or running coast restore");
            else
                B07bNeed(boundedDeliveryLedger.ReturnToSurvivors(map.uniqueID, ductNetwork, true,
                    checkpointHistory, checkpointTick), "resume delivery owner");
            resumeSpin = ductNetwork.RegressionFanSpin(0);
            if (partialRestored)
            {
                lastSimulationLaunchTick = lastSynchronizedSimulationTick = lastStepPreparingTick = partialAnchor;
            }
            if (!string.IsNullOrEmpty(series))
                resumeSeries=new ResumeSeries(partialAnchor);
            resumeIdentity = identity;
            RegressionAutoload.ReleaseReplayTickHold();
            Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
        }

        private bool HoldCheckpointTick(TickManager clock)
        {
#if AO_B10_RECOVERY
            if (pendingResumeIdentity != null && ordinaryCycleFailure == null)
            {
                if (clock == Find.TickManager && clock.CurTimeSpeed == TimeSpeed.Normal &&
                    clock.TicksGame >= checkpointTick && clock.TicksGame < PendingEnd + 60 &&
                    Find.CurrentMap == map && Find.Maps.Count == 1 && OrdinaryScheduler &&
                    regressionOwner == null && regressionRun == null && !DebugSettings.fastEcology &&
                    boundedMapGraph == ductNetwork && !ductTopologyDirty && !explosionSimulationRequested)
                    return false;
                LatchOrdinaryCycleFailure(new InvalidOperationException("Pending resume clock or owner changed."));
            }
#endif
            if (resumeIdentity != null && ordinaryCycleFailure == null)
            {
                if (clock == Find.TickManager && clock.CurTimeSpeed == TimeSpeed.Normal
                    && clock.TicksGame >= checkpointTick && clock.TicksGame - checkpointTick < (completedSteps==0 ? 120 : 960)
                    && Find.CurrentMap == map && Find.Maps.Count == 1 && !DebugSettings.fastEcology
                    && regressionOwner == null && regressionRun == null && OrdinaryScheduler
                    && completedSteps == (resumeSeries?.Count ?? 0) && boundedMapGraph == ductNetwork && !ductTopologyDirty
                    && !explosionSimulationRequested) return false;
                LatchOrdinaryCycleFailure(new InvalidOperationException("Resume clock or owner changed."));
            }
            clock.Pause();
            return true;
        }

        private void ObserveResumeLaunch(LocalAtmosphereEngine.AffineDispatch dispatch)
        {
            B07bCheckPacingSettings();
            var fan = ductFanComps.Single();
            var power = fan.parent.GetComp<CompPowerTrader>();
            var flick = fan.parent.GetComp<CompFlickable>();
            B07bNeed(power != null && flick != null && boundedDuctCycle != null && completedSteps == (resumeSeries?.Count ?? 0)
                && dispatch?.MapOwner == AffineCycleAdmission.MapKind.OpenFan && !dispatch.ObserveRegression
                && dispatch.Backend == LocalAtmosphereEngine.AffineBackend.BoundedInterior
                && engine.ActiveRegressionSolveTrace == null && fan.EffectiveSpeed == ductNetwork.FanSpeed[0]
                && (!IndependentCheckpoint || fan.EffectiveSpeed == 0),
                "resume launch");
            if (completedSteps != 0) return;
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-resumed-command.txt"), new[] {
                "launch=" + lastSimulationLaunchTick.ToString(Inv), "fanId=" + fan.parent.thingIDNumber.ToString(Inv),
                "powerOn=" + power.PowerOn, "switchOn=" + flick.SwitchIsOn,
                "target=" + fan.EffectiveSpeed.ToString("R", Inv) });
        }

        private void ObserveResumeDrain()
        {
            B07bNeed(resumeGrid == null && boundedDuctCycle != null && boundedMapGraph == ductNetwork
                && engine.ActiveRegressionSolveTrace == null && completedSteps == 0 && regressionRun == null
                && gasManager.HasPendingDuctGas && gasManager.B07bPendingTask == null, "resume drain owner");
            resumeGrid = ductNetwork.Grilles.Select(g => map.gasGrid.GetDirect(g.Port)).ToArray();
            resumeTakes = ductNetwork.GasTakeCarry.TryGetValue(BoundedDelivery.Species, out var take)
                ? (double[])take.Clone() : new double[ductNetwork.Grilles.Length];
            // The empty coast ledger has nothing to hand back to the graph.
            resumeGives = ductNetwork.GasGiveCarry.TryGetValue(BoundedDelivery.Species, out var give)
                ? (double[])give.Clone() : new double[ductNetwork.Grilles.Length];
            B07bNeed(!IndependentCheckpoint || BranchGasCheckpoint || ductNetwork.GasGiveCarry.Count == 0,
                "unexpected pre-drain gives");
            if (BranchGasCheckpoint)
            {
                var step = ductNetwork.PendingGas.Single();
                var rows = new StringBuilder("port,portAbs,chainQ,dt,substeps\n");
                for (int i = 0; i < resumeGrid.Length; i++)
                    rows.AppendFormat(Inv, "{0},{1:R},{2:R},{3:R},{4}\n", i, step.PortAbs[i],
                        step.ChainQ.Single(), step.Dt, step.Substeps);
                File.WriteAllText(Path.Combine(autoRegressionRoot, "result", "b10-resumed-gas.csv"), rows.ToString());
            }
        }

        private bool ObserveRestoredInput => partialRestored && resumeIdentity != null && (resumeSeries==null || resumeSeries.Count==0);

        private bool EndCheckpointResume()
        {
            if (resumeSeries!=null)
            {
                FinishResumeSample();
                if (completedSteps>1) return FinishResumeSeries();
            }
            else Find.TickManager.Pause();
            int now = Find.TickManager.TicksGame;
            B07bCheckPacingSettings();
            B07bNeed(completedSteps == 1 && lastSimulationLaunchTick == lastSynchronizedSimulationTick
                && lastSimulationLaunchTick > checkpointTick && lastSimulationLaunchTick <= checkpointTick + 6
                && now > lastSimulationLaunchTick && now - checkpointTick <= 120
                && simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                && !gasManager.HasPendingDuctGas && boundedDuctCycle == null && resumeGrid != null
                && boundedMapKind == AffineCycleAdmission.MapKind.OpenFan && BoundedReceiversIntact()
                && engine.LastIndependentSchedule == DynamicGuardedSolve.NumericalSchedule.BoundedInterior
                && lastCompletedSimulationElapsedGameTicks == 6 && regressionRun == null && regressionOwner == null
                && engine.ActiveRegressionSolveTrace == null && !ductNetwork.Prepared && ductNetwork.Recorded,
                "resume collection");
            if (IndependentCheckpoint)
            {
                CheckStoppedBranch(ductNetwork);
                if (BranchGasCheckpoint)
                {
                    var nodes = new StringBuilder("node,cell,layer,amount,smoke\n");
                    var gas = ductNetwork.GasConc[BoundedDelivery.Species];
                    for (int i = 0; i < ductNetwork.NodeCount; i++)
                        nodes.AppendFormat(Inv, "{0},{1},{2},{3:R},{4:R}\n", i, ductNetwork.NodeCell[i],
                            ductNetwork.NodeLayer[i], ductNetwork.GasAmountRef[i], gas[i]);
                    File.WriteAllText(Path.Combine(autoRegressionRoot, "result", "b10-resumed-nodes.csv"), nodes.ToString());
                }
            }
            var rows = new StringBuilder("port,id,cell,before,after,takeBefore,giveBefore,takeAfter,giveAfter,q\n");
            ductNetwork.GasTakeCarry.TryGetValue(BoundedDelivery.Species, out var take);
            for (int i = 0; i < ductNetwork.Grilles.Length; i++)
            {
                var g = ductNetwork.Grilles[i];
                rows.AppendFormat(Inv, "{0},{1},{2},{3},{4},{5:R},{6:R},{7:R},{8:R},{9:R}\n",
                    i, g.Id, g.Port, resumeGrid[i], map.gasGrid.GetDirect(g.Port), resumeTakes[i], resumeGives[i],
                    take?[i] ?? 0,
                    ductNetwork.GasGiveCarry[BoundedDelivery.Species][i], ductNetwork.GrilleQ[i]);
            }
            if (resumeSeries==null)
                B07bNeed(boundedDeliveryLedger.Collect(map.uniqueID, ductNetwork, true)
                    && ductNetwork.GasGiveCarry.Count == 0, "resume recollection");
            string ledger=resumeSeries==null ? boundedDeliveryLedger.Capture()
                : boundedDeliveryLedger.PreviewCollection(map.uniqueID,ductNetwork,true);
            B07bNeed(ledger!=null, "unsettled first drain");
            File.WriteAllText(Path.Combine(autoRegressionRoot, "result", "b10-resumed-ports.csv"), rows.ToString());
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-resumed-ledger.txt"),
                new[] { ledger });
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-resumed.txt"), new[] {
                "schema=ao.b10.resume.v1", "tick=" + checkpointTick.ToString(Inv),
                "launch=" + lastSimulationLaunchTick.ToString(Inv), "sync=" + now.ToString(Inv),
                "steps=" + completedSteps.ToString(Inv), "represented=" + lastCompletedSimulationElapsedGameTicks.ToString(Inv),
                "sweeps=" + engine.LastSolveSweeps.ToString(Inv), "mapOwner=" + boundedMapKind,
                "observer=0", "pending=0", "speed=" + ductNetwork.FanSpeed[0].ToString("R", Inv),
                "spinBefore=" + resumeSpin.ToString("R", Inv), "spinAfter=" + ductNetwork.RegressionFanSpin(0).ToString("R", Inv),
                "dt=" + ductNetwork.LastDt.ToString("R", Inv) });
            if (partialRestored) PublishIntervalReceipt(autoRegressionRoot);
            if (resumeSeries!=null) return false;
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot, "b10-reloaded.txt"), resumeIdentity);
            resumeIdentity = null;
            return true;
        }
    }
}
#endif
