import copy
from fractions import Fraction as F
import unittest

from audit_coarse_arithmetic import correction, geometry, store, cross_paths, replay
from audit_sor_arithmetic import round32
from test_audit_roundoff_history import fixture, history


def rows():
    a=fixture()
    for r in a: r[14]=1; r[16]=len(a); r[13]=1.125
    return a


class CoarseArithmeticTests(unittest.TestCase):
    def test_store_ties(self):
        self.assertEqual(store(1+2**-24),1.)
        self.assertEqual(store(1+3*2**-24),float(round32(1+F(3,2**24))))

    def test_two_cell_gs_and_store(self):
        a=rows()
        # Independent scalar recurrence for this two-singleton operator.
        x=y=0.
        for _ in range(24): x=(1+y)/1.125; y=(-.5+x)/1.125
        for legacy in (True,False):
            p,s,c=correction(a,5,[0.,0.],legacy)
            self.assertEqual(s,[x,y])
            p1=[store(x),store(y)]
            want=(1-.125*p1[0]-.5-.125*p1[1])/.25
            if legacy: want=store(want)
            self.assertEqual(c,want)
            self.assertEqual(p,[store(v+want) for v in p1])

    def test_partial_support(self):
        a=rows(); a[0][16]=3
        with self.assertRaisesRegex(ValueError,'partial'): correction(a,5,[0.,0.],True)

    def test_pressure_length(self):
        with self.assertRaisesRegex(ValueError,'length'): correction(rows(),5,[0.],False)

    def test_crossing(self):
        a=rows(); a[0][9]=1.
        with self.assertRaisesRegex(ValueError,'crossing'): correction(a,5,[0.,0.],True)

    def test_seed_order(self):
        a=rows(); a[0][15],a[1][15]=2,1
        with self.assertRaisesRegex(ValueError,'seed order'): correction(a,5,[0.,0.],True)

    def test_cross_paths(self):
        a=history(); a['before']=rows(); a['toSolver']=1.
        r=cross_paths(a)
        self.assertEqual([(x['sor'],x['coarse']) for x in r],
                         [('PackedSor','Legacy'),('PackedSor','Candidate'),('Sor','Legacy'),('Sor','Candidate')])
        self.assertEqual(r[0]['exactEnergyGap'],'0')

    def test_out_of_scope(self):
        d=history(); d['before']=rows(); d['physicalFaces']=[r[9:13] for r in d['before']]
        with self.assertRaisesRegex(ValueError,'geometry'): replay(d)


if __name__=='__main__': unittest.main()
