"""Counterfactual input screening for B03b, never a new solver/transport run.

Only the pressure input of an independently verified historical sample is
scaled. The captured velocity, temperature, base operator, topology and
pre-update multiplier state are held fixed. Each probe is independent.
No low-pressure live result or candidate acceptance is inferred.
"""
import argparse
from array import array
import io
import json
from pathlib import Path
import zipfile

from inspect_b03b_baseline import jread, need, sha
from inspect_b03b_manufactured import inspect_bundle
from inspect_b03b_observation import Reader, f32, read_header, read_state, read_sample, replay, mismatch, CAP

AMBIENTS = (1500, 2000, 3000, 4000)
SCALES = (1, 2, 4, 6, 8)
# Screening exclusions, NOT acceptance gates for a new Native experiment.
MAX_GAUGE = 2000.
MIN_ABSOLUTE = 1000.


def envelope(lo, hi, to_pa, scale, ambient):
    # Round the scaled pressure input to binary32 as in the actual replay.
    low = f32(f32(lo*scale)*to_pa)
    high = f32(f32(hi*scale)*to_pa)
    return dict(minAbsolutePa=f32(ambient+low),maxGaugePa=max(abs(low),abs(high)),
                admissible=f32(ambient+low)>=MIN_ABSOLUTE and max(abs(low),abs(high))<=MAX_GAUGE)


def screen_point(h, state, p, vx, vz, temp, ambient, scale):
    need(h.get('resetVersion')==2, 'require reconciled choke implementation')
    need(all(v==1 for k in ('mx','mz','ms') for v in state[k]), 'expected unit nominal factors')
    after,change,reset=replay(dict(h,ambient=f32(ambient)),state,
                              array('f',(v*scale for v in p)),vx,vz,temp)
    nonunit={k:sum(v<1 for v in after[k]) for k in ('mx','mz','ms')}
    need(mismatch(h,after)==0,'screened representation mismatch')
    return dict(nonunit=nonunit,minMultiplier=min(min(after[k]) for k in nonunit),
                change=change,reset=reset,rhsChanged=sum(a!=b for a,b in zip(state['rhs'],after['rhs'])))


def collect(data):
    # Caller has already independently verified all records and identities via
    # inspect_bundle. Here retain raw vectors without trusting JSON summaries.
    r=Reader(data);h=read_header(r);n=h['n'];total=h['sweeps']
    state=read_state(r,n);p0=read_sample(r,h,0,0)['p'];lo,hi=min(p0),max(p0)
    actual=[];hypothetical=[]
    def sample(stage,k):
        nonlocal lo,hi
        s=read_sample(r,h,stage,k);lo=min(lo,min(s['p']));hi=max(hi,max(s['p']));return s['p']
    def update(k,terminal):
        nonlocal state
        need(r.u8()==2 and r.i32()==k and r.flag()==terminal,'update cadence')
        p,vx,vz,t=[r.vec('f',n) for _ in range(4)];before=read_state(r,n);r.f32();after=read_state(r,n)
        actual.append((k,terminal,p,vx,vz,t,before));state=after
    for k in range(1,total+1):
        p=sample(1,k)
        if h['solver']=='Legacy' and (k%4==0 or k==total):update(k,False)
        if k in (8,16,total):p=sample(2,k)
        if h['solver']=='CoupledCoarse' and k in (4,8,12,16,20,total-1):
            hypothetical.append((k,p,state))
    sample(3,total);update(total,True)
    # CoupledCoarse has no actual iterative update. For its counterfactual
    # candidate checkpoints use terminal v/T, explicitly NOT measured there.
    _,_,_,vx,vz,t,_=actual[-1]
    points=[dict(sweep=k,kind='terminal' if term else 'actualUpdate',p=p,vx=x,vz=z,t=t0,state=s)
            for k,term,p,x,z,t0,s in actual]
    points.extend(dict(sweep=k,kind='hypotheticalCheckpoint',p=p,vx=vx,vz=vz,t=t,state=s)
                  for k,p,s in hypothetical)
    return h,lo,hi,points


def screen(path):
    verified=inspect_bundle(path)
    need(all(a.get('resetReconciled') is True and not a['forcedResetDefectReproduced'] for a in verified['arms']),
         'require accepted v2 detached reset proof')
    arms=[]
    with zipfile.ZipFile(path) as z:
        result=jread(z,'result.json')
        with zipfile.ZipFile(io.BytesIO(z.read('runtime.zip'))) as inner:
            for arm in verified['arms']:
                name=arm['runId']+'/result/b03b-observation.bin'
                need(inner.getinfo(name).file_size<=CAP,'observer size cap')
                h,lo,hi,points=collect(inner.read(name));cases=[]
                for ambient in AMBIENTS:
                    for scale in SCALES:
                        env=envelope(lo,hi,h['toPa'],scale,ambient)
                        row=dict(ambientPa=ambient,pressureScale=scale,**env,points=[])
                        if env['admissible']:
                            for q in points:
                                row['points'].append(dict(sweep=q['sweep'],kind=q['kind'],**screen_point(h,q['state'],q['p'],q['vx'],q['vz'],q['t'],ambient,scale)))
                        cases.append(row)
                arms.append(dict(runId=h['runId'],solver=h['solver'],sweeps=h['sweeps'],cases=cases))
    shortlisted=shortlist(arms)
    return dict(schema='ao.b03b-live-input-screen.v1',status='COUNTERFACTUAL_SCREEN_ONLY',candidateAuthorized=False,liveRun='NOT_RUN',
                archiveSha256=sha(Path(path).read_bytes()),assemblyMvid=result['assemblyMvid'],fixtureSha256=result['fixtureSha256'],
                exclusions=dict(maxGaugePa=MAX_GAUGE,minAbsolutePa=MIN_ABSOLUTE),shortlist=shortlisted,arms=arms)


def shortlist(arms):
    need({(a['solver'],a['sweeps']) for a in arms}=={('Legacy',23),('Legacy',24),('CoupledCoarse',23),('CoupledCoarse',24)} and len(arms)==4,'four matched arms required')
    shortlisted=[]
    for ambient in AMBIENTS:
        for scale in SCALES:
            matches=[next(c for c in a['cases'] if (c['ambientPa'],c['pressureScale'])==(ambient,scale)) for a in arms]
            if not all(c['admissible'] for c in matches):continue
            legacy=[(a,c) for a,c in zip(arms,matches) if a['solver']=='Legacy']
            if all(any(p['kind']=='actualUpdate' and p['minMultiplier']<1 for p in c['points']) for _,c in legacy):
                shortlisted.append(dict(ambientPa=ambient,pressureScale=scale,
                    maxGaugePa=max(c['maxGaugePa'] for c in matches),minAbsolutePa=min(c['minAbsolutePa'] for c in matches),
                    coupledCheckpointSignal=all(any(p['kind']=='hypotheticalCheckpoint' and p['minMultiplier']<1 for p in c['points']) for a,c in zip(arms,matches) if a['solver']=='CoupledCoarse'),
                    legacyJointRhsSignal=all(any(p['kind']=='actualUpdate' and p['minMultiplier']<1 and p['rhsChanged']>0 for p in c['points']) for _,c in legacy),
                    coupledCheckpointJointRhsSignal=all(any(p['kind']=='hypotheticalCheckpoint' and p['minMultiplier']<1 and p['rhsChanged']>0 for p in c['points']) for a,c in zip(arms,matches) if a['solver']=='CoupledCoarse')))
    return shortlisted


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    value=json.dumps(screen(a.archive),indent=2,allow_nan=False)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(value)
    else:print(value,end='')
