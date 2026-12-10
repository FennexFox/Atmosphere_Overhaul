import copy
import unittest
from test_inspect_b08_r01_frozen import witness
from inspect_b08_r01_detached import terminal, UPDATES


def sample():
    seed=witness(); seed.update(generation=1,runId='test',assemblyMvid='test',solve=1,arm='R10',protocol='b08-r01-v2-detached')
    t=dict(seed,stage='solved_before_record',flowLimitQ=64,finalEpoch=2,updates=UPDATES,
           epochBefore=[1,2,2,2,2,2],epochAfter=[2]*6,epochChangeMask=[2,0,0,0,0,0],
           pressure=[0.]*62500,rhs=[0.]*62500,exactFlow=[0.,0.])
    t['frames']=[dict(sweep=i,epoch=1 if i<=4 else 2,coarse=i in (8,16,24),residualGuard=False,maxPa=600.,maxQ=50.,blockEnergyUpper=0.,flow=[0.,0.],**(dict(jointRows=495,coarseEnergyUpper=0.) if i in (8,16,24) else {})) for i in range(1,25)]
    return seed,t

class Detached(unittest.TestCase):
    def test_success(self):
        s,t=sample();r=terminal(s,t);self.assertEqual(r['executedSweeps'],24);self.assertTrue(r['referenceWithinScreen']);self.assertFalse(r['transportAuthorized']);self.assertEqual(r['completedCycles'],0);self.assertNotIn('ownedRestored',r)
    def test_caps(self):
        for k,v in [('flowLimitQ',65),('recordLimitQ',7),('pressureLimitPa',2001),('transportAuthorized',True),('recorded',True)]:
            s,t=sample();t[k]=v;self.assertRaises(ValueError,terminal,s,t)
    def test_scratch_envelope(self):
        s,t=sample();t['frames'][0]['maxQ']=64.01;self.assertRaises(ValueError,terminal,s,t)
    def test_energy(self):
        s,t=sample();t['frames'][0]['blockEnergyUpper']=1e-15;self.assertRaises(ValueError,terminal,s,t)
    def test_coarse_skip(self):
        s,t=sample();t['frames'][7].update(coarseEnergyUpper=None,coarseSkippedEnergyUpper=1e-15,coarseUnchanged=True);self.assertEqual(terminal(s,t)['coarseSkips'],1)
    def test_epoch(self):
        s,t=sample();t['frames'][4]['epoch']=1;self.assertRaises(ValueError,terminal,s,t)
    def test_terminal_limit(self):
        s,t=sample();t['pressure'][2578]=7.;t['exactFlow']=[.875,-.875];t['frames'][-1]['flow']=t['exactFlow'];self.assertRaises(ValueError,terminal,s,t)
    def test_response(self):
        s,t=sample();t['y']=[0.]*4;self.assertRaises(ValueError,terminal,s,t)
    def test_sweep_coverage(self):
        s,t=sample();t['frames'].pop();self.assertRaises(ValueError,terminal,s,t)
