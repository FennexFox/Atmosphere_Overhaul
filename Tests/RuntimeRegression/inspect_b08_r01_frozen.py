"""B08 frozen initial represented operator; never a live admission or trajectory reference."""
import argparse
import json
import math
import struct
from pathlib import Path
import numpy as np
from inspect_b08_r01_admission import check as check_admission, classify, need, read
from audit_b04d_reference import reference


def passive_reference_input(w, flow):
    """Only represented passive operands; never dispatch the pump reference."""
    fields=('pressure','mask','x','z','alpha','beta','pn','rhs','portCells','f0','paPerUnit','fPerQ')
    a={k:w[k] for k in fields}
    return dict(a,open=[1,1],counts=[2],order=[0,1],starts=[0],offsets=[0],packedY=w['y'],exactFlow=flow)


def frozen(w,high_seed=False):
    initial=classify(w)
    need(w.get('operatorWitnessVersion')==1,'frozen operator version')
    n=w['width']*w['height']; width=w['width']; height=w['height']
    for k in ('pressure','mask','x','z','alpha','beta','pn','rhs','omega'):
        a=np.asarray(w[k],dtype=np.float64)
        need(a.shape==(n,) and np.isfinite(a).all(),'finite operand '+k)
        need(np.array_equal(a,a.astype(np.float32).astype(np.float64)),'not represented binary32 '+k)
    need(w['portCells']==[2578,2585] and w['activeGrilles']==[0,1] and w['f0']==[0,0], 'passive layout')
    a,b,c,d=w['y']
    if high_seed:
        # This detached fixture is passive with exact per-row cancellation.
        # Match the core's same-sign binary64 <=4 ULP rule; never change raw Y.
        need(a>0 and d>0 and b==-a and c==-d,'passive high-seed row cancellation')
        bits=lambda x:struct.unpack('>q',struct.pack('>d',x))[0]
        need(abs(bits(b)-bits(c))<=4,'bounded high-seed response skew')
    else:
        need(a>0 and a==d and b==c==-a,'passive exact two-port Laplacian')
    need(all(0<v<2 for v in (w['omega'][p] for p in w['portCells'])),'port omega')
    groups=w['coarseGroups'];need(isinstance(groups,list) and len(groups)==13 and all(isinstance(g,list) and g for g in groups),'joint groups')
    cells=[i for g in groups for i in g];need(len(cells)==len(set(cells))==495,'joint support coverage')
    need(all(type(i) is int and 0<=i<n and 0<i%width<width-1 and 0<i//width<height-1 and w['mask'][i]>0 for i in cells),'joint active cells')
    need(all(v==0 for v in w['f0']) and all(w['mask'][i]>0 for i in w['portCells']),'passive active ports')
    need(not initial['affineMismatchPorts'] and all(initial['storedNativeExactlyEqual']),'seed response mismatch')
    # Exact passive active layout maps directly into the established reference format.
    a=passive_reference_input(w,w['nativeFlow'])
    r=reference(a,a,width,height)
    # "control" in the common reference API is the seed here, not a terminal sample.
    r={k.replace('control_','seed_'):v for k,v in r.items()}
    need(all(math.isfinite(v) for v in r.values()),'nonfinite reference output')
    return dict(disposition='FROZEN_INITIAL_REFERENCE_ONLY_ADMISSION_OPEN',initial=initial,
                reference=r,referenceWithinPressureLimit=r['ref_max_pa']<=w['pressureLimitPa'],
                referenceWithinScratchLimit=r['ref_max_q']<=w['flowLimitQ'],
                referenceWithinRecordLimit=r['ref_max_q']<=w['recordLimitQ'],
                fixedLinearization=True,dynamicTrajectoryEvaluated=False,terminalRecordEvaluated=False,
                fullSolverCertificationEvaluated=False,transportAuthorized=False)


def check(root):
    initial=check_admission(root)
    out=frozen(read(root/'result'/'b06-r10-admission-0001.json'))
    need(out['initial']=={k:v for k,v in initial.items() if k not in ('ownedRestored','leaseRetired','noPublishedRecordOrQueue')},'initial witness comparison')
    out['initial']=initial
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
