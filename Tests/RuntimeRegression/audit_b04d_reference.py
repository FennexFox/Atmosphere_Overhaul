"""Offline sparse reference for B04 actual represented rows (numpy/scipy required).
Not imported by RimWorld runner; run on exported evidence. Fixed linearization,
not a nonlinear trajectory or physical-truth reference.
Usage: python audit_b04d_reference.py <outer evidence.zip> <control|candidate>
"""
import io
import json
import math
import sys
import zipfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

SELECTED=(1,10,11,30,31,40)
# RMS pressure error, max pressure error, RMS residual, max residual (Pa),
# max flow error (Q); fixed before any candidate evidence.
LIMITS={'R05':(3,85,.02,1.0,1.3),'R06':(1,16,.001,.04,.01),'R07':(1,16,.001,.04,.01),'R08':(1,16,.001,.04,.01)}

def reference(a,b,w,h):
    N=w*h
    def arr(k):
        x=np.array(a[k],dtype=np.float32)
        if x.shape!=(N,) or not np.isfinite(x).all(): raise ValueError('invalid '+k)
        return x
    mask=arr('mask'); c=np.arange(N); c=c[(mask>0)&(c%w>0)&(c%w<w-1)&(c//w>0)&(c//w<h-1)]; idx=np.full(N,-1);idx[c]=np.arange(len(c))
    x,z,alpha,beta,pn,rhs=[arr(k) for k in ('x','z','alpha','beta','pn','rhs')]
    # Keep native left-associative float32 diagonal. Remaining equation terms
    # are the exact represented operands accumulated in float64.
    diag=(x[c-1]+x[c]+z[c-w]+z[c]+alpha[c]+beta[c]).astype(float)
    rows=[np.arange(len(c))]; cols=[np.arange(len(c))]; vals=[diag]
    v=rhs[c].astype(float)+alpha[c].astype(float)*pn[c].astype(float)
    for shift,face in [(-1,x[c-1]),(1,x[c]),(-w,z[c-w]),(w,z[c])]:
        good=idx[c+shift]>=0;rows.append(np.arange(len(c))[good]);cols.append(idx[c[good]+shift]);vals.append(-face[good].astype(float))
    ports=np.array(a['portCells']); op=np.array(a['open'],bool); Y=np.zeros((len(ports),len(ports))); f0=np.array(a['f0'])
    for k,m in enumerate(a['counts']):
        members=a['order'][a['starts'][k]:a['starts'][k]+m];off=a['offsets'][k];Y[np.ix_(members,members)]=np.array(a['packedY'][off:off+m*m]).reshape(m,m)
    for g in np.flatnonzero(op):
        if idx[ports[g]]<0: raise ValueError('active fixed port')
        v[idx[ports[g]]]-=f0[g]
        for j in np.flatnonzero(op):
            rows.append(np.array([idx[ports[g]]]));cols.append(np.array([idx[ports[j]]]));vals.append(np.array([Y[g,j]]))
    B=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(len(c),len(c))).tocsr()
    p0=np.array(a['pressure']); rec=np.array(b['pressure']);
    if np.any(p0[idx<0]!=0) or np.any(rec[idx<0]!=0): raise ValueError('nonzero fixed pressure: reference scope')
    if np.min(diag)<=0 or np.min(np.asarray(B.sum(axis=1)))<=0: raise ValueError('nonpositive represented row margin')
    sol=spsolve(B,v); refres=v-B@sol
    if not np.isfinite(sol).all(): raise ValueError('nonfinite direct solution')
    pa=a['paPerUnit'];fq=a['fPerQ'];pfull=np.zeros(N);pfull[c]=sol;fref=f0+Y@pfull[ports];rr=v-B@rec[c];r0=v-B@p0[c]
    out=dict(active=len(c),min_diag=float(diag.min()),min_rowsum=float(np.asarray(B.sum(axis=1)).min()),ref_res_max_pa=float(np.max(abs(refres/diag))*pa),ref_max_pa=float(np.max(abs(sol))*pa),ref_max_q=float(np.max(abs(fref))/fq),initial_max_pa=float(np.max(abs(p0))*pa),initial_max_q=float(np.max(np.abs(a['exactFlow']))/fq),control_error_rms_pa=float(np.sqrt(np.mean((rec[c]-sol)**2))*pa),control_error_max_pa=float(np.max(abs(rec[c]-sol))*pa),control_res_rms_pa=float(np.sqrt(np.mean((rr/diag)**2))*pa),control_res_max_pa=float(np.max(abs(rr/diag))*pa),initial_res_rms_pa=float(np.sqrt(np.mean((r0/diag)**2))*pa),control_flow_error_q=float(np.max(abs(np.array(b['exactFlow'])-fref))/fq),control_max_q=float(np.max(np.abs(b['exactFlow']))/fq),control_max_pa=float(np.max(abs(rec))*pa))
    if out['ref_res_max_pa']>1e-8: raise ValueError('direct reference residual')
    return out

def main():
    path,kind=sys.argv[1:3]; results=[]
    if kind not in ('control','candidate'): raise ValueError('mode')
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.endswith('.zip') or n[:3] not in LIMITS: continue
            arm=n[:3]
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as q:
                r=json.loads(q.read('manifest.json'))['runs'][0];prefix=r['runId']+'/result/'
                if kind=='control':
                    t=json.loads(q.read(prefix+'matrix-trace.json').decode('utf-8-sig'));w,h=t['width'],t['height']
                    samples=t['b04ControlRows']['samples']; pairs=list(zip(samples[::2],samples[1::2]))
                    for a,b in pairs:
                        out=reference(a,b,w,h);out['groups']=len(next(v for v in t['corrections'] if v['solve']==a['solve'])['groups']);results.append(dict(scenario=arm,solve=a['solve'],**out))
                else:
                    for i in SELECTED:
                        a=json.loads(q.read(prefix+f'b04-record-{i:04d}.json').decode('utf-8-sig')); out=reference(a,a,a['width'],a['height']);keys=('control_error_rms_pa','control_error_max_pa','control_res_rms_pa','control_res_max_pa','control_flow_error_q');out['within_pretrial_reference_limits']=all(out[k]<=lim for k,lim in zip(keys,LIMITS[arm]));results.append(dict(scenario=arm,solve=i,**out))
    print(json.dumps(results,indent=2,allow_nan=False))
    if kind=='control' and len(results)!=24: raise ValueError('control coverage')
    if kind=='candidate' and (len(results)!=24 or not all(r['within_pretrial_reference_limits'] for r in results)): return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
