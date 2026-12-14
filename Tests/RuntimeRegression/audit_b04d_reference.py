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

def reference(a,b,w,h,*,regions=None):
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
    active='baseRhs' in a
    jet=a.get('protocol')=='b05-v4-jet'
    if jet:
        ps=a['nozzlePumps']; n=len(ps); U=np.zeros((len(c),n)); inlet=np.zeros(len(c)); outlets=[]
        first=ps[0]; inlet[idx[first['footprint']]]=first['weights']
        for j,pump in enumerate(ps):
            if pump['pinInlet'] or pump['pinOutlet'] or pump['footprint']!=first['footprint'] or pump['weights']!=first['weights'] or idx[pump['outlet']]<0 or any(idx[k]<0 for k in pump['footprint']): raise ValueError('real jet reference scope')
            U[:,j]=-inlet; outlets.append(idx[pump['outlet']]); U[outlets[-1],j]+=1.
        base=arr('baseRhs'); vbase=v-(rhs[c].astype(float)-base[c].astype(float))
        direct=spsolve(B,np.column_stack((vbase,U))); free=direct[:,0]; response=direct[:,1:]
        requested=np.array([p['requested'] for p in ps]); head=np.array([p['head'] for p in ps]); swept=np.array([p['sweptPerPa'] for p in ps]); ambient=a['nozzleAmbientPa']; scale=a['nozzlePaPerUnit']
        af=inlet@free; ar=inlet@response; bf=free[outlets]; br=response[outlets,:]
        def law(q):
            aa=af+ar@q; bb=bf+br@q
            return np.minimum(np.clip(requested-(requested/head)*(bb-aa),0.,requested),swept*max(0.,ambient+aa*scale))
        from scipy.optimize import root
        result=root(lambda q:q-law(q),np.zeros(n),tol=1e-11)
        qref=result.x
        if not np.isfinite(qref).all() or np.max(abs(qref-law(qref)))>1e-10 or np.min(qref)<-1e-10 or np.max(qref-requested)>1e-10: raise ValueError('real jet nonlinear reference did not close')
        sol=free+response@qref; refres=vbase+U@qref-B@sol
    elif active:
        pump=a['nozzlePumps'][0]
        if pump['pinInlet'] or pump['pinOutlet'] or pump['sweptPerPa']!=0: raise ValueError('unsupported reference pump')
        source=np.zeros(N); inlet=pump['footprint'] or [pump['inlet']]; weights=pump['weights'] or [1.]
        source[inlet]=-np.array(weights); source[pump['outlet']]+=1.
        ns=source[c]; base=arr('baseRhs'); vbase=v-(rhs[c].astype(float)-base[c].astype(float))
        # Solve two RHS against the same raw represented B; scalar clipped
        # law yields the coupled reference without iteration/legacy split.
        direct=spsolve(B,np.column_stack((vbase,ns))); base_pressure,p1=direct.T
        g=pump['requested']/pump['head']; qref=float(np.clip((pump['requested']-g*(ns@base_pressure))/(1+g*(ns@p1)),0,pump['requested']))
        sol=base_pressure+p1*qref; refres=vbase+ns*qref-B@sol
    else:
        sol=spsolve(B,v); refres=v-B@sol
    if not np.isfinite(sol).all(): raise ValueError('nonfinite direct solution')
    pa=a['paPerUnit'];fq=a['fPerQ'];pfull=np.zeros(N);pfull[c]=sol;fref=f0+Y@pfull[ports];rr=v-B@rec[c];r0=v-B@p0[c]
    out=dict(active=len(c),min_diag=float(diag.min()),min_rowsum=float(np.asarray(B.sum(axis=1)).min()),ref_res_max_pa=float(np.max(abs(refres/diag))*pa),ref_max_pa=float(np.max(abs(sol))*pa),ref_max_q=float(np.max(abs(fref))/fq),initial_max_pa=float(np.max(abs(p0))*pa),initial_max_q=float(np.max(np.abs(a['exactFlow']))/fq),control_error_rms_pa=float(np.sqrt(np.mean((rec[c]-sol)**2))*pa),control_error_max_pa=float(np.max(abs(rec[c]-sol))*pa),control_res_rms_pa=float(np.sqrt(np.mean((rr/diag)**2))*pa),control_res_max_pa=float(np.max(abs(rr/diag))*pa),initial_res_rms_pa=float(np.sqrt(np.mean((r0/diag)**2))*pa),control_flow_error_q=float(np.max(abs(np.array(b['exactFlow'])-fref))/fq),control_max_q=float(np.max(np.abs(b['exactFlow']))/fq),control_max_pa=float(np.max(abs(rec))*pa))
    if jet: out.update(refRates=qref.tolist(),rateError=float(np.max(abs(qref-np.array([p['rate'] for p in ps])))))
    elif active: out.update(refRate=qref,rateError=abs(pump['rate']-qref))
    if regions is not None:
        regional = {}
        for name, cells in regions.items():
            if not cells or not all(type(cell) is int and 0 <= cell < N and idx[cell] >= 0 for cell in cells):
                raise ValueError(f'inactive or missing reference cells: {name}')
            selected = np.asarray(sorted(cells))
            errors = (rec[selected] - pfull[selected]) * pa
            residual = rr[idx[selected]] / diag[idx[selected]] * pa
            if not np.isfinite(errors).all() or not np.isfinite(residual).all():
                raise ValueError(f'nonfinite selected reference values: {name}')
            regional[name] = dict(cells=len(selected), pressureErrorRmsPa=float(np.sqrt(np.mean(errors**2))),
                                  pressureErrorMaxPa=float(np.max(abs(errors))),
                                  scaledResidualMaxPa=float(np.max(abs(residual))))
        out['regions'] = regional
    if out['ref_res_max_pa']>1e-8: raise ValueError('direct reference residual')
    return out

def require_coverage(results):
    keys=[(r['scenario'],r['solve']) for r in results]
    expected={(arm,i) for arm in LIMITS for i in SELECTED}
    if len(keys)!=len(expected) or set(keys)!=expected:
        raise ValueError('scenario/solve coverage')


def control_pairs(samples):
    if len(samples)!=2*len(SELECTED): raise ValueError('control sample coverage')
    pairs=list(zip(samples[::2],samples[1::2]))
    for a,b in pairs:
        if a['stage']!='setup' or b['stage']!='recorded' or a['solve']!=b['solve']:
            raise ValueError('control setup/recorded solve identity')
    return pairs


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
                    if 'b04ControlRows' not in t: raise ValueError('missing control rows: '+n)
                    pairs=control_pairs(t['b04ControlRows']['samples'])
                    for a,b in pairs:
                        out=reference(a,b,w,h);out['groups']=len(next(v for v in t['corrections'] if v['solve']==a['solve'])['groups']);results.append(dict(scenario=arm,solve=a['solve'],**out))
                else:
                    for i in SELECTED:
                        a=json.loads(q.read(prefix+f'b04-record-{i:04d}.json').decode('utf-8-sig'))
                        if a['solve']!=i or a['arm']!=arm: raise ValueError('candidate receipt identity')
                        out=reference(a,a,a['width'],a['height']);keys=('control_error_rms_pa','control_error_max_pa','control_res_rms_pa','control_res_max_pa','control_flow_error_q');out['within_pretrial_reference_limits']=all(out[k]<=lim for k,lim in zip(keys,LIMITS[arm]));results.append(dict(scenario=arm,solve=i,**out))
    require_coverage(results)
    print(json.dumps(results,indent=2,allow_nan=False))
    if kind=='candidate' and not all(r['within_pretrial_reference_limits'] for r in results): return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
