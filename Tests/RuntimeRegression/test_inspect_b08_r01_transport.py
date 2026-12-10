import unittest
from inspect_b08_r01_transport import cap_history
from inspect_b06_r10_candidate import r01_policy, check_initial_coarse


def records():
    return [dict(solve=i,flowLimitQ=64 if i==1 else 20,pressureLimitPa=2000,recordLimitQ=6,frames=[dict(maxQ=47 if i==1 else 5)]*24,recordedFlow=[4,-4],fPerQ=1) for i in range(1,41)]

class R01TransportTests(unittest.TestCase):
    def test_history(self):
        h=cap_history(records());self.assertEqual([x['scratchLimitQ'] for x in h],[64]+[20]*39)
    def test_second_cap(self):
        a=records();a[1]['flowLimitQ']=64;self.assertRaises(ValueError,cap_history,a)
    def test_first_cap(self):
        a=records();a[0]['flowLimitQ']=20;self.assertRaises(ValueError,cap_history,a)
    def test_second_flow(self):
        a=records();a[1]['frames']=[dict(maxQ=21)]*24;self.assertRaises(ValueError,cap_history,a)
    def test_record_limit(self):
        a=records();a[0]['recordedFlow']=[7,-7];self.assertRaises(ValueError,cap_history,a)
    def test_missing(self):
        self.assertRaises(ValueError,cap_history,records()[:-1])
    def test_policy(self):
        a=dict(b08R01Transport=True,b07bPacing='PreTickV1',b06R10Aggregate=True);r01_policy(a,a,True);r01_policy({}, {}, False)
        self.assertRaises(ValueError,r01_policy,a,a,False)
        self.assertRaises(ValueError,r01_policy,a,{},True)
        self.assertRaises(ValueError,r01_policy,dict(a,b08R01Detached=True),a,True)
        self.assertRaises(ValueError,r01_policy,dict(a,b07bPacing='Off'),a,True)

    def test_initial_coarse_distinct_receipt(self):
        a=dict(initialCoarseApplied=True,seedMaxPa=600,seedMaxQ=47,
               initialCoarseEnergyUpper=-174,initialCoarseMaxPa=64,initialCoarseMaxQ=4.63)
        check_initial_coarse(a,1,True)
        check_initial_coarse(dict(initialCoarseApplied=False),2,True)
        check_initial_coarse({},1,False)
        for k,v in [('initialCoarseEnergyUpper',1),('initialCoarseMaxQ',21),('seedMaxQ',201),('seedMaxQ',float('nan'))]:
            self.assertRaises(ValueError,check_initial_coarse,dict(a,**{k:v}),1,True)
        self.assertRaises(ValueError,check_initial_coarse,a,2,True)
        self.assertRaises(ValueError,check_initial_coarse,a,1,False)

    def test_record_envelope_scope(self):
        a=dict(b08R01Transport=True,b07bPacing='PreTickV1',b06R10Aggregate=True,
               b09R01Initialization=True,b09R01RecordEnvelope=True,b07bAccounting='SelectedV1')
        r01_policy(a,a,True,True)
        self.assertRaises(ValueError,r01_policy,a,a,True,False)
        for k,v in [('b09R01Initialization',False),('b09R01RecordEnvelope',False),('b07bAccounting','Off'),('b08R01Detached',True)]:
            self.assertRaises(ValueError,r01_policy,dict(a,**{k:v}),a,True,True)
        self.assertRaises(ValueError,r01_policy,a,a,False,True)

    def test_policy_type(self):
        for value in (1, "true", None):
            self.assertRaises(ValueError,r01_policy,dict(b08R01Transport=value),dict(b08R01Transport=value),value)
    def test_advanced_dispatch(self):
        from pathlib import Path
        from unittest.mock import patch
        from inspect_advanced import verify_advanced
        for enabled in (False,True):
            run=dict(b06R10Affine=True,b05Affine=True,measurementTarget=0,b08R01Transport=enabled)
            with patch("inspect_advanced.verify_scenario_rows",return_value=[]), patch("inspect_advanced.rows",return_value=[]), patch("inspect_b06_r10_candidate.check") as check:
                self.assertEqual(verify_advanced(Path("run/result"),run,dict(scenario="R10"),{},{},{}),[])
                check.assert_called_once_with(Path("run"),reference=False,r01_transport=enabled)
