"""Synthetic evidence mutations; actual native outcomes require isolated replays."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from inspect_native_probe import inspect


class NativeProbeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.result = self.root / 'result'
        self.result.mkdir()

    def json(self, path, value):
        path.write_text(json.dumps(value), encoding='utf-8')

    def probe(self, p):
        (self.result / 'native-probe.txt').write_text('\n'.join(f'{k}={v}' for k,v in p.items())+'\n')

    def fixture(self, mode):
        wall = mode == 'WallLeak'
        base = '100,0,100,100'
        fixture = 'B' if wall else 'C'
        digest = 'a'*64
        descriptor = f'ao.fixture-base.v{4 if wall else 1},{fixture},12,12,9,1,10,10,{base},{digest}'
        self.launch = dict(schema='ao.regression-launch.v1', operation='run', solver='CoupledCoarse',
                           profile='Off', matrixTrace=True, warmup=0, ductPressurePa=200,
                           lobePressureDifferencePa=200, fixture=fixture, geometryVersion=4 if wall else 1,
                           scenario='Default' if wall else 'R10', measure=5 if wall else 10,
                           temporalProbe=mode in ('FineFault','Export'), assemblyMvid='test',
                           baseSaveSha256=digest, nativeProbe=mode, fanSchedule='0:0',
                           doorSchedule='0:0,1:1,2:0', ventSchedule='0:0,3:1,4:0',
                           grilleSchedule='0:1', ductSchedule='0:1')
        self.json(self.root/'launcher.json', self.launch)
        for name,value in [('baseline.txt',base), ('fixture-base.txt',descriptor),
                           ('isolated-ready.txt','test'), ('autoload-dispatched.txt','test'),
                           ('autoload-identity-confirmed.txt',base), ('background-confirmed.txt','true'),
                           ('fixture-replay-confirmed.txt',descriptor)]:
            (self.root/name).write_text(value)
        self.run = dict(schema='ao.regression-window.v1', assemblyMvid='test', mapId=0,
                        solver='CoupledCoarse', profile='Off', scenario=self.launch['scenario'],
                        measurementTarget=self.launch['measure'], warmupTarget=0, warmupCompleted=0,
                        armTick=100, startTick=101, endTick=140, status='completed', reason='target_reached',
                        measurementCompleted=self.launch['measure'], temporalProbe=self.launch['temporalProbe'])
        self.p = dict(schema='ao.native-probe.v1',mode=mode, assemblyMvid='test',mapId=0,
                      injected=1, paused=1, ownerCleared=1, runCleared=1, fixtureCleared=1,
                      tasksCleared=1, diagnosticsOff=1, matrixOff=1, observationOff=1,
                      temporalProbeOff=1, profilerOff=1, capturesActiveBeforeFinish=1,
                      finishCompleted=0, measured=0, completedDelta=0, armRejected=0,
                      faultCollected=0, faultTick=-1, faultMeasured=-1, error='none', exportWriteAttempt=0)
        if mode=='Arm':
            self.p.update(reason='bootstrap_failed',armRejected=1,error='UnauthorizedAccessException')
            (self.root/'bootstrap-error.txt').write_text('Regression window refused to arm.')
        elif mode=='Export':
            self.p.update(reason='target_reached', finishCompleted=1, measured=10, completedDelta=10,
                          error='IOException', exportWriteAttempt=1)
        elif mode=='FineFault':
            self.p.update(reason='conditions_changed', measured=1, completedDelta=1, faultCollected=1,
                          faultTick=112, faultMeasured=1)
            self.run.update(status='aborted', reason='conditions_changed', measurementCompleted=1, endTick=113)
            self.json(self.result/'run.json', self.run)
            self.obs = dict(schema='ao.simulation-observation.v1', assemblyMvid='test', mapId=0,
                            width=100,height=100,dropped=0,errors=0,events=[
                                dict(sequence=1,stage='synchronized',path='global',physicalTick=107,cycle=1),
                                dict(sequence=2,stage='fine_task_failed',path='temporal',physicalTick=107,cycle=0)])
            self.json(self.result/'simulation-observation.json',self.obs)
        elif wall:
            self.json(self.result/'run.json',self.run)
            self.wall = []
            for i,(stage,d,v) in enumerate([('initial',0,0),('door',1,0),('door',0,0),('vent',0,1),('vent',0,0)]):
                r=dict(stage=stage, completed=i,gameTick=100+6*i,mapId=0,assemblyMvid='test',
                       doorOpen=d,ventOpen=v,tableCount=100)
                for name,opened,center in [('door',d,1512),('vent',v,3516)]:
                    for suffix,value in [('A',center-1),('Center',center),('B',center+1),('MaskA',1),
                                         ('MaskCenter',opened),('MaskB',1),('Pairs',1-opened),
                                         ('Air',0 if opened else 1),('Heat',0 if opened else 1)]:
                        r[name+suffix]=value
                self.wall.append(r)
            self.write_wall()
            return
        self.probe(self.p)

    def write_wall(self):
        with (self.result/'wall-leak-probe.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(self.wall[0]));writer.writeheader();writer.writerows(self.wall)

    def test_arm(self):
        self.fixture('Arm'); self.assertEqual(inspect(self.root),'Arm')

    def test_arm_wrong_error(self):
        self.fixture('Arm'); self.p['error']='none'; self.probe(self.p)
        with self.assertRaisesRegex(ValueError,'arm did not fail'): inspect(self.root)

    def test_arm_stale_owner(self):
        self.fixture('Arm'); self.p['ownerCleared']=0; self.probe(self.p)
        with self.assertRaisesRegex(ValueError,'ownerCleared'): inspect(self.root)

    def test_export(self):
        self.fixture('Export'); self.assertEqual(inspect(self.root),'Export')

    def test_export_diagnostics_leaked(self):
        self.fixture('Export'); self.p['diagnosticsOff']=0; self.probe(self.p)
        with self.assertRaisesRegex(ValueError,'diagnosticsOff'): inspect(self.root)

    def test_export_captures_never_started(self):
        self.fixture('Export'); self.p['capturesActiveBeforeFinish']=0; self.probe(self.p)
        with self.assertRaisesRegex(ValueError,'export did not fail'): inspect(self.root)

    def test_export_unexpected_run(self):
        self.fixture('Export'); self.json(self.result/'run.json',self.run)
        with self.assertRaisesRegex(ValueError,'export did not fail'): inspect(self.root)

    def test_fine_fault(self):
        self.fixture('FineFault'); self.assertEqual(inspect(self.root),'FineFault')

    def test_fine_fault_missing_observation(self):
        self.fixture('FineFault'); self.obs['events'].pop();self.json(self.result/'simulation-observation.json',self.obs)
        with self.assertRaisesRegex(ValueError,'fault missing'): inspect(self.root)

    def test_fine_fault_relaunch(self):
        self.fixture('FineFault'); self.obs['events'].append(dict(sequence=3,stage='fine_step_completed',path='temporal',physicalTick=113))
        self.json(self.result/'simulation-observation.json',self.obs)
        with self.assertRaisesRegex(ValueError,'followed by new'): inspect(self.root)

    def test_fine_fault_wrong_abort_reason(self):
        self.fixture('FineFault'); self.run['reason']='target_reached'; self.json(self.result/'run.json',self.run)
        with self.assertRaisesRegex(ValueError,'abort record mismatch'): inspect(self.root)

    def test_wall(self):
        self.fixture('WallLeak'); self.assertEqual(inspect(self.root),'WallLeak')

    def test_wall_missing_initial_table(self):
        self.fixture('WallLeak');self.wall[0]['tableCount']=-1;self.write_wall()
        with self.assertRaisesRegex(ValueError,'table missing'): inspect(self.root)

    def test_wall_stale_open_pair(self):
        self.fixture('WallLeak');self.wall[1].update(doorPairs=1,doorAir=1,doorHeat=1);self.write_wall()
        with self.assertRaisesRegex(ValueError,'stale/missing pair'): inspect(self.root)

    def test_wall_missing_reclosed_vent(self):
        self.fixture('WallLeak');self.wall[4].update(ventPairs=0,ventAir=0,ventHeat=0);self.write_wall()
        with self.assertRaisesRegex(ValueError,'stale/missing pair'): inspect(self.root)

    def test_wall_missing_stage(self):
        self.fixture('WallLeak');self.wall.pop(2);self.write_wall()
        with self.assertRaisesRegex(ValueError,'transition coverage'): inspect(self.root)

    def test_wrong_identity(self):
        self.fixture('FineFault');self.p['assemblyMvid']='other';self.probe(self.p)
        with self.assertRaisesRegex(ValueError,'probe identity'): inspect(self.root)


if __name__=='__main__':
    unittest.main()
