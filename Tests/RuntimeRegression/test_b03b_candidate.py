"""Small independent numerical proof controls; not a native candidate run."""
import unittest
from fractions import Fraction as F
from inspect_b03b_candidate import *


def fixture():
    n=25;h=dict(width=5,height=5,n=n,ports=[6,8],Y=[1.,-1.,-1.,1.],F0=[0.,0.],alpha=[1.]*n,pn=[0.]*n,mask=[1.]*n,pa=12.,fq=10.,ambient=2000.)
    s=dict(X=[0.]*n,Z=[0.]*n,beta=[0.]*n,rhs=[0.]*n)
    s['rhs'][6]=3.;s['rhs'][8]=-3.
    return h,s


def frame():
    # B=[[2,-1],[-1,2]], r=[3,-3], exact store +/-1.
    return dict(before=[0.,0.],after=[1.,-1.],neighbours=[0.]*8,flow=[2.,-2.],maxPa=12.,maxQ=.2,energyUpper=-3.)


class TestCandidate(unittest.TestCase):
    def test_exact_pivot(self):
        self.assertEqual(exact_solve([[F(2),F(-1)],[F(-1),F(2)]],[F(3),F(-3)]),[F(1),F(-1)])
    def test_bad_pivot(self):
        with self.assertRaises(ValueError):exact_solve([[F(0)]],[F(1)])
    def test_port_energy(self):
        h,s=fixture();h['fq']=100.;f=frame();f['maxQ']=.02
        self.assertEqual(check_port_frame(h,s,f,[0.,0.],[row(h,s,i) for i in h['ports']]),[F(1),F(-1)])
    def test_reject_port_store(self):
        h,s=fixture();h['fq']=100.;f=frame();f['maxQ']=.02;f['after']=[2.,-2.]
        with self.assertRaises(ValueError):check_port_frame(h,s,f,[0.,0.],[row(h,s,i) for i in h['ports']])
    def test_reject_energy(self):
        h,s=fixture();h['fq']=100.;f=frame();f['maxQ']=.02;f['energyUpper']=.001
        with self.assertRaises(ValueError):check_port_frame(h,s,f,[0.,0.],[row(h,s,i) for i in h['ports']])
    def test_reject_stale_rows(self):
        h,s=fixture();h['fq']=100.;f=frame();f['maxQ']=.02;rows=[row(h,s,i) for i in h['ports']];s['rhs'][6]=2.;rows[0][2]=2.
        with self.assertRaises(ValueError):check_port_frame(h,s,f,[0.,0.],rows)
    def test_coarse_reference(self):
        h,s=fixture();h['fq']=100.;i=7;s['rhs'][i]=.25
        c=dict(rows=[[i,0,*row(h,s,i)[1:],0.,.25,1.,-1.,0.,0.]],shift=[.25],ports=[1.,-1.],flow=[2.,-2.],energyUpper=-.03125)
        p,values=check_coarse(h,s,c,[[i]],[F(1),F(-1)])
        self.assertEqual(values[i],(F(0),F(1,4)));self.assertEqual(p,[F(1),F(-1)])
        c['rows'][0][2]=2.
        with self.assertRaises(ValueError):check_coarse(h,s,c,[[i]],[F(1),F(-1)])
    def test_pressure_floor(self):
        h,s=fixture();p=[0.]*25;p[1]=-90.
        with self.assertRaises(ValueError):guard_field(h,p,[0.,0.])
    def test_quality_separate(self):
        self.assertTrue(quality(24,dict(rmsPa=.3,maxPa=5.5),dict(reportedChange=.02)))
        self.assertFalse(quality(24,dict(rmsPa=.3,maxPa=5.5),dict(reportedChange=.020001)))
        self.assertTrue(quality(23,dict(rmsPa=.95,maxPa=38),dict(reportedChange=.1)))
    def test_distinct_wire(self):
        import struct
        with self.assertRaisesRegex(ValueError,'observer magic'):read_header(Reader(struct.pack('<i',0x42303344)))
        with self.assertRaisesRegex(ValueError,'observer magic'):read_header(Reader(struct.pack('<i',0x42303342)),candidate=True)

class TestNominal(unittest.TestCase):
    def test_owned_map_ambient_selector(self):
        # Arm and every subsequent ambient refresh must use the same pilot value.
        # This catches the stale low-pressure return missed by the numeric tests.
        import re
        from pathlib import Path
        root=Path(__file__).resolve().parents[2]
        path=root/'1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs'
        source=path.read_text(encoding='utf-8-sig')
        self.assertRegex(source, r'private float ComputeAmbientSurfacePressure\(\)\s*\{\s*if \(b03bLiveOwned\) return LocalAtmosphereEngine\.B03bExpectedAmbientPa;')
        self.assertNotIn('return LocalAtmosphereEngine.B03bLiveAmbientPa;',source)
    def test_request(self):
        l=dict(dynamicPort=True,dynamicPortCoarse=True,b03bLive=True,ductPressurePa=1,lobePressureDifferencePa=200)
        self.assertTrue(nominal_request(l,24));self.assertTrue(nominal_request(dict(l,b03bWeightedJacobi=True),23))
        self.assertFalse(nominal_request(dict(l,lobePressureDifferencePa=1600),24))
        for bad in (dict(l,b03bTransport=True),dict(l,dynamicPortCoarse=False),dict(l,dynamicPortFault='Record'),dict(l,ductPressurePa=200)):
            with self.assertRaises(ValueError):nominal_request(bad,24)
        with self.assertRaises(ValueError):nominal_request(l,23)
    def test_noop_event(self):
        m=dict(reportedChange=0,multiplierDrift=0,changed={'X':0,'rhs':0})
        check_nominal_event(m)
        for bad in (dict(m,reportedChange=.01),dict(m,multiplierDrift=.01),dict(m,changed={'X':1})):
            with self.assertRaises(ValueError):check_nominal_event(bad)
    def test_reference(self):
        from array import array
        p=array('f',[0.,1.]);f=array('d',[.1,-.1]);j=dict(nominalReferencePressureSha256=sha(p.tobytes()),nominalReferenceFlowSha256=sha(f.tobytes()))
        check_nominal_reference(j,p,f);p[0]=-0.
        with self.assertRaises(ValueError):check_nominal_reference(j,p,f)
        p[0]=0.;f[0]=0.
        with self.assertRaises(ValueError):check_nominal_reference(j,p,f)
    def test_nominal_seed(self):
        from array import array
        p=array('f',[0.])*62500
        for x,z,w,d,v in ((74,8,7,5,1.),(74,18,12,12,100.),(95,18,12,12,-100.)):
            for i in range(z,z+d):
                for j in range(x,x+w):p[i*250+j]=v/12.
        h=dict(width=250,height=250,pn=p,pa=12.,mask=[1.]*62500)
        check_normalized_initial(h,p,nominal=True)
        with self.assertRaises(ValueError):check_normalized_initial(h,p)

class TestClosureIsolation(unittest.TestCase):
    def test_regression_partial_layout(self):
        from pathlib import Path
        root=Path(__file__).resolve().parents[2]/'1.6/Source/AtmosphereOverhaul'
        live=list((root/'Regression/B03b').glob('*.B03b*.cs'))
        self.assertEqual(len(live),7)
        self.assertFalse(list((root/'Simulation').glob('*.B03b*.cs')))
        self.assertFalse(list((root/'RimWorld').glob('*.B03b*.cs')))
        self.assertFalse(list(root.rglob('LocalAtmosphereEngine.B03bManufactured.cs')))
    def test_retired_native_override(self):
        from pathlib import Path
        root=Path(__file__).resolve().parents[2]/'1.6/Source/AtmosphereOverhaul'
        choke=(root/'Simulation/LocalAtmosphereEngine.Choke.cs').read_text(encoding='utf-8-sig')
        observation=(root/'Regression/B03b/LocalAtmosphereEngine.B03bObservation.cs').read_text(encoding='utf-8-sig')
        self.assertNotIn('UpdateChokeWithInputs',choke)
        self.assertIn('ReconcileChokeReset(rhs, beta, h, vx, vz)',choke)
        self.assertIn('retired manufactured probe',observation)
        self.assertNotIn('B03bManufacturedProbe',observation)
    def test_retired_command(self):
        import subprocess, sys
        from pathlib import Path
        folder=Path(__file__).resolve().parent
        result=subprocess.run([sys.executable,'-B',str(folder/'run_b03b_baseline.py'),
            '--fixture-base','unused','--manufactured-choke'],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertIn('unrecognized arguments: --manufactured-choke',result.stderr)
        launcher=(folder/'RunRegression.ps1').read_text(encoding='utf-8-sig')
        self.assertNotIn('$B03bManufactured',launcher)
        self.assertIn("$vals['B03B_MANUFACTURED'] = '0'",launcher)

if __name__=='__main__':unittest.main()
