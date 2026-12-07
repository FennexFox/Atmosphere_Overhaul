"""Predeclared matched-budget holdouts; offline arithmetic, not native acceptance."""
import argparse
from fractions import Fraction as F
from functools import partial
import hashlib
import json
from pathlib import Path
from audit_schedule_native import audit_native_pair, replay_native, simulate_fast, verify_export
from audit_correction_schedule import simulate
from audit_sor_arithmetic import add, round32
from compare_atmospheric_roundoff import compare_rows
from inspect_frozen_pressure import inspect_root as inspect_pressure, load, require

SCHEDULES=((8,16,24),(4,12,20),(5,13,21),(6,12,18))
PRESSURES=(50,400,800)
GEOMETRIES=((11,13,11,1),(10,14,17,1))
TRAINING_OPERATOR="4e98eccab9aeb2e9836a0281aeb6824d93144f770f552b073e001b1495496a77"


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def fingerprint(data):
    rows=data['before']
    return dict(operator=digest([data['width'],[[r[k] for k in (0,3,4,9,10,11,12,14,15,16,17)] for r in rows]]),
                input=digest([data['width'],[[r[k] for k in (0,5,6,7)] for r in rows],data['roundoffHistory']['omega']]))


def evaluate(data, simulate_fn=simulate):
    outputs={}; diagnostics={}
    for schedule in SCHEDULES:
        for legacy in (True,False):
            out,c,s=simulate_fn(data,schedule,legacy)
            outputs[schedule,legacy]=out
            diagnostics[schedule,legacy]=dict(sweepAscents=sum(F(v['exactEnergyChange'])>0 for v in s),
                                               coarseAscents=sum(F(v['exactEnergyChange'])>0 for v in c))
    base=outputs[SCHEDULES[0],True]
    def gap(a,b):
        return compare_rows(data['before'],a,b,data['width'],data['toSolver'])['exactEnergyGap']
    results=[]
    for schedule in SCHEDULES:
        l,c=outputs[schedule,True],outputs[schedule,False]
        old,matched=gap(base,c),gap(l,c)
        results.append(dict(schedule=list(schedule),vsOriginalLegacy=old,vsMatchedLegacy=matched,
                            originalPass=F(old)<=0,matchedPass=F(matched)<=0,
                            legacyDiagnostics=diagnostics[schedule,True],candidateDiagnostics=diagnostics[schedule,False]))
    return dict(**fingerprint(data),variants=results)


def synthetic(width,height,alpha,face,pattern):
    # Artificial closed rectangular stencil with two connected aggregates.
    rows=[]; n=width*height; split=width//2
    for z in range(height):
        for x in range(width):
            cell=(z+1)*(width+2)+x+1; g=1+int(x>=split)
            a=float(round32(F(alpha))); weights=[face if ok else 0 for ok in (x>0,x<width-1,z>0,z<height-1)]
            weights=[float(round32(F(v))) for v in weights]
            pn=float(round32(F((1 if x<split else -1)*pattern + ((x+2*z)%5-2),8)))
            rhs=float(round32(F(((x*3+z*7)%11)-5,512)))
            diag=float(add(*(F(v) for v in weights),F(a),F(0)))
            rows.append([cell,1.,1.,a,0.,pn,rhs,pn,pn,*weights,diag,1,g,n,height*(split if g==1 else width-split),rhs,21.])
    return dict(before=rows,width=width+2,sweeps=24,toSolver=1.,roundoffHistory=dict(omega=[1.625]*n))


def synthetic_suite():
    specs=((8,6,1/4096,1,16),(8,6,1/64,1,16),(6,8,1/4096,0.25,2),(10,4,1/16,2,32))
    return [dict(spec=list(s),**evaluate(synthetic(*s))) for s in specs]


def native_suite(root):
    files=verify_export(root)
    pairs={}; reports=[]; seen=set()
    for path in sorted(root.glob('*/launcher.json')):
        l=load(path)
        if not l.get('frozenPressure'): continue
        require(l['lobePressureDifferencePa'] in PRESSURES and l['ductPressurePa']==200,'unexpected holdout pressure')
        key=(l['lobePressureDifferencePa'],l['solver'])
        require(key not in pairs and key[1] in ('Legacy','CoupledCoarse'),'duplicate/unsupported holdout')
        pairs[key]=path.parent
    require(set(pairs)=={(p,s) for p in PRESSURES for s in ('Legacy','CoupledCoarse')},'incomplete holdout matrix')
    for p in PRESSURES:
        l,c=(pairs[p,s] for s in ('Legacy','CoupledCoarse'))
        proof=audit_native_pair(l,c)
        data=load(l/'result'/'frozen-pressure.json')
        result=evaluate(data,simulate_fast)
        require(result['input'] not in seen,'duplicate held-out input')
        seen.add(result['input'])
        require(F(result['variants'][0]['vsOriginalLegacy'])==F(proof['exactEnergyGap']),'baseline endpoint mismatch')
        reports.append(dict(lobePressureDifferencePa=p,revision=proof['revision'],assemblyMvid=proof['assemblyMvid'],nativeCellsReplayed=proof['nativeCellsReplayed'],nativeEnergyGap=proof['energyGap'],legacyEnergy=proof['legacyEnergy'],candidateEnergy=proof['candidateEnergy'],verifiedFiles=files,**result))
    require(len({(r['revision'],r['assemblyMvid']) for r in reports})==1,'mixed holdout builds')
    return reports


def geometry_suite(root):
    """Legacy-only independent operators; candidate schedules are hypothetical."""
    files=verify_export(root,allow_mixed_base=True); runs={}; reports=[]; seen={TRAINING_OPERATOR}
    for path in sorted(root.glob('*/launcher.json')):
        l=load(path)
        require(l.get('frozenPressure') is True and l['solver']=='Legacy'
                and not l.get('atmosphericCorrection') and not l.get('frozenCoupled')
                and l['lobePressureDifferencePa']==l['ductPressurePa']==200
                and l['dirtyStatus']=='', 'unexpected geometry holdout request')
        spec=tuple(l[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth'))
        require(spec in GEOMETRIES and spec not in runs, 'duplicate/unsupported geometry')
        runs[spec]=path.parent
    require(set(runs)==set(GEOMETRIES),'incomplete geometry holdout matrix')
    require(len({load(p/'launcher.json')['baseSaveSha256'] for p in runs.values()})==2, 'geometry base identity')
    for spec in GEOMETRIES:
        root=runs[spec]; l=load(root/'launcher.json'); data=load(root/'result'/'frozen-pressure.json')
        ref=inspect_pressure(root)
        count=replay_native(data,True,max_aggregates=19)
        require(simulate_fast(data,SCHEDULES[0],True,max_aggregates=19)[0]==data['after'], 'geometry baseline endpoint mismatch')
        result=evaluate(data,partial(simulate_fast,max_aggregates=19))
        require(result['operator'] not in seen,'duplicate or training operator')
        seen.add(result['operator'])
        reports.append(dict(geometry=list(spec),revision=l['revision'],assemblyMvid=l['assemblyMvid'],
                            assemblySha256=l['assemblySha256'],nativeLegacyCellsReplayed=count,
                            nativeCandidateCaptured=False,aggregates=ref['aggregates'],legacyEnergy=ref['after']['energyError'],verifiedFiles=files,**result))
    require(len({(r['revision'],r['assemblyMvid'],r['assemblySha256']) for r in reports})==1,'mixed geometry builds')
    return reports


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); m=p.add_mutually_exclusive_group(); m.add_argument('--native-root',type=Path); m.add_argument('--geometry-root',type=Path); a=p.parse_args()
    try:
        report=native_suite(a.native_root) if a.native_root else geometry_suite(a.geometry_root) if a.geometry_root else synthetic_suite()
        print(json.dumps(dict(scope='offline scheduled arithmetic, not native acceptance or timing',runtimeGateClosed=False,cases=report),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as e:
        p.exit(1,'FAIL: '+str(e)+'\n')
