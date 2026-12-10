import unittest
from test_inspect_b08_r01_detached import sample
from inspect_b08_r01_detached import terminal
from inspect_b08_r01_admission import classify

class HighSeedDetached(unittest.TestCase):
    def sample(self):
        s,t=sample()
        s['pressure'][2578]=4000/s['paPerUnit']
        # Match binary32 storage and native response exactly.
        import numpy as np
        s['pressure'][2578]=float(np.float32(s['pressure'][2578]))
        p=s['pressure'];y=s['y'];ports=s['portCells']
        f=[sum(y[2*g+h]*p[ports[h]] for h in range(2)) for g in range(2)]
        s['nativeFlow']=f;s['storedFlow']=f
        # Historical toy conductance is not representative; scale to 300Q.
        scale=300*s['fPerQ']/max(map(abs,f));s['y']=[x*scale for x in y];t['y']=s['y']
        f=[sum(s['y'][2*g+h]*p[ports[h]] for h in range(2)) for g in range(2)]
        s['nativeFlow']=f;s['storedFlow']=f
        c=classify(s)
        t.update(flowLimitQ=40,initialCoarseApplied=True,seedLimitPa=4500,seedLimitQ=400,seedMaxPa=c['maxPressurePa'],seedMaxQ=c['maxInitialQ'],initialMaxPa=500,initialMaxQ=32,initialCoarseEnergyUpper=-1)
        for frame in t['frames']:frame['maxQ']=32
        return s,t
    def test_detached_envelope(self):
        s,t=self.sample();r=terminal(s,t,high_seed=True);self.assertEqual(r['executedSweeps'],24);self.assertFalse(r['transportAuthorized'])
    def test_reject_bad_certificate(self):
        s,t=self.sample();t['initialCoarseEnergyUpper']=1;self.assertRaises(ValueError,terminal,s,t,True)
    def test_reject_accepted_overflow(self):
        s,t=self.sample();t['frames'][0]['maxQ']=40.01;self.assertRaises(ValueError,terminal,s,t,True)
    def test_no_legacy_protocol_relaxation(self):
        s,t=self.sample();self.assertRaises(ValueError,terminal,s,t)

    def raw_sample(self):
        s,t=self.sample()
        import math
        s['y'][3]=math.nextafter(s['y'][3],math.inf);s['y'][2]=-s['y'][3]
        p=s['pressure'];y=s['y'];ports=s['portCells']
        s['nativeFlow']=s['storedFlow']=[sum(y[2*g+h]*p[ports[h]] for h in range(2)) for g in range(2)]
        t.update(initialCoarseEnergyUpper=None,initialCoarseResidualGuard=True,initialCoarseResidualBefore=2.,initialCoarseResidualAfter=.1,initialCoarseResidualLimit=1.)
        for f in t['frames']:
            f.update(residualGuard=True,blockEnergyUpper=None,blockResidualBefore=2.,blockResidualAfter=.1,blockResidualLimit=1.)
            if f['coarse']:
                f.update(coarseEnergyUpper=None,coarseResidualBefore=2.,coarseResidualAfter=.1,coarseResidualLimit=1.)
        return s,t
    def test_raw_receipts(self):
        s,t=self.raw_sample();r=terminal(s,t,True);self.assertEqual(r['rawResidualFrames'],24);self.assertTrue(r['initialRawResidualGuard']);self.assertFalse(r['transportAuthorized'])
    def test_skew_outside_bound(self):
        s,t=self.raw_sample()
        import math
        for _ in range(5):s['y'][3]=math.nextafter(s['y'][3],math.inf)
        s['y'][2]=-s['y'][3]
        self.assertRaises(ValueError,terminal,s,t,True)
    def test_raw_initial_reject(self):
        s,t=self.raw_sample();t['initialCoarseResidualAfter']=1.1;self.assertRaises(ValueError,terminal,s,t,True)
    def test_raw_block_reject(self):
        s,t=self.raw_sample();del t['frames'][0]['blockResidualLimit'];self.assertRaises(ValueError,terminal,s,t,True)
    def test_raw_coarse_reject(self):
        s,t=self.raw_sample();t['frames'][7]['coarseResidualAfter']=2.;self.assertRaises(ValueError,terminal,s,t,True)
    def test_raw_not_energy(self):
        s,t=self.raw_sample();t['frames'][0]['blockEnergyUpper']=0.;self.assertRaises(ValueError,terminal,s,t,True)
    def test_raw_historical_scope(self):
        s,t=sample();t['frames'][0]['residualGuard']=True;self.assertRaises(ValueError,terminal,s,t)
    def test_fixed_epoch_mode_mismatch(self):
        s,t=self.raw_sample();t.update(epochBefore=[1]*6,epochAfter=[1]*6,epochChangeMask=[0]*6,finalEpoch=1)
        for f in t['frames']:f['epoch']=1
        t['frames'][0].update(residualGuard=False,blockEnergyUpper=0.)
        self.assertRaises(ValueError,terminal,s,t,True)
