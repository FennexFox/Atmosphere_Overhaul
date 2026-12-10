"""Bounded row-math audit for the planned B06 affine projection.

Not a launcher or acceptance gate. The legacy 0013 record can exercise the
row math but cannot satisfy the proposed low-pressure projection scope.
Choke-law replay, actual window pressure/support and terminal probe, and
pre-transport stop proof are intentionally separate future requirements.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from inspect_affine_epoch import check_selected, need
from audit_b04d_reference import reference


def row_math(r):
    w, h = r['width'], r['height']
    need(type(w) is int and type(h) is int and w >= 3 and h >= 3 and w*h <= 262144, 'grid')
    n = w*h
    def arr(k):
        a = np.asarray(r[k], dtype=np.float32)
        need(a.shape == (n,) and np.isfinite(a).all(), 'row '+k)
        return a
    p, mask, x, z, alpha, beta, pn, rhs = [arr(k) for k in ('pressure','mask','x','z','alpha','beta','pn','rhs')]
    ids = np.arange(n)
    active = (mask > 0) & (ids % w > 0) & (ids % w < w-1) & (ids // w > 0) & (ids // w < h-1)
    c = ids[active]
    need(len(c)>0 and np.all(p[~active]==0), 'fixed rows')
    need(all(np.all(a>=0) for a in (x,z,alpha,beta)), 'negative coefficient')
    need(r['counts']==[2] and r['starts']==[0] and r['offsets']==[0] and r['open']==[1,1]
         and sorted(r['order'])==[0,1], 'two-port scope')
    ports = r['portCells']
    need(len(ports)==2 and len(set(ports))==2 and all(type(i) is int and 0<=i<n and active[i] for i in ports), 'port identity')
    pa, fq = r['paPerUnit'], r['fPerQ']
    need(math.isfinite(pa) and pa>0 and math.isfinite(fq) and fq>0,'unit scales')
    raw = np.asarray(r['packedY'],dtype=float)
    f0 = np.asarray(r['f0'],dtype=float)
    need(raw.shape==(4,) and f0.shape==(2,) and np.isfinite(raw).all() and np.isfinite(f0).all(), 'response')
    y = np.zeros((2,2)); order = r['order']; y[np.ix_(order,order)] = raw.reshape(2,2)
    flow = f0 + y @ p[ports].astype(float)
    for key in ('recordedFlow','exactFlow'):
        a = np.asarray(r[key],dtype=float)
        need(a.shape==(2,) and np.isfinite(a).all() and np.allclose(a,flow,rtol=1e-9,atol=1e-10),key+' vs reconstructed affine flow')
    need(r['recordedFlow']==r['exactFlow'] and r['recordedPressure']==p[ports].tolist(),'actual Record identity')
    # Match the represented sequential binary32 diagonal; accumulate equation
    # products in float64. Unlike the existing normalized metric, this is
    # the unscaled Pa-equivalent residual used in B03b's historical screen.
    diag = (x[c-1]+x[c]+z[c-w]+z[c]+alpha[c]+beta[c]).astype(float)
    need(np.all(diag>0),'nonpositive diagonal')
    rr = rhs[c].astype(float)+alpha[c].astype(float)*pn[c].astype(float)-diag*p[c].astype(float)
    for shift, face in ((-1,x[c-1]),(1,x[c]),(-w,z[c-w]),(w,z[c])):
        rr += face.astype(float)*p[c+shift].astype(float)
    rr[np.searchsorted(c,ports)] -= flow
    unscaled = rr*pa; normalized = unscaled/diag
    def metrics(a): return dict(rmsPa=float(np.sqrt(np.mean(a*a))),maxPa=float(np.max(np.abs(a))))
    direct = reference(r,r,w,h)
    need(math.isclose(metrics(normalized)['rmsPa'],direct['control_res_rms_pa'],rel_tol=1e-8,abs_tol=1e-10)
         and math.isclose(metrics(normalized)['maxPa'],direct['control_res_max_pa'],rel_tol=1e-8,abs_tol=1e-10), 'independent residual disagreement')
    return dict(active=len(c),unscaled=metrics(unscaled),normalized=metrics(normalized),reference=direct)


def audit_projection(r):
    need(r.get('protocol')=='b06-v1-projection' and r.get('arm')=='Default' and r.get('solve')==1 and r.get('generation')==1,
         'not the proposed B06 record protocol')
    need(r.get('ambientPa')==2000 and r.get('sweeps')==24 and r.get('coarse') is True,
         'low-pressure SOR scope')
    need(not r.get('nozzlePumps') and 'baseRhs' not in r and r.get('f0')==[0,0], 'passive projection scope')
    receipt=check_selected(r)
    need(any(t['mask'] & 1 for t in receipt),'no actual atmospheric coefficient change')
    need(all(a['baseRhs']==a['rhs'] for a in r['epochAudit']), 'passive RHS receipts differ')
    need(r.get('width')==r.get('height')==250 and sorted(r.get('portCells',[]))==[2578,2585], 'projection fixture grid/ports')
    return dict(disposition='ROW_WITNESS_ONLY_NOT_B06_ACCEPTANCE',transitions=receipt,terminal=row_math(r))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path);p.add_argument('--row-math-only',action='store_true');a=p.parse_args()
    r=json.loads(a.record.read_text(encoding='utf-8-sig'))
    print(json.dumps(row_math(r) if a.row_math_only else audit_projection(r),allow_nan=False))

if __name__=='__main__': main()
