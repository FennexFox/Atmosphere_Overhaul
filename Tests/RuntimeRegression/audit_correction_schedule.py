"""Matched-work offline schedule interventions; not a native acceptance replay."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from audit_coarse_arithmetic import audit_pair, correction
from audit_roundoff_history import Model, f32
from audit_sor_arithmetic import sweep
from compare_atmospheric_roundoff import compare_rows
from inspect_frozen_pressure import load, require

SCHEDULES = ((8,16,24), (7,15,23), (6,14,22), (5,13,21),
             (4,12,20), (8,16,23), (8,16,22), (6,12,18))


def validate_schedule(schedule):
    require(len(schedule)==3 and all(type(k) is int and 1<=k<=24 for k in schedule)
            and tuple(schedule)==tuple(sorted(set(schedule))), 'invalid correction schedule')
    return tuple(schedule)


def energy_change(model, p, q):
    p=list(map(f32,p)); q=list(map(f32,q))
    d=[v-u for u,v in zip(p,q)]
    return -sum(r*v for r,v in zip(model.residual(p),d))+model.norm2(d)/2


def simulate(data, schedule, legacy):
    schedule=validate_schedule(schedule)
    require(data['sweeps']==24 and type(legacy) is bool, 'unsupported sweep budget or mode')
    rows=data['before']; width=data['width']; omega=data['roundoffHistory']['omega']
    model=Model(rows,width,omega)
    p=[r[7] for r in rows]; coarse=[]; sweeps=[]
    for k in range(1,25):
        q=list(map(float,sweep(rows,width,omega,p,legacy)))
        gap=energy_change(model,p,q)
        sweeps.append(dict(sweep=k,exactEnergyChange=str(gap),energyChange=float(gap)))
        p=q
        if k in schedule:
            q,_,_=correction(rows,width,p,legacy)
            gap=energy_change(model,p,q)
            coarse.append(dict(sweep=k,exactEnergyChange=str(gap),energyChange=float(gap)))
            p=q
    require(len(coarse)==3 and len(sweeps)==24,'incomplete work budget')
    return [r[:7]+[v]+r[8:] for r,v in zip(rows,p)],coarse,sweeps


def experiment(legacy,candidate):
    proof=audit_pair(legacy,candidate)
    l,c=(load(root/'result'/'frozen-pressure.json') for root in (legacy,candidate))
    variants=[]
    for schedule in SCHEDULES:
        results=[simulate(l,schedule,mode) for mode in (True,False)]
        if schedule==SCHEDULES[0]:
            require(results[0][0]==l['after'] and results[1][0]==c['after'],'native endpoint mismatch')
        reports=[]
        for mode,(out,coarse,sweeps) in zip(('Legacy','Candidate'),results):
            comp=compare_rows(l['before'],l['after'],out,l['width'],l['toSolver'])
            reports.append(dict(mode=mode,**comp,coarse=coarse,sweeps=sweeps,
                                coarseAscents=sum(Fraction(v['exactEnergyChange'])>0 for v in coarse),
                                sweepAscents=sum(Fraction(v['exactEnergyChange'])>0 for v in sweeps)))
        paired=compare_rows(l['before'],results[0][0],results[1][0],l['width'],l['toSolver'])
        variants.append(dict(schedule=list(schedule),sweeps=24,corrections=3,
                             finalSmoothingSweeps=24-schedule[-1],reports=reports,
                             matchedScheduleComparison=paired,
                             matchedScheduleNonRegression=Fraction(paired['exactEnergyGap'])<=0,
                             candidateVsOriginalLegacyNonRegression=Fraction(reports[1]['exactEnergyGap'])<=0))
    return dict(revision=proof['revision'],assemblyMvid=proof['assemblyMvid'],
                scope='offline isolated 297-cell fixed operator; scheduled corrections, native acceptance not replayed',
                runtimeGateClosed=False, wallClockParityEstablished=False, variants=variants)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path); p.add_argument('candidate',type=Path); a=p.parse_args()
    try: print(json.dumps(experiment(a.legacy,a.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: schedule experiment: '+str(ex)+'\n')
