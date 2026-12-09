"""B06 R10 passive affine candidate: bounded numerical trial, not physics approval."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from inspect_affine_epoch import need, read, check_masks, check_selected

SELECTED=(1,20,40)
SAVE='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
REGIONS={'ductRoom':[z*250+x for z in range(8,13) for x in range(74,81)],
         'A':[z*250+x for z in range(18,30) for x in range(74,86)],
         'B':[z*250+x for z in range(18,30) for x in range(95,107)],
         'corridor':list(range(5836,5845))}
AUX_SHA256='4eebefbe753b1dad70e2fa952b978eabc6dec17381b682628a81a306b19d9f3b'
REGIONAL_LIMITS={'A': 0.021629866114320256, 'B': 0.020959532949702472, 'corridor': 0.004763080304237742}
REFERENCE_LIMITS={'control_error_rms_pa':6.,'control_error_max_pa':90.,'control_res_rms_pa':.011,'control_res_max_pa':.2,'control_flow_error_q':.001}
PHYSICAL_LIMITS={'maxGaugePa':500.,'maxWindMps':8.,'minTempC':17.,'maxTempC':25.,'maxGrilleQ':2.}

def finite(v): return type(v) in (int,float) and math.isfinite(v)
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def close(a,b): return finite(a) and finite(b) and abs(a-b)<=1e-12*max(1.,abs(a),abs(b))
def passive(s):
    need(s['portCells']==[2578,2585] and s['open']==[1,1] and s['components']==[0,0]
         and s['order']==[0,1] and s['counts']==[2] and s['starts']==[0] and s['offsets']==[0]
         and len(s['portIds'])==len(set(s['portIds']))==2,'R10 passive two port response')
    need(all(type(s[k]) is int and s[k]==0 for k in ('skyCount','fanCount','nozzleCount')),'R10 source count')
    f0=s['f0']; y=s['packedY']; p=s['recordedPressure']
    need(len(f0)==len(p)==2 and len(y)==4 and all(finite(v) for v in f0+y+p),'finite affine operands')
    need(abs(sum(f0))<=1e-10*max(1.,*map(abs,f0)),'balanced passive intercept')
    tol=1e-10*max(1.,*map(abs,y))
    need(y[0]>=0 and y[3]>=0 and abs(y[0]+y[1])<=tol and abs(y[2]+y[3])<=tol and abs(y[1]-y[2])<=tol,'passive response balance')
    need(len(s['recordedFlow'])==2 and s['recordedFlow']==s['exactFlow'] and all(close(v,f0[i]+y[2*i]*p[0]+y[2*i+1]*p[1]) for i,v in enumerate(s['recordedFlow'])),'actual affine Record')

def support(s, aggregate=False):
    g=s['groups']; a=s['atmosphericGroups']; expected=set(REGIONS['A']+REGIONS['B']+REGIONS['corridor'])
    need(len(g)==1 and len(g[0]['cells'])==35 and set(g[0]['cells'])==set(REGIONS['ductRoom']) and s['portGroup']==[0,-1],'duct support')
    need(len(a)==2 and sorted(len(x['cells']) for x in a)==[163,297] and len({x['enclosure'] for x in a})==2 and all(type(x['enclosure']) is int and x['enclosure']>0 for x in a),'joint support')
    large=next(x['cells'] for x in a if len(x['cells'])==297)
    small=next(x['cells'] for x in a if len(x['cells'])==163)
    need(set(large)==expected and len(set(small))==163 and all(type(c) is int for c in small+large)
         and hashlib.sha256(','.join(map(str,sorted(small))).encode()).hexdigest()==AUX_SHA256,'exact atmospheric support membership')
    need('blockCells' not in s,'unexpected extended block')
    if aggregate:
        expected_groups=[REGIONS['ductRoom'],small,REGIONS['A'],REGIONS['B']]+[[c] for c in REGIONS['corridor']]
        actual=s.get('coarseGroups')
        need(isinstance(actual,list) and len(actual)==13
             and all(isinstance(g,list) and g and all(type(c) is int for c in g) for g in actual),
             'aggregate coarse group shape')
        need(set(actual[0])==set(REGIONS['ductRoom']) and
             sorted(tuple(sorted(g)) for g in actual)==sorted(tuple(sorted(g)) for g in expected_groups),
             'exact disjoint aggregate membership')
    else:
        need('coarseGroups' not in s,'unexpected aggregate basis in historical R10')
    return 495

def native_aggregate_partition(s, cells):
    # Independent reconstruction of the existing BuildAggregates partition.
    # This reader operates only on the selected nominal represented rows.
    w=s['width']; x=s['x']; z=s['z']; members=set(cells)
    def neighbours(c):
        return ((c-1,x[c-1]),(c+1,x[c]),(c-w,z[c-w]),(c+w,z[c]))
    def passage(c):
        l,r,d,u=(face>0 for _,face in neighbours(c))
        return (l and r and not d and not u) or (d and u and not l and not r)
    seen=set(); groups=[]
    for c in sorted(members):
        if c in seen: continue
        group=[c]; seen.add(c)
        if not passage(c):
            for i in group:
                for j,face in neighbours(i):
                    if j in members and face>0 and j not in seen and not passage(j):
                        group.append(j); seen.add(j)
        groups.append(sorted(group))
    return groups

def check_native_partition(s):
    expected=[g['cells'] for g in s['groups']]
    for g in s['atmosphericGroups']:
        expected.extend(native_aggregate_partition(s,g['cells']))
    need(sorted(tuple(sorted(g)) for g in s['coarseGroups'])==
         sorted(tuple(sorted(g)) for g in expected),'aggregate partition vs represented topology')

def regional_math(s):
    # Historical MatrixTrace face-form residual, same arithmetic on actual rows.
    import numpy as np
    p,x,z,alpha,beta,pn,rhs=[np.asarray(s[k],dtype=np.float32).astype(float) for k in ('pressure','x','z','alpha','beta','pn','rhs')]
    need(all(a.shape==(62500,) and np.isfinite(a).all() for a in (p,x,z,alpha,beta,pn,rhs)),'regional row arrays')
    out={}
    for name,cells in REGIONS.items():
        c=np.asarray(cells); r=rhs[c]+alpha[c]*(pn[c]-p[c])-beta[c]*p[c]
        for j,f in ((-1,x[c-1]),(1,x[c]),(-250,z[c-250]),(250,z[c])): r+=f*(p[c+j]-p[c])
        for port,flow in zip(s['portCells'],s['recordedFlow']): r[c==port]-=flow
        out[name]={'rms':float(np.sqrt(np.mean(r*r))),'maxAbs':float(np.max(np.abs(r))),'signedSum':float(r.sum())}
    return out

def quality(refs,metrics):
    need([r['solve'] for r in refs]==list(SELECTED),'quality sample coverage')
    direct=all(all(finite(r['terminal']['reference'][k]) and 0<=r['terminal']['reference'][k]<=v for k,v in REFERENCE_LIMITS.items()) for r in refs)
    regional={k:max(r['regional'][k]['rms'] for r in refs) for k in REGIONAL_LIMITS}
    region=all(finite(regional[k]) and 0<=regional[k]<=v for k,v in REGIONAL_LIMITS.items())
    phys=all(finite(metrics[k]) and (metrics[k]>=v if k=='minTempC' else metrics[k]<=v) for k,v in PHYSICAL_LIMITS.items())
    return dict(referenceWithinGate=direct,regionalWithinGate=region,regionalMaxRms=regional,physicalWithinScreen=phys,allScreensPass=direct and region and phys)

def r01_policy(l,r,enabled):
    need(type(enabled) is bool,'R01 transport policy type')
    need(l.get('b08R01Transport',False) is enabled and r.get('b08R01Transport',False) is enabled,'R01 transport identity')
    if enabled:
        need(l.get('b07bPacing')=='PreTickV1' and l.get('b06R10Aggregate') is True and r.get('b06R10Aggregate') is True
             and not any(a.get(k) for a in (l,r) for k in ('b08R01Admission','b08R01Detached','b07bAccounting','temporalProbe')),'R01 transport scope')


def scratch_limit(i,enabled):
    return 64 if enabled and i==1 else 20


def check_initial_coarse(s,i,enabled):
    if not enabled:
        need('initialCoarseApplied' not in s,'unexpected initialization evidence')
        return
    need(s.get('initialCoarseApplied') is (i==1),'initial coarse cadence')
    keys=('seedMaxPa','seedMaxQ','initialCoarseEnergyUpper','initialCoarseMaxPa','initialCoarseMaxQ')
    if i!=1:
        need(not any(k in s for k in keys),'unexpected repeated initialization')
        return
    need(all(finite(s.get(k)) for k in keys),'initial coarse finite evidence')
    need(0<=s['seedMaxPa']<=2000 and 20<s['seedMaxQ']<=200,'initial unaccepted seed envelope')
    need(s['initialCoarseEnergyUpper']<=0 and 0<=s['initialCoarseMaxPa']<=2000 and 0<=s['initialCoarseMaxQ']<=20,'initial proposal certificate')


def check(root,reference=True,*,r01_transport=False,r01_initialization=False):
    from inspect_b05_candidate import check_frames
    from inspect_b04_candidate import check_atmospheric_support
    l=read(root/'launcher.json'); d=root/'result'; r=read(d/'run.json')
    r01_policy(l,r,r01_transport)
    need(type(r01_initialization) is bool and (not r01_initialization or r01_transport) and all(a.get("b09R01Initialization",False) is r01_initialization for a in (l,r)),"R01 initialization identity")
    for k,v in dict(operation='run',fixture='C',scenario='R10',solver='RhsOnly',profile='Off',gameVersion='1.7.5028 rev893',geometryVersion=1,warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=600 if r01_transport else 200,lobePressureDifferencePa=200,matrixTrace=False,b05Affine=True,b06R10Affine=True).items(): need(l.get(k)==v,'launcher '+k)
    need(l['baseSaveSha256'].lower()==SAVE and not any(l.get(k) for k in ('b06Projection','b06R10ControlRows','b05Jet','b05Zero','b05Positive','b03bLive','dynamicPort','guardedPortBlock','frozenPressure')),'request scope')
    for k,v in dict(status='completed',reason='target_reached',solver='RhsOnly',scenario='R10',profile='Off',b05Affine=True,b06R10Affine=True,warmupTarget=0,warmupCompleted=0,measurementTarget=40,measurementCompleted=40,pressureIterations=24,jacobiConfigured=False).items(): need(r.get(k)==v,'run '+k)
    need(l['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'MVID')
    need(not l.get('b06AggregateOverflow') and not r.get('b06AggregateOverflow'),'overflow is not a completed candidate')
    aggregate=l.get('b06R10Aggregate',False)
    need(type(aggregate) is bool and r.get('b06R10Aggregate',False) is aggregate,'R10 aggregate launch/run identity')
    temporal=l.get('temporalProbe',False)
    need(type(temporal) is bool and r.get('temporalProbe',False) is temporal,'R10 temporal launch/run identity')
    temporal_summary=None
    if temporal:
        from inspect_temporal import affine_temporal_request, inspect_temporal
        need(affine_temporal_request(r,l),'R10 exact affine temporal request')
        obs=read(d/'simulation-observation.json')
        errors=inspect_temporal(r,l,obs,read(d/'fixture.json'))
        need(not errors,'R10 temporal lifecycle: '+repr(errors))
        events=obs['events']; fine=[e for e in events if e['stage']=='fine_step_completed']
        sync=[e for e in events if e['stage']=='synchronized']
        temporal_summary=dict(events=len(events),fineSteps=len(fine),fineElapsedTicks=sum(e['elapsedTicks'] for e in fine),
                              fineSweeps=sum(e['sweeps'] for e in fine),firstSyncTick=sync[0]['physicalTick'],
                              lastSyncTick=sync[-1]['physicalTick'],globalSynchronizations=len(sync))
    protocol='b09-r01-v4-initial-coarse' if r01_initialization else 'b08-r01-v3-first-transport' if r01_transport else 'b06-r10-v2-aggregate' if aggregate else 'b06-r10-v1'
    expected={f'b06-r10-{stage}-{i:04d}.json' for stage in ('record','queued') for i in range(1,41)}
    need({p.name for p in d.glob('b06-r10-*')}==expected and not any(d.glob('b05-record-*')),'record and queue inventory')
    flows=rows(d/'flows.csv'); tr=rows(d/'trajectory.csv'); sc=rows(d/'scenario.csv')
    need(len(flows)==82 and len(tr)==164 and len(sc)==41
         and {(int(t['cycle']),t['region']) for t in tr}=={(i,k) for i in range(41) for k in REGIONS}
         and {(int(t['cycle']),t['port']) for t in flows}=={(i,k) for i in range(41) for k in ('inside','outside')}
         and {int(t['cycle']) for t in sc}==set(range(41)),'trajectory coverage')
    ticks={int(t['cycle']):int(t['gameTick']) for t in sc}
    need(all(ticks[i]<ticks[i+1] for i in range(40)) and all(int(t['gameTick'])==ticks[int(t['cycle'])] for t in flows+tr),'synchronized trajectory ticks')
    refs=[]; masks=[]; skipped=0
    for i in range(1,41):
        def load(stage):
            s=read(d/f'b06-r10-{stage}-{i:04d}.json')
            need(s['schema']==f'ao.b06.r10.{stage}.v1' and s['protocol']==protocol and s['runId']==root.name and s['arm']=='R10' and s['solve']==s['generation']==i and s['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'receipt identity')
            return s
        s,q=load('record'),load('queued'); passive(s); count=support(s,aggregate)
        check_initial_coarse(s,i,r01_initialization)
        need(s['width']==s['height']==250 and s['sweeps']==24 and s['airStamp']>=0 and s['pressureLimitPa']==2000 and s['flowLimitQ']==scratch_limit(i,r01_transport and not r01_initialization) and s['recordLimitQ']==6 and all(finite(s[k]) and s[k]>0 for k in ('paPerUnit','fPerQ','ambientPa','dt')),'solver policy')
        check_frames(s,count,flow_limit=scratch_limit(i,r01_transport and not r01_initialization)); ms=check_masks(s); masks.extend(ms)
        skipped+=sum('coarseSkippedEnergyUpper' in f for f in s['frames'])
        need(q['skyQ']==[] and q['dt']==s['dt'] and type(q['substeps']) is int and q['substeps']>0 and len(q['nodeAmount'])==8 and all(finite(v) and v>0 for v in q['nodeAmount']) and all(finite(v) for v in q['chainQ']),'Finish/queue state')
        need(len(q['grilleQ'])==2 and all(close(a,b/s['fPerQ']) for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=6,'Record to Finish')
        f={int(x['z'])*250+int(x['x']):float(x['standardVolumeFlow']) for x in flows if int(x['cycle'])==i}
        need(set(f)=={2578,2585} and all(close(f[c],q['grilleQ'][j]) for j,c in enumerate(s['portCells'])),'Finish to synchronized flow')
        if i in SELECTED:
            need(s['recordedPressure']==[s['pressure'][c] for c in s['portCells']],'full pressure Record')
            check_selected(s); check_atmospheric_support(s,s['atmosphericGroups'])
            if aggregate: check_native_partition(s)
            need(all(all(s['enclosure'][c]==g['enclosure'] for c in g['cells']) for g in s['atmosphericGroups']),'support enclosure identity')
            if reference:
                from audit_b06_projection import row_math
                refs.append(dict(solve=i,terminal=row_math(s),regional=regional_math(s)))
        else: need('pressure' not in s and 'epochAudit' not in s,'unexpected full sample')
    metrics=dict(maxGaugePa=max(max(abs(float(t['minGaugePa'])),abs(float(t['maxGaugePa']))) for t in tr),maxWindMps=max(float(t['maxWindMps']) for t in tr),minTempC=min(float(t['minTempC']) for t in tr),maxTempC=max(float(t['maxTempC']) for t in tr),maxGrilleQ=max(abs(float(t['standardVolumeFlow'])) for t in flows))
    out=dict(disposition='R10_CANDIDATE_COLLECTED_NOT_PHYSICAL_APPROVAL',cycles=40,structural='PASS',trajectoryTicks=[ticks[i] for i in range(41)],epochChangeMasks={str(i):masks.count(i) for i in range(4)},skippedCoarse=skipped,references=refs,physicalScreens=metrics)
    if aggregate: out.update(coarseBasis='native-aggregates',coarseGroupCount=13)
    if temporal: out['temporalLifecycle']=temporal_summary
    if reference: out.update(quality(refs,metrics))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
