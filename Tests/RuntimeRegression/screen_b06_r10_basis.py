"""Frozen terminal-row diagnostic of the R10 missing differential mode.

Not a Native replay, a new acceptance gate or a change to the 24-sweep budget.
Every arm starts from the same *completed* record and receives 24 additional
offline sweeps, with binary32 pressure stores, fixed represented coefficients
and three Galerkin corrections. Native interval energy bounds, intermediate
hard guards, ownership, nonlinear updates and transport are NOT reproduced.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from inspect_b06_r10_candidate import (REGIONS, SELECTED, passive, support,
    native_aggregate_partition, check_native_partition, regional_math, quality)
from inspect_affine_epoch import check_selected, check_masks, need
from audit_b06_projection import row_math

SOURCE_SHA = "6bef9663a49512332cb204f266c793df7d61a2a1679b3d94b326dfd5265bc35d"

def model(s):
    passive(s); support(s); check_selected(s)
    w=s['width']; n=w*s['height']; ids=np.arange(n)
    p,mask,x,z,a,b,pn,rhs,omega=[np.array(s[k],dtype=np.float32) for k in
        ('pressure','mask','x','z','alpha','beta','pn','rhs','omega')]
    c=ids[(mask>0)&(ids%w>0)&(ids%w<w-1)&(ids//w>0)&(ids//w<s['height']-1)]
    idx=np.full(n,-1);idx[c]=np.arange(len(c))
    need(np.all(p[idx<0]==0),'nonzero fixed pressure')
    d=x[c-1]+x[c]+z[c-w]+z[c]+a[c]+b[c]
    rows=[idx[c]];cols=[idx[c]];vs=[d.astype(float)]
    for shift,f in ((-1,x[c-1]),(1,x[c]),(-w,z[c-w]),(w,z[c])):
        good=idx[c+shift]>=0
        rows.append(idx[c[good]]);cols.append(idx[c[good]+shift]);vs.append(-f[good].astype(float))
    ports=np.array(s['portCells']); ip=idx[ports]; y=np.array(s['packedY']).reshape(2,2)
    f0=np.array(s['f0'])
    rows.append(np.repeat(ip,2));cols.append(np.tile(ip,2));vs.append(y.ravel())
    mat=coo_matrix((np.concatenate(vs),(np.concatenate(rows),np.concatenate(cols))),
                    shape=(len(c),len(c))).tocsr()
    need(np.max(abs((mat-mat.T).data),initial=0.)<=1e-12 and
         np.min(np.asarray(mat.sum(axis=1)))>0,'symmetric strictly dominant represented operator')
    v=rhs[c].astype(float)+a[c].astype(float)*pn[c].astype(float);v[ip]-=f0
    reg={k:np.asarray(REGIONS[k]) for k in ('A','B','corridor')}
    groups=[np.array(g['cells']) for g in s['groups']+s['atmosphericGroups']]
    big=next(g for g in groups if len(g)==297)
    small=[g for g in groups if len(g)!=297]
    aggregates=[np.array(g['cells']) for g in s['groups']]
    for g in s['atmosphericGroups']:
        aggregates.extend(np.asarray(a) for a in native_aggregate_partition(s,g['cells']))
    # Check against the actual fixture evidence, not just the anticipated sizes.
    check=dict(s,coarseGroups=[g.tolist() for g in aggregates])
    support(check,True); check_native_partition(check)
    bases={'current':groups,'threeRegion':small+list(reg.values()),'nativeAggregates':aggregates}
    ref=spsolve(mat,v)
    need(np.isfinite(ref).all(),'direct reference')
    colors=[c[((c%w+c//w)%2==color)&~np.isin(c,ports)] for color in (0,1)]
    block=mat[ip][:,ip].toarray()
    def met(p):
        r=v-mat@p[c].astype(float)
        # Keep represented sums separate from the historical face-form gate.
        state=dict(s,pressure=p.tolist(),recordedFlow=(f0+y@p[ports].astype(float)).tolist())
        face=regional_math(state)
        return dict(representedRms={k:float(np.sqrt(np.mean(r[idx[g]]**2))) for k,g in reg.items()},
                    representedSum={k:float(r[idx[g]].sum()) for k,g in reg.items()},
                    faceRms={k:face[k]['rms'] for k in reg},
                    errorRmsPa=float(np.sqrt(np.mean((p[c]-ref)**2))*s['paPerUnit']),
                    errorMaxPa=float(np.max(abs(p[c]-ref))*s['paPerUnit']))
    def coarse(p,Z,H):
        r=v-mat@p[c].astype(float); q=Z.T@r
        delta=np.linalg.solve(H,q); out=p.copy()
        out[c]=(p[c].astype(float)+Z@delta).astype(np.float32)
        change=out[c].astype(float)-p[c]
        energy=float(change@(.5*(mat@change)-r))
        return out,dict(projected=q.tolist(),shift=delta.tolist(),storedEnergy=energy)
    def smooth(p):
        for cc in colors:
            dd=x[cc-1]+x[cc]+z[cc-w]+z[cc]+a[cc]+b[cc]
            gs=(rhs[cc]+a[cc]*pn[cc]+p[cc-1]*x[cc-1]+p[cc+1]*x[cc]+p[cc-w]*z[cc-w]+p[cc+w]*z[cc])/dd
            p[cc]=p[cc]+omega[cc]*(gs-p[cc])
        r=v-mat@p[c].astype(float)
        p[ports]=(p[ports]+np.linalg.solve(block,r[ip])).astype(np.float32)
    out={'before':met(p),'basis':{}}
    for name,gs in bases.items():
        Z=np.zeros((len(c),len(gs)))
        for i,g in enumerate(gs):
            need(np.all(idx[g]>=0) and not np.any(Z[idx[g],:]),'disjoint active group')
            Z[idx[g],i]=1
        H=Z.T@(mat@Z)
        need(np.all(np.linalg.eigvalsh(H)>0),'coarse SPD')
        q,info=coarse(p,Z,H); q2=p.copy(); applied=[]
        for i in range(1,25):
            smooth(q2)
            if i in (8,16,24):
                trial,ci=coarse(q2,Z,H)
                # Approximate offline energy screen only, not Native interval certificate.
                if ci['storedEnergy']<=0: q2=trial; applied.append(i)
        out['basis'][name]=dict(groupSizes=[len(g) for g in gs],
            projection=info,immediate=met(q),after24=met(q2),applied=applied)
    return out

def audit(path):
    need(hashlib.sha256(path.read_bytes()).hexdigest()==SOURCE_SHA,'0004 archive identity')
    with zipfile.ZipFile(path) as outer:
        need(outer.testzip() is None,'outer CRC')
        man=json.loads(outer.read('manifest.json').decode('utf-8-sig'))
        for f in man:
            b=outer.read(f['name'])
            need(len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],'outer member')
        inner=[n for n in outer.namelist() if n.endswith('.zip')]
        need(len(inner)==1,'single native export')
        with zipfile.ZipFile(io.BytesIO(outer.read(inner[0]))) as zz:
            need(zz.testzip() is None,'inner CRC')
            m=json.loads(zz.read('manifest.json')); need(len(m['runs'])==1,'single run')
            run=m['runs'][0]; root=run['runId']+'/'
            need(run['runtimeStatus']=='completed' and run['measurementCompleted']==40
                 and run['scenario']=='R10' and run['solver']=='RhsOnly','run identity')
            for f in run['files']:
                b=zz.read(root+f['path'])
                need(len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],'inner member')
            refs=[]; cases=[]; masks=[]
            for i in range(1,41):
                s=json.loads(zz.read(root+f'result/b06-r10-record-{i:04d}.json'))
                need(s['protocol']=='b06-r10-v1' and s['solve']==s['generation']==i and s['runId']==run['runId'],'old Record identity')
                passive(s);support(s);masks.extend(check_masks(s))
                if i in SELECTED:
                    refs.append(dict(solve=i,terminal=row_math(s),regional=regional_math(s)))
                    cases.append(dict(solve=i,**model(s)))
            supplied=json.loads(outer.read('RhsOnly-candidate-review.json').decode('utf-8-sig'))
            original=quality(refs,supplied['physicalScreens'])
            need(original['referenceWithinGate'] and not original['regionalWithinGate'] and
                 original['physicalWithinScreen'],'preserve original HOLD')
            return dict(disposition='FROZEN_TERMINAL_SCREEN_NOT_NATIVE_REPLAY',
                outerMembers=len(man),innerMembers=len(run['files']),epochMasks={str(i):masks.count(i) for i in range(4)},
                originalQuality=original,references=refs,cases=cases)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args(); result=audit(a.archive); payload=json.dumps(result,indent=2,allow_nan=False)
    if a.output:
        need(a.output.resolve()!=a.archive.resolve() and not (a.output.exists() and a.output.samefile(a.archive)), 'report output aliases evidence archive')
        a.output.write_text(payload+'\n',encoding='utf-8')
    else: print(payload)

if __name__=='__main__':main()
