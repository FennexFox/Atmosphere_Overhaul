import copy
import unittest
from check_b04_rollback import validate

class Tests(unittest.TestCase):
    def args(self, fault='AfterRecord'):
        mvid='test-mvid'; head='test-head'; sha='test-sha'; run_id='test-run'
        launch=dict(schema='ao.regression-launch.v1', operation='run', fixture='B', scenario='Default',
            solver='RhsOnly', profile='Off', warmup=0, measure=40, roomWidth=12, roomHeight=12,
            corridorLength=9, corridorWidth=1, ductPressurePa=200, lobePressureDifferencePa=200,
            geometryVersion=4, ventSchedule='0:0', doorSchedule='0:0', grillePort='insideA',
            grilleSchedule='0:1,10:0,30:1', ductSchedule='0:1', fanSchedule='0:100', matrixTrace=False,
            gameVersion='1.7.5028 rev893', revision=head, assemblyMvid=mvid, assemblySha256=sha,
            baseSaveSha256='989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD')
        run=dict(schema='ao.regression-window.v1', status='aborted', reason='simulation_failed', solver='RhsOnly',
            scenario='Default', profile='Off', assemblyMvid=mvid, warmupTarget=0, warmupCompleted=0,
            measurementTarget=40, measurementCompleted=0, pressureIterations=24, jacobiConfigured=False,
            mapId=0,startTick=6,endTick=8)
        evidence=dict(schema='ao.coupled-diagnostics.v1', enabled=False, mapId=0,startGameTick=6,exportGameTick=8,
            samples=[],summary=dict(completedCoupledSolves=0,failedCoupledSolves=1,sampledSolves=0,
            invalidSamples=0,recordedSamples=0,retainedSamples=0,coarseOutcomes=dict(Accepted=0,Rejected=0,Skipped=0,AlreadyConverged=0,Error=0)))
        rec=fault=='AfterRecord'
        reject=dict(schema='ao.b04.rejection.v1',assemblyMvid=mvid,runId=run_id,arm='R06',protocol='v2',solve=1,
            generation=1,fault=fault,stageAtFault='Recorded' if rec else 'Solving',updatesCompleted=6 if rec else 1,
            recordStarted=rec,recordedAtFault=rec,receiptAtFault=rec,recordedAfterRollback=False,ownedRestored=True,
            coefficientsRestored=True,pressureAndRecordRestored=True,fixedInputsUnchanged=True,leaseRetired=True,
            noPendingHandoff=True,published=False,reason='System.InvalidOperationException: '+('B04Affine: injected after Record receipt' if rec else 'DynamicGuardedSolve: injected after update'))
        return [run,launch,evidence,reject,['b04-reject-0001.json'],fault,mvid,head,sha,run_id]
    def test_update(self): self.assertEqual(validate(*self.args('AfterUpdate'))['updatesCompleted'],1)
    def test_record(self): self.assertEqual(validate(*self.args())['stageAtFault'],'Recorded')
    def test_missing_or_boolean_outcomes(self):
        for outcomes in ({},dict(Accepted=False,Rejected=0,Skipped=0,AlreadyConverged=0,Error=0)):
            a=self.args();a[2]['summary']['coarseOutcomes']=outcomes
            with self.assertRaisesRegex(ValueError,'published diagnostics'):validate(*a)
    def test_wrong_stage(self):
        a=self.args();a[3]['stageAtFault']='Solving'
        with self.assertRaises(ValueError): validate(*a)
    def test_unrestored(self):
        a=self.args();a[3]['pressureAndRecordRestored']=False
        with self.assertRaises(ValueError): validate(*a)
    def test_live_receipt(self):
        a=self.args();a[3]['leaseRetired']=False
        with self.assertRaises(ValueError): validate(*a)
    def test_published_queue(self):
        a=self.args();a[4].append('b04-queued-0001.json')
        with self.assertRaises(ValueError): validate(*a)
    def test_wrong_reason(self):
        a=self.args();a[3]['reason']='System.InvalidOperationException: pressure envelope'
        with self.assertRaises(ValueError): validate(*a)
    def test_completed_diagnostic(self):
        a=self.args();a[2]['summary']['completedCoupledSolves']=1
        with self.assertRaises(ValueError): validate(*a)
    def test_wrong_fixture(self):
        a=self.args();a[1]['grilleSchedule']='0:1'
        with self.assertRaises(ValueError): validate(*a)
    def test_false_success(self):
        a=self.args();a[0]['status']='completed'
        with self.assertRaises(ValueError): validate(*a)
if __name__=='__main__': unittest.main()
