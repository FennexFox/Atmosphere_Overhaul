"""Roundoff exception must be proved, never just a relaxed scalar limit."""
import copy
from fractions import Fraction
import math
from pathlib import Path
import sys
import unittest

import numpy as np
from audit_multi_roundoff import audit_record, rounding_radius, storage_grid, uniform_storage_targets, exact_storage_energy, f
from inspect_multi_aggregate import verify_record

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CoupledPressure'))
from check_diagnostics import validate


def record():
    # Exactly representable RHS for two weak-storage cells. Opposite
    # quarter-ULP errors at p=100 cancel at component level, but not
    # at the shared face when projected onto separate aggregates.
    alpha = 2**-12
    e = 2**-19
    rhs = [100*alpha+(alpha+2)*e,100*alpha-(alpha+2)*e]
    p = [0.,0.]
    q = [100.,100.]
    def rows(v):
        return [[7,alpha,0,0,rhs[0],v[0],0,1,0,0,0,v[1],0,0],
                [8,alpha,0,0,rhs[1],v[1],1,0,0,0,v[0],0,0,0]]
    def state(v):
        r=[rhs[0]-alpha*v[0]+v[1]-v[0],rhs[1]-alpha*v[1]+v[0]-v[1]]
        return dict(portPressureUnits=[v[0]],exactFlow=[0.],projectedResidual=r)
    return dict(groups=[dict(component=1,aggregate=i+1,basisIndex=i,cellIds=[c],cells=1,anchorCell=c)
                        for i,c in enumerate((7,8))],
                ports=[dict(x=1,z=1,group=0,airComponent=1,aggregate=1)],
                Y=[[0.]],F0=[0.],C=[[1+alpha,-1],[-1,1+alpha]],
                basisRowsBefore=rows(p),basisRowsAfter=rows(q),
                before=state(p),after=state(q),paPerUnit=12.,
                coarseOutcome=dict(status='Accepted',reason=None))


def proof():
    r=record()
    verify_record(r,6,5)
    return audit_record(r,6)


def session():
    a=proof()
    by_key={(i,j):copy.deepcopy(a) for i in range(1,41) for j in (8,16,24)}
    # Retain the first and last sample; the full trace covers all others.
    details=[dict(component=g[0],aggregate=g[1],cells=g[2],
                  signedResidualBefore=b,signedResidualAfter=c,nominalShiftPa=1200.)
             for g,b,c in zip(a['groups'],a['before'],a['after'])]
    corrections=[dict(sweep=s,status='Accepted',reason=None,groups=2,trials=1,relaxation=1.,
                      projectedResidualBefore=a['normBefore'],projectedResidualAfter=a['normAfter'],
                      maxShiftPa=1200.,groupDetails=copy.deepcopy(details)) for s in (8,16,24)]
    def residual(cells, signed):
        return dict(cells=cells,nonfiniteCells=0,rms=abs(signed),signedSum=signed,
                    minAbsolutePressurePa=101000.,meanAbsolutePressurePa=101000.,
                    maxAbsolutePressurePa=101000.)
    sample=dict(validFinalSample=True,recorded=True,sweeps=24,mode='CoupledCoarse',
                localSolver='SOR',corrections=corrections,recordedFlowGapSolverUnits=0.,
                recordedPortPressureGapPa=0.,fPerQ=1.,portCount=1,
                ports=[dict(exactFlowSolverUnits=0.,recordedFlowSolverUnits=0.,
                            preFinalLaggedFlowSolverUnits=0.,absolutePressurePa=101000.,
                            exactFlowM3PerSec=0.,recordedFlowM3PerSec=0.)],
                preFinalLaggedFlowGapSolverUnits=0.,nozzlePumps=[],
                finalCellResidual=residual(2,math.fsum(a['after'])),
                finalGroupResiduals=[dict(component=g[0],aggregate=g[1],**residual(g[2],v))
                                     for g,v in zip(a['groups'],a['after'])])
    samples=[dict(copy.deepcopy(sample),solve=i) for i in (1,40)]
    summary=dict(completedCoupledSolves=40,sampledSolves=2,retainedSamples=2,
                 invalidSamples=0,recordedSamples=2,coarseOutcomes=dict(
                     Skipped=0,AlreadyConverged=0,Rejected=0,Accepted=120,Error=0),
                 maxAcceptedProjectedResidualAfter=a['normAfter'],
                 maxAcceptedShiftPa=1200.,minAcceptedRelaxation=1.,
                 maxSampledRecordedFlowGapSolverUnits=0.,
                 maxSampledRecordedPortPressureGapPa=0.)
    return dict(schema='ao.coupled-diagnostics.v1',summary=summary,samples=samples,
                sampleEvery=40,sampleCapacity=10,portDetailLimit=64),by_key


def storage_record(uniform=True):
    # Native float32 inputs: independent two-cell reproduction of a tiny
    # projected residual with large opposite cell residuals.
    alpha=float(np.float32(.0003))
    p=[-0.013095693662762642,-0.0050791469402611256]
    rhs=[-0.03049582988023758,0.03049042634665966]
    shift=(sum(map(f,rhs))-f(alpha)*sum(map(f,p)))/(2*f(alpha))
    q=[float(v) for v in uniform_storage_targets(list(map(f,p)),[0,0],[shift])[0]] if uniform else [float(np.float32(float(f(v)+shift))) for v in p]
    def rows(v):
        return [[7,alpha,0,0,rhs[0],v[0],0,1,0,0,0,v[1],0,0],
                [8,alpha,0,0,rhs[1],v[1],1,0,0,0,v[0],0,0,0]]
    def state(v):
        return dict(portPressureUnits=[v[0]],exactFlow=[0.],projectedResidual=[sum(rhs)-alpha*sum(v)])
    return dict(groups=[dict(component=1,aggregate=0,basisIndex=0,cellIds=[7,8],cells=2,anchorCell=7)],
                ports=[dict(x=1,z=1,group=0,airComponent=1,aggregate=0)],Y=[[0.]],F0=[0.],C=[[2*alpha]],
                basisRowsBefore=rows(p),basisRowsAfter=rows(q),before=state(p),after=state(q),paPerUnit=12.,
                coarseOutcome=dict(status='Accepted',reason='uniform_storage_step' if uniform else None))


class RoundoffTests(unittest.TestCase):
    def test_storage_ascent_and_uniform_fallback(self):
        with self.assertRaisesRegex(ValueError,'actual rounded energy ascent'):
            verify_record(storage_record(False),6,5)
        rec=storage_record()
        self.assertLess(verify_record(rec,6,5)['energyChange'],0)
        proof=audit_record(rec,6)
        self.assertEqual(proof['uniformCells'],2)
        self.assertEqual(proof['roundedCells'],0)
        self.assertLess(proof['normAfter'],1e-10)

    def test_uniform_diagnostic_coverage(self):
        d,a=session()
        rec=storage_record()
        verify_record(rec,6,5)
        proof=audit_record(rec,6)
        a[(1,8)]=proof
        sample=d['samples'][0]['corrections'][0]
        shift=proof['uniformShiftsPa'][0]
        sample.update(reason=proof['reason'],groups=1,projectedResidualBefore=proof['normBefore'],
                      projectedResidualAfter=proof['normAfter'],maxShiftPa=abs(shift),
                      groupDetails=[dict(component=1,aggregate=0,cells=2,
                                         signedResidualBefore=proof['before'][0],
                                         signedResidualAfter=proof['after'][0],nominalShiftPa=shift)])
        errors,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertEqual(errors,[])
        sample['groupDetails'][0]['nominalShiftPa']*=.5
        sample['maxShiftPa']*=.5
        errors,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('uniform storage shift' in e for e in errors))

    def test_unmarked_uniform_step_rejected(self):
        rec=storage_record()
        rec['coarseOutcome']['reason']=None
        with self.assertRaisesRegex(ValueError,'rounded full'):
            audit_record(rec,6)

    def test_forged_uniform_reason_rejected(self):
        rec=record()
        rec['coarseOutcome']['reason']='uniform_storage_step'
        with self.assertRaisesRegex(ValueError,'unnecessary uniform'):
            audit_record(rec,6)

    def test_wrong_quantized_step_rejected(self):
        rec=storage_record()
        p=[f(row[5]) for row in rec['basisRowsBefore']]
        q=[float(v+Fraction(1,2**20)) for v in p]
        for row,v in zip(rec['basisRowsAfter'],q):
            row[5]=v
        rec['basisRowsAfter'][0][11]=q[1]
        rec['basisRowsAfter'][1][10]=q[0]
        rec['after']['portPressureUnits']=[q[0]]
        alpha=rec['basisRowsBefore'][0][1]
        rec['after']['projectedResidual']=[sum(row[4] for row in rec['basisRowsBefore'])-alpha*sum(q)]
        verify_record(rec,6,5)
        with self.assertRaisesRegex(ValueError,'not the exact uniform'):
            audit_record(rec,6)

    def test_storage_grid_boundaries(self):
        self.assertEqual(storage_grid(Fraction(0)),Fraction(1,2**149))
        self.assertEqual(storage_grid(Fraction(1)),Fraction(1,2**23))
        self.assertEqual(storage_grid(Fraction(1)-Fraction(1,2**24)),Fraction(1,2**24))
        q,_=uniform_storage_targets([Fraction(1),Fraction(1)-Fraction(1,2**24)],[0,0],[Fraction(1,8)])
        self.assertNotEqual(f(np.float32(float(q[1]))),q[1])

    def test_exact_refined_step(self):
        p=proof()
        self.assertGreater(p['normAfter'],1e-6)
        self.assertLess(p['componentNorm'],1e-6)
        self.assertLessEqual(p['normAfter'],p['bound'])
        self.assertEqual(p['roundedCells'],2)

    def test_midpoint_even(self):
        midpoint=Fraction(1)+Fraction(1,2**24)
        self.assertGreater(rounding_radius(midpoint,1.),0)
        with self.assertRaisesRegex(ValueError,'rounded full'):
            rounding_radius(midpoint,float(np.nextafter(np.float32(1),np.float32(2))))

    def test_wrong_full_step(self):
        r=record()
        # Still energy-decreasing, but only half the Galerkin step.
        for row in r['basisRowsAfter']:
            row[5]=50.
        r['basisRowsAfter'][0][11]=50.
        r['basisRowsAfter'][1][10]=50.
        r['after']['portPressureUnits']=[50.]
        a=r['basisRowsBefore']
        r['after']['projectedResidual']=[x[4]-50*x[1] for x in a]
        verify_record(r,6,5)
        with self.assertRaisesRegex(ValueError,'rounded full'):
            audit_record(r,6)

    def test_unrounded_report(self):
        r=record()
        r['after']['projectedResidual'][0]=0.
        with self.assertRaisesRegex(ValueError,'residual mismatch'):
            audit_record(r,6)

    def test_legacy_gate_without_evidence(self):
        d,a=session()
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse')
        self.assertTrue(any('summary projected residual' in v for v in e))

    def test_complete_audit(self):
        d,a=session()
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertEqual(e,[])

    def test_missing_correction(self):
        d,a=session()
        del a[(20,8)]
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('coverage' in v for v in e))

    def test_wrong_summary(self):
        d,a=session()
        d['summary']['maxAcceptedProjectedResidualAfter'] *= .5
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('summary raw projected residual / trace' in v for v in e))

    def test_wrong_sample(self):
        d,a=session()
        d['samples'][0]['corrections'][0]['projectedResidualAfter'] *= .5
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('trace projected after' in v for v in e))

    def test_component_gate(self):
        d,a=session()
        a[(20,8)]['componentNorm']=2e-6
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('component projected residual' in v for v in e))

    def test_unrefined_gate(self):
        d,a=session()
        a[(20,8)]['refined']=False
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('unrefined projected residual' in v for v in e))

    def test_bound_gate(self):
        d,a=session()
        a[(20,8)]['bound']=0.
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('rounded projected residual' in v for v in e))

    def test_final_group_identity(self):
        d,a=session()
        d['samples'][0]['finalGroupResiduals'][0]['aggregate']=2
        e,_=validate(d,fixed_sweeps=24,expected_mode='CoupledCoarse',projected_audit=a)
        self.assertTrue(any('duplicate final group identity' in v for v in e))

if __name__=='__main__':
    unittest.main()
