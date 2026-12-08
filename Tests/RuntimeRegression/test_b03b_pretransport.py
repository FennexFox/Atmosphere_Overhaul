import math
import unittest
import tempfile
from pathlib import Path
from array import array
from screen_b03b_pretransport import port_demand, scalar_gradient, raw_face_jets, mixing_certificate, screen

class TestPretransport(unittest.TestCase):
    def test_standard_vs_actual(self):
        x=port_demand(.01,.2,2000,20)
        self.assertAlmostEqual(x['actualQIdealGas'],.506625)
        self.assertAlmostEqual(x['donorRemovalFraction'],.020265)
        self.assertAlmostEqual(x['standardStepOverNominalNodeVolume'],.004)
    def test_direction_and_temperature(self):
        x=port_demand(-.01,.2,2000,40)
        self.assertEqual(x['donorRemovalFraction'],0)
        self.assertGreater(x['actualQIdealGas'],.506625)
        self.assertAlmostEqual(x['modelCellExchangeFraction'],.020265)
    def test_invalid_inputs(self):
        for args in ((math.nan,.2,2000,20),(.01,.2,999,20),(.01,0,2000,20),(.01,.2,2000,-260)):
            with self.subTest(args=args), self.assertRaises(ValueError):port_demand(*args)
    def fixture(self):
        n=16; zero=array('f',[0])*n; one=array('f',[1])*n
        h=dict(width=4,height=4,mask=one,h=1.,ambient=2000.,toPa=12.,dt=.2,k=.4,bx=one,bz=one,bs=zero)
        s=dict(X=array('f',one),Z=array('f',one),beta=zero,mx=array('f',one),mz=array('f',one),ms=one,faces=array('i',[10]))
        return h,s,zero
    def test_gradient(self):
        h,s,z=self.fixture();p=array('f',[i%4 for i in range(16)])
        x=scalar_gradient(h,s,p,z,z);self.assertEqual(x['maxSpeedMps'],2)
        self.assertEqual(x['vx'],-2);self.assertEqual(x['vz'],0)
    def test_weighted_gradient(self):
        h,s,z=self.fixture();h['mask']=array('f',z);h['mask'][5]=1;s['X'][4]=0
        p=array('f',z);p[6]=3
        self.assertEqual(scalar_gradient(h,s,p,z,z)['maxSpeedMps'],6)
    def test_actual_not_hypothetical_jets(self):
        h,s,z=self.fixture();p=array('f',z);p[5]=10
        self.assertEqual(raw_face_jets(h,s,p,z,z),[])
        s['mx'][5]=s['X'][5]=.5
        j=raw_face_jets(h,s,p,z,z)[0]
        self.assertEqual(j['upstream'],5);self.assertEqual(j['downstream'],6)
        self.assertAlmostEqual(j['rawJetTargetMps'],2*101325/2120/.2,places=3)
    def test_reject_inconsistent_jet(self):
        h,s,z=self.fixture();s['mx'][5]=.5
        with self.assertRaises(ValueError):raw_face_jets(h,s,z,z,z)
    def test_balanced_mixer(self):
        r=mixing_certificate(2,[(0,.01),(1,-.01)],[(0,1,.01)],.2)
        self.assertEqual(r['keyBalance'],[0,0]);self.assertGreater(r['minPivot'],0)
        self.assertFalse(r['transportAuthorized'])
        self.assertAlmostEqual(r['matrix'][1][0],-.002)
    def test_reverse_mixer(self):
        r=mixing_certificate(2,[(0,-.01),(1,.01)],[(0,1,-.01)],.2)
        self.assertAlmostEqual(r['matrix'][0][1],-.002)
    def test_local_balance_not_just_port_balance(self):
        with self.assertRaisesRegex(ValueError,'key flow balance'):
            mixing_certificate(2,[(0,.01),(1,-.01)],[(0,1,.009)],.2)
    def test_reject_bad_mixer(self):
        for ports,chains in (([(2,.01)],[]), ([(0,.2),(1,-.2)],[(0,1,.2)]),([],[(0,0,.01)]),([],[(0,1,math.inf)])):
            with self.subTest(ports=ports,chains=chains),self.assertRaises(ValueError):mixing_certificate(2,ports,chains,.2)
    def test_unaccepted_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'other.zip';p.write_bytes(b'not the accepted archive')
            with self.assertRaisesRegex(ValueError,'not the accepted 0020 archive'):screen(p)
    def test_zero_flow_hold_not_inventory(self):
        r=mixing_certificate(2,[],[],.2);self.assertEqual(r['minPivot'],1e-6);self.assertFalse(r['transportAuthorized'])

if __name__=='__main__':unittest.main()
