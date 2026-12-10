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
        self.assertLess(branch.index('B04CaptureQueuedTransport(net, substeps)'), branch.index('net.PendingGas.Add(record)'))
        self.assertIn('() => engine.B04RetireQueuedTransport(net)', branch)
        self.assertNotIn('PendingGas.Clear', body)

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
