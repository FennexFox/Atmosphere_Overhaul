import copy
import unittest
from inspect_b06_aggregate_rollback import validate, REGIONS, SAVE

# Exact existing R10 auxiliary membership, from reviewed 0016 solve 1.
AUX = [1518, 1524, 1765, 1766, 1767, 1768, 1769, 1770, 1771, 1772, 1773, 1774, 1775, 1776, 1777, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2264, 2265, 2266, 2267, 2268, 2269, 2270, 2271, 2272, 2273, 2274, 2275, 2276, 2277, 2278, 2514, 2515, 2516, 2517, 2518, 2519, 2520, 2521, 2522, 2523, 2524, 2525, 2526, 2527, 2528, 2764, 2765, 2766, 2767, 2768, 2769, 2770, 2771, 2772, 2773, 2774, 2775, 2776, 2777, 2778, 3014, 3015, 3016, 3017, 3018, 3019, 3020, 3021, 3022, 3023, 3024, 3025, 3026, 3027, 3028, 3264, 3265, 3266, 3267, 3268, 3269, 3270, 3271, 3272, 3273, 3274, 3275, 3276, 3277, 3278, 3514, 3515, 3516, 3517, 3518, 3519, 3520, 3521, 3522, 3523, 3524, 3525, 3526, 3527, 3528, 3764, 3765, 3766, 3767, 3768, 3769, 3770, 3771, 3772, 3773, 3774, 3775, 3776, 3777, 3778, 4014, 4015, 4016, 4017, 4018, 4019, 4020, 4021, 4022, 4023, 4024, 4025, 4026, 4027, 4028, 4265, 4266, 4267, 4268, 4269, 4270, 4271, 4272, 4273, 4274, 4275, 4276, 4277]


def sample():
    mvid='test-mvid';rid='test-run'
    launch=dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='R10',solver='RhsOnly',profile='Off',warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,geometryVersion=1,matrixTrace=False,b05Affine=True,b06R10Affine=True,b06R10Aggregate=True,b06AggregateOverflow=True,gameVersion='1.7.5028 rev893',baseSaveSha256=SAVE,assemblyMvid=mvid)
    run=dict(schema='ao.regression-window.v1',status='aborted',reason='simulation_failed',solver='RhsOnly',scenario='R10',profile='Off',assemblyMvid=mvid,warmupTarget=0,warmupCompleted=0,measurementTarget=40,measurementCompleted=0,pressureIterations=24,jacobiConfigured=False,intervalTicks=6,b05Affine=True,b06R10Affine=True,b06R10Aggregate=True,mapId=0,startTick=6,endTick=8)
    evidence=dict(schema='ao.coupled-diagnostics.v1',enabled=False,mapId=0,startGameTick=6,exportGameTick=8,samples=[],summary=dict(completedCoupledSolves=0,failedCoupledSolves=1,sampledSolves=0,invalidSamples=0,recordedSamples=0,retainedSamples=0,coarseOutcomes={'accepted':0}))
    original=[REGIONS['ductRoom'],AUX,REGIONS['A'],REGIONS['B']]+[[c] for c in REGIONS['corridor']]
    proposed=original[:1]+[[c] for c in AUX[:4]]+[AUX[4:]]+original[2:]
    reject=dict(schema='ao.b06.r10.rejection.v1',protocol='b06-r10-v2-aggregate',arm='R10',assemblyMvid=mvid,runId=rid,solve=1,generation=1,fault='GroupCap',stageAtFault='Solving',updatesCompleted=0,recordStarted=False,recordedAtFault=False,receiptAtFault=False,recordedAfterRollback=False,ownedRestored=True,coefficientsRestored=True,pressureAndRecordRestored=True,fixedInputsUnchanged=True,leaseRetired=True,noPendingHandoff=True,published=False,aggregateGroupCap=16,aggregateCellCap=4096,reason='System.InvalidOperationException: AffineDynamicSolve: aggregate group cap',originalGroups=original,proposedGroups=proposed)
    return copy.deepcopy([launch,run,evidence,reject,['b06-r10-reject-0001.json'],rid])

class OverflowTests(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(validate(*sample())['proposedGroups'],17)
    def test_invalid(self):
        for idx,key,value in [(0,'b06AggregateOverflow',False),(0,'temporalProbe',True),(1,'measurementCompleted',1),
                (3,'ownedRestored',False),(3,'leaseRetired',False),(3,'recordStarted',True),(3,'updatesCompleted',1),
                (3,'reason','wrong rejection'),(3,'aggregateGroupCap',17),(3,'noPendingHandoff',False)]:
            with self.subTest(key=key):
                args=sample();args[idx][key]=value
                with self.assertRaises(ValueError):validate(*args)
    def test_wrong_partition(self):
        args=sample();args[3]['proposedGroups'][1][0]=args[3]['proposedGroups'][2][0]
        with self.assertRaises(ValueError):validate(*args)
    def test_unexpected_publication(self):
        args=sample();args[4].append('b06-r10-queued-0001.json')
        with self.assertRaises(ValueError):validate(*args)

if __name__=='__main__':unittest.main()
