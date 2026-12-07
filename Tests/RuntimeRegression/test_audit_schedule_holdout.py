import unittest
from fractions import Fraction as F
from audit_schedule_holdout import SCHEDULES, PRESSURES, GEOMETRIES, evaluate, synthetic, fingerprint
from audit_roundoff_history import Model

class HoldoutTests(unittest.TestCase):
    def test_design(self):
        self.assertEqual(SCHEDULES,((8,16,24),(4,12,20),(5,13,21),(6,12,18)))
        self.assertEqual(PRESSURES,(50,400,800))

    def test_geometry_design(self):
        self.assertEqual(len(set(GEOMETRIES)),2)
        self.assertTrue(all(2*w*h+l*c==297 for w,h,l,c in GEOMETRIES))
        self.assertNotIn((12,12,9,1),GEOMETRIES)

    def test_operator_identity(self):
        a=synthetic(4,3,1/64,1,16); b=synthetic(4,3,1/64,1,32)
        self.assertEqual(fingerprint(a)['operator'],fingerprint(b)['operator'])
        self.assertNotEqual(fingerprint(a)['input'],fingerprint(b)['input'])
        self.assertNotEqual(fingerprint(a)['operator'],fingerprint(synthetic(4,3,1/32,1,16))['operator'])
        Model(a['before'],a['width'],a['roundoffHistory']['omega'])

    def test_exact_signs(self):
        r=evaluate(synthetic(4,3,1/64,1,16))
        self.assertEqual(len(r['variants']),4)
        for v in r['variants']:
            self.assertEqual(v['originalPass'],F(v['vsOriginalLegacy'])<=0)
            self.assertEqual(v['matchedPass'],F(v['vsMatchedLegacy'])<=0)

if __name__=='__main__': unittest.main()
