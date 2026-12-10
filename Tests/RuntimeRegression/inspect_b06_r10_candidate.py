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

def quality(refs,metrics,selected=SELECTED):
    need([r['solve'] for r in refs]==list(selected),'quality sample coverage')
    direct=all(all(finite(r['terminal']['reference'][k]) and 0<=r['terminal']['reference'][k]<=v for k,v in REFERENCE_LIMITS.items()) for r in refs)
    regional={k:max(r['regional'][k]['rms'] for r in refs) for k in REGIONAL_LIMITS}
    region=all(finite(regional[k]) and 0<=regional[k]<=v for k,v in REGIONAL_LIMITS.items())
    phys=all(finite(metrics[k]) and (metrics[k]>=v if k=='minTempC' else metrics[k]<=v) for k,v in PHYSICAL_LIMITS.items())
    return dict(referenceWithinGate=direct,regionalWithinGate=region,regionalMaxRms=regional,physicalWithinScreen=phys,allScreensPass=direct and region and phys)

def r01_policy(l,r,enabled,record_envelope=False):
    need(type(enabled) is bool,'R01 transport policy type')
    need(l.get('b08R01Transport',False) is enabled and r.get('b08R01Transport',False) is enabled,'R01 transport identity')
    need(type(record_envelope) is bool and (not record_envelope or enabled) and all(a.get('b09R01RecordEnvelope',False) is record_envelope for a in (l,r)), 'R01 record envelope identity')
    if record_envelope:
        need(all(a.get('b09R01Initialization') is True and a.get('b07bAccounting')=='SelectedV1' for a in (l,r)), 'R01 record accounting scope')
    if enabled:
        need(l.get('b07bPacing')=='PreTickV1' and l.get('b06R10Aggregate') is True and r.get('b06R10Aggregate') is True
             and not any(a.get(k) for a in (l,r) for k in ('b08R01Admission','b08R01Detached','temporalProbe')) and (record_envelope or not any(a.get('b07bAccounting') for a in (l,r))),'R01 transport scope')


def scratch_limit(i,enabled):
    return 64 if enabled and i==1 else 20


def check_certificate_modes(s, initial_raw=None):
    skew=s['packedY'][1]!=s['packedY'][2]
    for f in s['frames']:
        raw=f['residualGuard']
        need(type(raw) is bool and (not skew or raw), 'skew response requires raw frame certificate')
        if initial_raw is not None and (f['sweep']<=4 or not any(s['epochChangeMask'])):
            need(raw is initial_raw,'initial/unchanged epoch frame mode')


def check_record_pressure(s):
    # Native Observe multiplies stored float pressure by the double Pa scale;
    # both are serialized with round-trip formatting. Do not relax the hard cap.
    pa=max(abs(v)*s['paPerUnit'] for v in s['recordedPressure'])
    observed=s['frames'][-1]['maxPa']
    need(finite(pa) and pa<=s['pressureLimitPa'],'actual Record pressure envelope')
    need(finite(observed) and pa<=observed+1e-12*max(1.,observed),'actual Record exceeds observed terminal maximum')


def check_initial_coarse(s,i,enabled,high_seed_tracer=False):
    if not enabled:
        need('initialCoarseApplied' not in s,'unexpected initialization evidence')
        return
    need(s.get('initialCoarseApplied') is (i==1),'initial coarse cadence')
    keys=('seedMaxPa','seedMaxQ','initialCoarseEnergyUpper','initialCoarseMaxPa','initialCoarseMaxQ')
    if i!=1:
        need(not any(k in s for k in keys),'unexpected repeated initialization')
        return
    if high_seed_tracer:
        from inspect_b08_r01_detached import residual_receipt
        need(i==1 and s.get('seedLimitPa')==4500 and s.get('seedLimitQ')==400, 'high seed limits')
        need(all(finite(s.get(k)) for k in keys if k!='initialCoarseEnergyUpper'), 'high seed finite evidence')
        need(3999<=s['seedMaxPa']<=4500 and 40<s['seedMaxQ']<=400 and 0<=s['initialCoarseMaxPa']<=2000 and 0<=s['initialCoarseMaxQ']<=40, 'high seed proposal envelope')
        raw=s.get('initialCoarseResidualGuard')
        need(type(raw) is bool, 'high seed certificate mode')
        if s['packedY'][1]!=s['packedY'][2]: need(raw, 'skew initial certificate')
        if raw:
            residual_receipt(s,'initialCoarseResidual','initialCoarseEnergyUpper')
        else:
            need(finite(s.get('initialCoarseEnergyUpper')) and s['initialCoarseEnergyUpper']<=0, 'high seed energy certificate')
        check_certificate_modes(s,raw)
        for f in s['frames']:
            if f['residualGuard']:
                residual_receipt(f,'blockResidual','blockEnergyUpper')
                if f['coarse']: residual_receipt(f,'coarseResidual','coarseEnergyUpper')
        return
    need(not any(k in s for k in ('seedLimitPa','seedLimitQ','initialCoarseResidualGuard')),'unexpected high seed evidence')
    need(all(finite(s.get(k)) for k in keys),'initial coarse finite evidence')
    need(0<=s['seedMaxPa']<=2000 and 20<s['seedMaxQ']<=200,'initial unaccepted seed envelope')
    need(s['initialCoarseEnergyUpper']<=0 and 0<=s['initialCoarseMaxPa']<=2000 and 0<=s['initialCoarseMaxQ']<=20,'initial proposal certificate')


def check_observations(tr,flows):
    need(all(math.isfinite(float(t[k])) for t in tr for k in ('minGaugePa','maxGaugePa','maxWindMps','minTempC','maxTempC')),'nonfinite trajectory observation')
    ports={'inside':(78,10),'outside':(85,10)}
    need(all((int(t['x']),int(t['z']))==ports[t['port']] and math.isfinite(float(t['standardVolumeFlow'])) for t in flows),'flow label/cell or nonfinite flow')


def check(root,reference=True,*,r01_transport=False,r01_initialization=False,r01_record_envelope=False,tracer_control=False,high_seed_tracer=False,tracer_repeat=False):
    from inspect_b05_candidate import check_frames
    from inspect_b04_candidate import check_atmospheric_support
    l=read(root/'launcher.json'); d=root/'result'; r=read(d/'run.json')
    r01_policy(l,r,r01_transport,r01_record_envelope)
    need(type(tracer_control) is bool and (not tracer_control or r01_record_envelope) and all(a.get("b09TracerControl",False) is tracer_control for a in (l,r)), "tracer control identity")
    need(type(high_seed_tracer) is bool and (not high_seed_tracer or (tracer_control and r01_record_envelope and r01_initialization)) and all(a.get('b09R01HighSeedTracer',False) is high_seed_tracer for a in (l,r)), 'high seed tracer identity')
    need(type(tracer_repeat) is bool and (not tracer_repeat or (tracer_control and high_seed_tracer)) and all(a.get("b09TracerRepeat",False) is tracer_repeat for a in (l,r)), "repeat tracer identity")
    count_cycles=1 if tracer_control and not tracer_repeat else 40
    selected=(1,) if count_cycles==1 else SELECTED
    need(not r01_record_envelope or r01_initialization,"R01 record requires initialization")
    record_limit=40 if high_seed_tracer else 20 if r01_record_envelope else 6
    need(type(r01_initialization) is bool and (not r01_initialization or r01_transport) and all(a.get("b09R01Initialization",False) is r01_initialization for a in (l,r)),"R01 initialization identity")
    for k,v in dict(operation='run',fixture='C',scenario='R10',solver='RhsOnly',profile='Off',gameVersion='1.7.5028 rev893',geometryVersion=1,warmup=0,measure=count_cycles,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=4000 if high_seed_tracer else 1600 if r01_record_envelope else 600 if r01_transport else 200,lobePressureDifferencePa=200,matrixTrace=False,b05Affine=True,b06R10Affine=True).items(): need(l.get(k)==v,'launcher '+k)
    need(l['baseSaveSha256'].lower()==SAVE and not any(l.get(k) for k in ('b06Projection','b06R10ControlRows','b05Jet','b05Zero','b05Positive','b03bLive','dynamicPort','guardedPortBlock','frozenPressure')),'request scope')
    for k,v in dict(status='completed',reason='target_reached',solver='RhsOnly',scenario='R10',profile='Off',b05Affine=True,b06R10Affine=True,warmupTarget=0,warmupCompleted=0,measurementTarget=count_cycles,measurementCompleted=count_cycles,pressureIterations=24,jacobiConfigured=False).items(): need(r.get(k)==v,'run '+k)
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
    protocol='b09-r01-v7-high-seed-tracer' if high_seed_tracer else 'b09-r01-v5-record-envelope' if r01_record_envelope else 'b09-r01-v4-initial-coarse' if r01_initialization else 'b08-r01-v3-first-transport' if r01_transport else 'b06-r10-v2-aggregate' if aggregate else 'b06-r10-v1'
    expected={f'b06-r10-{stage}-{i:04d}.json' for stage in ('record','queued') for i in range(1,count_cycles+1)}
    need({p.name for p in d.glob('b06-r10-*')}==expected and not any(d.glob('b05-record-*')),'record and queue inventory')
    flows=rows(d/'flows.csv'); tr=rows(d/'trajectory.csv'); sc=rows(d/'scenario.csv')
    need(len(flows)==2*(count_cycles+1) and len(tr)==4*(count_cycles+1) and len(sc)==count_cycles+1
         and {(int(t['cycle']),t['region']) for t in tr}=={(i,k) for i in range(count_cycles+1) for k in REGIONS}
         and {(int(t['cycle']),t['port']) for t in flows}=={(i,k) for i in range(count_cycles+1) for k in ('inside','outside')}
         and {int(t['cycle']) for t in sc}==set(range(count_cycles+1)),'trajectory coverage')
    check_observations(tr,flows)
    ticks={int(t['cycle']):int(t['gameTick']) for t in sc}
    need(all(ticks[i]<ticks[i+1] for i in range(count_cycles)) and all(int(t['gameTick'])==ticks[int(t['cycle'])] for t in flows+tr),'synchronized trajectory ticks')
    refs=[]; masks=[]; skipped=0
    for i in range(1,count_cycles+1):
        def load(stage):
            s=read(d/f'b06-r10-{stage}-{i:04d}.json')
            need(s['schema']==f'ao.b06.r10.{stage}.v1' and s['protocol']==protocol and s['runId']==root.name and s['arm']=='R10' and s['solve']==s['generation']==i and s['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'receipt identity')
            return s
        s,q=load('record'),load('queued'); passive(s); count=support(s,aggregate)
        check_initial_coarse(s,i,r01_initialization,high_seed_tracer)
        scratch=40 if high_seed_tracer else scratch_limit(i,r01_transport and not r01_initialization)
        need(s['width']==s['height']==250 and s['sweeps']==24 and s['airStamp']>=0 and s['pressureLimitPa']==2000 and s['flowLimitQ']==scratch and s['recordLimitQ']==record_limit and all(finite(s[k]) and s[k]>0 for k in ('paPerUnit','fPerQ','ambientPa','dt')),'solver policy')
        check_frames(s,count,flow_limit=scratch); ms=check_masks(s); masks.extend(ms)
        check_certificate_modes(s); check_record_pressure(s)
        if tracer_repeat and i>1:
            need(not any(k in s for k in ('seedLimitPa','seedLimitQ','initialCoarseResidualGuard','initialCoarseResidualBefore','initialCoarseResidualAfter','initialCoarseResidualLimit')), 'repeated enlarged seed evidence')
            from inspect_b08_r01_detached import residual_receipt
            for frame in s['frames']:
                if frame['residualGuard']:
                    residual_receipt(frame,'blockResidual','blockEnergyUpper')
                    if frame['coarse']: residual_receipt(frame,'coarseResidual','coarseEnergyUpper')
        skipped+=sum('coarseSkippedEnergyUpper' in f for f in s['frames'])
        need(q['skyQ']==[] and q['dt']==s['dt'] and type(q['substeps']) is int and q['substeps']>0 and len(q['nodeAmount'])==8 and all(finite(v) and v>0 for v in q['nodeAmount']) and isinstance(q['chainQ'],list) and len(q['chainQ'])==0,'Finish/queue state')
        need(len(q['grilleQ'])==2 and all(close(a,b/s['fPerQ']) for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=record_limit,'Record to Finish')
        f={int(x['z'])*250+int(x['x']):float(x['standardVolumeFlow']) for x in flows if int(x['cycle'])==i}
        need(set(f)=={2578,2585} and all(close(f[c],q['grilleQ'][j]) for j,c in enumerate(s['portCells'])),'Finish to synchronized flow')
        if i in selected:
            need(s['recordedPressure']==[s['pressure'][c] for c in s['portCells']],'full pressure Record')
            check_selected(s); check_atmospheric_support(s,s['atmosphericGroups'])
            if aggregate: check_native_partition(s)
            need(all(all(s['enclosure'][c]==g['enclosure'] for c in g['cells']) for g in s['atmosphericGroups']),'support enclosure identity')
            if reference:
                from audit_b06_projection import row_math
                refs.append(dict(solve=i,terminal=row_math(s),regional=regional_math(s)))
        else: need('pressure' not in s and 'epochAudit' not in s,'unexpected full sample')
    metrics=dict(maxGaugePa=max(max(abs(float(t['minGaugePa'])),abs(float(t['maxGaugePa']))) for t in tr),maxWindMps=max(float(t['maxWindMps']) for t in tr),minTempC=min(float(t['minTempC']) for t in tr),maxTempC=max(float(t['maxTempC']) for t in tr),maxGrilleQ=max(abs(float(t['standardVolumeFlow'])) for t in flows))
    out=dict(disposition='R10_CANDIDATE_COLLECTED_NOT_PHYSICAL_APPROVAL',cycles=count_cycles,structural='PASS',trajectoryTicks=[ticks[i] for i in range(count_cycles+1)],epochChangeMasks={str(i):masks.count(i) for i in range(4)},skippedCoarse=skipped,references=refs,physicalScreens=metrics)
    if aggregate: out.update(coarseBasis='native-aggregates',coarseGroupCount=13)
    if temporal: out['temporalLifecycle']=temporal_summary
    if reference: out.update(quality(refs,metrics,selected))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
