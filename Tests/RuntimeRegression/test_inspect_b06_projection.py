import copy
import unittest
from pathlib import Path
from inspect_b06_projection import identity, SAVE


class ProjectionIdentityTests(unittest.TestCase):
    def setUp(self):
        self.root=Path('run-test')
        self.launch=dict(b06Projection=True,scenario='Default',solver='RhsOnly',fixture='C',warmup=0,measure=1,ductPressurePa=1,lobePressureDifferencePa=1600,baseSaveSha256=SAVE,assemblyMvid='abc')
        self.run=dict(assemblyMvid='abc',b06Projection=True,status='aborted',reason='simulation_failed',measurementCompleted=0,measurementTarget=1,warmupCompleted=0,pressureIterations=24)
        self.record=dict(schema='ao.b06.record.v1',runId=self.root.name,assemblyMvid='abc',protocol='b06-v1-projection',solve=1,generation=1)
        self.windows=dict(self.record,schema='ao.b06.windows.v1')
        self.stop=dict(self.record,schema='ao.b06.stop.v1',stage='afterAffineRecordBeforeGradient',recorded=True,transportAuthorized=False,sweeps=24)
        self.quarantine=dict(schema='ao.b03b-live-quarantine.v1',runId=self.root.name,assemblyMvid='abc',expectedStop=True,hadPrepared=True,hadRecorded=True,noPendingDuctGas=True,clearedDucts=True,normalSynchronizationSkipped=True,completedCycle=False)
    def check(self):
        identity(self.root,self.launch,self.run,self.record,self.windows,self.stop,self.quarantine)
    def test_identity(self): self.check()
    def test_wrong_launch(self):
        self.launch['b06Projection']=False
        with self.assertRaises(ValueError): self.check()
    def test_old_dispatch(self):
        self.launch['b03bLive']=True
        with self.assertRaises(ValueError): self.check()
    def test_completed_cycle(self):
        self.run['measurementCompleted']=1
        with self.assertRaises(ValueError): self.check()
    def test_stop_stage(self):
        self.stop['stage']='afterTransport'
        with self.assertRaises(ValueError): self.check()
    def test_gas(self):
        self.quarantine['noPendingDuctGas']=False
        with self.assertRaises(ValueError): self.check()
    def test_stale_receipt(self):
        self.windows['generation']=2
        with self.assertRaises(ValueError): self.check()
    def test_mixed_run(self):
        self.record['runId']='other'
        with self.assertRaises(ValueError): self.check()
