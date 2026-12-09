import unittest
import importlib.util
from inspect_b05_candidate import check_frames, check_sky, check_zero, check_source_rows, rate_law, f32

def frames(n=1):
    fs=[]
    for i in range(1,25):
        f=dict(sweep=i,epoch=1,coarse=bool(n and i in (8,16,24)),maxPa=300,maxQ=2,residualGuard=False,blockEnergyUpper=-1)
        if f['coarse']: f.update(jointRows=n,coarseEnergyUpper=-1)
        fs.append(f)
    return dict(coarse=bool(n),updates=[[i,1,1] for i in (4,8,12,16,20,23)],frames=fs,finalEpoch=1,initialResidual=[1,1,1],finalResidual=[0,0,0])
class Candidate(unittest.TestCase):
    def test_normal_and_no_coarse(self):
        self.assertEqual(check_frames(frames(),1),1);self.assertEqual(check_frames(frames(0),0),1)
    def test_changed_epoch(self):
        s=frames();s['updates']=[[i,1 if i==4 else 2,2] for i in (4,8,12,16,20,23)]
        for f in s['frames'][4:]:f['epoch']=2
        s['finalEpoch']=2;self.assertEqual(check_frames(s,1),2)
        s['frames'][4]['epoch']=1
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_coarse_skip(self):
        s=frames();f=s['frames'][7];f.update(coarseSkippedEnergyUpper=1,coarseUnchanged=True,coarseEnergyUpper=None)
        self.assertEqual(check_frames(s,1),1);f['coarseUnchanged']=False
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_extended_block_store_floor(self):
        s=frames(); s['blockCells']=[6,7]; f=s['frames'][0]
        f.update(blockEnergyUpper=0,blockSkippedEnergyUpper=1e-15,blockSkipResidualBefore=1e-8,
                 blockSkipResidualTrial=2e-8,blockSkipResidualFloor=1e-7,blockUnchanged=True)
        self.assertEqual(check_frames(s,1),1)
        f['blockSkipResidualBefore']=2e-7
        with self.assertRaises(ValueError):check_frames(s,1)
        f['blockSkipResidualBefore']=1e-8;f['blockUnchanged']=False
        with self.assertRaises(ValueError):check_frames(s,1)
        f['blockUnchanged']=True;del s['blockCells']
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_port_store_floor_discard_scope(self):
        s=frames(); s.update(portStoreFloorDiscard=True,arm='FanLong',protocol='b06-vent-v3-fan-long')
        f=s['frames'][0]; f.update(blockEnergyUpper=0,blockSkippedEnergyUpper=1e-15,blockSkipResidualBefore=1e-8,
                 blockSkipResidualTrial=2e-8,blockSkipResidualFloor=1e-7,blockUnchanged=True)
        self.assertEqual(check_frames(s,1),1)
        for key,bad in [('portStoreFloorDiscard',False),('arm','Closed'),('protocol','b06-vent-v1'),('blockCells',[6,7])]:
            old=s.get(key);s[key]=bad
            with self.assertRaises(ValueError):check_frames(s,1)
            if old is None:del s[key]
            else:s[key]=old
        f['blockSkipResidualTrial']=2e-7
        with self.assertRaises(ValueError):check_frames(s,1)
        f['blockSkipResidualTrial']=2e-8;f['blockEnergyUpper']=1e-15
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_hard_cap(self):
        s=frames();s['frames'][0]['maxQ']=20.01
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_sky(self):
        s=dict(skyGrille=1,skyActive=True,skyKey=0,open=[1,0],skyId=10);q=dict(skyGrille=1,skyId=10,skyQ=[-1],grilleQ=[1,0]);t=dict(skyStandardFlow='-1',activeSkyPorts='1')
        check_sky(s,q,t);q['skyQ']=[1]
        with self.assertRaises(ValueError):check_sky(s,q,t)
    def test_zero_rate_and_footprint(self):
        p=dict(inlet=42,outlet=58,requested=0,rate=0,sweptPerPa=0,head=100,
               pinInlet=False,pinOutlet=False,pinInletPressure=0,pinOutletPressure=0,
               footprint=list(range(36,49)),weights=[1/13]*13)
        s=dict(open=[1,1],width=20,height=20,nozzlePumps=[p],nozzlePaPerUnit=12,paPerUnit=12,nozzleAmbientPa=90000,ambientPa=90000)
        q=dict(skyQ=[]); row=dict(activeSkyPorts='0',skyPorts='0',skyStandardFlow='0')
        self.assertIs(check_zero(s,q,row,43,58),p)
        for key,value in [('rate',.01),('requested',.02),('pinInlet',True),('footprint',[42]*13),('weights',[0.01]*13)]:
            original=p[key]; p[key]=value
            with self.assertRaises(ValueError): check_zero(s,q,row,43,58)
            p[key]=original
        q['skyQ']=[0]
        with self.assertRaises(ValueError):check_zero(s,q,row,43,58)
    def test_positive_source_rows(self):
        p=dict(inlet=6,outlet=7,requested=f32(.02),rate=f32(.01),head=100,footprint=[],weights=[])
        s=dict(width=4,height=4,baseRhs=[0.]*16,rhs=[0.]*16,pressure=[0.]*16,nozzleLoadedInlet=0.,nozzleLoadedOutlet=0.)
        s['rhs'][6]=-p['rate'];s['rhs'][7]=p['rate'];check_source_rows(s,p)
        self.assertEqual(rate_law(p,0.,50.),p['rate'])
        s['rhs'][6]=0.
        with self.assertRaises(ValueError):check_source_rows(s,p)
    def test_active_outlet(self):
        p=dict(inlet=58,outlet=43,requested=f32(.02),rate=f32(.02),head=100,sweptPerPa=0,
               pinInlet=False,pinOutlet=False,pinInletPressure=0,pinOutletPressure=0,footprint=[],weights=[])
        # Fixture ports share a row.
        p['inlet']=49
        s=dict(open=[1,1],width=20,height=20,nozzlePumps=[p],nozzlePaPerUnit=12,paPerUnit=12,nozzleAmbientPa=90000,ambientPa=90000,
               nozzleRateUpdates=[p['rate']]*7,nozzleTerminalLaw=p['rate'],nozzleLoadedInlet=1.,nozzleLoadedOutlet=0.,legacyDiagnosticNozzleExcluded=True)
        q=dict(skyQ=[]); row=dict(activeSkyPorts='0',skyPorts='0',skyStandardFlow='0')
        self.assertIs(check_zero(s,q,row,43,49,'R12Outlet'),p)
        s['nozzleTerminalLaw']=0.
        with self.assertRaises(ValueError):check_zero(s,q,row,43,49,'R12Outlet')
    @unittest.skipUnless(importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy'), 'offline sparse reference dependencies unavailable')
    def test_positive_reference_full_grid_indices(self):
        # Active compact sparse vectors have nine elements but global cell indices
        # extend to 18. Keep the original full-grid pressure for residual reporting.
        from audit_b04d_reference import reference
        n=25; q=.02/(1+.0004); rhs=[0.]*n; pressure=[0.]*n
        rhs[6]=-q; rhs[7]=q; pressure[6]=-q; pressure[7]=q
        row=dict(mask=[1.]*n,x=[0.]*n,z=[0.]*n,alpha=[1.]*n,beta=[0.]*n,pn=[0.]*n,rhs=rhs,
                 baseRhs=[0.]*n,pressure=pressure,portCells=[6,7],open=[1,1],counts=[2],order=[0,1],starts=[0],offsets=[0],packedY=[0.]*4,f0=[0.,0.],exactFlow=[0.,0.],paPerUnit=1.,fPerQ=1.,
                 nozzlePumps=[dict(pinInlet=False,pinOutlet=False,sweptPerPa=0.,inlet=6,outlet=7,footprint=[],weights=[],requested=.02,head=100.,rate=q)])
        result=reference(row,row,5,5)
        self.assertAlmostEqual(result['refRate'],q,places=10)
        self.assertLess(result['control_error_max_pa'],1e-8)
        self.assertLess(result['initial_res_rms_pa'],1e-8)
    def test_real_jet_represented_scales(self):
        from inspect_b05_candidate import check_jet_scales
        s=dict(dt=f32(.2),paPerUnit=12.,nozzlePaPerUnit=f32(12.000000953674316),ambientPa=90883.6484375,nozzleAmbientPa=90883.6484375)
        check_jet_scales(s,2.)
        s['nozzlePaPerUnit']=12.
        with self.assertRaises(ValueError): check_jet_scales(s,2.)
        s['nozzlePaPerUnit']=f32(12.000000953674316)
        with self.assertRaises(ValueError): check_jet_scales(s,3.)
    def test_real_jet_source_overlap_and_availability(self):
        from inspect_b05_candidate import check_jet_source_rows, jet_law
        ps=[dict(inlet=6,outlet=j,footprint=[6,7],weights=[.5,.5],rate=.125,requested=.5,head=1.,sweptPerPa=.25) for j in (8,11)]
        s=dict(width=5,height=5,baseRhs=[0.]*25,rhs=[0.]*25,pressure=[0.]*25,jetLoadedInlet=0.,jetLoadedOutlets=[0.,0.])
        s['rhs'][6]=s['rhs'][7]=-.125;s['rhs'][8]=s['rhs'][11]=.125
        check_jet_source_rows(s,ps)
        self.assertEqual(jet_law(ps[0],0.,0.,.5,1.),.125)
        self.assertEqual(jet_law(ps[0],-1.,0.,.5,1.),0.)
        s['rhs'][6]=-.0625
        with self.assertRaises(ValueError):check_jet_source_rows(s,ps)
    @unittest.skipUnless(importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy'), 'offline sparse reference dependencies unavailable')
    def test_real_jet_reference_shared_inlet(self):
        from audit_b04d_reference import reference
        # B=I. Both pumps use the same inlet; p_in=-2q, p_out=q.
        # first cap inactive: q=.2/(1+.2*3)=.125; second availability cap
        # active: q=.1*(1-q1-q2), hence q1,q2 coupled but unequal.
        n=25; ps=[dict(pinInlet=False,pinOutlet=False,sweptPerPa=s,inlet=6,outlet=j,footprint=[6],weights=[1.],requested=.2,head=1.,rate=0.) for j,s in [(7,10.),(8,.1)]]
        # q1=.2*(1-2*q1-q2), q2=.1*(1-q1-q2).
        q1=(.2-.2*.1/1.1)/(1.4-.2*.1/1.1);q2=.1*(1-q1)/1.1
        rhs=[0.]*n;rhs[6]=-q1-q2;rhs[7]=q1;rhs[8]=q2
        ps[0]['rate']=q1;ps[1]['rate']=q2
        row=dict(protocol='b05-v4-jet',mask=[1.]*n,x=[0.]*n,z=[0.]*n,alpha=[1.]*n,beta=[0.]*n,pn=[0.]*n,rhs=rhs,baseRhs=[0.]*n,pressure=rhs,portCells=[6,7],open=[1,1],counts=[2],order=[0,1],starts=[0],offsets=[0],packedY=[0.]*4,f0=[0.,0.],exactFlow=[0.,0.],paPerUnit=1.,fPerQ=1.,nozzleAmbientPa=1.,nozzlePaPerUnit=1.,nozzlePumps=ps)
        out=reference(row,row,5,5)
        self.assertAlmostEqual(out['refRates'][0],q1,places=10);self.assertAlmostEqual(out['refRates'][1],q2,places=10)
        self.assertLess(out['rateError'],1e-10);self.assertLess(out['control_error_max_pa'],1e-8)
if __name__=='__main__':unittest.main()
