from fractions import Fraction as F
import unittest
from audit_sor_arithmetic import round32, sweep, replay
from test_audit_roundoff_history import fixture, history


class SorArithmeticTests(unittest.TestCase):
    def test_midpoint_even(self):
        self.assertEqual(round32(1+F(1,2**24)),1)
        self.assertEqual(round32(1+F(3,2**24)),1+F(1,2**22))
        self.assertEqual(round32(-1-F(1,2**24)),-1)

    def test_subnormal(self):
        self.assertEqual(round32(F(1,2**150)),0)
        self.assertEqual(round32(F(3,2**150)),F(1,2**148))

    def test_overflow(self):
        with self.assertRaisesRegex(ValueError,'overflow'): round32(F(2)**128)

    def test_sweep_two_cells(self):
        rows=fixture()
        for r in rows: r[13]=1.125
        for packed in (False,True):
            p=sweep(rows,5,[1.,1.],[0.,0.],packed)
            self.assertEqual(p[0],round32(F(8,9)))
            self.assertEqual(p[1],round32((p[0]-F(1,2))*round32(F(8,9))) if packed else round32((p[0]-F(1,2))/F(9,8)))

    def test_complete_and_tampered(self):
        d=history()
        for r in d['before']: r[13]=1.125
        stages=d['roundoffHistory']['stages']
        for i,s in enumerate(stages):
            if s['stage']=='beforeSweep':
                stages[i+1]['p']=[float(v) for v in sweep(d['before'],d['width'],d['roundoffHistory']['omega'],s['p'],True)]
        self.assertEqual(replay(d)['mismatches'],0)
        stages[1]['p'][0]=0.
        self.assertEqual(replay(d)['mismatches'],1)

    def test_diagonal_mismatch(self):
        with self.assertRaisesRegex(ValueError,'diagonal'): sweep(fixture(),5,[1.,1.],[0.,0.],True)


if __name__=='__main__': unittest.main()
