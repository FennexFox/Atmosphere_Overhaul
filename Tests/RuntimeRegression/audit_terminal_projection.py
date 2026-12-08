"""Offline terminal constant-mode projection on validated 08g endpoints.

Extra work, not a native or matched-budget result. Duct projection holds the
external port fixed; it does not model subsequent full-map flow or transport.
"""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

from audit_multi_roundoff import uniform_storage_targets
from audit_schedule_native import verify_export
from audit_sor_arithmetic import round32
from compare_atmospheric_roundoff import compare_rows
from frozen_schedule import post_smooth
from inspect_atmospheric_correction import inspect_root as inspect_atmospheric
from inspect_frozen_coupled import _operator, _reference
from inspect_frozen_pressure import load, require


def constant_targets(p, shift, uniform):
    if uniform:
        targets, _ = uniform_storage_targets(p, [0]*len(p), [shift])
        require(all(round32(v)==v for v in targets), 'uniform target not representable')
        return targets
    return [round32(v+shift) for v in p]


def isolated(iso):
    import numpy as np
    rows=iso['after']; p=[F(r[7]) for r in rows]; width=iso['width']; scale=iso['toSolver']
    # Internal symmetric faces cancel in the sum, exactly.
    residual=sum(F(r[6])+F(r[3])*F(r[5])-(F(r[3])+F(r[4]))*v for r,v in zip(rows,p))
    storage=sum(F(r[3])+F(r[4]) for r in rows)
    shift=residual/storage
    A,b=_operator(np.array(rows),[r[0] for r in rows],width,iso['physicalFaces'])
    result=dict(shiftPa=float(shift)/scale,before=_reference(A,b,np.array(list(map(float,p))),scale))
    for name,uniform in [('direct',False),('uniform',True)]:
        q=constant_targets(p,shift,uniform)
        after=[r[:7]+[float(v)]+r[8:] for r,v in zip(rows,q)]
        gap=compare_rows(rows,rows,after,width,scale)
        result[name]=dict(after=_reference(A,b,np.array(list(map(float,q))),scale),
                          exactEnergyGap=gap['exactEnergyGap'],energyChange=gap['energyGap'],
                          nonAscent=F(gap['exactEnergyGap'])<=0)
    return result


def duct(iso,data):
    import numpy as np
    s=data['snapshots'][-1]; rows=s['duct']; ids=[r[0] for r in rows]; n=len(ids)
    width=iso['width']; scale=iso['toSolver']; ports=iso['ports']; slots={c:i for i,c in enumerate(ids)}
    # Exact conditional equation Bp=g from stored binary values. External
    # port pressures are frozen at their final recorded values.
    B=[[F(0) for _ in ids] for _ in ids];g=[];p=[F(r[7]) for r in rows]
    for i,r in enumerate(rows):
        B[i][i]=F(r[3])+F(r[4]);g.append(F(r[6])+F(r[3])*F(r[5]))
        for j,c in enumerate((ids[i]-1,ids[i]+1,ids[i]-width,ids[i]+width)):
            f=F(r[9+j]);B[i][i]+=f
            if f: B[i][slots[c]]-=f
    for j,c in enumerate(ports):
        if c not in slots: continue
        i=slots[c];g[i]-=F(s['F0'][j])
        for k,d in enumerate(ports):
            y=F(s['Y'][j][k])
            if d in slots: B[i][slots[d]]+=y
            else: g[i]-=y*F(s['portPressure'][k])
    r=[v-sum(a*b for a,b in zip(row,p)) for v,row in zip(g,B)]
    denom=sum(map(sum,B));require(denom>0,'nonpositive constant mode');shift=sum(r)/denom
    mat=np.array(B,dtype=float);rhs=np.array(g,dtype=float)
    result=dict(shiftPa=float(shift)/scale,before=_reference(mat,rhs,np.array(p,dtype=float),scale))
    for name,uniform in [('direct',False),('uniform',True)]:
        q=constant_targets(p,shift,uniform);d=[a-b for a,b in zip(q,p)]
        gap=-sum(a*b for a,b in zip(d,r))+sum(a*sum(v*w for v,w in zip(row,d)) for a,row in zip(d,B))/2
        result[name]=dict(after=_reference(mat,rhs,np.array(q,dtype=float),scale),exactEnergyGap=str(gap),
                          energyChange=float(gap),nonAscent=gap<=0)
    return result


def audit(root):
    files=verify_export(root);manifest=load(root/'manifest.json');result={}
    require(len(manifest['runs'])==12,'expected 12 original arms')
    for entry in manifest['runs']:
        run=root/entry['runId'];launch=load(run/'launcher.json')
        if not post_smooth(launch): continue
        pressure=launch['lobePressureDifferencePa'];require(pressure not in result,'duplicate post arm')
        inspect_atmospheric(run)
        iso=load(run/'result'/'frozen-pressure.json');data=load(run/'result'/'frozen-coupled.json')
        result[pressure]=dict(isolated=isolated(iso),duct=duct(iso,data))
    require(set(result)=={50,200,400,800},'missing post arm')
    return dict(filesVerified=files,scope='offline extra work; external duct port fixed; not native or transport',
                results=[dict(pressurePa=k,**v) for k,v in sorted(result.items())])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(audit(a.root),indent=2,allow_nan=False))
