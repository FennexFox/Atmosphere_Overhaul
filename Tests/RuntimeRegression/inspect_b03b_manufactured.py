"""Detached native choke probe: audit raw states, never authorize a solver."""
import argparse
from array import array
import io
import json
from pathlib import Path
import zipfile

from inspect_b03b_baseline import check_files, jread, need
from inspect_b03b_observation import (Reader, FIELDS, f32, read_state, state_equal,
    replay, mismatch, inspect_observation, inspect_observed_bundle, CAP)

AMBIENT, DEPRESSION, VELOCITY, TEMPERATURE = 2000., -1000., 1., 20.


def target(h, state):
    w,height=h['width'],h['height']
    for z in range(1,height-1):
        for x in range(1,w-1):
            i=z*w+x
            if h['mask'][i]<=0 or h['enc'][i]<=0:continue
            for axis,key in ((0,'X'),(1,'Z')):
                if (axis==0 and x>=w-2) or (axis==1 and z>=height-2):continue
                nb=i+(1 if axis==0 else w)
                if h['mask'][nb]<=0 or h['enc'][nb]<=0 or state[key][i]<.5:continue
                if i not in h['ports'] and nb not in h['ports']:return i*2+axis
    raise ValueError('manufactured internal face missing')


def inputs(h, code):
    n=h['n'];i=code>>1;axis=code&1;nb=i+(h['width'] if axis else 1)
    p=array('f',[0.])*n; p[nb]=f32(DEPRESSION/h['toPa'])
    vx=array('f',[0.])*n;vz=array('f',[0.])*n
    v=vz if axis else vx;v[i]=v[nb]=VELOCITY
    return p,vx,vz,array('f',[TEMPERATURE])*n


def inspect_manufactured(data,h,nominal,launch):
    r=Reader(data);n=h['n']
    need(launch.get('b03bManufactured') is True and launch.get('b03bObserve') is True,'manufactured request missing')
    need(r.i32()==0x4230334D,'manufactured magic')
    version=r.i32();need(version in (1,2) and version==h.get('resetVersion',1),'manufactured schema/observer version')
    need(r.string().lower()==h['mvid'].lower() and r.string()==h['runId'],'manufactured run identity')
    code=r.i32();need(code==target(h,nominal),'manufactured target identity')
    need(tuple(r.f32() for _ in range(4))==(AMBIENT,DEPRESSION,VELOCITY,TEMPERATURE),'manufactured input identity')
    state=read_state(r,n);need(state_equal(state,nominal),'manufactured initial state differs from nominal restore')
    need(not state['any'] and all(v==1 for key in ('mx','mz','ms') for v in state[key]) and mismatch(h,state)==0,'manufactured initial state not unit')
    synthetic=dict(h,ambient=AMBIENT)
    p,vx,vz,t=inputs(h,code)
    i=code>>1;nb=i+(h['width'] if code&1 else 1);mk,rep=('mz','Z') if code&1 else ('mx','X')
    results=[]
    for step in range(3):
        need(r.i32()==step,'manufactured step order')
        expected_before=dict(state)
        if step==1:p=array('f',[0.])*n
        if step==2:expected_before['stamp']=-2147483648
        before=read_state(r,n);need(state_equal(before,expected_before),'manufactured state continuity')
        reported=r.f32();after=read_state(r,n)
        expected,change,reset=replay(synthetic,before,p,vx,vz,t)
        need(state_equal(after,expected),'manufactured independent replay mismatch')
        need(reported==change,'manufactured reported change mismatch')
        count={key:sum(a!=b for a,b in zip(before[key],after[key])) for key in FIELDS}
        bad=mismatch(h,after);factor=after[mk][i]
        if step==0:
            need(f32(.0001)<factor<.1 and count[rep]>0 and count['rhs']>0 and after['rhs'][i]>before['rhs'][i] and bad==0,'manufactured nonunit/RHS transition missing')
        elif step==1:
            need(not reset and factor==f32(before[mk][i]*2) and factor<.2 and count['rhs']>0 and after['rhs'][i]<before['rhs'][i] and bad==0,'manufactured recovery missing')
        elif version==1:
            need(reset and reported==0 and factor==1 and not after['any'] and bad>0 and after[rep][i]<h['bz' if code&1 else 'bx'][i] and all(count[key]==0 for key in ('X','Z','beta','rhs')),'expected stale representation not reproduced')
        else:
            need(reset and reported>0 and factor==1 and not after['any'] and bad==0 and after[rep][i]==h['bz' if code&1 else 'bx'][i] and count[rep]>0 and count['rhs']>0,'reset reconciliation/repack missing')
            # No new pressure forcing in the reset step. Prior rounded stores
            # can leave tiny RHS roundoff; do not require a false bitwise inverse.
            need(all(abs(a-b)<=max(1.,abs(a),abs(b))*2**-20 for a,b in zip(after['rhs'],nominal['rhs'])),'reset RHS drift exceeds frozen roundoff bound')
        results.append(dict(step=('nonunit','recovery','forced-reset')[step],factor=factor,face=after[rep][i],rhsAtTarget=after['rhs'][i],rhsAtNeighbour=after['rhs'][nb],reportedChange=reported,reset=reset,changed=count,representationMismatch=bad))
        state=after
    need(r.flag(),'manufactured rollback flag')
    need(state_equal(read_state(r,n),nominal),'manufactured rollback state')
    need(r.u8()==255 and r.f.read()==b'','manufactured trailer')
    return dict(runId=h['runId'],solver=h['solver'],sweeps=h['sweeps'],targetCode=code,targetCell=i,neighbourCell=nb,
                syntheticAmbientPa=AMBIENT,syntheticGaugePa=DEPRESSION,syntheticVelocity=VELOCITY,
                syntheticTemperatureC=TEMPERATURE,steps=results,restored=True,forcedResetDefectReproduced=(version==1),candidateAuthorized=False,
                **({'resetReconciled':True} if version==2 else {}))


def inspect_pair(data, observation, launch, trace):
    capture={};inspect_observation(observation,launch,trace,capture=capture)
    return inspect_manufactured(data,capture['header'],capture['state'],launch)


def inspect_manufactured_export(path,observed):
    out=[]
    with zipfile.ZipFile(path) as z:
        for arm in observed['observations']:
            pre=arm['runId']+'/';names=[pre+'result/b03b-manufactured.bin',pre+'result/b03b-observation.bin']
            need(all(z.getinfo(name).file_size<=CAP for name in names),'manufactured evidence cap')
            proof=inspect_pair(z.read(names[0]),z.read(names[1]),jread(z,pre+'launcher.json'),jread(z,pre+'result/matrix-trace.json'))
            need(proof['runId']==arm['runId'] and proof['solver']==arm['solver'] and proof['sweeps']==arm['sweeps'],'manufactured arm binding')
            out.append(proof)
    need(len(out)==4 and len({x['targetCode'] for x in out})==1,'manufactured matrix/target mismatch')
    need(len({x['forcedResetDefectReproduced'] for x in out})==1,'mixed manufactured schema')
    return dict(status='DETACHED_MANUFACTURED_ONLY',candidateAuthorized=False,arms=out)


def inspect_bundle(path):
    observed=inspect_observed_bundle(path)
    with zipfile.ZipFile(path) as z:
        check_files(z,jread(z,'manifest.json'));result=jread(z,'result.json')
        need(result['status']=='MANUFACTURED_COLLECTED' and result['manufacturedChoke'] is True,'manufactured bundle incomplete')
        out=inspect_manufactured_export(io.BytesIO(z.read('runtime.zip')),observed)
        need(out==jread(z,'manufactured-metrics.json'),'manufactured summary mismatch')
        for arm in out['arms']:
            need(arm==jread(z,f"{arm['solver']}-{arm['sweeps']}-manufactured.json"),'manufactured per-arm mismatch')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);a=p.parse_args()
    print(json.dumps(inspect_bundle(a.archive),indent=2,allow_nan=False))
