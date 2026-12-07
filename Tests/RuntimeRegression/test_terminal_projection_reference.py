import copy
import unittest
from fractions import Fraction as F
from terminal_projection_reference import verify_region
from frozen_schedule import terminal_projection, bind_request, snapshot_schedule
import test_frozen_schedule as schedule_tests


def rows(p, rhs):
    return [[i,1,1,1,0,0,r,v,0,0,0,0,0,1,1,1,len(p),len(p),0,21] for i,(v,r) in enumerate(zip(p,rhs))]


class TerminalReferenceTests(unittest.TestCase):
    def test_exact_shift(self):
        out=verify_region(rows([1,2],[2,3]),rows([2,3],[2,3]))
        self.assertEqual(F(out['exactEnergyGap']),-1)
        self.assertEqual(out['signedAfter'],0)
    def test_nonuniform(self):
        with self.assertRaisesRegex(ValueError,'nonuniform'):
            verify_region(rows([1,2],[2,3]),rows([2,2],[2,3]))
    def test_overshoot(self):
        with self.assertRaisesRegex(ValueError,'ascent'):
            verify_region(rows([1,2],[2,3]),rows([4,5],[2,3]))
    def test_noop_not_silently_accepted(self):
        with self.assertRaisesRegex(ValueError,'expected representable'):
            verify_region(rows([1,2],[2,3]),rows([1,2],[2,3]))
    def test_quantized_zero(self):
        a=rows([1,2],[1,2]); self.assertFalse(verify_region(a,a,[F(1,2**30)])['applied'])
    def test_flag_binding(self):
        a=dict(frozenPostSmooth=True,frozenTerminalProjection=True,path='CoupledCoarseSor',sweeps=24)
        b=dict(frozenPostSmooth=True,frozenTerminalProjection=True,frozenPressure=True,frozenCoupled=True,atmosphericCorrection=True,solver='CoupledCoarse')
        self.assertTrue(bind_request(a,b))
        with self.assertRaises(ValueError): bind_request(a,{**b,'frozenTerminalProjection':False})
        with self.assertRaises(ValueError): terminal_projection({'frozenTerminalProjection':True})
        with self.assertRaises(ValueError): terminal_projection({'frozenPostSmooth':True,'frozenTerminalProjection':1})
        self.assertEqual(snapshot_schedule(24,True,True)[-3:],[('postSmooth',24),('terminal',24),('final',24)])
    def test_terminal_snapshot(self):
        f=schedule_tests.ScheduleTests().fixture()
        for obj in (f.data,f.iso,f.launch): obj['frozenTerminalProjection']=True
        pre=f.data['snapshots'][-2]; post=copy.deepcopy(pre); post['stage']='terminal'
        f.data['snapshots'].insert(-1,post)
        self.assertEqual(f.check()['snapshots'],10)
        post['workingFlow'][0]+=1
        with self.assertRaises(ValueError): f.check()
