import copy
import unittest
from inspect_temporal import inspect_temporal


class TemporalTests(unittest.TestCase):
    def setUp(self):
        self.run = dict(temporalProbe=True, intervalTicks=6, assemblyMvid='abc', mapId=0, measurementTarget=2)
        self.launch = dict(temporalProbe=True, scenario='R10', fixture='C', profile='Off', solver='CoupledCoarse', warmup=0)
        self.fixture = dict(originX=10, originZ=20)
        self.obs = dict(schema='ao.simulation-observation.v1', assemblyMvid='abc', mapId=0,
                        width=100, height=100, targetCell=2517, dropped=0, errors=0, capacity=4096, events=[])
        def emit(stage, tick, *, elapsed=0, cycle=0):
            self.obs['events'].append(dict(sequence=len(self.obs['events'])+1, stage=stage,
                path='global' if stage in ('projection_completed', 'synchronized') else 'temporal',
                physicalTick=tick, elapsedTicks=elapsed, cycle=cycle, sweeps=24 if stage=='fine_step_completed' else 0,
                active=True, globalFallback=False, domainTick=tick, activeCells=35, targetRegion=3,
                geometry='0123456789abcdef', nonfinite=0, maxAbsPressureRaw=3.0, maxWindMps=0.1,
                minTempC=20.0, maxTempC=21.0))
        for cycle, tick in ((1, 6), (2, 12)):
            if cycle == 2:
                emit('fine_step_completed', 9, elapsed=3)
                emit('fine_publish', 9)
            emit('detection_completed', tick)
            if cycle == 2:
                emit('fine_step_completed', 12, elapsed=3)
                emit('fine_publish', 12)
            for stage in ('merge_completed', 'projection_completed', 'rebase_completed', 'synchronized'):
                emit(stage, tick, cycle=cycle if stage=='synchronized' else 0)

    def check(self):
        return inspect_temporal(self.run, self.launch, self.obs, self.fixture)

    def test_pass(self):
        self.assertEqual(self.check(), [])

    def test_no_patch(self):
        self.obs['events'][0]['active'] = False
        self.assertIn('temporal patch/port not actually active', self.check())

    def test_wrong_port(self):
        self.obs['targetCell'] += 1
        self.assertIn('observation fixture port identity', self.check())

    def test_fallback(self):
        self.obs['events'][0]['globalFallback'] = True
        self.assertIn('unsupported fallback or fine task fault', self.check())

    def test_no_fine(self):
        self.obs['events'] = [e for e in self.obs['events'] if e['stage'] != 'fine_step_completed']
        for i, e in enumerate(self.obs['events'], 1):
            e['sequence'] = i
        self.assertIn('no actual temporal fine step', self.check())

    def test_wrong_order(self):
        es = self.obs['events']
        es[1], es[2] = es[2], es[1]
        for i, e in enumerate(es, 1):
            e['sequence'] = i
        self.assertIn('global cycle stage ordering', self.check())

    def test_wrong_mvid(self):
        self.obs['assemblyMvid'] = 'wrong'
        self.assertIn('observation identity', self.check())

    def test_drop(self):
        self.obs['dropped'] = 1
        self.assertIn('observation lost events', self.check())

    def test_missing_merge(self):
        self.obs['events'] = [e for e in self.obs['events'] if e['stage'] != 'merge_completed']
        for i,e in enumerate(self.obs['events'],1):
            e['sequence'] = i
        self.assertIn('global cycle stage coverage', self.check())

    def test_fine_gap(self):
        next(e for e in self.obs['events'] if e['stage']=='fine_step_completed')['elapsedTicks'] = 2
        self.assertIn('fine interval gap/overlap', self.check())

    def test_nonfinite(self):
        next(e for e in self.obs['events'] if e['stage']=='fine_publish')['maxWindMps'] = float('nan')
        self.assertIn('missing or nonfinite published snapshot', self.check())

    def test_geometry(self):
        next(e for e in self.obs['events'] if e['stage']=='rebase_completed')['geometry'] = 'abcdef0123456789'
        self.assertIn('merge/rebase geometry mismatch', self.check())

    def test_request_mismatch(self):
        self.launch['temporalProbe'] = False
        self.assertIn('temporal probe request/runtime mismatch', self.check())

    def test_cycle_count(self):
        self.run['measurementTarget'] = 3
        self.assertIn('synchronized cycle coverage', self.check())


if __name__ == '__main__':
    unittest.main()
