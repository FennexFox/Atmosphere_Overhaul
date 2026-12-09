import copy
import importlib.util
import unittest

@unittest.skipUnless(importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy'),'reference dependencies unavailable')
class Cases(unittest.TestCase):
    def fixture(self):
        from inspect_b06_r10_controls import SAVE
        l=dict(operation='run',fixture='C',scenario='R10',solver='CoupledCoarse',gameVersion='1.7.5028 rev893',profile='Off',warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,geometryVersion=1,matrixTrace=True,baseSaveSha256=SAVE,b06R10ControlRows=True,assemblyMvid='mid')
        r=dict(status='completed',reason='target_reached',solver='CoupledCoarse',scenario='R10',profile='Off',warmupCompleted=0,measurementTarget=40,measurementCompleted=40,pressureIterations=24,jacobiConfigured=False,assemblyMvid='mid')
        t=dict(schema='ao.coarse-matrix-trace.v1',assemblyMvid='mid',width=250,height=250,solvesStarted=40,errors=0,b06R10ControlRows={})
        return l,r,t
    def check(self,l,r,t):
        from inspect_b06_r10_controls import identity
        return identity(l,r,t,l['solver'])
    def test_coupled(self): self.check(*self.fixture())
    def test_legacy(self):
        l,r,t=self.fixture(); l['solver']=r['solver']='Legacy'; del l['b06R10ControlRows']; del t['b06R10ControlRows'];self.check(l,r,t)
    def test_missing_request(self):
        l,r,t=self.fixture();del l['b06R10ControlRows'];self.assertRaises(ValueError,self.check,l,r,t)
    def test_old_schema(self):
        l,r,t=self.fixture();t['b05ControlRows']={};self.assertRaises(ValueError,self.check,l,r,t)
    def test_abort(self):
        l,r,t=self.fixture();r['status']='aborted';self.assertRaises(ValueError,self.check,l,r,t)
    def test_conflicting_projection(self):
        l,r,t=self.fixture();l['b06Projection']=True;self.assertRaises(ValueError,self.check,l,r,t)
    def test_wrong_fixture(self):
        l,r,t=self.fixture();l['baseSaveSha256']='bad';self.assertRaises(ValueError,self.check,l,r,t)
    def test_missing_rows(self):
        l,r,t=self.fixture();del t['b06R10ControlRows'];self.assertRaises(ValueError,self.check,l,r,t)
    def test_mixed_mvid(self):
        l,r,t=self.fixture();t['assemblyMvid']='other';self.assertRaises(ValueError,self.check,l,r,t)

    def rows(self):
        n=250*250
        a=dict(scenario='R10',solve=1,stage='setup',airStamp=1,paPerUnit=12.,fPerQ=.101325,ambientPa=90000.,dt=.2,portIds=[1,2],portCells=[2578,2585],components=[0,0],order=[0,1],counts=[2],starts=[0],offsets=[0],open=[1,1],packedY=[.1,-.1,-.1,.1],f0=[0.,0.],workingFlow=[0.,0.],exactFlow=[0.,0.],skyTerminals=[],nozzlePumps=[])
        for k in ('mask','pressure','x','z','alpha','beta','pn','rhs','omega','roof','airComponent','enclosure'):
            a[k]=[0]*n
        for c in a['portCells']:
            a['mask'][c]=a['alpha'][c]=1
        b=copy.deepcopy(a);b.update(stage='recorded',recordedFlow=[0.,0.],recordedPressure=[0.,0.])
        return a,b
    def test_raw_pair(self):
        from inspect_b06_r10_controls import control_pair
        out=control_pair(*self.rows(),250,250,1)
        self.assertEqual(out['terminal']['active'],2)
        self.assertEqual(out['terminal']['unscaled']['maxPa'],0.)
    def test_stale_rows(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.rows();b['rhs'][2578]=1
        self.assertRaises(ValueError,control_pair,a,b,250,250,1)
    def test_stale_record(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.rows();b['recordedFlow']=[1.,0.]
        self.assertRaises(ValueError,control_pair,a,b,250,250,1)
    def test_wrong_setup_flow(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.rows();a['exactFlow']=[1.,0.]
        self.assertRaises(ValueError,control_pair,a,b,250,250,1)

    def nonzero_rows(self):
        a,b=self.rows()
        # Two open floor ports with an inertial intercept; no external source.
        for r in (a,b):
            r['f0']=[.02,-.02]
            r['exactFlow']=[.02,-.02]
            r['workingFlow']=[.02,-.02]
        b['recordedFlow']=[.02,-.02]
        return a,b
    def test_passive_inertial_intercept(self):
        from inspect_b06_r10_controls import control_pair
        r=control_pair(*self.nonzero_rows(),250,250,1)
        self.assertAlmostEqual(r['setupMaxQ'],.02/.101325)
        self.assertGreater(r['terminal']['reference']['control_error_max_pa'],0)
    def test_unbalanced_intercept(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.nonzero_rows()
        a['f0']=b['f0']=[.02,.02]
        self.assertRaisesRegex(ValueError,'balanced passive intercept',control_pair,a,b,250,250,1)
    def test_nonfinite_intercept(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.nonzero_rows();a['f0']=[float('inf'),float('-inf')]
        self.assertRaisesRegex(ValueError,'finite passive intercept',control_pair,a,b,250,250,1)
    def test_setup_omits_intercept(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.nonzero_rows();a['exactFlow']=[0.,0.]
        self.assertRaisesRegex(ValueError,'setup affine mismatch',control_pair,a,b,250,250,1)
    def test_intercept_changes_within_solve(self):
        from inspect_b06_r10_controls import control_pair
        a,b=self.nonzero_rows();b['f0']=[.03,-.03]
        self.assertRaisesRegex(ValueError,'operator or support changed',control_pair,a,b,250,250,1)
