"""Tests of expanded scope and unchanged roundoff gates."""
import copy
import unittest
from inspect_multi_regression import request, expected_groups, verify_partition
from test_audit_multi_roundoff import session
from check_diagnostics import validate


def manifests(name='C', scenario='Default', n=40, trace=True, sweeps=24):
    launch=dict(schema='ao.regression-launch.v1',operation='run',
                fixtureBaseSource='prepared',loadMethod='ExplicitGameDataSaveLoader',
                multiAggregate=True,atmosphericCorrection=True,solver='CoupledCoarse',
                profile='Off',warmup=0,fixture=name,scenario=scenario,measure=n,
                geometryVersion=4 if name=='B' else 1,matrixTrace=trace,
                assemblyMvid='test',ventSchedule='0:0,10:1,30:0',
                doorSchedule='0:0,15:1,25:0')
    run=dict(multiAggregate=True,atmosphericCorrection=True,solver='CoupledCoarse',
             profile='Off',warmupTarget=0,warmupCompleted=0,status='completed',
             reason='target_reached',scenario=scenario,assemblyMvid='test',
             measurementTarget=n,measurementCompleted=n,pressureIterations=sweeps,
             jacobiConfigured=sweeps==23)
    if sweeps!=24:
        launch['jacobiSweeps']=sweeps
    fixture=dict(fixture=name,scenario=scenario,geometryVersion=launch['geometryVersion'],
                 originX=10,originZ=10)
    return launch,run,fixture


def record(cycle=11):
    launch,run,fixture=manifests('B')
    w=100
    groups=[]
    ox,oz=fixture['originX'],fixture['originZ']
    cell=lambda x,z:(oz+z)*w+ox+x
    room=cell(7,25)
    bath=cell(3,25)
    vent=cell(6,25)
    sets=expected_groups(fixture,launch,w,cycle)
    opened=any(vent in s for s in sets)
    for i,cells in enumerate(sorted(sets,key=lambda s:min(s))):
        ids=sorted(cells)
        low=bool({room,bath,vent}&cells)
        comp=3 if low else 1 if cell(7,5) in cells else 2
        groups.append(dict(component=comp,aggregate=i+1 if opened and low else 0,
                           basisIndex=i,cellIds=ids,cells=len(ids),anchorCell=ids[0]))
    ports=[]
    for c in (cell(7,5),cell(16,5),cell(7,15),room):
        i=next((i for i,g in enumerate(groups) if c in g['cellIds']),-1)
        comp=groups[i]['component'] if i>=0 else 4
        ports.append(dict(x=c%w,z=c//w,group=i,airOpen=i<0,airComponent=comp,
                          airCells=sum(g['cells'] for g in groups if g['component']==comp)))
    return dict(solve=cycle,groups=groups,ports=ports,basisSkip=None,nozzleCount=0),launch,fixture,w


class ExpandedMultiTests(unittest.TestCase):
    def test_nominal_requests(self):
        for name in ('A','B','C'):
            with self.subTest(name=name):
                self.assertEqual(request(*manifests(name)), 'full')

    def test_jacobi23(self):
        self.assertEqual(request(*manifests('B',sweeps=23)),'full')

    def test_disallowed_jacobi(self):
        with self.assertRaises(ValueError): request(*manifests('B',sweeps=31))

    def test_jacobi23_requires_default_full_trace(self):
        for scenario, n, trace in [('R09', 40, False), ('R10', 40, True),
                                   ('R11Sky', 40, True), ('R12Zero', 40, True),
                                   ('Default', 500, False)]:
            with self.subTest(scenario=scenario, n=n, trace=trace), self.assertRaises(ValueError):
                request(*manifests('C', scenario, n, trace, 23))

    def test_full_trace_measurement_boundaries(self):
        for n in (1, 40):
            self.assertEqual(request(*manifests(n=n)), 'full')
        for n in (0, 41, True):
            with self.subTest(n=n), self.assertRaises(ValueError):
                request(*manifests(n=n))

    def test_long_measurement_boundaries(self):
        for n in (41, 500):
            self.assertEqual(request(*manifests(n=n, trace=False)), 'long')
        for n in (40, 501):
            with self.subTest(n=n), self.assertRaises(ValueError):
                request(*manifests(n=n, trace=False))

    def test_manifest_identity_mismatch(self):
        for field, value in [('assemblyMvid', 'different'), ('measurementCompleted', 39),
                             ('pressureIterations', 23), ('jacobiConfigured', True),
                             ('warmupCompleted', 1), ('scenario', 'R10')]:
            l,r,f=manifests(); r[field]=value
            with self.subTest(field=field), self.assertRaises(ValueError):
                request(l,r,f)

    def test_r09(self):
        self.assertEqual(request(*manifests('C','R09',trace=False)),'inactive')
        with self.assertRaises(ValueError):request(*manifests('C','R09'))

    def test_long_c_only(self):
        self.assertEqual(request(*manifests('C',n=500,trace=False)),'long')
        for name,n,trace in [('C',501,False),('B',500,False),('C',500,True),('C',40,False)]:
            with self.subTest(name=name,n=n,trace=trace),self.assertRaises(ValueError):
                request(*manifests(name,n=n,trace=trace))

    def test_mismatched_flag(self):
        l,r,f=manifests();r['multiAggregate']=False
        with self.assertRaises(ValueError):request(l,r,f)

    def test_incompatible_probe(self):
        l,r,f=manifests();l['stiffnessDivisor']=128
        with self.assertRaises(ValueError):request(l,r,f)

    def test_advanced_c_only(self):
        for s in ('R10','R11Sky','R11Open','R12Inlet','R12Outlet','R12Zero'):
            self.assertEqual(request(*manifests('C',s)),'full')
            with self.assertRaises(ValueError):request(*manifests('B',s))

    def test_dynamic_partition(self):
        for cycle, count in [(10,3),(11,5),(16,4),(26,5),(31,3)]:
            r,l,f,w=record(cycle)
            self.assertEqual(len(r['groups']),count)
            verify_partition(r,f,l,w)

    def test_missing_basis(self):
        r,l,f,w=record();r['groups'].pop()
        with self.assertRaises(ValueError):verify_partition(r,f,l,w)

    def test_merged_disconnected_component(self):
        r,l,f,w=record()
        r['groups'][0]['component']=r['groups'][-1]['component']
        with self.assertRaises(ValueError):verify_partition(r,f,l,w)

    def test_wrong_port_component(self):
        r,l,f,w=record();r['ports'][-1]['airCells']-=1
        with self.assertRaises(ValueError):verify_partition(r,f,l,w)

    def test_excluded_unchanged(self):
        l,_,f=manifests('C','R12Zero')
        r=dict(solve=1,groups=[],basisSkip='no_eligible_closed_duct_component',
               coarseOutcome=dict(status='Skipped',reason='no_eligible_closed_duct_component'),
               basisRowsBefore=[],basisRowsAfter=[],ports=[dict(group=-1)],
               before=dict(workingFlow=[1]),after=dict(workingFlow=[1]))
        verify_partition(r,f,l,100)
        r['after']['workingFlow']=[2]
        with self.assertRaises(ValueError):verify_partition(r,f,l,100)

    def test_short_jacobi_audit_coverage(self):
        d,a=session()
        a={(i,23 if s==24 else s):v for (i,s),v in a.items() if i<=2}
        d['summary'].update(completedCoupledSolves=2,coarseOutcomes=dict(
            Skipped=0,AlreadyConverged=0,Rejected=0,Accepted=6,Error=0))
        d['sampleEvery']=2
        for sample,k in zip(d['samples'],(1,2)):
            sample.update(solve=k,sweeps=23,localSolver='Jacobi')
            sample['corrections'][-1]['sweep']=23
        e,_=validate(d,fixed_sweeps=23,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertEqual(e,[])
        del a[(2,23)]
        e,_=validate(d,fixed_sweeps=23,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('coverage' in v for v in e))


if __name__=='__main__':
    unittest.main()
