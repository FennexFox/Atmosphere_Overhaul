"""Wiring checks for regression-only receipt-before-queue ownership."""
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2] / '1.6/Source/AtmosphereOverhaul'

class QueuePublication(unittest.TestCase):
    def test_regression_receipts_precede_visible_queue(self):
        s = (ROOT / 'RimWorld/AtmosphereMapComponent.Ducts.cs').read_text(encoding='utf-8')
        body = s.split('private void CompleteDuctStepUnsafe(', 1)[1].split('private void CompleteDuctsMainThread(', 1)[0]
        self.assertIn('if (!b07bAuditCycle && !engine.B04HasPendingTransport)', body)
        branch = body.split('RegressionEvidencePublication.PublishQueuedStep(', 1)[1]
        self.assertLess(branch.index('B07bAuditEnqueue(record)'), branch.index('B04CaptureQueuedTransport(net, substeps)'))
        self.assertLess(branch.index('B04CaptureQueuedTransport(net, substeps)'), branch.index('() => PublishDuctStep(net,record)'))
        publish = body.split('private void PublishDuctStep(', 1)[1]
        self.assertLess(publish.index('boundedDuctCycle.Enqueue(net,record);'), publish.index('net.PendingGas.Add(record)'))
        self.assertIn('() => engine.B04RetireQueuedTransport(net)', branch)
        self.assertNotIn('PendingGas.Clear', body)

    def test_bounded_queue_precedes_sources_and_guards_synchronization(self):
        s = (ROOT / 'RimWorld/AtmosphereMapComponent.cs').read_text(encoding='utf-8')
        launch = s.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        self.assertLess(launch.index('new BoundedDuctCycle(affineDispatch.Graph)'), launch.index('PrepareTemperatureSources();'))
        collect = s.split('private void CompleteFinishedSimulation()', 1)[1]
        ordered = ('RequireOrdinaryWorkersHealthy();', 'boundedDuctCycle?.RequireQueued(',
                   'CompleteAirMoverGasTransfers();', 'CompleteDuctsMainThread();', 'boundedDuctCycle?.Complete(',
                   'completedSteps++;', 'boundedDuctCycle=null;', 'simulationTask = null;')
        offset = 0
        for token in ordered:
            offset = collect.index(token, offset) + len(token)
        drain = (ROOT / 'Gases/AtmosphereGasManager.Ducts.cs').read_text(encoding='utf-8')
        # Preserve the queue receipt ordering with the explicit general mask.
        self.assertLess(drain.index('net.GasAmountRef = step.Amount;'), drain.index('MoveDuctGas(net, gases[i], step, boundedRecovery, generalMask);'))
        self.assertIn('ApplyPendingDuctGas(boundedRecovery: true,generalMask:general?mask:null);', drain)
        move = drain.split('private void MoveDuctGas(', 1)[1]
        self.assertLess(move.index('if (generalMask!=null && generalMask[c]==0f) continue;'), move.index('float density = ReadGasDensity(state, c);'))
        blocked_credit = move.split('if (generalMask!=null && generalMask[c]==0f)', 2)[2]
        self.assertLess(blocked_credit.index('giveCarry[g]=total;'), blocked_credit.index('float receiver = ReadGasDensity(state, c);'))

    def test_general_stock_save_selects_actual_owner(self):
        s = (ROOT / 'RimWorld/AtmosphereMapComponent.PendingCheckpoint.cs').read_text(encoding='utf-8-sig')
        body = s.split('private (string Delivery, string History, string Interval) CaptureRecoverySnapshot(', 1)[1].split('private void PublishPendingCapture(', 1)[0]
        ordered = ('RequireBoundedSaveSettled();', 'CheckRecoveryDomain();',
                   'SettledPartialInputs(boundedMapKind == MapKind.GeneralDuct)',
                   'recovery.Launch != lastSimulationLaunchTick', 'recovery.Launch != lastSynchronizedSimulationTick',
                   'lastCompletedSimulationElapsedGameTicks != PartialInterval', 'PreviewSettledRecovery(')
        offset = 0
        for token in ordered:
            offset = body.index(token, offset) + len(token)
        self.assertNotIn('SettledPartialInputs()', body)

    def test_marker_retirement_and_audit_identity(self):
        s = (ROOT / 'Regression/PhaseB/LocalAtmosphereEngine.AffineEvidence.cs').read_text(encoding='utf-8')
        retire = s.split('internal void B04RetireQueuedTransport(', 1)[1].split('internal void B04CaptureQueuedTransport(', 1)[0]
        self.assertIn('if (!ReferenceEquals(net, b04PendingNetwork)) return;', retire)
        self.assertIn('b04PendingNetwork=null; b04PendingOrdinal=b04PendingGeneration=0;', retire)
        capture = s.split('internal void B04CaptureQueuedTransport(', 1)[1]
        self.assertNotIn('b04PendingNetwork=null', capture)
        s = (ROOT / 'RimWorld/AtmosphereMapComponent.Regression.cs').read_text(encoding='utf-8')
        enqueue = s.split('private void B07bAuditEnqueue(', 1)[1].split('internal static AtmosphereMapComponent', 1)[0]
        self.assertLess(enqueue.index('B07bAuditQueue("enqueue"'), enqueue.index('b07bAuditQueued = step'))

if __name__ == '__main__':
    unittest.main()
