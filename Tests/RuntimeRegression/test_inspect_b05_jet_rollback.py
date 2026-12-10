
import unittest
from inspect_b05_jet_rollback import FIXTURE, OUTLETS, validate


def sample(fault):
    record=fault=='AfterRecord'; n=len(OUTLETS); mvid='sample-mvid'; rid='sample-run'
    launch=dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='R12Jet',solver='RhsOnly',profile='Off',warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,geometryVersion=1,matrixTrace=False,b05Affine=True,b05Jet=True,b05JetFault=fault,gameVersion='1.7.5028 rev893',baseSaveSha256=FIXTURE,assemblyMvid=mvid)
    run=dict(schema='ao.regression-window.v1',status='aborted',reason='simulation_failed',solver='RhsOnly',scenario='R12Jet',profile='Off',assemblyMvid=mvid,warmupTarget=0,warmupCompleted=0,measurementTarget=40,measurementCompleted=0,pressureIterations=24,jacobiConfigured=False,intervalTicks=6,b05Affine=True,b05Jet=True,b05JetFault=fault,mapId=0,startTick=6,endTick=8)
    evidence=dict(schema='ao.coupled-diagnostics.v1',enabled=False,mapId=0,startGameTick=6,exportGameTick=8,samples=[],summary=dict(completedCoupledSolves=0,failedCoupledSolves=1,sampledSolves=0,invalidSamples=0,recordedSamples=0,retainedSamples=0,coarseOutcomes={'Accepted':0}))
    proposals=[[.003]*n for _ in range(7 if record else 2)]
    reject=dict(schema='ao.b05.rejection.v1',protocol='b05-v4-jet',arm='R12Jet',assemblyMvid=mvid,runId=rid,solve=1,fault=fault,stageAtFault='Recorded' if record else 'Solving',updatesCompleted=6 if record else 1,recordStarted=record,recordedAtFault=record,receiptAtFault=record,recordedAfterRollback=False,ownedRestored=True,coefficientsRestored=True,pressureAndRecordRestored=True,fixedInputsUnchanged=True,leaseRetired=True,noPendingHandoff=True,published=False,jetMembershipRestored=True,generation=1,reason='System.InvalidOperationException: '+('B04Affine: injected after Record receipt' if record else 'DynamicGuardedSolve: injected after update'),jetOutlets=OUTLETS.copy(),jetRequested=[.004]*n,jetRatesBefore=[0.]*n,jetRatesAtFault=proposals[-1].copy() if record else [0.]*n,jetRatesAfter=[0.]*n,jetRateProposals=proposals)
    return [launch,run,evidence,reject,['b05-reject-0001.json'],fault,rid]


class Rollback(unittest.TestCase):
    def test_expected_update(self):
        self.assertEqual(validate(*sample('AfterUpdate'))['maxLiveRateAtFault'],0.)

    def test_expected_record(self):
        self.assertGreater(validate(*sample('AfterRecord'))['maxLiveRateAtFault'],0.)

    def test_fault_and_stage(self):
        for k,v in [('fault','AfterUpdate'),('stageAtFault','Solving'),('reason','other failure'),('updatesCompleted',1),('recordedAtFault',False),('receiptAtFault',False),('generation',0)]:
            with self.subTest(k=k):
                s=sample('AfterRecord');s[3][k]=v
                with self.assertRaises(ValueError):validate(*s)

    def test_rollback_flags(self):
        for k in ('ownedRestored','coefficientsRestored','pressureAndRecordRestored','fixedInputsUnchanged','leaseRetired','noPendingHandoff','jetMembershipRestored'):
            with self.subTest(k=k):
                s=sample('AfterRecord');s[3][k]=False
                with self.assertRaises(ValueError):validate(*s)

    def test_rate_vectors(self):
        for k,v in [('jetRatesBefore',.003),('jetRatesAfter',.003),('jetRatesAfter',-0.),('jetRatesAtFault',0.),('jetRatesAtFault',.002),('jetRatesAtFault',float('nan')),('jetRequested',.001)]:
            with self.subTest(k=k,v=v):
                s=sample('AfterRecord');s[3][k][0]=v
                with self.assertRaises(ValueError):validate(*s)
        s=sample('AfterUpdate');s[3]['jetRatesAtFault'][0]=.003
        with self.assertRaises(ValueError):validate(*s)

    def test_proposal_coverage(self):
        s=sample('AfterUpdate');s[3]['jetRateProposals'].pop()
        with self.assertRaises(ValueError):validate(*s)
        s=sample('AfterUpdate');s[3]['jetRateProposals'][-1]=[0.]*len(OUTLETS)
        with self.assertRaises(ValueError):validate(*s)

    def test_source_order(self):
        s=sample('AfterRecord');s[3]['jetOutlets'][0]=s[3]['jetOutlets'][1]
        with self.assertRaises(ValueError):validate(*s)

    def test_identity_and_published_state(self):
        for i,k,v in [(0,'b05JetFault','AfterUpdate'),(0,'baseSaveSha256','invalid'),(1,'status','completed'),(1,'measurementCompleted',1),(3,'assemblyMvid','stale'),(3,'published',True),(3,'recordedAfterRollback',True)]:
            with self.subTest(k=k):
                s=sample('AfterRecord');s[i][k]=v
                with self.assertRaises(ValueError):validate(*s)
        s=sample('AfterRecord');s[4].append('b05-record-0001.json')
        with self.assertRaises(ValueError):validate(*s)
        s=sample('AfterRecord');s[2]['summary']['completedCoupledSolves']=1
        with self.assertRaises(ValueError):validate(*s)


if __name__=='__main__':unittest.main()
