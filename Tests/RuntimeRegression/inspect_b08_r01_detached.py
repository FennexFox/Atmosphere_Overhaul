"""B08-0007: isolated first-solve detached diagnostic, never live admission."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from inspect_b08_r01_admission import check as check_admission, equal, need, numbers, read
from inspect_b08_r01_frozen import frozen, passive_reference_input
from audit_b04d_reference import reference

# Existing R10 direct-reference screen, used descriptively for this isolated R01 solve.
REFERENCE_LIMITS={'control_error_rms_pa':6.,'control_error_max_pa':90.,'control_res_rms_pa':.011,'control_res_max_pa':.2,'control_flow_error_q':.001}
UPDATES=[4,8,12,16,20,23]


def residual_receipt(obj,prefix,energy):
    need(obj[energy] is None,'raw residual is not an energy certificate')
    vals=[obj.get(prefix+k) for k in ('Before','After','Limit')]
    need(all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in vals),'invalid raw residual receipt '+prefix)
    before,after,limit=vals
    need(limit>=.5*before and after<=limit,'raw residual contraction '+prefix)


def terminal(seed,t,high_seed=False):
    scratch=40 if high_seed else 64
    initial=frozen(seed,high_seed=high_seed)
    equal(t,dict(stage='solved_before_record',width=250,height=250,recorded=False,
                 transportAuthorized=False,pressureLimitPa=2000,flowLimitQ=scratch,recordLimitQ=6))
    for k in ('generation','runId','assemblyMvid','solve','arm','protocol','dt','paPerUnit','fPerQ','portCells','activeGrilles','components','f0','y','mask','alpha','pn','omega'):
        need(t[k]==seed[k],'fixed operand '+k)
    i=initial['initial']
    need(not i['affineMismatchPorts'] and all(i['storedNativeExactlyEqual']),'seed response mismatch')
    if high_seed:
        equal(t,dict(initialCoarseApplied=True,seedLimitPa=4500,seedLimitQ=400))
        need(3999<=i['maxPressurePa']<=4500 and i['maxInitialQ']<=400,'4000 Pa seed envelope')
        for k,v in [('seedMaxPa',i['maxPressurePa']),('seedMaxQ',i['maxInitialQ'])]:
            need(math.isclose(t[k],v,rel_tol=1e-12,abs_tol=1e-9),'seed receipt '+k)
        for k,lim in [('initialMaxPa',2000),('initialMaxQ',scratch)]:
            need(type(t[k]) in (float,int) and math.isfinite(t[k]) and 0<=t[k]<=lim,'initial correction envelope '+k)
        initial_raw=t.get('initialCoarseResidualGuard',False)
        need(type(initial_raw) is bool,'initial residual mode')
        if seed['y'][1]!=seed['y'][2]:
            need(initial_raw,'skew seed requires raw initial certificate')
        if initial_raw:
            residual_receipt(t,'initialCoarseResidual','initialCoarseEnergyUpper')
        else:
            need(type(t['initialCoarseEnergyUpper']) in (float,int) and math.isfinite(t['initialCoarseEnergyUpper']) and t['initialCoarseEnergyUpper']<=0,'initial coarse energy')
    else:
        need(i['maxInitialQ']<=64 and not i['pressureViolationCount'],'seed outside diagnostic scope')
    for k in ('pressure','mask','x','z','alpha','beta','pn','rhs','omega'):
        a=np.asarray(t[k],dtype=np.float64)
        need(a.shape==(62500,) and np.isfinite(a).all() and np.array_equal(a,a.astype(np.float32).astype(np.float64)),'represented terminal '+k)
    equal(t,dict(updates=UPDATES))
    before=t['epochBefore'];after=t['epochAfter'];change=t['epochChangeMask']
    need(len(before)==len(after)==len(change)==6 and all(type(x) is int for x in before+after+change),'transition coverage')
    need(all(a>0 and c in (0,1,2,3) and b==a+int(c!=0) for a,b,c in zip(before,after,change)) and before[1:]==after[:-1] and t['finalEpoch']==after[-1],'epoch transitions')
    frames=t['frames'];need(len(frames)==24,'sweep coverage')
    need([f['sweep'] for f in frames]==list(range(1,25)),'sweep order')
    need([f['sweep'] for f in frames if f['coarse']]==[8,16,24],'coarse cadence')
    expected_epochs=[before[0]]*4+[after[0]]*4+[after[1]]*4+[after[2]]*4+[after[3]]*4+[after[4]]*3+[after[5]]
    need([f['epoch'] for f in frames]==expected_epochs,'frame epoch coverage')
    skips=0
    raw_frames=0
    for f in frames:
        raw=f['residualGuard']
        need(type(raw) is bool and (high_seed or not raw),'unexpected non-symmetric block policy')
        if high_seed:
            need(seed['y'][1]==seed['y'][2] or raw,'skew response requires raw frame certificate')
            if f['sweep']<=4 or not any(change):
                need(raw is initial_raw,'initial/unchanged epoch residual mode mismatch')
        raw_frames+=int(raw)
        for k,lim in (('maxPa',2000),('maxQ',scratch)):
            need(type(f[k]) in (int,float) and math.isfinite(f[k]) and 0<=f[k]<=lim,'observed envelope '+k)
        if raw:
            residual_receipt(f,'blockResidual','blockEnergyUpper')
        else:
            v=f['blockEnergyUpper'];need(type(v) in (int,float) and math.isfinite(v) and v<=0,'block energy certificate')
        flow=numbers(f,'flow',2);need(max(map(abs,flow))/t['fPerQ']<=scratch,'frame flow envelope')
        if f['coarse']:
            equal(f,dict(jointRows=495));v=f['coarseEnergyUpper']
            if raw:
                need(not f.get('coarseUnchanged',False),'raw coarse cannot be energy skip')
                residual_receipt(f,'coarseResidual','coarseEnergyUpper')
            elif f.get('coarseUnchanged') is True:
                need(v is None and type(f['coarseSkippedEnergyUpper']) in (int,float) and math.isfinite(f['coarseSkippedEnergyUpper']) and f['coarseSkippedEnergyUpper']>0,'coarse skip certificate');skips+=1
            else:
                need(type(v) in (int,float) and math.isfinite(v) and v<=0,'coarse energy certificate')
    native=numbers(t,'exactFlow',2);p=t['pressure'];y=t['y'];ports=t['portCells']
    affine=[t['f0'][g]+sum(y[2*g+h]*p[ports[h]] for h in range(2)) for g in range(2)]
    need(all(abs(a-b)<=1e-12*max(1.,abs(b)) for a,b in zip(native,affine)),'terminal native-affine mismatch')
    need(native==frames[-1]['flow'],'terminal frame flow mismatch')
    max_pa=max(map(abs,p))*t['paPerUnit'];max_q=max(map(abs,native))/t['fPerQ']
    need(max_pa<=2000 and max_q<=(scratch if high_seed else 6),'detached terminal envelope')
    a=passive_reference_input(t,native)
    ref=reference(a,a,250,250)
    need(all(math.isfinite(v) for v in ref.values()),'nonfinite reference')
    within=all(0<=ref[k]<=lim for k,lim in REFERENCE_LIMITS.items())
    return dict(disposition='DETACHED_NUMERICAL_SCREEN_PASS_ADMISSION_OPEN' if within else 'DETACHED_REFERENCE_SCREEN_HOLD_ADMISSION_OPEN',
                initialReference=initial,executedSweeps=24,updates=UPDATES,coarseCorrections=3,coarseSkips=skips,rawResidualFrames=raw_frames,initialRawResidualGuard=high_seed and initial_raw,
                observedMaxPressurePa=max([max_pa]+[f['maxPa'] for f in frames]),observedMaxScratchQ=max([max_q]+[f['maxQ'] for f in frames]),
                terminalMaxPressurePa=max_pa,terminalMaxQ=max_q,terminalNativeQ=[v/t['fPerQ'] for v in native],terminalRecordLimitWithinScreen=max_q<=6,initialCoarseApplied=high_seed,
                terminalReference=ref,existingR10DirectReferenceLimits=REFERENCE_LIMITS,referenceWithinScreen=within,
                transportAuthorized=False,completedCycles=0,physicalScreenEvaluated=False)


def check(root,high_seed=False):
    initial=check_admission(root,detached=True,high_seed=high_seed)
    r=root/'result';seed=read(r/'b06-r10-admission-0001.json');t=read(r/'b06-r10-detached-0001.json')
    equal(t,dict(schema='ao.b06.r10.detached.v1',protocol='b09-r01-v6-high-seed-detached' if high_seed else 'b08-r01-v2-detached',arm='R10',solve=1))
    result=terminal(seed,t,high_seed=high_seed);result['initialReference']['initial']=initial
    result.update(ownedRestored=True,leaseRetired=True,noPublishedRecordOrQueue=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--high-seed',action='store_true');a=p.parse_args()
    print(json.dumps(check(a.root,high_seed=a.high_seed),allow_nan=False))
