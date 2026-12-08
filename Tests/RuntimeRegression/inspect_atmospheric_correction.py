"""Independent validation of the first opt-in atmospheric correction (not physics)."""
import argparse
import json
import math
import sys
from pathlib import Path

from inspect_frozen_coupled import _array, _rows, _operator, _close, _same32, _reference
from inspect_frozen_pressure import load, require
from inspect_atmospheric_support import inspect_root as inspect_support_root


def verify_region(region, snap, data, iso):
    import numpy as np
    rows = region['rowsBefore']
    ids = [r[0] for r in rows]
    require(ids and ids == sorted(set(ids)) and len(ids) <= 4096, 'correction cell membership')
    a = _rows(rows, ids, data['width'], data['height'])
    require(int(a[0,14]) == region['enclosure'], 'correction enclosure identity')
    A,b = _operator(a,ids,data['width'],region['physicalFaces'])
    _operator(a,ids,data['width'],region['ventFaces'])
    p = a[:,7]; after = _array(region['pressureAfter'],p.shape)
    require(np.array_equal(after,after.astype(np.float32).astype(np.float64)), 'after not float32')
    require(not set(ids)&(set(snap['ports'])|{c for g in snap['groups'] for c in g['cells']}),
            'atmospheric support overlaps ports or coupled basis')
    g_ids = sorted(set(a[:,15]))
    Z = np.column_stack([a[:,15]==g for g in g_ids]).astype(float)
    C = Z.T @ A @ Z
    residual = b-A@p
    rhs = Z.T@residual
    shifts = np.zeros(len(g_ids))
    np.linalg.cholesky(C)
    if len(shifts)==1:
        shifts[0]=rhs[0]/C[0,0]
    else:
        for _ in range(24):
            for k in range(len(shifts)):
                shifts[k]=(rhs[k]-C[k,:k]@shifts[:k]-C[k,k+1:]@shifts[k+1:])/C[k,k]
    status=region['status']
    # Required nominal case: a safety skip is a failed gate, not success.
    require(status=='Accepted' and region['reason'] is None,'atmospheric correction not accepted: '+str(region.get('reason')))
    native_shifts=_array(region['aggregateShifts'],shifts.shape)
    _close(native_shifts,shifts,'independent coarse GS shifts',atol=2e-10,rtol=2e-10)
    native_constant=region['constantShift']
    require(type(native_constant) in (float,int) and math.isfinite(native_constant),'constant shift')
    p1=(p+Z@native_shifts).astype(np.float32).astype(np.float64)
    constant=float(np.sum(b-A@p1)/np.sum(a[:,3]))
    _close(native_constant,constant,'independent constant mode',atol=2e-9,rtol=2e-10)
    require(_same32(after,(p1+native_constant).astype(np.float32)), 'native rounded pressure mismatch')
    pa=snap['paPerUnit']
    require(max(np.max(np.abs(native_shifts)),abs(native_constant),
                np.max(np.abs(native_shifts+native_constant)),np.max(np.abs(p1-p)),
                np.max(np.abs(after-p1)),np.max(np.abs(after-p)))*pa<=20000.00000001,
            'shift cap')
    delta=after-p
    lin=float(delta@residual); quad=float(delta@A@delta)
    energy=-lin+.5*quad
    tol=64*np.finfo(float).eps*max(1.,abs(lin),abs(quad))
    require(energy<=tol,'material atmospheric energy ascent')
    _close(region['energyChange'],energy,'reported energy',atol=2e-10,rtol=2e-10)
    r=b-A@after
    q=np.abs(b)+np.abs(A)@np.abs(after)
    q=np.maximum(q,1e-12*max(1.,float(q.max())))
    signed=float(r.sum())
    require(abs(signed)<=64*np.finfo(np.float32).eps*float(q.sum()),'constant-mode signed residual')
    _close(region['signedAfter'],signed,'reported signed residual',atol=2e-10,rtol=2e-10)
    _close(region['maxShiftPa'],float(np.max(np.abs(delta)))*pa,'reported max shift',atol=1e-10,rtol=1e-10)
    return {'enclosure':region['enclosure'],'cells':len(ids),'aggregates':len(g_ids),
            'energyChange':energy,'signedAfter':signed,
            'before':_reference(A,b,p,iso['toSolver']),
            'after':_reference(A,b,after,iso['toSolver'])}


def inspect(data,iso,launch,run):
    import numpy as np
    require(launch.get('atmosphericCorrection') is True and run.get('atmosphericCorrection') is True,
            'missing independent atmospheric correction request')
    reports=[]
    for snap in data['snapshots']:
        if snap['stage']!='before':
            require('atmosphericCorrection' not in snap,'unexpected correction stage')
            continue
        report=snap['atmosphericCorrection']
        require(report['sweep']==snap['sweep'] and report['paPerUnit']==snap['paPerUnit'],
                'correction report boundary or scale')
        require(report['outsidePressureUnchanged'] is True, 'native full-map write verification missing')
        for k,after in [('portPressureBefore',snap['portPressure']),
                        ('ductPressureBefore',[r[7] for r in snap['duct']]),
                        ('workingFlowBefore',snap['workingFlow']),
                        ('recordedFlowBefore',snap['recordedFlow']),
                        ('recordedPressureBefore',snap['recordedPressure'])]:
            require(report[k]==after,'atmospheric correction changed '+k)
        require(type(report['recordedBefore']) is bool and report['recordedBefore']==snap['recorded'],
                'recorded flag changed')
        audit=snap['supportAudit']; eligible=[d['enclosure'] for d in audit['decisions'] if d['reason']=='eligible']
        regions=report['regions']
        require([r['enclosure'] for r in regions]==eligible and eligible,'missing/extra correction outcomes')
        seen=set(); summaries=[]
        for region in regions:
            cells={r[0] for r in region['rowsBefore']}
            require(not cells&seen,'overlapping correction regions')
            seen.update(cells)
            summaries.append(verify_region(region,snap,data,iso))
            if region['enclosure']==audit['isolatedEnclosure']:
                before=np.array(region['rowsBefore']); native=np.array(snap['isolated'])
                fixed=[i for i in range(before.shape[1]) if i!=7]
                require(np.array_equal(before[:,fixed],native[:,fixed]),'isolated correction operator differs')
                require(_same32(np.array(region['pressureAfter']),native[:,7]),'isolated actual apply mismatch')
        reports.append({'sweep':snap['sweep'],'regions':summaries})
    require(reports,'no correction reports')
    return reports


def inspect_root(root):
    inspect_support_root(root)
    return inspect(load(root/'result'/'frozen-coupled.json'),load(root/'result'/'frozen-pressure.json'),
                   load(root/'launcher.json'),load(root/'result'/'run.json'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root),indent=2,allow_nan=False))
        print('PASS: restricted atmospheric correction; baseline comparison and runtime gates still required')
        return 0
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,ImportError,RuntimeError) as ex:
        print('FAIL: atmospheric correction:',ex,file=sys.stderr);return 1

if __name__=='__main__':
    sys.exit(main())
