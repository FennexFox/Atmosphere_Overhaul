"""B04-v1 isolated SOR evidence; existing RunRegression validators also run.
No physical verdict from envelope or completion alone. Standard library only.
"""
import csv
import json
import math
import sys
import struct
from pathlib import Path
from review_observation_checks import samples, window, TRAJECTORY, C_REGIONS, B_REGIONS

SELECTED = (1,10,11,30,31,40)
FIXED_OMEGA = struct.unpack("<f",struct.pack("<f",1.65))[0]
FIELDS = ('pressure','mask','x','z','alpha','beta','pn','rhs','omega')
LIMITS = dict(R05=(500,8,0,30,4),R06=(500,.25,17,24,4),R07=(500,.25,17,24,4),R08=(500,.25,17,24,4),R09=(500,2,15,25,0))

def need(ok, message):
    if not ok: raise ValueError(message)

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def vector(v,n):
    return isinstance(v,list) and len(v)==n and all(finite(x) for x in v)

def ints(v,n):
    return isinstance(v,list) and len(v)==n and all(type(x) is int for x in v)

def close(a,b):
    return finite(a) and finite(b) and abs(a-b)<=1e-12*max(1,abs(a),abs(b))

def packed_flow(s):
    n=len(s['portCells']); counts=s['counts']; nc=len(counts); comp=s['components']; order=s['order']; y=s['packedY']; f0=s['f0']; op=s['open']; p=s['recordedPressure']
    need(ints(counts,nc) and all(0<=c<=n for c in counts), 'counts')
    need(ints(s['starts'],nc) and ints(s['offsets'],nc) and ints(comp,n) and all(-1<=c<nc for c in comp),'component shape')
    need(ints(order,sum(counts)) and len(set(order))==len(order) and set(order)=={i for i,c in enumerate(comp) if c>=0},'order')
    need(ints(op,n) and all(v in (0,1) for v in op) and vector(f0,n) and vector(p,n) and vector(y,max(1,sum(c*c for c in counts))), 'response shape')
    flow=[0.]*n; cursor=off=0
    for c,m in enumerate(counts):
        need(s['starts'][c]==cursor and s['offsets'][c]==off,'offsets')
        members=order[cursor:cursor+m]
        for i,g in enumerate(members):
            need(comp[g]==c,'component membership'); v=f0[g]
            for j,h in enumerate(members):
                value=y[off+i*m+j]; need((op[g] and op[h]) or value==0,'inactive response'); v+=value*p[h]
            flow[g]=v
        cursor+=m; off+=m*m
    for g in range(n):
        need((op[g] and comp[g]>=0) or (not op[g] and f0[g]==0 and flow[g]==0),'inactive affine flow')
    return flow

def check_atmospheric_support(s, groups):
    w,h=s['width'],s['height']; size=w*h
    for key in ('roof','physicalX','physicalZ','ventX','ventZ'):
        need(vector(s[key],size),'atmospheric snapshot '+key)
    for g in groups:
        cells=set(g['cells']); first=min(cells); storage=s['alpha'][first]
        need(storage>0,'atmospheric storage')
        seen={first}; pending=[first]
        for c in cells:
            need(s['mask'][c]>0 and s['roof'][c]>.5 and s['alpha'][c]==storage and s['beta'][c]==0,'atmospheric row eligibility')
            for nb,k,j in ((c-1,'X',c-1),(c+1,'X',c),(c-w,'Z',c-w),(c+w,'Z',c)):
                face=s[k.lower()][j]; raw=s['physical'+k][j]; vent=s['vent'+k][j]
                need(min(face,raw,vent)>=0 and (nb in cells or face==raw==vent==0),'atmospheric crossing face')
        while pending:
            c=pending.pop()
            for nb,face in ((c-1,s['x'][c-1]),(c+1,s['x'][c]),(c-w,s['z'][c-w]),(c+w,s['z'][c])):
                if face>0 and nb not in seen:
                    need(nb in cells,'atmospheric connectivity'); seen.add(nb); pending.append(nb)
        need(seen==cells,'disconnected atmospheric support')

def check(root,arm,joint=False,source_envelope=False,fixed_omega=False):
    launch=read(root/'launcher.json'); result=root/'result'; run=read(result/'run.json'); ev=read(result/'evidence.json')
    need(not joint or arm!='R09','joint active scope')
    need(not fixed_omega or (joint and source_envelope and arm in ('R05','R06','R07','R08')),'fixed omega scope')
    need(not source_envelope or (joint and arm in ('R05','R06','R07','R08')),'source-envelope joint scope')
    # Historical 500 Pa remains the original screen. Explicit joint-only
    # 0014 trials use the existing core hard cap, not a physical PASS.
    pressure_cap=2000 if source_envelope else 500
    over_first_trial_frames=0
    need(arm in LIMITS and run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==40 and run['pressureIterations']==24 and run['jacobiConfigured'] is False,'run completion/method')
    need(launch['assemblyMvid']==run['assemblyMvid'] and launch['solver']==('CoupledCoarse' if arm=='R09' else 'RhsOnly'),'launch identity/carrier')
    def load(stage,i):
        s=read(result/f'b04-{stage}-{i:04d}.json'); need(s['schema']==f'ao.b04.{stage}.v1' and s['runId']==root.name and s['arm']==arm and s['solve']==i and s['assemblyMvid']==run['assemblyMvid'],f'{stage} {i} identity'); need(s.get('protocol')==('v2' if joint else None),'candidate protocol'); return s
    need(not list(result.glob('b04-reject-*')) and not list(result.glob('b04-*.tmp')),'unexpected rejection/temp file')
    skipped_coarse=0
    if arm=='R09':
        need(len(list(result.glob('b04-inactive-*.json')))==40 and not list(result.glob('b04-record-*')) and not list(result.glob('b04-queued-*')),'inactive coverage')
        for i in range(1,41):
            s=load('inactive',i); need(s['path']==ev['samples'][i-1]['path'] and s['path'] in ('Sor','PackedSor','AdaptiveSor'),'inactive legacy dispatch')
    else:
        need(len(list(result.glob('b04-record-*.json')))==len(list(result.glob('b04-queued-*.json')))==40 and not list(result.glob('b04-inactive-*')),'active coverage')
        with (result/'topology.csv').open(encoding='utf-8-sig',newline='') as f: topology={int(r['cycle']):r for r in csv.DictReader(f)}
        with (result/'flows.csv').open(encoding='utf-8-sig',newline='') as f: flows=list(csv.DictReader(f))
        previous=0
        for i in range(1,41):
            s=load('record',i); q=load('queued',i); n=4; w,h=s['width'],s['height']; size=w*h
            need(s['generation']==q['generation']==previous+1,'generation/Finish ownership'); previous=s['generation']
            need(s.get('pressureLimitPa')==2000 if source_envelope else 'pressureLimitPa' not in s,'source-envelope record identity')
            need(s.get('fixedOmega')==FIXED_OMEGA if fixed_omega else 'fixedOmega' not in s,'fixed omega record identity')
            need(s['sweeps']==24 and s['coarse'] is True and finite(s['paPerUnit']) and s['paPerUnit']>0 and finite(s['fPerQ']) and s['fPerQ']>0 and s['airStamp']>=0,'solver/scales')
            need(ints(s['portCells'],n) and all(0<=c<size for c in s['portCells']) and ints(s['portIds'],n) and len(set(s['portIds']))==n,'ports')
            need(vector(s['recordedFlow'],n) and s['recordedFlow']==s['exactFlow'] and all(close(a,b) for a,b in zip(packed_flow(s),s['recordedFlow'])),'exact Record')
            need(vector(q['grilleQ'],n) and all(a==b/s['fPerQ'] for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=4,'transport rate')
            need(type(q['substeps']) is int and q['substeps']>0 and finite(q['dt']) and q['dt']>0 and vector(q['chainQ'],len(q['chainQ'])) and vector(q['nodeAmount'],len(q['nodeAmount'])) and min(q['nodeAmount'])>0,'queued gas batch')
            t=topology[i]; positions={int(r['z'])*w+int(r['x']):r['port'] for r in flows if int(r['cycle'])==i}; names=[positions[c] for c in s['portCells']]
            need(set(names)=={'inside','outside','insideA','insideB'},'fixture mapping')
            measured={r['port']:float(r['standardVolumeFlow']) for r in flows if int(r['cycle'])==i}
            need(all(close(measured[name],q['grilleQ'][g]) for g,name in enumerate(names)),'queue / completed trajectory flow')
            need([s['components'][g] for g in range(n)]==[int(t[name+'Component']) for name in names],'topology component')
            expected_open=[int(name!=t['grillePort'] or int(t['grilleOpen'])) for name in names]; need(s['open']==expected_open,'topology open mask')
            groups=s['groups']; cells=[c for g in groups for c in g['cells']]; ng=2 if int(t['doorOpen']) else 3
            need(ints(s['portGroup'],n) and len(groups)==ng and all(g['cells'] for g in groups) and len({g['component'] for g in groups})==ng and len(cells)==len(set(cells)) and all(type(c) is int and 0<c%w<w-1 and 0<c//w<h-1 for c in cells),'support membership')
            for g,name in enumerate(names):
                matches=[j for j,b in enumerate(groups) if s['portCells'][g] in b['cells']]; expected=(name=='outside' or (name=='inside' and int(t['doorOpen'])))
                need(s['portGroup'][g]==(-1 if expected else matches[0] if len(matches)==1 else -2) and (not matches if expected else len(matches)==1),'door/support exclusion')
            atmospheric=s.get('atmosphericGroups',[])
            if joint:
                extra=[c for g in atmospheric for c in g['cells']]
                need(bool(atmospheric) and len(groups)+len(atmospheric)<=16 and len(cells)+len(extra)<=4096
                     and all(type(g['enclosure']) is int and g['enclosure']>0 and g['cells'] for g in atmospheric)
                     and len({g['enclosure'] for g in atmospheric})==len(atmospheric)
                     and len(extra)==len(set(extra)) and not (set(extra)&(set(cells)|set(s['portCells'])))
                     and all(type(c) is int and 0<c%w<w-1 and 0<c//w<h-1 for c in extra),'joint support membership')
            else: need('atmosphericGroups' not in s,'unexpected atmospheric basis')
            need([x[0] for x in s['updates']]==[4,8,12,16,20,23],'update schedule')
            epoch=1; updates={x[0]:x for x in s['updates']}; frames=s['frames']; need([f['sweep'] for f in frames]==list(range(1,25)),'sweep coverage')
            for f in frames:
                j=f['sweep']; need(f['epoch']==epoch and f['coarse']==(j in (8,16,24)) and finite(f['maxPa']) and 0<=f['maxPa']<=pressure_cap and finite(f['maxQ']) and 0<=f['maxQ']<=40,'frame schedule/envelope')
                over_first_trial_frames+=int(f['maxPa']>500)
                if joint and f['coarse']: need(f.get('jointRows')==len(cells)+len(extra),'joint correction coverage')
                skip='coarseSkippedEnergyUpper' in f or 'coarseUnchanged' in f
                if skip:
                    need(f['coarse'] is True and f['residualGuard'] is False and f.get('coarseUnchanged') is True
                         and finite(f.get('coarseSkippedEnergyUpper')) and f['coarseSkippedEnergyUpper']>0
                         and f.get('coarseEnergyUpper') is None,'discarded coarse energy trial')
                    skipped_coarse+=1
                for k in ('block','coarse') if f['coarse'] else ('block',):
                    if k=='coarse' and skip: continue
                    if f['residualGuard']:
                        need(f[k+'EnergyUpper'] is None and finite(f[k+'ResidualAfter']) and finite(f[k+'ResidualLimit']) and 0<=f[k+'ResidualAfter']<=f[k+'ResidualLimit'],'local residual screen')
                    else: need(finite(f[k+'EnergyUpper']) and f[k+'EnergyUpper']<=0,'stored energy guard')
                if j in updates:
                    _,before,after=updates[j];need(before==epoch and after in (epoch,epoch+1),'epoch transition');epoch=after
            need(epoch==s['finalEpoch'] and vector(s['initialResidual'],3) and vector(s['finalResidual'],3),'final epoch/residual')
            if i in SELECTED:
                for k in FIELDS: need(vector(s[k],size),'reference snapshot '+k)
                if fixed_omega: need(all(v==FIXED_OMEGA for v in s['omega']),'fixed omega snapshot mismatch')
                need(s['recordedPressure']==[s['pressure'][c] for c in s['portCells']],'full recorded pressure')
                need(all(s['mask'][c]>0 for c in cells),'support active mask')
                if joint: check_atmospheric_support(s,atmospheric)
            else: need('pressure' not in s,'unexpected reference snapshot')
    # Independent post-transport trajectory stop/review limits, not proof of physics.
    cap,wind,lo,hi,flow=LIMITS[arm]
    if source_envelope: cap=pressure_cap
    with (result/'trajectory.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    ticks=samples(rows,40,'region',C_REGIONS if arm=='R09' else B_REGIONS,TRAJECTORY);window(ticks,run)
    metrics={'maxGaugePa':max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in rows),'maxWindMps':max(float(r['maxWindMps']) for r in rows),'minTempC':min(float(r['minTempC']) for r in rows),'maxTempC':max(float(r['maxTempC']) for r in rows)}
    with (result/'flows.csv').open(encoding='utf-8-sig',newline='') as f: observations=list(csv.DictReader(f))
    ports=('inside','outside') if arm=='R09' else ('inside','outside','insideA','insideB')
    need(samples(observations,40,'port',ports,('standardVolumeFlow',))==ticks,'flow/trajectory clocks')
    metrics['maxTransportQ']=max(abs(float(r['standardVolumeFlow'])) for r in observations)
    need(all(finite(v) for v in metrics.values()) and metrics['maxGaugePa']<=cap and metrics['maxWindMps']<=wind and metrics['minTempC']>=lo and metrics['maxTempC']<=hi and metrics['maxTransportQ']<=flow,'physical review envelope: '+str(metrics))
    return {'arm':arm,'cycles':40,'recordedAndQueued':0 if arm=='R09' else 40,'physicalScreens':metrics,'skippedCoarseEnergyTrials':skipped_coarse,
            'pressureLimitPa':pressure_cap,'fixedOmega':FIXED_OMEGA if fixed_omega else None,'framesOverFirstTrial500Pa':over_first_trial_frames,
            'trajectoryRowsOverFirstTrial500Pa':sum(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa'])))>500 for r in rows),
            'referenceAndPhysicalVerdict':'pending independent review'}

if __name__=='__main__':
    try:
        args=sys.argv[3:]
        need(len(sys.argv)>=3 and args in ([],['--joint-a'],['--joint-a','--source-envelope'],['--joint-a','--source-envelope','--fixed-omega']),'arguments')
        print(json.dumps(check(Path(sys.argv[1]),sys.argv[2],'--joint-a' in args,'--source-envelope' in args,'--fixed-omega' in args),allow_nan=False))
    except Exception as e: print('B04 candidate rejected:',e,file=sys.stderr);sys.exit(1)
