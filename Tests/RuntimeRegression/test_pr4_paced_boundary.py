"""Review-0002 wiring checks. Managed tests exercise the source-linked boundary."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '1.6/Source/AtmosphereOverhaul/RimWorld'


class PacedBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.main = (BASE / 'AtmosphereMapComponent.cs').read_text(encoding='utf-8-sig')
        self.reg = (BASE / 'AtmosphereMapComponent.Regression.cs').read_text(encoding='utf-8-sig')

    def test_both_drain_paths_before_classification_and_launch(self):
        tick = self.main.split('public override void MapComponentTick()', 1)[1].split('private void CollectFinishedTasks()', 1)[0]
        self.assertLess(tick.index('b07bQuarantined'), tick.index('TryCollect(CollectFinishedTasks, B07bCollectionFailed)) return;'))
        self.assertLess(tick.index('TryCollect(CollectFinishedTasks, B07bCollectionFailed)) return;'), tick.index('RegressionAfterSynchronization()) return;'))
        self.assertLess(tick.index('RegressionAfterSynchronization()) return;'), tick.index('StartSimulationTask();'))
        collect = self.main.split('private void CollectFinishedTasks()', 1)[1].split('public override void MapComponentUpdate()', 1)[0]
        ordered = ['CompleteScheduledBatchIfReady();', 'TickWorkers(engine);', 'CompleteFinishedPatchSimulation();', 'CompleteFinishedSimulation();']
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
        self.assertLess(q.index('b07bQuarantined = true;'), q.index('b07bQuarantineFailure = failure;'))
        self.assertLess(q.index('if (b07bQuarantineFailure != null) return;'), q.index('b07bQuarantineFailure = failure;'))
        self.assertNotIn('lock (', q)
        self.assertNotIn('.Wait(', q)
        self.assertIn('bootstrap-error.txt', q)


if __name__ == '__main__':
    unittest.main()
