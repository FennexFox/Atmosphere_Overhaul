import copy
import unittest
from inspect_frozen_pressure import COLUMNS, expected_geometry, inspect


class FrozenReferenceTests(unittest.TestCase):
    def setUp(self):
        self.launch = dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='Default',
                           profile='Off',warmup=0,measure=1,frozenPressure=True,solver='CoupledCoarse',
                           assemblyMvid='m',roomWidth=3,roomHeight=3,corridorLength=1,corridorWidth=1)
        self.run = dict(schema='ao.regression-window.v1',status='completed',reason='target_reached',
                        solver='CoupledCoarse',profile='Off',scenario='Default',warmupTarget=0,warmupCompleted=0,
                        measurementTarget=1,measurementCompleted=1,assemblyMvid='m',mapId=1,startTick=6,endTick=12,
                        pressureIterations=24,frozenPressure=True)
        self.fixture = dict(schema='ao.regression-fixture.v1',fixture='C',scenario='Default',originX=1,originZ=1,
                            aCells=9,bCells=9,corridorCells=1)
        groups,ports=expected_geometry(self.launch,self.fixture,24,24)
        ids=sorted(sum(groups.values(),[])); bycell={i:k for k,cs in enumerate(groups.values(),1) for i in cs}
        rows=[]
        for i in ids:
            ws=[int(j in bycell) for j in (i-1,i+1,i-24,i+24)]
            group=bycell[i]; n=len(groups[list(groups)[group-1]])
            rows.append([i,1,1,.125,0,0,.25,0,0,*ws,sum(ws)+.125,1,group,len(ids),n,0,21])
        after=copy.deepcopy(rows)
        for row in after: row[7]=2
        self.data=dict(schema='ao.frozen-pressure-isolated.v1',runId='run',assemblyMvid='m',mapId=1,
                       width=24,height=24,startTick=6,exportTick=12,solves=1,sweeps=24,enabled=False,error=None,
                       path='CoupledCoarseSor',dt=.25,acceleration=2,h=1,toSolver=.125,ambientPa=90000,
                       referencePa=100000,ports=ports,columns=list(COLUMNS),physicalFaces=[r[9:13] for r in rows],before=rows,after=after)

    def check(self): return inspect(self.data,self.launch,self.run,self.fixture,'run')
    def test_reference(self):
        r=self.check(); self.assertEqual(r['cells'],19); self.assertEqual(r['aggregates'],3)
        self.assertLess(r['after']['maxAbs'],1e-12); self.assertGreater(r['before']['energyError'],r['after']['energyError'])
    def test_duplicate_cell(self):
        self.data['before'][1][0]=self.data['before'][0][0]; self.assertRaises(ValueError,self.check)
    def test_nonfinite(self):
        self.data['after'][0][7]=float('nan'); self.assertRaises(ValueError,self.check)
    def test_changed_operator(self):
        self.data['after'][0][6]=.5; self.assertRaises(ValueError,self.check)
    def test_crossing_face(self):
        for stage in ('before','after'):
            self.data[stage][0][9]=1; self.data[stage][0][13]+=1
        self.assertRaises(ValueError,self.check)
    def test_crossing_physical_face(self):
        self.data['physicalFaces'][0][0]=1; self.assertRaises(ValueError,self.check)
    def test_asymmetric_face(self):
        for stage in ('before','after'):
            self.data[stage][0][10]=.5; self.data[stage][0][13]-=.5
        self.assertRaises(ValueError,self.check)
    def test_bad_diag(self):
        for stage in ('before','after'): self.data[stage][0][13]+=1
        self.assertRaises(ValueError,self.check)
    def test_partial_aggregate(self):
        for stage in ('before','after'): self.data[stage][0][17]+=1
        self.assertRaises(ValueError,self.check)
    def test_wrong_port(self):
        self.data['ports'][0]=self.data['before'][0][0]; self.assertRaises(ValueError,self.check)
    def test_missing_capture(self):
        self.data['after']=None; self.assertRaises(ValueError,self.check)
    def test_capture_error(self):
        self.data['error']='overflow'; self.assertRaises(ValueError,self.check)
    def test_wrong_mvid(self):
        self.data['assemblyMvid']='other'; self.assertRaises(ValueError,self.check)
    def test_wrong_initial_iterate(self):
        self.data['before'][0][7]=1; self.assertRaises(ValueError,self.check)
    def test_wrong_conversion(self):
        for stage in ('before','after'): self.data[stage][0][8]=1
        self.assertRaises(ValueError,self.check)
    def test_wrong_dispatch(self):
        self.data['path']='PackedSor'; self.assertRaises(ValueError,self.check)
    def test_wrong_request(self):
        self.launch['frozenPressure']=False; self.assertRaises(ValueError,self.check)


if __name__=='__main__': unittest.main()
