"""Manufactured evidence tests, not native runtime captures."""
import copy
import unittest
import numpy as np
from inspect_frozen_pressure import COLUMNS, expected_geometry, inspect as inspect_isolated
from inspect_frozen_coupled import inspect

class FrozenCoupledTests(unittest.TestCase):
    def setUp(self):
        self.launch=dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='Default',
            profile='Off',warmup=0,measure=1,frozenPressure=True,frozenCoupled=True,solver='CoupledCoarse',
            assemblyMvid='m',roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1)
        self.run=dict(schema='ao.regression-window.v1',status='completed',reason='target_reached',
            solver='CoupledCoarse',profile='Off',scenario='Default',warmupTarget=0,warmupCompleted=0,
            measurementTarget=1,measurementCompleted=1,assemblyMvid='m',mapId=1,startTick=6,endTick=12,
            pressureIterations=24,frozenPressure=True,frozenCoupled=True)
        self.fixture=dict(schema='ao.regression-fixture.v1',fixture='C',scenario='Default',originX=1,originZ=1,
            aCells=144,bCells=144,corridorCells=9,ductRoomCells=35)
        w=h=50
        groups,ports=expected_geometry(self.launch,self.fixture,w,h)
        ids=sorted(sum(groups.values(),[])); D=sorted((z+1)*w+x+1 for z in range(3,8) for x in range(3,10))
        def rows(cells, e, g, pn, rhs):
            members=set(cells); r=[]
            for i in cells:
                ws=[int(j in members) for j in (i-1,i+1,i-w,i+w)]
                r.append([i,1,1,.125,0,pn,rhs,pn,pn*8,*ws,sum(ws)+.125,e,g,len(cells),len(cells),0,21])
            return r
        ir=rows(ids,1,1,0,.25); dr=rows(D,2,2,1,.25)
        ia=copy.deepcopy(ir)
        for row in ia: row[7]=2
        self.iso=dict(schema='ao.frozen-pressure-isolated.v1',runId='run',assemblyMvid='m',mapId=1,
            width=w,height=h,startTick=6,exportTick=12,solves=1,sweeps=24,enabled=False,error=None,
            path='CoupledCoarseSor',dt=.25,acceleration=2,h=1,toSolver=.125,ambientPa=90000,
            referencePa=100000,ports=ports,columns=list(COLUMNS),physicalFaces=[r[9:13] for r in ir],
            before=ir,after=ia)
        Y=np.array([[.5,-.5],[-.5,.5]]); F0=np.array([.125,-.125])
        port_index=D.index(ports[0])
        snapshots=[]
        def snapshot(stage,sweep,ip,dp,outside,recorded=False):
            r=copy.deepcopy(dr)
            for row in r: row[7]=float(dp)
            P=[r[port_index][7],outside]; F=(F0+Y@P).tolist()
            return dict(stage=stage,sweep=sweep,isolated=copy.deepcopy(ip),duct=r,ports=ports.copy(),
                Y=Y.tolist(),F0=F0.tolist(),paPerUnit=8.,fPerQ=.5,portPressure=P,
                exactFlow=F,workingFlow=F.copy(),recorded=recorded,
                recordedFlow=F.copy() if recorded else [0.,0.],
                recordedPressure=P.copy() if recorded else [0.,0.])
        snapshots.append(snapshot('initial',0,ir,1.,0.))
        C=35*.125+.5
        for sweep,dp,outside in [(8,1.,0.),(16,2.,.5),(24,4.,1.)]:
            before=snapshot('before',sweep,ia,dp,outside)
            residual=35*(.25+.125-.125*dp)-before['exactFlow'][0]
            before.update(groups=[dict(component=2,cells=D.copy())],coarseMatrix=[[C]],projectedResidual=[residual])
            shift=residual/C
            new=float(np.float32(dp+shift))
            after=snapshot('after',sweep,ia,new,outside)
            after.update(status='Accepted',reason=None,residualBefore=abs(residual),
                         residualAfter=abs(35*(.25+.125-.125*new)-after['exactFlow'][0]),
                         relaxation=1.,maxShiftPa=abs(shift)*8)
            snapshots.extend([before,after])
        final=copy.deepcopy(snapshots[-1]); final.update(stage='final',recorded=True,
            recordedFlow=final['exactFlow'].copy(),recordedPressure=final['portPressure'].copy())
        snapshots.append(final)
        self.data=dict(schema='ao.frozen-pressure-coupled-restricted.v1',runId='run',assemblyMvid='m',mapId=1,
            width=w,height=h,startTick=6,exportTick=12,enabled=False,error=None,path='CoupledCoarseSor',
            sweeps=24,ductPhysicalFaces=[r[9:13] for r in dr],snapshots=snapshots)
    def check(self):
        inspect_isolated(self.iso,self.launch,self.run,self.fixture,'run')
        return inspect(self.data,self.iso,self.launch,self.run,self.fixture,'run')
    def test_valid(self):
        r=self.check()
        self.assertEqual(r['snapshots'],8)
        self.assertEqual(r['ductCells'],35)
        self.assertTrue(all(x['ductEnergyChange']<0 for x in r['corrections']))
    def test_missing_stage(self):
        del self.data['snapshots'][2]; self.assertRaises(ValueError,self.check)
    def test_wrong_basis(self):
        self.data['snapshots'][1]['groups'][0]['cells'][0]=self.iso['before'][0][0]
        self.assertRaises(ValueError,self.check)
    def test_wrong_coarse_matrix(self):
        self.data['snapshots'][1]['coarseMatrix'][0][0]+=1
        self.assertRaises(ValueError,self.check)
    def test_wrong_projected_residual(self):
        self.data['snapshots'][1]['projectedResidual'][0]+=1
        self.assertRaises(ValueError,self.check)
    def test_isolated_write(self):
        self.data['snapshots'][2]['isolated'][0][7]=3
        self.assertRaises(ValueError,self.check)
    def test_outside_port_write(self):
        s=self.data['snapshots'][2];s['portPressure'][1]=1.
        s['exactFlow']=(np.asarray(s['F0'])+np.asarray(s['Y'])@s['portPressure']).tolist()
        self.assertRaises(ValueError,self.check)
    def test_changed_operator(self):
        self.data['snapshots'][2]['duct'][0][6]=.5
        self.assertRaises(ValueError,self.check)
    def test_changed_y(self):
        self.data['snapshots'][2]['Y'][0][0]+=1
        self.assertRaises(ValueError,self.check)
    def test_nonfinite(self):
        self.data['snapshots'][1]['exactFlow'][0]=float('nan')
        self.assertRaises(ValueError,self.check)
    def test_flow_gap(self):
        self.data['snapshots'][-1]['recordedFlow'][0]+=1e-6
        self.assertRaises(ValueError,self.check)
    def test_crossing_physical(self):
        self.data['ductPhysicalFaces'][0][0]=1
        self.assertRaises(ValueError,self.check)
    def test_bad_shift(self):
        self.data['snapshots'][2]['duct'][0][7]=2.
        self.assertRaises(ValueError,self.check)
    def test_failed_outcome(self):
        self.data['snapshots'][2]['status']='Rejected'
        self.assertRaises(ValueError,self.check)
    def test_missing_request(self):
        self.launch['frozenCoupled']=False
        self.assertRaises(ValueError,self.check)
    def test_wrong_identity(self):
        self.data['assemblyMvid']='other'
        self.assertRaises(ValueError,self.check)
    def test_bad_final_pressure(self):
        self.data['snapshots'][-1]['duct'][0][7]=9.
        self.assertRaises(ValueError,self.check)
    def test_capture_error(self):
        self.data['error']='overflow'
        self.assertRaises(ValueError,self.check)

if __name__=='__main__': unittest.main()
