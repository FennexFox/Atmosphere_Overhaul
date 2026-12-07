import unittest
from fractions import Fraction as F
from audit_correction_schedule import SCHEDULES, validate_schedule, simulate, energy_change
from audit_roundoff_history import Model
from compare_atmospheric_roundoff import compare_rows
from test_audit_coarse_arithmetic import rows
from test_audit_roundoff_history import history


class ScheduleTests(unittest.TestCase):
    def fixture(self):
        d=history(); d['before']=rows(); d['toSolver']=1.
        return d

    def test_design(self):
        self.assertEqual(len(set(SCHEDULES)),8)
        for s in SCHEDULES: self.assertEqual(validate_schedule(s),s)

    def test_reject_invalid(self):
        for s in ((8,16),(8,16,24,25),(0,16,24),(8,8,24),(16,8,24),(8,16,25),(True,16,24),(8.,16,24)):
            with self.subTest(s=s), self.assertRaisesRegex(ValueError,'invalid'):
                validate_schedule(s)

    def test_budget(self):
        for legacy in (True,False):
            for schedule in SCHEDULES:
                out,c,s=simulate(self.fixture(),schedule,legacy)
                self.assertEqual([v['sweep'] for v in c],list(schedule))
                self.assertEqual([v['sweep'] for v in s],list(range(1,25)))
                self.assertEqual(len(out),2)

    def test_endpoint_energy_telescopes(self):
        d=self.fixture()
        for legacy in (True,False):
            out,c,s=simulate(d,(7,15,23),legacy)
            total=sum(F(v['exactEnergyChange']) for v in c+s)
            gap=compare_rows(d['before'],d['before'],out,d['width'],1.)
            self.assertEqual(total,F(gap['exactEnergyGap']))

    def test_energy_sign(self):
        m=Model(rows(),5,[1.25]*2)
        self.assertEqual(energy_change(m,[0.,0.],[0.,0.]),0)
        self.assertLess(energy_change(m,[0.,0.],[1.,0.]),0)
        self.assertGreater(energy_change(m,[0.,0.],[-1.,0.]),0)

    def test_bad_budget(self):
        d=self.fixture(); d['sweeps']=25
        with self.assertRaisesRegex(ValueError,'unsupported'): simulate(d,(8,16,24),True)

    def test_determinism(self):
        d=self.fixture()
        self.assertEqual(simulate(d,(7,15,23),False),simulate(d,(7,15,23),False))

if __name__=='__main__': unittest.main()
