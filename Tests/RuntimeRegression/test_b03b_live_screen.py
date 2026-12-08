"""Input-screen controls. No Native authorization or live solver emulation."""
import unittest
from array import array
from screen_b03b_live import envelope, screen_point, collect, shortlist, AMBIENTS, SCALES
from test_b03b_observation import fixture, wire


class TestLiveScreen(unittest.TestCase):
    def test_bounds(self):
        self.assertTrue(envelope(-500,1000,1,2,2000)['admissible'])
        self.assertFalse(envelope(-501,1000,1,2,2000)['admissible'])
        self.assertFalse(envelope(-500,1001,1,2,2000)['admissible'])

    def probe(self, velocity):
        h,s=fixture();h['resetVersion']=2
        p=array('f',[0.])*25;p[7]=-500.
        v=array('f',[velocity])*25;t=array('f',[20.])*25
        return h,s,p,v,t

    def test_pressure_transition_without_rhs(self):
        h,s,p,v,t=self.probe(0.)
        before=s['X'].tobytes()
        result=screen_point(h,s,p,v,v,t,2000,1)
        self.assertEqual(result['nonunit']['mx'],1)
        self.assertLess(result['minMultiplier'],1.)
        self.assertEqual(result['rhsChanged'],0)
        self.assertEqual(before,s['X'].tobytes())
        self.assertEqual(h['ambient'],100000.)

    def test_joint_transition(self):
        h,s,p,v,t=self.probe(1.)
        result=screen_point(h,s,p,v,v,t,2000,1)
        self.assertEqual(result['nonunit']['mx'],1)
        self.assertEqual(result['rhsChanged'],2)

    def test_nominal_noop(self):
        h,s,p,v,t=self.probe(0.)
        result=screen_point(h,s,p,v,v,t,100000,1)
        self.assertEqual(result['minMultiplier'],1.)
        self.assertEqual(result['rhsChanged'],0)

    def test_reject_old_or_nonunit(self):
        h,s,p,v,t=self.probe(0.);h['resetVersion']=1
        with self.assertRaisesRegex(ValueError,'reconciled'):screen_point(h,s,p,v,v,t,2000,1)
        h['resetVersion']=2;s['mx'][6]=.5;s['X'][6]=.5
        with self.assertRaisesRegex(ValueError,'unit nominal'):screen_point(h,s,p,v,v,t,2000,1)

    def test_checkpoint_schedule(self):
        for solver in ('Legacy','CoupledCoarse'):
            for sweeps in (23,24):
                data,_,_=wire(solver,sweeps)
                h,lo,hi,points=collect(data)
                self.assertEqual((lo,hi),(-2.,2.))
                self.assertEqual([p['sweep'] for p in points if p['kind']=='terminal'],[sweeps])
                kind='actualUpdate' if solver=='Legacy' else 'hypotheticalCheckpoint'
                self.assertEqual([p['sweep'] for p in points if p['kind']==kind],[4,8,12,16,20,sweeps if solver=='Legacy' else sweeps-1])

    def test_shortlist_requires_both_legacy_and_distinguishes_rhs(self):
        arms=[]
        for solver in ('Legacy','CoupledCoarse'):
            for sweeps in (23,24):
                cases=[]
                for amb in AMBIENTS:
                    for scale in SCALES:
                        good=(amb,scale)==(2000,8)
                        cases.append(dict(ambientPa=amb,pressureScale=scale,admissible=True,maxGaugePa=1600,minAbsolutePa=1200,points=[dict(kind='actualUpdate' if solver=='Legacy' else 'hypotheticalCheckpoint',minMultiplier=.1 if good else 1.,rhsChanged=0)]))
                arms.append(dict(solver=solver,sweeps=sweeps,cases=cases))
        rows=shortlist(arms)
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0]['coupledCheckpointSignal'])
        self.assertFalse(rows[0]['legacyJointRhsSignal'])
        arms[0]['cases'][list(AMBIENTS).index(2000)*len(SCALES)+list(SCALES).index(8)]['points'][0]['minMultiplier']=1.
        self.assertEqual(shortlist(arms),[])


if __name__=='__main__':unittest.main()
