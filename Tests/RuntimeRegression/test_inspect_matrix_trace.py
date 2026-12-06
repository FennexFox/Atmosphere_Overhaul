import copy
import unittest
from inspect_matrix_trace import inspect, verify_vent_records


def trace():
    def state(p, residual):
        f = 2*(p[0]-p[1])
        return dict(portPressureUnits=p, exactFlow=[f,-f], workingFlow=[f,-f], recorded=False,
                    recordedFlow=[0,0], recordedPressureUnits=[0,0], projectedResidual=[residual], groupMeanPressureUnits=[p[0]])
    before, after = state([1,0], 1), state([-2,0], -2)
    r = dict(solve=1,sweep=8,kind='legacy_enclosure',paPerUnit=12,fPerQ=.1,ambientPa=101325,dt=.2,
             ports=[dict(group=0,enclosure=1,portDiagonal=1),dict(group=-1,enclosure=0,portDiagonal=1)],
             groups=[dict(cells=31)],Y=[[2,-2],[-2,2]],F0=[0,0],ZtAZ=[[1]],ZtSYSZ=[[2]],C=[[3]],
             before=before,after=after,legacyEnclosures=[dict(id=1,weight=1,residual=-3,shiftUnits=-3)],
             portAggregateShiftUnits=[0,0],stageRecordedFlow=[2,-2])
    return dict(schema='ao.coarse-matrix-trace.v1',assemblyMvid='test',errors=0,solvesStarted=1,maxSolves=40,maxCorrections=120,
                solveEnds=[dict(solve=1,sweeps=8,path='PackedSor',final=after)],corrections=[r])


class Tests(unittest.TestCase):
    def test_legacy(self):
        row=inspect(trace(),'Legacy','test',1)[0]
        self.assertEqual(row['flow_gain'],2)
        self.assertEqual(row['aggregate_residual'],3)
        self.assertEqual(row['enclosure_ratios'],[(1,2)])
        if row['enclosure_spectral_radius'] is not None:
            self.assertAlmostEqual(row['enclosure_spectral_radius'],2)

    def test_coupled(self):
        t=trace(); t['solveEnds'][0]['path']='CoupledCoarseSor'; t['corrections'][0]['kind']='coupled_coarse'
        self.assertEqual(len(inspect(t,'CoupledCoarse')),1)

    def test_reject_bad_matrix(self):
        for key in ('ZtSYSZ','C'):
            t=trace(); t['corrections'][0][key][0][0]+=1
            with self.assertRaises(ValueError): inspect(t)

    def test_reject_bad_state(self):
        for key,value in [('exactFlow',[3,-2]),('portPressureUnits',[None,0])]:
            t=trace(); t['corrections'][0]['before'][key]=value
            with self.assertRaises(ValueError): inspect(t)

    def test_reject_bad_session(self):
        for key,value in [('errors',1),('solvesStarted',2),('corrections',[])]:
            t=trace(); t[key]=value
            with self.assertRaises(ValueError): inspect(t)
        with self.assertRaises(ValueError): inspect(trace(),'CoupledCoarse')
        with self.assertRaises(ValueError): inspect(trace(),'Legacy','wrong')
        with self.assertRaises(ValueError): inspect(trace(),expected_solves=20)

    def test_reject_bad_legacy_shift(self):
        t=trace(); t['corrections'][0]['legacyEnclosures'][0]['shiftUnits']=1
        with self.assertRaises(ValueError): inspect(t)

    def test_vent_topology(self):
        t=trace(); p=t['corrections'][0]['ports'][0]
        p.update(x=11,z=30,airCells=31,enclosureCells=31,airOpen=False)
        t["corrections"][0]["ports"][1].update(x=20,z=10)
        f=dict(originX=4,originZ=5)
        self.assertEqual(verify_vent_records(t,f,{0:1,1:1}),[])
        self.assertTrue(verify_vent_records(t,f,{0:0,1:0}))
        self.assertTrue(verify_vent_records(t,f,{0:1,1:1,2:1}))
        p['enclosureCells']=15
        self.assertTrue(verify_vent_records(t,f,{0:1,1:1}))

    def test_zero_group(self):
        t=trace(); r=t['corrections'][0]; r['groups']=[]; r['ports'][0]['group']=-1
        self.assertIsNone(inspect(t)[0]['residual_before'])


if __name__=='__main__': unittest.main()
