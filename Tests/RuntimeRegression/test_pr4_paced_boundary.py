"""PR4/B10 paced wiring checks; source-linked Managed tests exercise behavior."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '1.6/Source/AtmosphereOverhaul/RimWorld'


class PacedBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.main = (BASE / 'AtmosphereMapComponent.cs').read_text(encoding='utf-8-sig')
        self.reg = (BASE / 'AtmosphereMapComponent.Regression.cs').read_text(encoding='utf-8-sig')

    def test_isolated_probe_handshakes_and_terminal_ownership(self):
        start = self.main.split('private void StartSimulationTask(', 1)[1].split('private bool vacuumSeedPending', 1)[0]
        for ready, release, operation in (
            ('grilleReady', 'grilleEdited', 'ApplyInflightGrille('),
            ('pauseReady', 'pauseEntry', 'BeginCollectorProbe('),
        ):
            worker, caller = start.split('}, TaskCreationOptions.DenyChildAttach);', 1)
            self.assertLess(worker.index(ready + '.SetResult(true)'), worker.index(release + '.Task.Wait('))
            self.assertLess(caller.index(ready + '.Task'), caller.index(operation))
            self.assertLess(caller.index(operation), caller.index(release + '.SetResult(true)'))
            self.assertIn('finally { ' + release + '.TrySetResult(false); }', caller)
        partial = (BASE / 'AtmosphereMapComponent.PartialPause.cs').read_text(encoding='utf-8-sig')
        entry = partial.split('private void TryBeginPartialPause(', 1)[1].split('private void RequirePartialPauseBoundary(', 1)[0]
        self.assertIn('if (!ReservePartialCollection())', self.main)
        self.assertNotIn('.IsCompleted', entry)
        self.assertIn('simulationTask == local', entry)

    def test_both_drain_paths_before_classification_and_launch(self):
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        gate = tick.index('if (b07bPaced)')
        wrapper = tick.index('if (!PacedRegressionBoundary.TryCollect(() => ready = b07bCycleFence.Collect(', gate)
        defer = tick.index('B07bCollectionFailed) || !ready) return;', wrapper)
        ordinary = tick.index('else CollectFinishedTasks();', defer)
        classify = tick.index('RegressionAfterSynchronization()) return;', ordinary)
        self.assertLess(tick.index('b07bQuarantined'), gate)
        self.assertLess(gate, wrapper)
        self.assertLess(wrapper, defer)
        self.assertLess(defer, ordinary)
        self.assertLess(ordinary, classify)
        args = tick[wrapper:defer]
        self.assertIn('simulationTask, patchSimulationTask, gasManager.B07bPendingTask, simulationException,', args)
        self.assertIn('completedSteps, CollectFinishedTasks,', args)
        self.assertIn('() => simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null,', args)
        self.assertIn('() => completedSteps, () => regressionLastCycleSucceeded)', args)
        self.assertLess(tick.index('RegressionAfterSynchronization()) return;'), tick.index('StartSimulationTask(affineDispatch,inactiveSelection,inactiveGraph);'))
        collect = self.main.split('private void CollectFinishedTasks()', 1)[1].split('public override void MapComponentUpdate()', 1)[0]
        ordered = ['CompleteScheduledBatchIfReady(OrdinaryScheduler, allowDuctDrain: !OrdinaryScheduler);', 'TickWorkers(engine);', 'CompleteFinishedPatchSimulation();', 'CompleteFinishedSimulation();']
        self.assertEqual(sorted(collect.index(s) for s in ordered), [collect.index(s) for s in ordered])

    def test_finish_defers_before_owner_clear_and_lock(self):
        finish = self.reg.split('private void FinishRegression(', 1)[1]
        guard = finish.index('if (b07bPaced && !B07bWorkersSettled)')
        self.assertLess(guard, finish.index('regressionOwner = null;'))
        self.assertLess(guard, finish.index('lock (engineLock)'))
        self.assertIn('failure = b07bQuarantineFailure;', finish)
        removed = self.main.split('public override void MapRemoved()', 1)[1].split('public void RebuildObstacleMask()', 1)[0]
        self.assertLess(removed.index('simulationTask.Wait(250)'), removed.index('B07bFinishQuarantineIfSettled();'))

    def test_control_rows_predicate_not_a_conflict(self):
        gate = self.reg.split('private void B07bPreparePacing(', 1)[1].split('private void B07bCheckPacingSettings()', 1)[0]
        self.assertIn('B07bRequest("B05_CONTROL_ROWS") == (solver == ExperimentalDuctSolverMode.CoupledCoarse && !fanLong ? "v2-r10" : "")', gate)
        conflict = gate.split('foreach (string flag in new[] { "B04_FAULT"', 1)[1].split('"conflicting protocol " + flag);', 1)[0]
        self.assertIn('"B04_CONTROL_ROWS"', conflict)
        self.assertNotIn('"B05_CONTROL_ROWS"', conflict)

    def test_quarantine_preserves_first_cause(self):
        q = self.reg.split('private void B07bQuarantine(', 1)[1].split('private void B07bCollectionFailed(', 1)[0]
        ordered = ['b07bQuarantined = true;', 'if (b07bQuarantineFailure != null) return;',
                   'b07bCycleFence?.Fail(failure);',
                   'b07bQuarantineFailure = b07bCycleFence?.Failure ?? failure;',
                   'b07bQuarantineStage = stage;', 'Log.Error(']
        positions = [q.index(s) for s in ordered]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('"stage=" + stage + "\\n" + b07bQuarantineFailure', q)
        self.assertNotIn('lock (', q)
        self.assertNotIn('.Wait(', q)
        self.assertIn('bootstrap-error.txt', q)

    def test_fence_launch_observation_and_finish(self):
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        ordered = ['RegressionBeforeLaunch()) return;', 'if (b07bPaced) b07bCycleFence.BeginLaunch(completedSteps);',
                   'engine.CaptureAffineDispatch();', 'PrepareTemperatureSources();', 'StartSimulationTask(affineDispatch,inactiveSelection,inactiveGraph);',
                   'if (b07bPaced) b07bCycleFence.Launched(simulationTask);',
                   'catch (Exception ex) when (b07bPaced)', 'B07bLaunchFailed(ex);']
        positions = [tick.index(s) for s in ordered]
        self.assertEqual(positions, sorted(positions))
        obs = self.reg.split('private void B07bAfterSynchronization()', 1)[1].split('private sealed class RegressionRun', 1)[0]
        self.assertLess(obs.index('B07bNeed(!pending,'), obs.index('File.AppendAllText('))
        self.assertLess(obs.index('File.AppendAllText('), obs.index('b07bCycleFence.Observed();'))
        finish = self.reg.split('private void FinishRegression(', 1)[1]
        self.assertLess(finish.index('if (b07bPaced && completed && !b07bCycleFence.Idle)'),
                        finish.index('regressionOwner = null;'))

    def test_production_candidate_observation_has_no_execution_grant(self):
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        launch = self.main.split('private void StartSimulationTask(', 1)[1]
        select = self.main.split('private bool TrySelectAffineLaunch(', 1)[1].split('private AffineCycleAdmission.TopologyDecision AssessAffineTopology(', 1)[0]
        observe = self.main.split('private void ObserveProductionAffineCandidate(', 1)[1].split('private bool RejectIndependentPreflight(', 1)[0]
        self.assertLess(observe.index('if (!B10OrdinaryFaultOwned || !b10IndependentPassiveWitness) return;'), observe.index('File.AppendAllText('))
        self.assertLess(tick.index('if (B10OrdinaryFaultOwned && b10IndependentPassiveWitness)'), tick.index('TrySelectAffineLaunch('))
        self.assertLess(tick.index('TrySelectAffineLaunch('), tick.index('RejectIndependentPreflight(decision,stage)'))
        self.assertEqual(self.main.count('RaiseStepPreparing('), 1)
        self.assertLess(tick.index('RaiseStepPreparing('), tick.index('MatchesIndependentGraph(affineDispatch)'))
        self.assertLess(tick.index('MatchesIndependentGraph(affineDispatch)'), tick.index('PrepareTemperatureSources();'))
        self.assertLess(tick.index('RejectIndependentPreflight(decision,stage)'), tick.index('PrepareTemperatureSources();'))
        ordered = ['stage="registry"', 'AssessAffineTopology(true,false', 'observe?.Invoke(stage,decision)',
                   'decision.SelectedRoute!=AffineCycleAdmission.Route.AffineCandidate) return false',
                   'engine.CaptureIndependentPassiveDispatch(', 'RebuildDuctNetwork();', 'stage="graph"',
                   'AssessAffineTopology(true,true', 'observe?.Invoke(stage,decision)',
                   'decision.SelectedRoute!=AffineCycleAdmission.Route.AffineCandidate) return false',
                   'affineDispatch.Powered.Matches(decision.Powered)', 'engine.BindIndependentPassiveGraph(']
        offset = 0
        for step in ordered:
            offset = select.index(step, offset) + len(step)
        for token in ('regressionRun', 'b10', 'B10Ordinary', 'RejectIndependentPreflight', 'PrepareTemperatureSources'):
            self.assertNotIn(token, select)
        self.assertLess(launch.index('!ReferenceEquals(affineDispatch.Graph,ductNetwork)'), launch.index('PrepareDuctLaunch();'))
        self.assertLess(launch.index('!ReferenceEquals(affineDispatch.Graph,preparedDucts)'), launch.index('simulationTask = Task.Factory.StartNew'))
        self.assertNotIn('EnterAffineDispatch(', observe)
        self.assertNotIn('ExperimentalDuctMode', observe)
        assess = self.main.split('private AffineCycleAdmission.TopologyDecision AssessAffineTopology(', 1)[1].split('private AffineRequest IndependentWitnessRequest(', 1)[0]
        for source in ('ductNodes','ductGrilles','ductFans','ductCowls','net.GrilleComponent','ProductionAffineScheduleEligible'):
            self.assertIn(source, assess)
        for token in ('Environment.GetEnvironmentVariable', 'regressionRun', 'b10'):
            self.assertNotIn(token, assess)

    def test_affine_dispatch_scope_before_graph_and_worker_mutation(self):
        launch = self.main.split('private void StartSimulationTask(', 1)[1].split('private void RefreshWallLeak()', 1)[0]
        ordered = ['engine.ValidateAffineDispatch(affineDispatch);', 'PrepareLocalForcings(',
                   'engine.ValidateAffineDispatch(affineDispatch);', 'PrepareDuctLaunch();',
                   'lock (engineLock)', 'using (engine.EnterAffineDispatch(affineDispatch))', 'engine.ApplyGroundEnergy(']
        pos = -1
        for token in ordered:
            pos = launch.index(token, pos + 1)
        sim = BASE.parent / 'Simulation'
        duct = (sim / 'LocalAtmosphereEngine.Ducts.cs').read_text(encoding='utf-8-sig')
        prep = duct.split('internal bool PrepareDucts(', 1)[1].split('private bool PrepareDuctsCore(', 1)[0]
        self.assertLess(prep.index('RequireAffineDispatch()'), prep.index('PrepareDynamicDucts('))
        self.assertIn('affineBudget);', prep)
        solve = (sim / 'LocalAtmosphereEngine.Compressible.cs').read_text(encoding='utf-8-sig')
        self.assertLess(solve.index('var affineDispatch=RequireAffineDispatch();'), solve.index('bool b04JointBasis = affineDispatch!=null'))
        self.assertLess(solve.index('affine dispatch changed during setup'), solve.index('if (affineDispatch!=null)'))
        self.assertLess(solve.index('if (affineDispatch!=null)'), solve.index('solverPath = SolveAffineNative('))
        record = (sim / 'LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        self.assertLess(record.index('RequireAffineDispatch()!=null'), record.index('PublishAffineRecord('))
        self.assertLess(record.index('PublishAffineRecord('), record.index('B04Need(fault!="AfterRecord"'))
        bridge = (sim / 'LocalAtmosphereEngine.DuctPreparation.cs').read_text(encoding='utf-8-sig')
        publish = bridge.split('private void PublishAffineRecord(', 1)[1].split('private void MarkDynamicRecorded(', 1)[0]
        ordered = ['RequireDynamicPreparation(net);', 'policy.RequirePublish(', 'recordStarted=true;',
                   'publishBoundaryRates?.Invoke();', 'Array.Copy(final.Pressure,', 'DuctsEndSolve(Pressure.Read);',
                   '"Record mismatch"', 'MarkDynamicRecorded(net);']
        positions = [publish.index(s) for s in ordered]
        self.assertEqual(positions, sorted(positions))
        finish = bridge.split('private void ConsumeDynamicFinish(', 1)[1]
        self.assertLess(finish.index('RequireAffineDispatch()'), finish.index('dynamicPreparation.ConsumeFinish('))

    def test_affine_record_witness_stops_and_observers(self):
        sim = BASE.parent / 'Simulation'
        core = (sim / 'LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        ordered = ['solvePolicy.StopStage==AffineRegressionStopStage.DetachedBeforeRecordScreen',
                   'recordPolicy.RequireLimit(exact,net.FPerQ);',
                   'solvePolicy.StopStage==AffineRegressionStopStage.DetachedAfterRecordScreen',
                   'B04Need(!admissionWitness', 'RequireAffineDispatch()!=null', 'PublishAffineRecord(',
                   'B04Need(fault!="AfterRecord"', 'TryCaptureCoupledDiagnosticSample(run,', 'B04WriteRecord(pathEvidence,']
        pos = -1
        for token in ordered:
            pos = core.index(token, pos + 1)
        bridge = (sim / 'LocalAtmosphereEngine.DuctPreparation.cs').read_text(encoding='utf-8-sig')
        publish = bridge.split('private void PublishAffineRecord(', 1)[1].split('private void MarkDynamicRecorded(', 1)[0]
        for token in ('B04', 'B05', 'B06', 'session.', 'File.', 'GuardedPortRequest('):
            self.assertNotIn(token, publish)

    def test_ordinary_scheduler_rejects_before_drain_or_replacement(self):
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        self.assertLess(tick.index('if (ordinaryCycleFailure != null)'), tick.index('EnsureEngine();'))
        self.assertIn('catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }', tick)
        self.assertLess(tick.index('AffineCycleFence.LocalHandlesConsumed(simulationTask, patchSimulationTask)'), tick.index('PrepareTemperatureSources();'))
        self.assertIn('catch (Exception ex) when (OrdinaryScheduler)', tick)
        collect = self.main.split('private void CollectFinishedTasks()', 1)[1].split('public override void MapComponentUpdate()', 1)[0]
        self.assertLess(collect.index('RequireOrdinaryWorkersHealthy();'), collect.index('CompleteScheduledBatchIfReady(OrdinaryScheduler, allowDuctDrain: !OrdinaryScheduler);'))
        complete = self.main.split('private void CompleteFinishedSimulation()', 1)[1].split('private void DrawActiveAtmosphereOverlays()', 1)[0]
        self.assertLess(complete.index('RequireOrdinaryWorkersHealthy();'), complete.index('PruneApiRegions();'))
        self.assertLess(complete.index('RequireOrdinaryWorkersHealthy();'), complete.index('completedSteps++;'))
        patch = self.main.split('private void CompleteFinishedPatchSimulation()', 1)[1].split('private void RoutePendingAcousticResidueToPatchUnsafe()', 1)[0]
        self.assertLess(patch.index('RequireOrdinaryWorkersHealthy();'), patch.index('gasManager.AdvanceTemporalPatchGases('))
        fine = self.main.split('private void TickTemporalPatch(', 1)[1].split('private void CompleteFinishedPatchSimulation()', 1)[0]
        self.assertLess(fine.index('LocalHandlesConsumed(simulationTask, patchSimulationTask)'), fine.index('patchSimulationTask = Task.Factory.StartNew'))
        save = self.main.split('public override void ExposeData()', 1)[1].split('private void RequireOrdinaryWorkersHealthy()', 1)[0]
        self.assertLess(save.index('if (Scribe.mode == LoadSaveMode.Saving) RequireOrdinarySaveEntry();'), save.index('base.ExposeData();'))
        entry = self.main.split('private void RequireOrdinarySaveEntry()', 1)[1].split('private void RequireOrdinarySaveBoundary()', 1)[0]
        self.assertIn('if (ordinaryCycleFailure != null)', entry)
        self.assertIn('throw new InvalidOperationException("Cannot serialize quarantined atmosphere state.", ordinaryCycleFailure);', entry)
        self.assertIn('if (ordinarySave) RequireOrdinarySaveBoundary();', save)
        prefix = self.main.split('[HarmonyPatch(typeof(Map), nameof(Map.ExposeData))]', 1)[1].split('public override void ExposeData()', 1)[0]
        self.assertIn('if (Scribe.mode != LoadSaveMode.Saving) return;', prefix)
        self.assertIn('owner.SettleOrdinaryWorkersForSave();', prefix)
        self.assertIn('catch (Exception ex) { LatchOrdinaryCycleFailure(ex); throw; }', prefix)
        self.assertIn('bool collectWorkers = Scribe.mode == LoadSaveMode.Saving && !ordinarySave;', save)
        latch = self.main.split('private void LatchOrdinaryCycleFailure(', 1)[1].split('private void RequireOrdinarySaveBoundary()', 1)[0]
        self.assertIn('if (ordinaryCycleFailure == null)', latch)
        self.assertLess(latch.index('ordinaryCycleFailure = failure;'), latch.index('Find.TickManager?.Pause();'))
        self.assertNotIn('Wait(', latch)
        self.assertNotIn('lock (', latch)
        gas = (BASE.parent / 'Gases/AtmosphereGasManager.cs').read_text(encoding='utf-8-sig')
        self.assertLess(gas.index('if (rejectFailedWorker) AffineCycleFence.RequireSettledSuccess('), gas.index('ApplyGasBatchResult(scheduledGasTask.Result);'))
        self.assertIn('if (scheduledGasTask != null || isSolverLaunchTick)', gas)

    def test_ordinary_duct_drain_owned_by_successful_local_collection(self):
        gas = (BASE.parent / 'Gases/AtmosphereGasManager.cs').read_text(encoding='utf-8-sig')
        air = (BASE.parent / 'Gases/AtmosphereGasManager.AirMovers.cs').read_text(encoding='utf-8-sig')
        batch = gas.split('internal void CompleteScheduledBatchIfReady(', 1)[1].split('public void TickGasScheduler(', 1)[0]
        self.assertIn('bool allowDuctDrain = true', batch)
        self.assertEqual(batch.count('ApplyPendingAirMoverGasTransfers(allowDuctDrain);'), 2)
        self.assertNotIn('ApplyPendingAirMoverGasTransfers();', batch)
        transfer = air.split('private void ApplyPendingAirMoverGasTransfers(', 1)[1].split('private void ExposeAirMoverGasTransfers()', 1)[0]
        self.assertIn('bool allowDuctDrain = true', transfer)
        self.assertEqual(transfer.count('ApplyPendingDuctGas();'), 1)
        self.assertIn('if (allowDuctDrain) ApplyPendingDuctGas();', transfer)
        collect = self.main.split('private void CollectFinishedTasks()', 1)[1].split('public override void MapComponentUpdate()', 1)[0]
        self.assertIn('CompleteScheduledBatchIfReady(OrdinaryScheduler, allowDuctDrain: !OrdinaryScheduler);', collect)
        complete = self.main.split('private void CompleteFinishedSimulation()', 1)[1].split('private void DrawActiveAtmosphereOverlays()', 1)[0]
        ordered = ['RequireOrdinaryWorkersHealthy();', 'if (gasManager.HasPendingDuctGas && gasManager.B07bPendingTask != null) return;',
                   'CompleteAirMoverGasTransfers();', 'CompleteDuctsMainThread();',
                   'if (OrdinaryScheduler && gasManager.HasPendingDuctGas)', 'completedSteps++;']
        pos = -1
        for token in ordered:
            pos = complete.index(token, pos + 1)
        save = self.main.split('private void SettleOrdinaryWorkersForSave()', 1)[1].split('public override void ExposeData()', 1)[0]
        ordered = ['RequireOrdinarySaveEntry();', 'simulationTask.GetAwaiter().GetResult();', 'RequireOrdinaryWorkersHealthy();',
                   'gasTask.GetAwaiter().GetResult();', 'RequireOrdinaryWorkersHealthy();',
                   'CompleteScheduledBatchIfReady(true, allowDuctDrain: false);', 'CompleteFinishedSimulation();',
                   'if (simulationTask != null)', 'RequireOrdinaryWorkersHealthy();']
        pos = -1
        for token in ordered:
            pos = save.index(token, pos + 1)

    def test_ordinary_probe_uses_actual_quarantine_boundaries(self):
        gate = self.reg.split('private void B07bPreparePacing(', 1)[1].split('private void B07bCheckPacingSettings()', 1)[0]
        ordered = ['RegressionAutoload.ReplayLoadReturned', 'BASE_SHA256', 'nonidle arm', 'B07bCheckPacingSettings();',
                   'B10 fault requires exact admitted ordinary replay', 'if (ordinaryFault)', 'b10OrdinaryFault = cycleFault',
                   'return; // No tick hold, paced fence or paced evidence.', 'b07bCycleFence = new AffineCycleFence();']
        pos = -1
        for token in ordered:
            pos = gate.index(token, pos + 1)
        self.assertIn('(request == "Off" && ordinaryFault)', gate)
        self.assertIn('regressionOwner == this && regressionRun != null', self.reg)
        self.assertIn('(regressionOwner == null || B10OrdinaryFaultOwned)', self.main)
        obs = self.reg.split('private void B10FinishOrdinaryFaultIfSettled()', 1)[1].split('private float b07bDt', 1)[0]
        self.assertLess(obs.index('!B07bWorkersSettled'), obs.index('RequireOrdinarySaveEntry();'))
        self.assertLess(obs.index('RequireOrdinarySaveEntry();'), obs.index('MapComponentTick();'))
        self.assertLess(obs.index('MapComponentTick();'), obs.index('FinishRegression(false, "ordinary_quarantined"'))
        self.assertIn('ReferenceEquals(ex.InnerException, failure)', obs)
        self.assertNotIn('.Wait(', obs)
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        self.assertLess(tick.index('if (ordinaryCycleFailure != null) { Find.TickManager?.Pause(); return; }'), tick.index('EnsureEngine();'))
        self.assertIn('B10OrdinaryFaultOwned && b10OrdinaryFault != "None" && completedSteps != regressionRun.ObservedSteps', tick)

    def test_ordinary_nominal_requires_successful_owned_queue(self):
        gate = self.reg.split('private void B07bPreparePacing(', 1)[1].split('private void B07bCheckPacingSettings()', 1)[0]
        self.assertIn('cycleFault == "OrdinaryNominal" && solver == ExperimentalDuctSolverMode.Legacy', gate)
        self.assertIn('b10IndependentPassiveWitness=affine && (cycleFault=="OrdinaryNominal" || unsupported || direct);', gate)
        self.assertLess(gate.index('B10 fault requires exact admitted ordinary replay'), gate.index('b10OrdinaryFault = cycleFault == "OrdinaryNominal" || unsupported || direct ? "None"'))
        complete = self.main.split('private void CompleteFinishedSimulation()', 1)[1].split('private void DrawActiveAtmosphereOverlays()', 1)[0]
        ordered = ['RequireOrdinaryWorkersHealthy();', 'bool inactiveNominal = ordinaryNominal && b10DirectAffine && FixtureInactive;', 'if (ordinaryNominal && (!OrdinaryScheduler || (!inactiveNominal && !gasManager.HasPendingDuctGas)))',
                   'CompleteDuctsMainThread();', 'if (OrdinaryScheduler && gasManager.HasPendingDuctGas)', 'completedSteps++;',
                   'RaiseStepApplied(previousSynchronizedTick);', 'if (ordinaryNominal) b10OrdinaryNominalCollections++;']
        pos = -1
        for token in ordered:
            pos = complete.index(token, pos + 1)
        finish = self.reg.split('private void FinishRegression(', 1)[1]
        self.assertLess(finish.index('b10OrdinaryNominalCollections != r.Window.MeasureTarget'), finish.index('regressionRun = null;'))
        self.assertLess(finish.index('int ordinaryNominalCollections = b10OrdinaryNominalCollections;'), finish.index('B07bClearPreparedPacing();'))
        self.assertLess(finish.index('B07bClearPreparedPacing();'), finish.index('"b10-ordinary-nominal.txt"'))
        launcher = (BASE.parent.parent.parent.parent / 'Tests/RuntimeRegression/RunRegression.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("if ($B10CycleFault -notin @('None','OrdinaryNominal','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet'))", launcher)

    def test_direct_affine_has_no_b05_diagnostic_authority(self):
        self.assertIn('b05.Kind == (affine && !fanLong && !direct ?', self.reg)
        self.assertIn('b10DirectAffine=direct;', self.reg)
        self.assertIn('DirectAffine = b10DirectAffine', self.reg)
        self.assertIn('if (r.DirectAffine || r.Solver == ExperimentalDuctSolverMode.Legacy', self.reg)
        self.assertIn('r.DirectAffine && !FixtureInactive ? path != LocalAtmosphereSolverPath.CoupledRhsSor', self.reg)
        self.assertIn('ao.b10.independent-dispatch.v1', self.reg)
        self.assertIn('request.Direct && (affineDispatch!=null || engine.ActiveCoupledDiagnosticsIdentity!=null)', self.main)
        self.assertIn('new AffineRequest(b10DirectAffine,b10SkyCandidate', self.main)
        self.assertIn('AffineRegressionSolvePolicy.HistoricalRecordQ);', self.main)
        self.assertIn('!request.Direct,request.Seed,request.Backend,mapOwner,request.IsolatedSeedPa)', self.main)
        self.assertIn('b10R01SeedPa==4000?GuardedPortBlock.SeedPolicy.HighInitialCoarse:', self.main)
        self.assertIn('b10R01SeedPa=directR01?', self.reg)

    def test_inactive_selection_is_pre_source_not_fallback(self):
        tick = self.main.split('public override void MapComponentTick()',1)[1].split('private void CollectFinishedTasks()',1)[0]
        select = self.main.split('private bool TrySelectAffineLaunch(', 1)[1].split('private AffineCycleAdmission.TopologyDecision AssessAffineTopology(', 1)[0]
        self.assertLess(tick.index('TrySelectAffineLaunch('),tick.index('PrepareTemperatureSources();'))
        self.assertLess(select.index('inactiveSelection=request.Direct'),select.index('engine.CaptureIndependentPassiveDispatch('))
        self.assertIn('if (!inactiveSelection) affineDispatch=engine.CaptureIndependentPassiveDispatch',select)
        self.assertLess(select.index('inactiveGraph=ductNetwork;'),select.index('engine.BindIndependentPassiveGraph('))
        launch=self.main.split('private void StartSimulationTask(',1)[1]
        self.assertLess(launch.index('Inactive affine selection changed after source preparation.'),launch.index('PrepareDuctLaunch();'))
        self.assertLess(launch.index('Inactive affine opening changed.'),launch.index('simulationTask = Task.Factory.StartNew'))
        self.assertLess(launch.index('Inactive affine selection became active during preparation.'),launch.index('B07bAuditUse("projection"'))
        self.assertIn('DirectReference = r.DirectAffine && !FixtureInactive',self.reg)
        self.assertIn('directInactive = cycleFault == "OrdinaryDirect" && FixtureInactive',self.reg)

    def test_unsupported_preflight_is_not_partial_failure(self):
        reject = self.main.split('private bool RejectIndependentPreflight(',1)[1].split('public override void MapComponentTick()',1)[0]
        self.assertLess(reject.index('Route.AffineCandidate) return false;'), reject.index('!B07bWorkersSettled'))
        self.assertLess(reject.index('!B07bWorkersSettled'), reject.index('b10-preflight-rejected.txt'))
        self.assertLess(reject.index('b10-preflight-rejected.txt'), reject.index('FinishRegression(false,"affine_preflight_rejected",true)'))
        self.assertNotIn('LatchOrdinaryCycleFailure(',reject)
        self.assertNotIn('StartSimulationTask(',reject)
        self.assertNotIn('PrepareTemperatureSources(',reject)
        launcher = (BASE.parent.parent.parent.parent / 'Tests/RuntimeRegression/RunRegression.ps1').read_text(encoding='utf-8-sig')
        self.assertLess(launcher.index("if ($B10CycleFault -eq 'OrdinaryUnsupported') {\n            $rejected"),launcher.index("if ($B10CycleFault -notin @('None','OrdinaryNominal','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet')) {"))

    def test_isolated_save_guard_before_collection_or_serialization(self):
        save = self.main.split('public override void ExposeData()', 1)[1].split('public override void MapComponentTick()', 1)[0]
        guard = save.index('if (Scribe.mode == LoadSaveMode.Saving && (b07bPaced || b07bQuarantined))')
        self.assertLess(guard, save.index('throw new InvalidOperationException(', guard))
        self.assertLess(save.index('throw new InvalidOperationException(', guard), save.index('base.ExposeData();'))
        self.assertLess(guard, save.index('CompleteFinishedSimulation();'))


if __name__ == '__main__':
    unittest.main()
