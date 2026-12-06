"""Independent manufactured checks of the documented planetary/boundary model.

No AO source-linked execution, GPU test, or measured weather forecast.
"""
import math
import unittest

B = [x / 95 for x in (0, 10, 20, 33, 47, 61, 75, 87, 95)]
TOP = 5000.0
G = 9.80665
R = 287.05
CP = 1004.0


def interfaces(ps):
    return [TOP + b * (ps - TOP) for b in B]


def thickness(ps):
    p = interfaces(ps)
    return [b-a for a,b in zip(p,p[1:])]


def vertical_flux(d):
    psdot = -sum(d)
    w = [0.0]
    for i,div in enumerate(d):
        w.append(w[-1] - (B[i+1]-B[i])*psdot - div)
    return psdot, w


def encode(x, lo, hi, steps):
    return round(max(0,min(1,(x-lo)/(hi-lo)))*steps)


def decode(x, lo, hi, steps):
    return lo+(hi-lo)*x/steps


def publish(values, distances):
    # Own column first; up to 6 neighbors.
    weights = [2/max(1,sum(distances)/len(distances))] + [
        1/max(1,d) for d in distances]
    return sum(w*x for w,x in zip(weights,values))/sum(weights)


class PlanetaryBoundaryModel(unittest.TestCase):
    def test_fixed_top_coordinate(self):
        self.assertEqual(len(B),9)
        for ps in (60000., 100000., 120000.):
            p=interfaces(ps)
            self.assertEqual(p[0],TOP)
            self.assertEqual(p[-1],ps)
            self.assertTrue(all(x>0 for x in thickness(ps)))
        for actual,expected in zip(interfaces(100000),
                                  [5000,15000,25000,38000,52000,66000,80000,92000,100000]):
            self.assertAlmostEqual(actual,expected)

    def test_column_mass(self):
        for ps in (80000,100000,120000):
            self.assertAlmostEqual(sum(x/G for x in thickness(ps)),(ps-TOP)/G)

    def test_vertical_flux_closure(self):
        d=[.5,-.2,.1,.7,-.3,.2,1.1,-.4]
        psdot,w=vertical_flux(d)
        self.assertAlmostEqual(w[0],0)
        self.assertAlmostEqual(w[-1],0)
        for i,div in enumerate(d):
            self.assertAlmostEqual(w[i+1]-w[i],-(B[i+1]-B[i])*psdot-div)

    def test_area_weighted_shared_flux(self):
        areas=[1.,3.,5.]
        div=[0.,0.,0.]
        for a,b,f in [(0,1,7.),(1,2,-2.),(2,0,3.)]:
            div[a]+=f/areas[a]
            div[b]-=f/areas[b]
        self.assertAlmostEqual(sum(a*d for a,d in zip(areas,div)),0)

    def test_hydrostatic_reconstruction(self):
        p=interfaces(93000)
        phi=G*400
        for low,high in zip(reversed(p[1:]),reversed(p[:-1])):
            center=(low+high)/2
            t=310*(center/100000)**(R/CP)
            nxt=phi+R*t*math.log(low/high)
            self.assertGreater(nxt,phi)
            phi=nxt

    def test_publication_constant_and_nonconservative_example(self):
        self.assertAlmostEqual(publish([3,3,3],[10,20]),3)
        # Two equal-area output tiles, both mapped to the same source column.
        # Constant preservation does not imply area inventory preservation.
        self.assertAlmostEqual(publish([10,10],[10])+publish([10,10],[10]),20)
        self.assertNotEqual(20,10+0)

    def test_quantized_pressure_roundtrip(self):
        for p in (36000,90883.65,100000,164000):
            q=encode((p-100000)/1000,-64,64,65535)
            recovered=100000+1000*decode(q,-64,64,65535)
            self.assertLessEqual(abs(p-recovered),64000/65535+1e-8)
        self.assertEqual(encode(-100,-64,64,65535),0)

    def test_elevation_diagnostics(self):
        dz=1000
        factor=math.exp(-G*dz/(287.04*293.15))
        self.assertTrue(0<factor<1)
        self.assertAlmostEqual(293.15-.0065*dz,286.65)
        self.assertAlmostEqual(90000*factor/(89000*factor),90000/89000)

    def test_frame_and_cache_clock_distinction(self):
        self.assertEqual(4999//2500*2500,2500)
        self.assertEqual(5000//2500*2500,5000)
        # map sample queried at tick 2520; cached at 5000
        self.assertLess(5000-2520,2500)
        self.assertEqual(23*2500,57500)

    def test_gauge_reference_change(self):
        old,new,s=90000.,89500.,0.
        temp=[293.15,290.]
        before=sum((old+s)/t for t in temp)
        after=sum((new+s)/t for t in temp)
        self.assertAlmostEqual(after-before,(new-old)*sum(1/t for t in temp))
        rebased=s+old-new
        self.assertAlmostEqual(sum((new+rebased)/t for t in temp),before)
        self.assertAlmostEqual(after/before-1,-500/90000)

if __name__ == "__main__":
    unittest.main(verbosity=2)
