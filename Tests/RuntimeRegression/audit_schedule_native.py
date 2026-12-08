"""Fast native-history replay and matched-budget offline interventions.

NumPy binary32 ufuncs are separated at every source rounding boundary.
This is not exact rational arithmetic for the sweep; native stage equality
and independent rational sweep spot checks are required. Energy signs use
exact dyadic arithmetic through the existing comparison and Model helpers.
"""
import hashlib
from fractions import Fraction as F
from pathlib import Path

from audit_coarse_arithmetic import correction
from audit_correction_schedule import energy_change, validate_schedule
from audit_roundoff_history import Model, f32
from audit_sor_arithmetic import sweep as exact_sweep
from compare_atmospheric_roundoff import compare_roots
from inspect_atmospheric_correction import inspect_root as inspect_atmospheric
from inspect_frozen_pressure import load, require


def verify_export(root, *, allow_mixed_base=False):
    root=Path(root)
    manifest=load(root/'manifest.json')
    require(manifest['schema']=='ao.regression-export.v1', 'export schema')
    allowed=[]
    if allow_mixed_base:
        bases={r['baseSaveSha256'] for r in manifest['runs']}
        require(all(isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdefABCDEF' for c in v) for v in bases), 'invalid base hash')
        if len(bases)>1:
            allowed=['Mixed baseSaveSha256: '+', '.join(sorted(bases))]
    require(manifest['warnings']==allowed, 'unexpected export warnings')
    seen=set(); runs=set()
    for run in manifest['runs']:
        rid=run['runId']
        require(Path(rid).name==rid and rid not in runs, 'duplicate/invalid run ID')
        runs.add(rid)
        for file in run['files']:
            rel=Path(rid)/file['path']
            require(not rel.is_absolute() and '..' not in rel.parts and rel not in seen, 'invalid manifest path')
            seen.add(rel)
            b=(root/rel).read_bytes()
            require(len(b)==file['bytes'] and hashlib.sha256(b).hexdigest()==file['sha256'], 'export integrity: '+str(rel))
    if allow_mixed_base:
        for run in manifest['runs']:
            launcher=load(root/run['runId']/'launcher.json')
            require(launcher['baseSaveSha256']==run['baseSaveSha256'], 'manifest base identity')
    require(seen=={p.relative_to(root) for p in root.rglob('*') if p.is_file() and p!=root/'manifest.json'}, 'unlisted export file')
    return len(seen)


def sweep32(rows,width,omega,pressure,packed):
    import numpy as np
    a=np.asarray(rows,dtype=np.float32)
    p=np.array(pressure,dtype=np.float32)
    om=np.asarray(omega,dtype=np.float32)
    ids=[r[0] for r in rows]; slots={c:i for i,c in enumerate(ids)}
    colors=np.array([(c%width+c//width)%2 for c in ids]); faces=a[:,9:13]
    diag=faces[:,0]+faces[:,1]; diag=diag+faces[:,2]; diag=diag+faces[:,3]
    diag=diag+a[:,3]; diag=diag+a[:,4]
    require(np.array_equal(diag,a[:,13]) and np.all(diag>0), 'diagonal mismatch')
    const=a[:,6]+a[:,3]*a[:,5]
    idx=np.array([[slots.get(j,0) for j in (c-1,c+1,c-width,c+width)] for c in ids])
    for color in (0,1):
        mask=colors==color; n=p[idx[mask]]; f=faces[mask]; w=om[mask]; old=p[mask]; c=const[mask]; d=diag[mask]
        if packed:
            k=w/d; v=(np.float32(1)-w)*old+c*k; terms=(f*k[:,None])*n
            for i in range(4): v=v+terms[:,i]
        else:
            v=c.copy(); terms=f*n
            for i in range(4): v=v+terms[:,i]
            v=old+w*(v/d-old)
        p[mask]=v
    require(np.all(np.isfinite(p)), 'nonfinite sweep')
    return p.astype(float).tolist()


def simulate_fast(data,schedule,legacy,*,max_aggregates=16):
    schedule=validate_schedule(schedule)
    require(data['sweeps']==24 and type(legacy) is bool, 'unsupported work budget')
    rows=data['before']; width=data['width']; omega=data['roundoffHistory']['omega']
    model=Model(rows,width,omega,max_aggregates=max_aggregates); p=[r[7] for r in rows]; cs=[]; ss=[]
    for k in range(1,25):
        q=sweep32(rows,width,omega,p,legacy)
        g=energy_change(model,p,q)
        ss.append(dict(sweep=k,exactEnergyChange=str(g),energyChange=float(g))); p=q
        if k in schedule:
            q,_,_=correction(rows,width,p,legacy,max_aggregates=max_aggregates); g=energy_change(model,p,q)
            cs.append(dict(sweep=k,exactEnergyChange=str(g),energyChange=float(g))); p=q
    return [r[:7]+[v]+r[8:] for r,v in zip(rows,p)],cs,ss


def replay_native(data,legacy,coupled=None,*,max_aggregates=16):
    rows=data['before']; width=data['width']; h=data['roundoffHistory']; omega=h['omega']
    require(data['sweeps']==24 and data['path']==('PackedSor' if legacy else 'CoupledCoarseSor'), 'native path')
    require(h['schema']=='ao.frozen-roundoff-history.v1' and h['error'] is None, 'history capture')
    Model(rows,width,omega,max_aggregates=max_aggregates)
    require(len(rows)==297 and len(data['physicalFaces'])==len(rows) and all(r[9:13]==f for r,f in zip(rows,data['physicalFaces'])) and not set(r[0] for r in rows)&set(data['ports']), 'unsupported closed geometry')
    from frozen_schedule import post_smooth, correction_schedule, terminal_projection
    post = post_smooth(data)
    require(not post or not legacy, 'post-smoothing on legacy')
    terminal = terminal_projection(data)
    schedule = correction_schedule(24, post)
    expected=[(k,s) for k in range(1,25) for s in (('beforeSweep','afterSweep','afterCorrection') if k in schedule else ('beforeSweep','afterSweep'))]
    if terminal: expected.append((24,'afterTerminal'))
    require([(s['sweep'],s['stage']) for s in h['stages']]==expected, 'stage schedule')
    stages={(s['sweep'],s['stage']):s['p'] for s in h['stages']}
    for p in stages.values():
        require(len(p)==len(rows), 'stage length')
        for v in p: f32(v)
    regions={}
    if not legacy:
        require(coupled is not None, 'missing coupled evidence')
        for s in coupled['snapshots']:
            if s['stage']!='before': continue
            r=[v for v in s['atmosphericCorrection']['regions'] if [x[0] for x in v['rowsBefore']]==[x[0] for x in rows]]
            require(len(r)==1 and r[0]['status']=='Accepted', 'unsupported native correction')
            regions[s['sweep']]=r[0]
        require(set(regions)==set(schedule), 'native correction coverage')
    p=[r[7] for r in rows]
    for k in range(1,25):
        require(p==stages[k,'beforeSweep'], 'recursive sweep input')
        q=sweep32(rows,width,omega,p,legacy)
        if k in set(schedule)|{1,24}:
            require(q==list(map(float,exact_sweep(rows,width,omega,p,legacy))), 'independent rational spot-check mismatch')
        require(q==stages[k,'afterSweep'], 'recursive sweep output'); p=q
        if k in schedule:
            p,shifts,constant=correction(rows,width,p,legacy,max_aggregates=max_aggregates)
            require(p==stages[k,'afterCorrection'], 'recursive correction output')
            if not legacy:
                r=regions[k]
                require([x[7] for x in r['rowsBefore']]==q and r['pressureAfter']==p and r['aggregateShifts']==shifts and r['constantShift']==constant, 'native coarse evidence')
    if terminal:
        from terminal_projection_reference import verify_terminal
        snapshots=coupled['snapshots']
        require(snapshots[-3]['stage']=='postSmooth' and snapshots[-2]['stage']=='terminal', 'terminal evidence sequence')
        require(p==[r[7] for r in snapshots[-3]['isolated']], 'preterminal native endpoint')
        verify_terminal(snapshots[-3],snapshots[-2])
        p=stages[24,'afterTerminal']
        require(p==[r[7] for r in snapshots[-2]['isolated']], 'terminal history/snapshot mismatch')
    require(p==[r[7] for r in data['after']], 'native endpoint')
    return (27+int(terminal))*len(rows)


def audit_native_pair(legacy,candidate):
    proof=compare_roots(legacy,candidate); inspect_atmospheric(candidate)
    l,c=(load(root/'result'/'frozen-pressure.json') for root in (legacy,candidate))
    require(l['roundoffHistory']['omega']==c['roundoffHistory']['omega'], 'omega mismatch')
    proof['nativeCellsReplayed']=replay_native(l,True)+replay_native(c,False,load(candidate/'result'/'frozen-coupled.json'))
    return proof
