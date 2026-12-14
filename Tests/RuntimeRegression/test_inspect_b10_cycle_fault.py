import csv
import json
import tempfile
import unittest
from pathlib import Path
from inspect_b10_cycle_fault import inspect, BASE_SHA, FAULTS


class B10CycleFaultEvidenceTests(unittest.TestCase):
    def fixture(self, root, fault):
        stage, reason, status, pending = FAULTS[fault]
        d = root / 'result'; d.mkdir()
        def put(name, value):
            (root / name).write_text(json.dumps(value), encoding='utf-8')
        put('launcher.json', dict(operation='run', fixture='C', baseSaveSha256=BASE_SHA, b07bPacing='PreTickV1',
            b10CycleFault=fault, b05Affine=True, ductPressurePa=200, lobePressureDifferencePa=200, measure=40,
            warmup=0, profile='Off', assemblySha256='abc', assemblyMvid='mvid', solver='RhsOnly', scenario='R10'))
        put('result/run.json', dict(solver='RhsOnly', scenario='R10', b06R10Aggregate=True, status='aborted', reason=reason,
            warmupTarget=0, warmupCompleted=0, measurementCompleted=0, measurementTarget=40, pressureIterations=24,
            intervalTicks=6, assemblyMvid='mvid', armTick=1, startTick=6, endTick=6+(fault=='AfterDrain')))
        (root / 'isolated-ready.txt').write_text('mvid')
        error = 'stage='+stage+'\nSystem.InvalidOperationException: B10 cycle fault: '+fault+'\n'
        (root / 'bootstrap-error.txt').write_text(error); (d / 'failure.txt').write_text(error)
        values = dict(schema='ao.b10.cycle-fault.v1', fault=fault, quarantined='True', settled='True', firstCause='True',
            disposition='ContainPartialCycle', synced=0, pendingGas=pending, localTask=status, patchTask='null', gasTask='null',
            launchTick=6, lastSyncTick=0, completedSteps=10, observedSteps=10)
        (d/'b10-cycle-fault.txt').write_text(''.join(f'{k}={v}\n' for k,v in values.items()))
        (d/'b07b-cycles.csv').write_text('cycle,launchTick\n')
        (d/'b07b-ticks.csv').write_text('beforeTick,localCompleted,pendingDuctGas\n' + ''.join(f'{t},0,0\n' for t in range(1,6))
            + ('6,1,1\n' if fault=='AfterDrain' else ''))
        for name in ('record','queued'):
            put(f'result/b06-r10-{name}-0001.json', dict(schema=f'ao.b06.r10.{name}.v1', assemblyMvid='mvid',
                runId=root.name, arm='R10', protocol='b06-r10-v2-aggregate', solve=1, generation=1, sweeps=24, substeps=1))
        return d

    def ordinary_fixture(self, root, where):
        d = self.fixture(root, where)
        for name in ('b07b-cycles.csv', 'b07b-ticks.csv', 'b10-cycle-fault.txt'):
            (d/name).unlink()
        (root/'bootstrap-error.txt').unlink()
        l = json.loads((root/'launcher.json').read_text()); l.pop('b07bPacing'); l['b10CycleFault'] = 'Ordinary'+where
        (root/'launcher.json').write_text(json.dumps(l))
        r = json.loads((d/'run.json').read_text()); r['reason'] = 'ordinary_quarantined'; r['endTick'] = 20
        (d/'run.json').write_text(json.dumps(r))
        (d/'failure.txt').write_text('stage=ordinary_collection\nSystem.InvalidOperationException: B10 cycle fault: '+where+'\n')
        queue = where == 'AfterQueue'
        values = dict(schema='ao.b10.ordinary-fault.v1', fault=where, ordinaryScheduler='True', paced='False',
            settled='True', paused='True', saveEntryRejected='True', reentryBlocked='True', workerCause=str(queue),
            completedSteps=10, observedSteps=10, launchTick=6, lastSyncTick=0, pendingGas=str(queue),
            localTask='Faulted' if queue else 'RanToCompletion', patchTask='null', gasTask='RanToCompletion' if queue else 'null')
        (d/'b10-ordinary-fault.txt').write_text(''.join(f'{k}={v}\n' for k,v in values.items()))
        return d

    def test_ordinary_aborts_and_save_entry(self):
        for where in FAULTS:
            with self.subTest(where=where), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); self.ordinary_fixture(root, where)
                self.assertEqual(inspect(root, 'Ordinary'+where, 'mvid', 'abc')['completedCycles'], 0)

    def test_ordinary_rejects_wrong_boundary(self):
        for old,new in [('ordinaryScheduler=True','ordinaryScheduler=False'), ('paced=False','paced=True'),
                        ('saveEntryRejected=True','saveEntryRejected=False'), ('reentryBlocked=True','reentryBlocked=False'),
                        ('paused=True','paused=False'), ('workerCause=True','workerCause=False'),
                        ('pendingGas=True','pendingGas=False'), ('completedSteps=10','completedSteps=11')]:
            with self.subTest(old=old), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); d=self.ordinary_fixture(root,'AfterQueue'); f=d/'b10-ordinary-fault.txt'
                f.write_text(f.read_text().replace(old,new))
                with self.assertRaises(ValueError): inspect(root,'OrdinaryAfterQueue','mvid','abc')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); d=self.ordinary_fixture(root,'AfterDrain'); (d/'trajectory.csv').write_text('cycle,gameTick\n1,7\n')
            with self.assertRaises(ValueError): inspect(root,'OrdinaryAfterDrain','mvid','abc')

    def test_both_exact_aborts(self):
        for fault in FAULTS:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); self.fixture(root, fault)
                self.assertEqual(inspect(root, fault, 'mvid', 'abc')['completedCycles'], 0)

    def test_reject_partial_or_replayed_evidence(self):
        mutations = [('pendingGas=True','pendingGas=False'), ('firstCause=True','firstCause=False'),
                     ('completedSteps=10','completedSteps=11'), ('settled=True','settled=False'),
                     ('localTask=Faulted','localTask=RanToCompletion')]
        for old,new in mutations:
            with self.subTest(old=old), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); d=self.fixture(root,'AfterQueue'); f=d/'b10-cycle-fault.txt'
                f.write_text(f.read_text().replace(old,new))
                with self.assertRaises(ValueError): inspect(root,'AfterQueue','mvid','abc')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d=self.fixture(root,'AfterDrain'); (d/'b06-r10-queued-0002.json').write_text('{}')
            with self.assertRaises(ValueError): inspect(root,'AfterDrain','mvid','abc')


if __name__ == '__main__': unittest.main()
