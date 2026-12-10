import copy
import unittest
import importlib.util
from test_inspect_affine_epoch import sample

@unittest.skipUnless(importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy'), 'offline reference dependencies unavailable')
class ProjectionRows(unittest.TestCase):
    def fixture(self):
        # Five-by-five passive fixture, two connected interior ports. Synthetic
        # equation only, not a native low-pressure run. Build receipts from
        # the existing helper on 3x3 then pad/recompute using its algorithm.
        from inspect_affine_epoch import SCHEDULE,FIELDS,digest
        n=25; a={k:[0.]*n for k in FIELDS};a['x'][6]=1.; a['rhs'][6]=1.;a['baseRhs'][6]=1.
        before=copy.deepcopy(a);a['x'][6]=.5
        audits=[];updates=[];frames=[];epoch=1
        for sweep in range(1,25):
            frames.append(dict(sweep=sweep,epoch=epoch))
            if sweep not in SCHEDULE: continue
            old=before if sweep==4 else a
            audits.append(dict(sweep=sweep,**{k:dict(beforeSha256=digest(old[k]),afterSha256=digest(a[k]),delta=[[i,x,y] for i,(x,y) in enumerate(zip(old[k],a[k])) if x!=y]) for k in FIELDS}))
            updates.append([sweep,epoch,2]);epoch=2
        # Diagonal alpha=1; actual atmospheric coupling .5 and duct .5.
        pressure=[0.]*n;pressure[6]=2/3;pressure[7]=1/3
        import struct
        pressure=[struct.unpack('<f',struct.pack('<f',v))[0] for v in pressure]
        flow=(pressure[6]-pressure[7])*.5
        a.pop('baseRhs')
        return dict(**a,width=5,height=5,mask=[1.]*n,alpha=[1.]*n,pn=[0.]*n,pressure=pressure,
            portCells=[6,7],counts=[2],order=[0,1],starts=[0],offsets=[0],open=[1,1],packedY=[.5,-.5,-.5,.5],f0=[0,0],
            exactFlow=[flow,-flow],recordedFlow=[flow,-flow],recordedPressure=[pressure[6],pressure[7]],paPerUnit=12.,fPerQ=.1,
            protocol='b06-v1-projection',arm='Default',solve=1,generation=1,ambientPa=2000,sweeps=24,coarse=True,
            epochAudit=audits,epochChangeMask=[1,0,0,0,0,0],updates=updates,frames=frames,finalEpoch=2)
    def test_row_witness(self):
        from audit_b06_projection import audit_projection, row_math
        r=self.fixture();self.assertLess(row_math(r)['unscaled']['maxPa'],1e-6)
        with self.assertRaisesRegex(ValueError,'projection fixture grid/ports'):audit_projection(r)
    def test_wrong_protocol(self):
        from audit_b06_projection import audit_projection
        r=self.fixture();r['protocol']='b05-v3-source'
        with self.assertRaises(ValueError):audit_projection(r)
    def test_stale_flow(self):
        from audit_b06_projection import row_math
        r=self.fixture();r['recordedFlow']=[0.,0.]
        with self.assertRaises(ValueError):row_math(r)
    def test_bad_mask(self):
        from audit_b06_projection import audit_projection
        r=self.fixture();r['epochChangeMask'][0]=2
        with self.assertRaises(ValueError):audit_projection(r)
    def test_fixed_pressure(self):
        from audit_b06_projection import row_math
        r=self.fixture();r['pressure'][0]=1.
        with self.assertRaises(ValueError):row_math(r)
    def test_bad_port(self):
        from audit_b06_projection import row_math
        r=self.fixture();r['portCells']=[6,6]
        with self.assertRaises(ValueError):row_math(r)
    def test_changed_rhs_not_coefficient(self):
        from audit_b06_projection import audit_projection
        r=sample({4:[('rhs',4,.25),('baseRhs',4,.25)]});r.update(protocol='b06-v1-projection',arm='Default',solve=1,generation=1,ambientPa=2000,sweeps=24,coarse=True,f0=[0,0]);r.pop('baseRhs')
        with self.assertRaisesRegex(ValueError,'no actual atmospheric'):audit_projection(r)
    def test_reversed_port_order(self):
        from audit_b06_projection import row_math
        r=self.fixture();r['order']=[1,0];self.assertLess(row_math(r)['unscaled']['maxPa'],1e-6)
