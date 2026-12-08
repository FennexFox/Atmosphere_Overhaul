"""Weighted configuration and full-field replay negative controls."""
import unittest
from array import array
from inspect_b03b_observation import Reader, read_header, f32
from inspect_b03b_weighted import Replay, WEIGHT, weight_identity, canonical_control
from test_b03b_candidate import fixture as grid
from test_b03b_observation import fixture, Writer


def header(version=3, weight=WEIGHT, sweeps=23, candidate=True):
    h,_=fixture();w=Writer()
    w.i(0x42303344 if candidate else 0x42303342,version)
    w.text('mid');w.text('rid');w.text('RhsOnly' if candidate else 'Legacy');w.i(5,5,sweeps,4,4)
    w.f(*(h[k] for k in ('h','dt','toPa','k','ambient','discharge')))
    w.d(h['pa'],h['fq']);w.i(*h['ports']);w.d(*h['Y']);w.d(*h['F0']);w.f(*h['mask']);w.f(*h['roof']);w.ints(h['enc']);w.u(*h['holes'])
    for k in ('alpha','pn','bx','bz','bs'):w.f(*h[k])
    if version==3:w.f(weight)
    w.u(255)
    return Reader(w.b.getvalue())


class TestWeighted(unittest.TestCase):
    def test_wire(self):
        r=header();h=read_header(r,candidate=True)
        self.assertEqual(h['jacobiWeight'],WEIGHT);self.assertEqual(h['resetVersion'],2);self.assertEqual(r.u8(),255)
        r=header(2);self.assertNotIn('jacobiWeight',read_header(r,candidate=True));self.assertEqual(r.u8(),255)
    def test_wire_rejection(self):
        for r in (header(weight=1),header(weight=.8),header(sweeps=24)):
            with self.assertRaises(ValueError):read_header(r,candidate=True)
        with self.assertRaises(ValueError):read_header(header(candidate=False))
    def test_identity(self):
        self.assertFalse(weight_identity({}, {}, {},24))
        self.assertTrue(weight_identity({'jacobiWeight':WEIGHT},{'jacobiWeight':WEIGHT},{'b03bWeightedJacobi':True},23))
    def test_identity_rejection(self):
        h={'jacobiWeight':WEIGHT};p=h.copy();l={'b03bWeightedJacobi':True}
        for args in ((h,p,{},23),(h,{},l,23),({},p,l,23),(h,{'jacobiWeight':.8},l,23),(h,p,l,24),
                     (h,p,dict(l,b03bTransport=True),23),(h,p,dict(l,dynamicPortFault='Record'),23),(h,p,{'b03bWeightedJacobi':1},23)):
            with self.assertRaises(ValueError):weight_identity(*args)
    def test_transport_permission_narrow(self):
        h={'jacobiWeight':WEIGHT};p=h.copy();l={'b03bWeightedJacobi':True,'b03bTransport':True,'dynamicPortCoarse':True}
        self.assertTrue(weight_identity(h,p,l,23,allow_transport=True))
        for bad in (dict(l,dynamicPortCoarse=False),dict(l,dynamicPortFault='Record'),dict(l,b03bTransport=1)):
            with self.assertRaises(ValueError):weight_identity(h,p,bad,23,allow_transport=True)
        with self.assertRaises(ValueError):weight_identity(h,p,l,23)
    def test_direct_and_weighted_store(self):
        h,s=grid();s['rhs'][7]=3.;p=array('f',[0.]*25);p[7]=.5
        u=Replay(h,s,p,1.);u.smooth();self.assertEqual(u.p[7],3.)
        w=Replay(h,s,p,WEIGHT);w.smooth();expect=f32(.5+f32(WEIGHT*2.5));self.assertEqual(w.p[7],expect);w.smooth();self.assertEqual(w.p[7],f32(expect+f32(WEIGHT*f32(3.-expect))))
        self.assertEqual(w.p[6],0.);self.assertEqual(w.p[8],0.)
    def test_read_write_separation(self):
        h,s=grid();s['X'][11]=1.;s['rhs'][11]=4.;p=array('f',[0.]*25)
        w=Replay(h,s,p,WEIGHT);w.smooth();self.assertEqual(w.p[11],f32(2.*WEIGHT));self.assertEqual(w.p[12],0.)
        w.smooth();self.assertGreater(w.p[12],0.)
    def test_blocked_and_boundary(self):
        h,s=grid();h['mask'][7]=0;p=array('f',[0.]*25);p[0]=7.;p[7]=4.
        w=Replay(h,s,p,WEIGHT);w.smooth();self.assertEqual(w.p[0],7.);self.assertEqual(w.p[7],0.)
    def test_port_binding(self):
        h,s=grid();w=Replay(h,s,array('f',[0.]*25),WEIGHT);w.smooth()
        frame=dict(before=[0.,0.],neighbours=[0.]*8,after=[1.,-1.]);w.port(frame);self.assertEqual([w.p[6],w.p[8]],[1.,-1.])
        frame['before']=[1.,-1.];frame['neighbours'][0]=3.
        with self.assertRaises(ValueError):w.port(frame)
    def test_coarse_binding(self):
        h,s=grid();w=Replay(h,s,array('f',[0.]*25),WEIGHT);w.smooth()
        row=[7,0]+[0.]*9+[0.,.25]+[0.]*4;frame={'rows':[row]};w.coarse(frame);self.assertEqual(w.p[7],.25)
        with self.assertRaises(ValueError):w.coarse(frame)
    def test_boundary_corruption(self):
        h,s=grid();w=Replay(h,s,array('f',[0.]*25),WEIGHT);w.smooth();p=array('f',w.p);w.boundary(p);p[7]=-0.
        with self.assertRaises(ValueError):w.boundary(p)
    def test_canonical_rejection(self):
        w=Writer();w.i(0x42303344,2);w.text('mid');w.text('rid');w.u(255)
        with self.assertRaisesRegex(ValueError,'bitwise control mismatch'):canonical_control(w.b.getvalue(),'rid','mid',(23,True))
        with self.assertRaisesRegex(ValueError,'control identity'):canonical_control(w.b.getvalue(),'wrong','mid',(23,True))

if __name__=='__main__':unittest.main()
