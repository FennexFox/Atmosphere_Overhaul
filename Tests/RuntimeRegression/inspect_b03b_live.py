"""Independent B03b projection-only evidence. A deliberate abort is NOT a completed cycle."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
import re
import sys
import zipfile
from inspect_b03b_baseline import ARMS, check_files, jread, need, sha
from inspect_b03b_observation import (CAP, SAVE, inspect_observation, Reader, read_header, read_state,
                                     read_sample, read_update, state_equal, mismatch, residual)


def read_json(read, name):
    return json.loads(read(name).decode('utf-8-sig'))


def validate_request(launch, run):
    need(launch.get('b03bLive') is True and launch.get('b03bObserve') is True and not launch.get('b03bManufactured'), 'live flags')
    need(launch['schema']=='ao.regression-launch.v1' and launch['operation']=='run' and launch['fixture']=='C'
         and launch['scenario']=='Default' and launch['profile']=='Off' and launch['measure']==1 and launch['warmup']==0
         and launch['matrixTrace'] is True and launch['gameVersion']=='1.7.5028 rev893' and launch['baseSaveSha256'].lower()==SAVE,'live request')
    need([launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,1,1600], 'live geometry/seeds')
    need(not any(launch.get(k) for k in ('guardedPortBlock','dynamicPort','nativeProbe','stiffnessDivisor','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','temporalProbe','ventTransition','e4Timing','cBaseSweep')), 'conflicting probe')
    solver,sweeps=launch['solver'],run['pressureIterations']
    need((solver,sweeps) in ARMS and launch.get('jacobiSweeps',0)==(23 if sweeps==23 else 0),'live solver/sweeps')
    need(run['schema']=='ao.regression-window.v1' and run['status']=='aborted' and run['reason']=='simulation_failed'
         and run['measurementCompleted']==0 and run['measurementTarget']==1 and run['warmupCompleted']==run['warmupTarget']==0
         and run['solver']==solver and run['profile']=='Off' and run['scenario']=='Default' and run['jacobiConfigured']==(sweeps==23)
         and not run.get('temporalProbe'), 'expected zero-cycle deliberate stop')
    mid=launch['assemblyMvid'].lower()
    need(run['assemblyMvid'].lower()==mid and re.fullmatch(r'[0-9a-f]{64}',launch['assemblySha256'].lower()),'live build identity')
    return solver,sweeps,mid


def validate_markers(read, rid, mid, sweeps, *, candidate=False, nominal=False):
    need(not nominal or candidate, "nominal candidate only")
    ambient=90883.6484375 if nominal else 2000
    lobe=200 if nominal else 1600
    values={}
    for name in ('seed','prepared','stop','quarantine'):
        m=read_json(read,'result/b03b-live-'+name+'.json')
        need(m['schema']=='ao.b03b-live-'+name+'.v1' and m['runId']==rid and m['assemblyMvid'].lower()==mid,'live marker identity: '+name)
        values[name]=m
    seed,prep,stop,q=(values[k] for k in ('seed','prepared','stop','quarantine'))
    need(seed['ambientPa']==ambient and seed['ductSeedPa']==1 and seed['lobeDifferencePa']==lobe
         and 0<seed['nodeCount']<=64 and seed['nodePressureAbs']==[ambient]*seed['nodeCount'] and seed['nodeAmount']==[.5]*seed['nodeCount']
         and seed['zeroFlowHistory'] is True and seed['unitThrottle'] is True,'live node initialization')
    need(prep['ambientPa']==ambient and all(prep[k] is True for k in ('sameNetwork','zeroFlowHistory','unitThrottle')),'live prepare ownership')
    need(stop['stage']==('afterDynamicRecordBeforeGradient' if candidate else 'afterMatrixTraceBeforeGradient') and stop['ambientPa']==ambient and stop['sweeps']==sweeps
         and stop['recorded'] is True and stop['transportAuthorized'] is False,'live stop stage')
    need(all(q[k] is True for k in ('expectedStop','hadPrepared','hadRecorded','noPendingDuctGas','clearedDucts','normalSynchronizationSkipped'))
         and q['completedCycle'] is False,'live quarantine/transport exclusion')
    return seed['nodeCount']


def pressure_initialization(read, rid, mid, required=False):
    try:
        m=read_json(read,'result/b03b-live-pressure-init.json')
    except (FileNotFoundError, KeyError):
        need(not required,'missing normalized pressure initialization marker')
        return None
    need(m['schema']=='ao.b03b-live-pressure-init.v1' and m['runId']==rid
         and m['assemblyMvid'].lower()==mid and m['width']==m['height']==250
         and m['nonzeroSeedCells']==323 and m['zeroGaugeCells']==62177
         and m['verifiedStoredField'] is True,'normalized pressure marker identity/counts')
    count=m['normalizedCells'];lo=m['priorBackgroundMinPa'];hi=m['priorBackgroundMaxPa']
    need(type(count) is int and 0<=count<=62177 and math.isfinite(lo) and math.isfinite(hi)
         and lo<=0<=hi and ((count==0)==(lo==hi==0)), 'normalized background diagnostics')
    return m


def check_normalized_initial(h, p, *, nominal=False):
    # Independently reconstruct the matched prepared C geometry from its
    # fixed descriptor (origin 71,5; 12x12 lobes, 9x1 corridor).
    need(h['width']==h['height']==250 and len(p)==len(h['pn'])==62500,
         'normalized initial pressure geometry')
    expected=[0.]*62500
    half=100. if nominal else 800.
    for x0,z0,w,d,value in ((74,8,7,5,1.),(74,18,12,12,half),(95,18,12,12,-half)):
        for z in range(z0,z0+d):
            for x in range(x0,x0+w):expected[z*250+x]=value
    for field,values in (('pn',h['pn']),('pressure',p)):
        for i,(actual,gauge) in enumerate(zip(values,expected)):
            need(math.isfinite(actual) and abs(actual*h['pa']-gauge)<=.001,
                 f'normalized initial {field} differs at cell {i}')
    need(all(h['mask'][i]>0 for i,gauge in enumerate(expected) if gauge!=0),
         'normalized initial seed not active')


def check_normalized_binary(data):
    r=Reader(data);h=read_header(r);read_state(r,h['n']);a=read_sample(r,h,0,0)
    check_normalized_initial(h,a['p'])


def inspect_rejected_prefix(data, launch, rid, sweeps):
    """Diagnostic-only prefix ending at the first rejected sample. No success trailer."""
    r=Reader(data);h=read_header(r);n=h['n'];total=h['sweeps'];s=read_state(r,n)
    need(h['runId']==rid and h['mvid'].lower()==launch['assemblyMvid'].lower()
         and h['solver']==launch['solver'] and total==sweeps and h['ambient']==2000
         and h['resetVersion']==2 and launch.get('b03bLive') is True,'rejected prefix identity')
    samples=[];initial=None
    def take(stage,k,state):
        nonlocal initial
        a=read_sample(r,h,stage,k)
        if stage==0:
            initial=a;need(not a['recorded'],'initial already recorded')
        pressure=[v*h['pa'] for v in a['p']]
        pressure_bad=any(abs(v)>2000 or (h['mask'][i]>0 and 2000+v<1000) for i,v in enumerate(pressure))
        operator_bad=mismatch(h,state)!=0 or any(v<0 for field in (state['X'],state['Z'],state['beta'],h['alpha']) for v in field)
        q={name:[x/h['fq'] for x in a[key]] for name,key in (('exact','exact'),('working','working'),('recorded','frec'))}
        exceeding=[dict(channel=ch,port=h['ports'][i],standardQ=value) for ch,values in q.items() for i,value in enumerate(values) if abs(value)>.1]
        reason='pressure' if pressure_bad else 'operator' if operator_bad else 'standard flow' if exceeding else None
        ports=[];w=h['width']
        for c in h['ports']:
            ports.append(dict(cell=c,gaugePa=pressure[c],initialGaugePa=initial['p'][c]*h['pa'],
                pnGaugePa=h['pn'][c]*h['pa'],alpha=h['alpha'][c],beta=state['beta'][c],rhs=state['rhs'][c],
                neighborGaugePa=[pressure[j] for j in (c-1,c+1,c-w,c+w)],
                faceWeights=[state['X'][c-1],state['X'][c],state['Z'][c-w],state['Z'][c]]))
        samples.append(dict(stage=stage,sweep=k,ports=ports,standardQ=q,recorded=a['recorded'],
                            peakAbsGaugePa=max(map(abs,pressure)),minActiveAbsolutePa=min(2000+v for i,v in enumerate(pressure) if h['mask'][i]>0),
                            representationMismatch=mismatch(h,state),exceeding=exceeding,reason=reason))
        if r.f.tell()==len(data):
            need(reason is not None,'prefix ends without a rejected sample')
            return a,dict(status='REJECTED_SAMPLE_DIAGNOSTIC_ONLY',candidateAuthorized=False,transportAuthorized=False,
                runId=rid,solver=h['solver'],sweeps=total,ambientPa=h['ambient'],paPerUnit=h['pa'],fPerQ=h['fq'],
                width=h['width'],height=h['height'],portCells=h['ports'],
                Y=[list(h['Y'][:2]),list(h['Y'][2:])],F0=list(h['F0']),samples=samples,
                rejectedResidual=residual(h,state,a['p'],a['exact']))
        need(reason is None,'prefix continues past the first rejected sample')
        return a,None
    a,report=take(0,0,s)
    if report:return report
    for k in range(1,total+1):
        a,report=take(1,k,s)
        if report:return report
        if h['solver']=='Legacy' and (k%4==0 or k==total):s,_=read_update(r,h,s,a,k,False)
        if k in (8,16,total):
            a,report=take(2,k,s)
            if report:return report
    a,report=take(3,total,s)
    if report:return report
    read_update(r,h,s,a,total,True)
    need(r.u8()==3,'terminal restore record');r.string();need(r.flag(),'terminal restore flag')
    restored=read_state(r,n);need(state_equal(s,restored),'terminal state not restored')
    _,report=take(4,total,restored)
    need(report is not None,'unexpected complete observation in rejected prefix')
    return report


def inspect_live_rejected_root(root, *, require_normalized=False):
    root=Path(root);read=lambda name:(root/name).read_bytes()
    launch=read_json(read,'launcher.json');run=read_json(read,'result/run.json')
    solver,sweeps,mid=validate_request(launch,run)
    q=read_json(read,'result/b03b-live-quarantine.json')
    need(q['schema']=='ao.b03b-live-quarantine.v1' and q['runId']==root.name and q['assemblyMvid'].lower()==mid
         and q['expectedStop'] is False and q['completedCycle'] is False
         and all(q[k] is True for k in ('hadPrepared','noPendingDuctGas','clearedDucts','normalSynchronizationSkipped')),'rejection quarantine identity')
    need(not (root/'result/b03b-live-stop.json').exists() and not (root/'result/b03b-observation.bin').exists(),'unexpected success evidence')
    proof=root/'result/b03b-live-rejected-prefix.bin';need(0<proof.stat().st_size<=CAP,'rejected prefix cap')
    data=proof.read_bytes();report=inspect_rejected_prefix(data,launch,root.name,sweeps)
    normalized=pressure_initialization(read,root.name,mid,require_normalized)
    if normalized is not None:
        check_normalized_binary(data);report['pressureInitialization']=normalized
    need(report['width']==report['height']==250 and set(report['portCells'])=={2578,2585},'rejected prefix fixture geometry')
    desc=read('fixture-base.txt').decode('utf-8-sig').strip()
    need(desc.split(',')[:-1]==['ao.fixture-base.v1','C','12','12','9','1','71','5','1','0','250','250']
         and desc.split(',')[-1].lower()==SAVE and read('fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc
         and read('isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'rejected prefix fixture handshake')
    reason=read('result/b03b-live-rejection.txt').decode('utf-8-sig').splitlines()[0]
    report['nativeRejection']=reason
    if report['samples'][-1]['reason']=='standard flow':
        last=report['samples'][-1];match=re.search(r'standard flow guard stage=(\d+) sweep=(\d+) q=(\S+)',reason)
        need(match is not None and (int(match[1]),int(match[2]))==(last['stage'],last['sweep'])
             and math.isclose(float(match[3]),last['exceeding'][0]['standardQ'],rel_tol=2e-12,abs_tol=2e-12),'native flow rejection mismatch')
    return report


def inspect_live_run(read, rid, *, require_normalized=False):
    need(re.fullmatch(r'\d{8}_\d{6}_\d{3}_[0-9a-f]{32}',rid,re.I),'run ID')
    launch=read_json(read,'launcher.json');run=read_json(read,'result/run.json');trace=read_json(read,'result/matrix-trace.json')
    solver,sweeps,mid=validate_request(launch,run)
    quarantine=read_json(read,'result/b03b-live-quarantine.json')
    if quarantine.get('expectedStop') is False:
        reason=read('result/b03b-live-rejection.txt').decode('utf-8-sig').splitlines()[0]
        raise ValueError('Native projection rejected: '+reason)
    nodes=validate_markers(read,rid,mid,sweeps)
    normalized=pressure_initialization(read,rid,mid,require_normalized)
    desc=read('fixture-base.txt').decode('utf-8-sig').strip()
    need(desc.split(',')[:-1]==['ao.fixture-base.v1','C','12','12','9','1','71','5','1','0','250','250'] and desc.split(',')[-1].lower()==SAVE
         and read('fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc
         and read('isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'live fixture handshake')
    need(trace['errors']==0 and trace['solvesStarted']==1 and trace['mapId']==run['mapId']==0 and trace['startTick']==run['startTick'] and trace['exportTick']==run['endTick'] and trace['width']==trace['height']==250,'live trace identity')
    data=read('result/b03b-observation.bin');need(len(data)<=CAP,'observer file cap');capture={}
    obs=inspect_observation(data,launch,trace,capture=capture)
    if normalized is not None:check_normalized_binary(data)
    need(obs['runId']==rid and obs['solver']==solver and obs['sweeps']==sweeps and capture['header']['ambient']==2000 and set(capture['header']['ports'])=={2578,2585},'live binary identity')
    # Initial rows alone: no physical cycle or transport row may be exported.
    rows=list(csv.DictReader(io.StringIO(read('result/trajectory.csv').decode('utf-8-sig'))))
    regions={'ductRoom':(35,1),'A':(144,800),'B':(144,-800),'corridor':(9,0)}
    need(len(rows)==4 and {r['region'] for r in rows}==set(regions),'live initial trajectory')
    for row in rows:
        count,p=regions[row['region']]
        need(int(row['cycle'])==0 and int(row['cells'])==count and all(abs(float(row[k])-p)<=.1 for k in ('minGaugePa','maxGaugePa','meanGaugePa')),'live seed pressure or completed row')
    flows=list(csv.DictReader(io.StringIO(read('result/flows.csv').decode('utf-8-sig'))))
    need(len(flows)==2 and {r['port'] for r in flows}=={'inside','outside'}
         and all(int(r['cycle'])==0 and float(r['standardVolumeFlow'])==0 for r in flows),'live initial flows only')
    # Nonunit transitions, including negative outcome, must be reported rather than forced.
    transitions=[x for x in obs['updates'] if any(x['changed'][k] for k in ('X','Z','beta','mx','mz','ms'))]
    rhs=[x['sweep'] for x in obs['updates'] if x['changed']['rhs']]
    need(not any(x['representationMismatchBefore'] or x['representationMismatchAfter'] for x in obs['updates']+[obs['terminalProbe']]),'live representation')
    report=dict(runId=rid,solver=solver,sweeps=sweeps,nodeCount=nodes,completedCycles=0,transportAuthorized=False,
                actualTransitionSweeps=[x['sweep'] for x in transitions],actualRhsTransitionSweeps=rhs,observation=obs)
    if normalized is not None:report['pressureInitialization']=normalized
    return report


def inspect_live_root(root, *, require_normalized=False):
    root=Path(root)
    return inspect_live_run(lambda name:(root/name).read_bytes(),root.name,require_normalized=require_normalized)


def inspect_live_export(path, expected=None, *, require_normalized=False):
    with zipfile.ZipFile(path) as z:
        m=jread(z,'manifest.json');need(m['schema']=='ao.regression-export.v1' and len(m['runs'])==4,'live export arm count')
        entries={};arms=[];ids=set();identities=set();seen=set()
        for r in m['runs']:
            rid=r['runId'];need(rid not in ids,'duplicate live run');ids.add(rid)
            for f in r['files']:
                n=rid+'/'+f['path'];need(n not in entries,'duplicate export member');entries[n]={'size':f['bytes'],'sha256':f['sha256']}
        check_files(z,entries)
        for r in m['runs']:
            rid=r['runId'];read=lambda name:z.read(rid+'/'+name);l=read_json(read,'launcher.json');run=read_json(read,'result/run.json')
            a=inspect_live_run(read,rid,require_normalized=require_normalized);arm=a['solver'],a['sweeps'];need(arm not in seen,'duplicate live arm');seen.add(arm)
            for key in ('assemblyMvid','assemblySha256','baseSaveSha256','revision','gameVersion'):
                need(str(r[key]).lower()==str(l[key]).lower(),'manifest/launcher '+key)
            need(r['runtimeStatus']=='aborted' and r['reason']=='simulation_failed' and r['measurementCompleted']==0 and r['measurementTarget']==1,'manifest live disposition')
            identity=(l['revision'],l['assemblyMvid'].lower(),l['assemblySha256'].lower(),l['baseSaveSha256'].lower(),l['gameVersion'],run['intervalTicks']);identities.add(identity)
            if expected:
                need(identity[:4]==(expected['revision'],expected['assemblyMvid'].lower(),expected['assemblySha256'].lower(),expected['fixtureSha256'].lower()),'bundle live identity')
                match=[x for x in expected['arms'] if (x['solver'],x['sweeps'])==arm]
                need(len(match)==1 and match[0]['exitCode']==0 and match[0]['runIds']==[rid],'bundle live arm binding')
            arms.append(a)
        need(seen==ARMS and len(identities)==1,'unmatched live arms')
        return dict(status='LIVE_PROJECTIONS_ONLY',manifestFiles=len(entries),candidateAuthorized=False,transportAuthorized=False,arms=arms)


def inspect_live_bundle(path):
    with zipfile.ZipFile(path) as z:
        check_files(z,jread(z,'manifest.json'));r=jread(z,'result.json');need(r['status']=='LIVE_PROJECTIONS_COLLECTED' and r['liveChoke'] is True and r['candidate']=='NOT_RUN' and r['sourceUnchanged'] is True,'incomplete live bundle')
        before=jread(z,'before/source.json');need(before==jread(z,'after/source.json'),'source changed')
        for stage in ('before','after'):
            for n,k in [('staged.diff','stagedSha256'),('unstaged.diff','unstagedSha256'),('untracked.z','untrackedPathsSha256')]:
                need(sha(z.read(stage+'/'+n))==before[k],'source snapshot digest')
        wanted={p:v for p,v in before['expectedBlobs'].items() if p.startswith(('1.6/Source/','1.7/Source/')) and not p.endswith('1.6/Source/AtmosphereOverhaul/AtmosphereOverhaul.csproj')}
        need(jread(z,'build-source-blobs.json')==wanted,'build source identity')
        m=inspect_live_export(io.BytesIO(z.read('runtime.zip')),r);need(m==jread(z,'live-metrics.json'),'live report mismatch')
        for arm in m['arms']:
            need(arm==jread(z,f"{arm['solver']}-{arm['sweeps']}-live.json"),'per-arm live report')
        return m


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('archive',nargs='?');ap.add_argument('--run-root');a=ap.parse_args()
    if bool(a.archive)==bool(a.run_root):ap.error('supply archive or --run-root')
    try:
        print(json.dumps(inspect_live_root(a.run_root) if a.run_root else inspect_live_bundle(a.archive),indent=2,allow_nan=False))
    except (ValueError, OSError, KeyError) as ex:
        print(str(ex),file=sys.stderr);raise SystemExit(1)
