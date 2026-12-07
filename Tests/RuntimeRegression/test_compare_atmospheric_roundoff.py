import struct
import unittest
from fractions import Fraction

from compare_atmospheric_roundoff import compare_rows, float32_step_envelope


class RoundoffComparisonTests(unittest.TestCase):
    def fixture(self):
        a,b=[0]*20,[0]*20
        a[0],b[0]=6,7
        for r in (a,b):
            r[3]=.125
        a[10]=b[9]=1.
        a[6]=1.
        b[6]=-.5
        before=[a,b]
        legacy=[r.copy() for r in before]
        candidate=[r.copy() for r in before]
        candidate[0][7]=1.
        return before,legacy,candidate

    def test_dyadic_energy_gap(self):
        before,legacy,candidate=self.fixture()
        t=compare_rows(before,legacy,candidate,5,1.)
        self.assertEqual(Fraction(t['exactEnergyGap']),Fraction(-7,16))
        self.assertEqual(t['cellsOutsideFinalStoreEnvelope'],1)
        self.assertFalse(t['propagationBoundEstablished'])

    def test_identical(self):
        before,legacy,_=self.fixture()
        t=compare_rows(before,legacy,legacy,5,1.)
        self.assertEqual(t['energyGap'],0)
        self.assertTrue(t['gapWithinFinalStoreEnvelope'])
        self.assertEqual(t['cellsOutsideFinalStoreEnvelope'],0)
        self.assertFalse(t['propagationBoundEstablished'])

    def test_zero_half_ulp(self):
        self.assertEqual(float32_step_envelope(0.),Fraction(1,2**150))
        self.assertEqual(float32_step_envelope(-0.),Fraction(1,2**150))

    def test_power_of_two(self):
        self.assertEqual(float32_step_envelope(1.),Fraction(1,2**24))
        self.assertEqual(float32_step_envelope(-1.),Fraction(1,2**24))

    def test_endpoint_reject(self):
        endpoint=struct.unpack('<f',struct.pack('<I',0x7f7fffff))[0]
        with self.assertRaises(ValueError):
            float32_step_envelope(endpoint)

    def test_operator_mismatch(self):
        a,b,c=self.fixture()
        c[0][3]=.25
        with self.assertRaises(ValueError):
            compare_rows(a,b,c,5,1.)

    def test_crossing_face(self):
        a,b,c=self.fixture()
        for rows in (a,b,c):
            rows[0][9]=1.
        with self.assertRaises(ValueError):
            compare_rows(a,b,c,5,1.)

    def test_asymmetric_face(self):
        a,b,c=self.fixture()
        for rows in (a,b,c):
            rows[1][9]=.5
        with self.assertRaises(ValueError):
            compare_rows(a,b,c,5,1.)


if __name__=='__main__':
    unittest.main()
