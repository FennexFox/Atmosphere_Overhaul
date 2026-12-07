import unittest
from fractions import Fraction as F
from audit_precision_candidates import (precise_sweep, precise_correction, simulate,
                                        SOR_MODES, COARSE_MODES, sum64)
from audit_coarse_arithmetic import correction
from audit_sor_arithmetic import sweep, round32
from test_audit_coarse_arithmetic import rows
from test_audit_roundoff_history import history


class PrecisionTests(unittest.TestCase):
    def test_baselines(self):
        for mode in ('PackedSor','Sor'):
            self.assertEqual(precise_sweep(rows(),5,[1.25]*2,[0.,0.],mode),
                             list(map(float,sweep(rows(),5,[1.25]*2,[0.,0.],mode=='PackedSor'))))

    def test_exact_one_store_per_color(self):
        a=rows()
        # cell 6 is even, cell 7 odd. Second update observes rounded first.
        x=round32(F(5,4)/F(9,8))
        y=round32(F(5,4)*(x-F(1,2))/F(9,8))
        self.assertEqual(precise_sweep(a,5,[1.25]*2,[0.,0.],'ExactStore'),list(map(float,(x,y))))

    def test_widened_paths_on_simple_operator(self):
        args=(rows(),5,[1.25]*2,[0.,0.])
        for mode in ('Sor64','Packed64'):
            self.assertEqual(precise_sweep(*args,mode),precise_sweep(*args,'ExactStore'))

    def test_coarse_baselines(self):
        for mode in ('Legacy','Candidate'):
            self.assertEqual(precise_correction(rows(),5,[0.,0.],mode),
                             correction(rows(),5,[0.,0.],mode=='Legacy')[0])

    def test_single_store(self):
        a=rows(); _,s,_=correction(a,5,[0.,0.],False)
        c=(.5-.125*(s[0]+s[1]))/.25
        self.assertEqual(precise_correction(a,5,[0.,0.],'SingleStore'),
                         [float(round32(F(v+c))) for v in s])

    def test_sum_order(self):
        self.assertEqual(sum64([1e16,1.,-1e16]),0.)

    def test_bad_mode(self):
        with self.assertRaisesRegex(ValueError,'unknown'): precise_sweep(rows(),5,[1.]*2,[0.]*2,'bad')
        with self.assertRaisesRegex(ValueError,'unknown'): precise_correction(rows(),5,[0.]*2,'bad')

    def test_all_scheduled_modes(self):
        a=history(); a['before']=rows()
        for s in SOR_MODES:
            for c in COARSE_MODES:
                result,ascents=simulate(a,s,c)
                self.assertEqual(len(result),2)
                self.assertTrue(all(v['sweep'] in (8,16,24) for v in ascents))

    def test_pressure_length(self):
        with self.assertRaisesRegex(ValueError,'length'): precise_sweep(rows(),5,[1.]*2,[0.],'Sor64')


if __name__=='__main__': unittest.main()
