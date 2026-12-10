"""Independent exact represented-energy and mixed-row scale counterexample."""
import struct
import unittest
from fractions import Fraction as F


def f32(x):
    return F(struct.unpack('<f', struct.pack('<f', float(x)))[0])


class RowStoreFloorTests(unittest.TestCase):
    def test_mixed_scale_positive_energy(self):
        d = f32(1 + f32(.001))
        alpha = f32(3e-10)
        rhs = [f32(.0010000778129324317), f32(.0010000159963965416), f32(1e-12)]
        a = [[d, -1, 0], [-1, d, 0], [0, 0, alpha]]
        p = [F(1), F(1), F(0)]
        q = [f32((d*rhs[0]+rhs[1])/(d*d-1)), f32((rhs[0]+d*rhs[1])/(d*d-1)), f32(rhs[2]/alpha)]
        def residual(v):
            return [rhs[i]-sum(a[i][j]*v[j] for j in range(3)) for i in range(3)]
        def scale(v):
            return [abs(rhs[i])+sum(abs(a[i][j]*v[j]) for j in range(3)) for i in range(3)]
        r0,r1=residual(p),residual(q)
        s0,s1=scale(p),scale(q)
        delta=[q[i]-p[i] for i in range(3)]
        energy=sum(delta[i]*(-r0[i]+sum(a[i][j]*delta[j] for j in range(3))/2) for i in range(3))
        floors=[F(8,16777216)*max(s0[i],s1[i]) for i in range(3)]
        self.assertGreater(energy,0)
        self.assertLessEqual(max(map(abs,r0+r1)),max(floors))
        self.assertGreater(abs(r0[2]),floors[2])
        self.assertTrue(all(max(abs(r0[i]),abs(r1[i]))<=floors[i] for i in (0,1)))
        self.assertAlmostEqual(float(q[2]*1900),6.333333,places=5)
        self.assertLessEqual(max(q)*1900,2000)
        self.assertLess((d+1)/alpha,10**10)


if __name__ == '__main__':
    unittest.main()
