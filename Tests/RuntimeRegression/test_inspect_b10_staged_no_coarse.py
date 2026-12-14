import unittest
from inspect_b10_staged_no_coarse import SCHEDULE, verify_schedule, verify_transitions


def example():
    launch = dict(b10Schedule=SCHEDULE, ductPressurePa=20, lobePressureDifferencePa=20)
    run = dict(b10Schedule=SCHEDULE)
    samples = [dict(cycle=i, numericalSchedule=SCHEDULE) for i in range(1, 41)]
    record = dict(numericalSchedule=SCHEDULE, scheduleTransitions=[
        dict(sweep=s, before=1, after=1 if s != 23 else 2, change=0 if s != 23 else 32)
        for s in (4, 8, 12, 16, 20, 23)])
    return launch, run, samples, record


class StagedNoCoarseTests(unittest.TestCase):
    def test_nominal(self):
        a,b,c,d=example(); verify_schedule(a,b,c); self.assertEqual(verify_transitions(d),2)
    def test_wrong_seed(self):
        a,b,c,_=example(); a["ductPressurePa"]=200
        with self.assertRaises(ValueError): verify_schedule(a,b,c)
    def test_missing_receipt(self):
        a,b,c,_=example(); c.pop()
        with self.assertRaises(ValueError): verify_schedule(a,b,c)
    def test_wrong_receipt(self):
        a,b,c,_=example(); c[10]["numericalSchedule"]="ExistingMap"
        with self.assertRaises(ValueError): verify_schedule(a,b,c)
    def test_unrequested_schedule(self):
        a,b,c,_=example(); a.pop("b10Schedule")
        with self.assertRaises(ValueError): verify_schedule(a,b,c)
    def test_combined_change(self):
        *_,d=example(); d["scheduleTransitions"][-1]["change"]=35
        self.assertEqual(verify_transitions(d),2)
    def test_missing_relaxation(self):
        *_,d=example(); d["scheduleTransitions"][-1]["change"]=0
        with self.assertRaises(ValueError): verify_transitions(d)
    def test_early_relaxation(self):
        *_,d=example(); d["scheduleTransitions"][0]["change"]=32
        with self.assertRaises(ValueError): verify_transitions(d)
    def test_stale_lease(self):
        *_,d=example(); d["scheduleTransitions"][-1]["after"]=1
        with self.assertRaises(ValueError): verify_transitions(d)
    def test_wrong_schedule_record(self):
        *_,d=example(); d["numericalSchedule"]="ExistingMap"
        with self.assertRaises(ValueError): verify_transitions(d)
