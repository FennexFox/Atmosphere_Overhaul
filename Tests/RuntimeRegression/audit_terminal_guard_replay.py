"""Translate the proposed native scalar guard for offline replay on 08g endpoints."""
import argparse, copy, json, math, struct
from pathlib import Path
from inspect_frozen_pressure import load
from inspect_frozen_coupled import inspect_root as inspect_coupled
from terminal_projection_reference import verify_terminal
from frozen_schedule import post_smooth
from audit_schedule_native import verify_export

def f32(x): return struct.unpack('f',struct.pack('f',x))[0]
# Translation of proposed binary64 helper, not execution of C#.
def targets(rows, extra,diag,scale):
    r=0.; m=0.; h=diag;p=[]
    for t in extra: r+=t;m+=abs(t)
    for row in rows:
        a,b,v=row[3],row[4],row[7];p.append(v)
        t1,t2,t3=row[6],a*row[5],-a*v
        r+=t1;r+=t2;r+=t3;m+=abs(t1)+abs(t2)+abs(t3);h+=a
    ideal=r/h;maximum=max(max(abs(v),abs(v+ideal)) for v in p)
    grid=2.**max(-149,math.frexp(maximum)[1]-1-23) if maximum else 2.**-149
    d=round(ideal/grid)*grid; margin=8192*2.2204460492503131e-16
    if abs(ideal)*scale>20000 or not d or d*r<=0 or abs(d)*scale>20000 or not abs(d)*(h+margin*max(1,h))<2*(abs(r)-margin*max(1,m)): return p
    q=[]
    for v in p:
        s=v+d;z=s-v;err=(v-(s-z))+(d-z);vv=f32(s)
        if err or vv!=s:return p
        q.append(vv)
    return q

def audit(root):
    files=verify_export(root)
    results=[]
    for item in load(root/'manifest.json')['runs']:
        run=root/item['runId'];launch=load(run/'launcher.json')
        if not post_smooth(launch):continue
        # The scalar certificate assumes closed supports and a validated
        # operator. File hashes alone cannot establish either condition.
        inspect_coupled(run)
        s=load(run/'result'/'frozen-coupled.json')['snapshots'][-2];q=copy.deepcopy(s);q['stage']='terminal'
        ids={r[0] for r in s['duct']};i=next(j for j,c in enumerate(s['ports']) if c in ids); y=s['Y'];p=s['portPressure'];sc=s['paPerUnit']
        for kind,extra,h in [('isolated',[],0.),('duct',[-s['F0'][i],-y[i][0]*p[0],-y[i][1]*p[1]],y[i][i])]:
            v=targets(s[kind],extra,h,sc)
            for row,x in zip(q[kind],v):row[7]=x
        q['portPressure'][i]=next(r[7] for r in q['duct'] if r[0]==s['ports'][i]);
        v=verify_terminal(s,q)
        results.append(dict(pressure=launch['lobePressureDifferencePa'],**v))
    if sorted(x['pressure'] for x in results)!=[50,200,400,800]:
        raise ValueError('incomplete original 08g post-smoothing arms')
    return dict(scope='Python translation of proposed native helper on 08g preterminal endpoints; not native',filesVerified=files,results=sorted(results,key=lambda x:x['pressure']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path)
    print(json.dumps(audit(parser.parse_args().root),indent=2,allow_nan=False))
