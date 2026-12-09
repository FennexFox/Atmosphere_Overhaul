"""B08-0007: isolated first-solve detached diagnostic, never live admission."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from inspect_b08_r01_admission import check as check_admission, equal, need, numbers, read
from inspect_b08_r01_frozen import frozen
from audit_b04d_reference import reference

# Existing R10 direct-reference screen, used descriptively for this isolated R01 solve.
REFERENCE_LIMITS={'control_error_rms_pa':6.,'control_error_max_pa':90.,'control_res_rms_pa':.011,'control_res_max_pa':.2,'control_flow_error_q':.001}
UPDATES=[4,8,12,16,20,23]


def terminal(seed,t):
    initial=frozen(seed)
    equal(t,dict(stage='solved_before_record',width=250,height=250,recorded=False,
                 transportAuthorized=False,pressureLimitPa=2000,flowLimitQ=64,recordLimitQ=6))
    for k in ('generation','runId','assemblyMvid','solve','arm','protocol','dt','paPerUnit','fPerQ','portCells','activeGrilles','components','f0','y','mask','alpha','pn','omega'):
        need(t[k]==seed[k],'fixed operand '+k)
    need(initial['initial']['maxInitialQ']<=64 and not initial['initial']['pressureViolationCount'] and not initial['initial']['affineMismatchPorts'] and all(initial['initial']['storedNativeExactlyEqual']),'seed outside diagnostic scope')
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
    for f in frames:
        need(f['residualGuard'] is False,'unexpected non-symmetric block policy')
        for k,lim in (('maxPa',2000),('maxQ',64)):
            need(type(f[k]) in (int,float) and math.isfinite(f[k]) and 0<=f[k]<=lim,'observed envelope '+k)
        v=f['blockEnergyUpper'];need(type(v) in (int,float) and math.isfinite(v) and v<=0,'block energy certificate')
        flow=numbers(f,'flow',2);need(max(map(abs,flow))/t['fPerQ']<=64,'frame flow envelope')
        if f['coarse']:
            equal(f,dict(jointRows=495));v=f['coarseEnergyUpper']
            if f.get('coarseUnchanged') is True:
                need(v is None and type(f['coarseSkippedEnergyUpper']) in (int,float) and math.isfinite(f['coarseSkippedEnergyUpper']) and f['coarseSkippedEnergyUpper']>0,'coarse skip certificate');skips+=1
            else:
                need(type(v) in (int,float) and math.isfinite(v) and v<=0,'coarse energy certificate')
    native=numbers(t,'exactFlow',2);p=t['pressure'];y=t['y'];ports=t['portCells']
    affine=[t['f0'][g]+sum(y[2*g+h]*p[ports[h]] for h in range(2)) for g in range(2)]
    need(all(abs(a-b)<=1e-12*max(1.,abs(b)) for a,b in zip(native,affine)),'terminal native-affine mismatch')
    need(native==frames[-1]['flow'],'terminal frame flow mismatch')
    max_pa=max(map(abs,p))*t['paPerUnit'];max_q=max(map(abs,native))/t['fPerQ']
    need(max_pa<=2000 and max_q<=6,'unchanged terminal envelope')
    a=dict(t,open=[1,1],counts=[2],order=[0,1],starts=[0],offsets=[0],packedY=y)
    ref=reference(a,a,250,250)
    need(all(math.isfinite(v) for v in ref.values()),'nonfinite reference')
    within=all(0<=ref[k]<=lim for k,lim in REFERENCE_LIMITS.items())
    return dict(disposition='DETACHED_NUMERICAL_SCREEN_PASS_ADMISSION_OPEN' if within else 'DETACHED_REFERENCE_SCREEN_HOLD_ADMISSION_OPEN',
                initialReference=initial,executedSweeps=24,updates=UPDATES,coarseCorrections=3,coarseSkips=skips,
                observedMaxPressurePa=max([max_pa]+[f['maxPa'] for f in frames]),observedMaxScratchQ=max([max_q]+[f['maxQ'] for f in frames]),
                terminalMaxPressurePa=max_pa,terminalMaxQ=max_q,terminalNativeQ=[v/t['fPerQ'] for v in native],terminalRecordLimitWithinScreen=True,
                terminalReference=ref,existingR10DirectReferenceLimits=REFERENCE_LIMITS,referenceWithinScreen=within,
                transportAuthorized=False,completedCycles=0,physicalScreenEvaluated=False)


def check(root):
    initial=check_admission(root,detached=True)
    r=root/'result';seed=read(r/'b06-r10-admission-0001.json');t=read(r/'b06-r10-detached-0001.json')
    equal(t,dict(schema='ao.b06.r10.detached.v1',protocol='b08-r01-v2-detached',arm='R10',solve=1))
    result=terminal(seed,t);result['initialReference']['initial']=initial
    result.update(ownedRestored=True,leaseRetired=True,noPublishedRecordOrQueue=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
