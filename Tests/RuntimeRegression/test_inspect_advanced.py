import copy
import csv
import tempfile
import unittest
from pathlib import Path
from inspect_advanced import verify_scenario_rows, verify_trace


def example(scenario):
    sky=scenario.startswith('R11'); opened=scenario=='R11Open'; nozzle=scenario.startswith('R12'); excluded=opened or nozzle
    pump=[]
    if nozzle:
        outlet=scenario=='R12Outlet'; zero=scenario=='R12Zero'
        pump=[dict(inlet=514 if outlet else 506,outlet=507 if outlet else 514,
                   inletComponent=1 if outlet else 2,outletComponent=2 if outlet else 1,
                   requested=0 if zero else .02,rate=0 if zero else .01,
                   footprint=[] if outlet else [506,507],footprintComponents=[] if outlet else [2,2])]
    r=dict(solve=1,sweep=8,ports=[dict(x=7,z=5,open=True,airOpen=opened,airCells=100 if opened else 35,group=-1 if excluded else 0,airComponent=1 if opened else 2),dict(x=14,z=5,open=not sky,airOpen=True,group=-1)],skyPorts=int(sky),ductNodes=8,ductComponents=1,groups=[] if excluded else [{}],basisSkip='no_eligible_closed_duct_component' if excluded else None,Y=[[1,0],[0,0]],F0=[0,0],nozzleCount=int(nozzle),nozzles=pump,after=dict(projectedResidual=[0]))
    r['coarseOutcome']=dict(status='Skipped' if excluded else 'Accepted', reason='no_eligible_closed_duct_component' if excluded else None)
    final=dict(recorded=True,exactFlow=[0,0],recordedFlow=[0,0])
    end=dict(sweeps=8,regionResiduals={'A':dict(cells=35,nonfiniteCells=0,rms=.1,signedSum=0,maxAbsResidual=.2,meanAbsolutePressurePa=100000,relativeL2=.1)},nozzles=copy.deepcopy(pump),activeSkyPorts=int(sky),final=final)
    data=dict(width=100,corrections=[r],solveEnds=[end]); fixture=dict(originX=0,originZ=0); run=dict(measurementTarget=1,solver='CoupledCoarse',pressureIterations=8)
    evidence=dict(summary=dict(coarseOutcomes={'Accepted':int(not excluded),'AlreadyConverged':0,'Skipped':int(excluded),'Rejected':0,'Error':0}),samples=[dict(solve=1,corrections=[dict(sweep=8,**r['coarseOutcome'])])])
    return data,scenario,fixture,run,{'A':35},evidence


class AdvancedTests(unittest.TestCase):
    def test_expected_scenarios(self):
        for scenario in ('R10','R11Sky','R11Open','R12Inlet','R12Outlet','R12Zero'):
            with self.subTest(scenario=scenario): self.assertEqual(verify_trace(*example(scenario)),[])
    def test_bad_sky(self):
        a=example('R11Sky'); a[0]['corrections'][0]['Y'][1][0]=.1
        self.assertTrue(verify_trace(*a))
    def test_bad_basis(self):
        a=example('R11Open'); a[0]['corrections'][0]['ports'][0]['group']=0
        self.assertTrue(verify_trace(*a))
    def test_bad_footprint(self):
        a=example('R12Inlet'); a[0]['corrections'][0]['nozzles'][0]['footprintComponents'][0]=1
        self.assertTrue(verify_trace(*a))
    def test_zero_nozzle(self):
        a=example('R12Zero'); a[0]['solveEnds'][0]['nozzles'][0]['rate']=.01
        self.assertTrue(verify_trace(*a))
    def test_bad_skip(self):
        a=example('R12Outlet'); a[-1]['summary']['coarseOutcomes']['Skipped']=0
        self.assertTrue(verify_trace(*a))
    def test_bad_residual_and_recording(self):
        a=example('R10'); a[0]['solveEnds'][0]['regionResiduals']['A']['rms']=float('nan')
        self.assertTrue(verify_trace(*a))
        a=example('R10'); a[0]['solveEnds'][0]['final']['recordedFlow'][0]=.1
        self.assertTrue(verify_trace(*a))
    def rejection_example(self):
        a=example('R11Sky'); r=a[0]['corrections'][0]
        r['before']=dict(projectedResidual=[3.21e-10],portPressureUnits=[.1,.2],exactFlow=[0,0])
        r['after']=copy.deepcopy(r['before'])
        r['coarseOutcome']=dict(status='Rejected',reason='no_projected_residual_decrease')
        a[-1]['summary']['coarseOutcomes'].update(Accepted=0,Rejected=1)
        a[-1]['samples'][0]['corrections'][0]=dict(sweep=8,**r['coarseOutcome'])
        return a
    def test_noise_floor_rejection(self):
        self.assertEqual(verify_trace(*self.rejection_example()),[])
    def test_rejection_must_be_small_and_unchanged(self):
        a=self.rejection_example(); r=a[0]['corrections'][0]
        r['before']['projectedResidual']=r['after']['projectedResidual']=[1e-4]
        self.assertIn('unexpected coarse rejection',verify_trace(*a))
        a=self.rejection_example(); a[0]['corrections'][0]['after']['exactFlow'][0]=.01
        self.assertIn('unexpected coarse rejection',verify_trace(*a))
    def test_rejection_reason_and_evidence(self):
        a=self.rejection_example(); a[0]['corrections'][0]['coarseOutcome']['reason']='singular_or_nonfinite'
        self.assertIn('unexpected coarse rejection',verify_trace(*a))
        a=self.rejection_example(); a[-1]['summary']['coarseOutcomes'].update(Accepted=1,Rejected=0)
        self.assertIn('traced coarse outcomes differ from evidence summary',verify_trace(*a))
        a=self.rejection_example(); a[-1]['samples'][0]['corrections'][0]['status']='Accepted'
        self.assertIn('traced coarse outcome differs from retained sample',verify_trace(*a))
        a=self.rejection_example(); del a[0]['corrections'][0]['coarseOutcome']
        self.assertIn('missing or invalid traced coarse outcome',verify_trace(*a))
    def test_actual_inactive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); fields='cycle,gameTick,scenario,roomSealed,roomCells,openGrilles,skyPorts,activeSkyPorts,skyStandardFlow,ductNodes,ductComponents'.split(',')
            rows=[[0,10,'R09',1,35,0,0,0,0,8,1],[1,20,'R09',1,35,0,0,0,0,8,1]]
            def write():
                with (p/'scenario.csv').open('w',newline='') as f:
                    w=csv.writer(f); w.writerow(fields); w.writerows(rows)
            write(); self.assertEqual(verify_scenario_rows(p,'R09',{0:10,1:20}),[])
            rows[1][5]=1; write(); self.assertTrue(verify_scenario_rows(p,'R09',{0:10,1:20}))
