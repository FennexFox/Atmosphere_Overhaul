"""Manufactured algebra checks for 04, 06 and 07; not source-linked tests.

Python 3.9+ standard library only. No Unity, Burst, map or runtime validation.
"""
import unittest


def mask_diffusion(x, neighbors, masks, rate):
    d = min(rate, .24) / 4
    return [v + d * masks[i] * sum(masks[j] * (x[j] - v)
                                    for j in neighbors[i])
            for i, v in enumerate(x)]


def face_diffusion(x, neighbors, faces, rate):
    return [v + min(rate, .24) * sum(faces[i, j] * (x[j] - v)
                                     for j in neighbors[i])
            for i, v in enumerate(x)]


def gas_diffusion(x, neighbors, masks, rate):
    result = []
    for i, v in enumerate(x):
        weight = sum(masks[j] for j in neighbors[i])
        mean = sum(masks[j] * x[j] for j in neighbors[i]) / weight if weight else v
        result.append(v + min(rate, .24) * (mean - v))
    return result


class GroundTransportChecks(unittest.TestCase):
    def assertVector(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=12)

    def test_roofed_floor_exchange(self):
        for capacity in (1, 2, 30, 100):
            for k in (0, .0051, .25, .5):
                for air, ground in ((10, 30), (30, 10)):
                    q = k * (ground - air)
                    new_air, new_ground = air + q, ground - q / capacity
                    self.assertAlmostEqual(new_air + capacity * new_ground,
                                           air + capacity * ground)
                    self.assertAlmostEqual(new_ground - new_air,
                        (1 - k * (1 + 1 / capacity)) * (ground - air))
                    self.assertLessEqual(abs(new_ground-new_air), abs(ground-air))

    def test_reservoir_and_roof_solar(self):
        air, ground = 20, 30
        q = (ground - air) * .15
        self.assertGreater(air + q + 30 * ground, air + 30 * ground)
        for solar in (0, 1, 100):
            for roof_albedo in (.1, .3, .9):
                roofed = True
                cell_sun = 0 if roofed else solar
                self.assertEqual(cell_sun * (1 - roof_albedo), 0)

    def test_wall_pair_ledgers(self):
        for pa, pb in ((100, -100), (-100, 100)):
            flow = min(.25, 8e-5 * 6) * (pa-pb)
            ledger = [-flow / 100000, flow / 100000]
            self.assertAlmostEqual(sum(ledger), 0)
            v = [3., 7.]
            a, b = (0, 1) if flow > 0 else (1, 0)
            carried = min(1, abs(flow) / 100000) * v[a]
            v[a] -= carried
            v[b] += carried
            self.assertAlmostEqual(sum(v), 10)
        a, b = 10, 30
        delta = min(.25, 1.7e-4*6) * (b-a)
        self.assertAlmostEqual(a+delta+b-delta, a+b)

    def test_mask_diffusion_sum_and_convexity(self):
        neighbors = [[1], [0, 2], [1]]
        for masks in ([1,1,1], [1,.5,1], [1,0,1]):
            x = [1., 4., 2.]
            y = mask_diffusion(x, neighbors, masks, .3)
            self.assertAlmostEqual(sum(x), sum(y))
            self.assertTrue(all(min(x) <= v <= max(x) for v in y))

    def test_face_diffusion_sum_and_zero_face(self):
        n = [[1],[0]]
        f = {(0,1):0., (1,0):0.}
        x = [10.,30.]
        self.assertVector(face_diffusion(x,n,f,.24),x)
        self.assertNotEqual(mask_diffusion(x,n,[1,1],.24),x)
        for weight in (.01, .5, 1):
            f = {(0,1):weight, (1,0):weight}
            y = face_diffusion(x,n,f,.24)
            self.assertAlmostEqual(sum(x),sum(y))
            self.assertTrue(all(min(x)<=v<=max(x) for v in y))

    def test_normalized_gas_counterexamples(self):
        n = [[1], [0,2], [1]]
        degree = [len(row) for row in n]
        for x, expected in (([1,0,0],[.8,.1,0]),([0,1,0],[.2,.8,.2])):
            y = gas_diffusion(x,n,[1,1,1],.2)
            self.assertVector(y,expected)
            self.assertNotAlmostEqual(sum(y),sum(x))
            self.assertAlmostEqual(sum(v*d for v,d in zip(x,degree)),
                                   sum(v*d for v,d in zip(y,degree)))
        self.assertVector(gas_diffusion([1,1,1],n,[1,1,1],.2),[1,1,1])

    def test_one_sided_gas_budget(self):
        source = [0.,1.,0.]
        for x, expected_sum in (([.2,.8,.2],1),([.1,.7,.1],.9)):
            total = sum(x)
            k = sum(source)/total if total>sum(source)+.001 else 1
            self.assertAlmostEqual(sum(v*k for v in x),expected_sum)

    def test_temperature_sum_not_air_proxy(self):
        p = 100000.
        initial = [280.,320.]
        final = [300.,300.]
        self.assertAlmostEqual(sum(initial),sum(final))
        self.assertNotAlmostEqual(sum(p/t for t in initial),
                                  sum(p/t for t in final))


if __name__ == "__main__":
    unittest.main()
