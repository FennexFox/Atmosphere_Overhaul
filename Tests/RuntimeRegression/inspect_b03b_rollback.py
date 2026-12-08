"""Audit SOR24 or WeightedJacobi23/coarse Native failures; never a successful cycle."""
import argparse
import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from inspect_b03b_baseline import need, sha, check_files, jread
from inspect_b03b_observation import Reader, SAVE, read_header, read_state, mismatch, state_equal
from inspect_b03b_candidate import (FIXED, FIXED_KEYS, INITIAL, STATE_KEYS, read_event,
                                    verify_update_json, affine, guard_field, same)
from inspect_b03b_live import read_json, pressure_initialization, check_normalized_initial

# Canonical payload digests from independently reviewed 0024 SOR24/coarse ON
# proof (header identifiers omitted), before seeing the fault trial results.
# Scratch stops at 8 before the second update; the last evaluator's pressure is
# the accepted arm's sweep-8 boundary (including its coarse correction).
FAULTS = {
    'Update': (13, (4,), 'c3cf4c256011229fe3e69f6d96b2d56de9bb94b7421e9550648cdf4e5d63baa7',
               'ad890ff3ca80a6ef6932dee50387f2a4033a4340e57d42b873a50d2b2fb52a4c', 'InvalidOperationException: DynamicGuardedNative: injected after update'),
    'Scratch': (27, (4,), 'c3cf4c256011229fe3e69f6d96b2d56de9bb94b7421e9550648cdf4e5d63baa7',
                'd98cddd8ef10e78371b01b6cb83102fab2bd4c114a72b660dd6099fea41a8ec3', 'InvalidOperationException: DynamicGuardedSolve: injected after window'),
    'Record': (82, (4,8,12,16,20,23,24), '5f4921f3c7d635f3fcfbe12024b91c98d2a7778ec8c5cd6f7c35dc3a534f1673',
               'e0567eeb25a6baba0cb8b2f07096b91109e2a29688ba3d000f524e7060fecdcc', 'InvalidOperationException: DynamicGuardedNative: injected after Record'),
}
# Frozen from the independently reviewed 0032 weighted coarse-ON success.
WEIGHTED_FAULTS = {
    'Update': (9, (4,), 'a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40',
               'f43705a7eb851fa43a0f24366ca49e2b7722fc98c5290f073f472ea7a0337016', FAULTS['Update'][4]),
    'Scratch': (19, (4,), 'a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40',
                'ebf6ac3db36d09d4892eb4cbcfe7e4e6cec64c0835608f20fd15c2bd8cbc0847', FAULTS['Scratch'][4]),
    'Record': (56, (4,8,12,16,20,22,23), 'e57e06359bf11debcb2f31a8523d776969b6fa0963a1d435e0afbfa098949164',
               '0af68ac7b60935df79367235904479da75456b0066221515adb616f847fe709c', FAULTS['Record'][4]),
}


def rollback_weighted(launch):
    weighted=launch.get('b03bWeightedJacobi',False)
    need(type(weighted) is bool and launch.get('jacobiSweeps',0)==(23 if weighted else 0)
         and not launch.get('b03bTransport',False),'rollback relaxation request')
    return weighted


SLOTS = (
    ('X',1),('Z',1),('beta',1),('rhs',1),('mx',1),('mz',1),('ms',1),
    ('bx',1),('bz',1),('bs',1),('faces',3),('holes',3),
    ('pressureRead',1),('pressureWrite',1),('Fs',2),('FRecorded',2),('PortEvalUnits',2),
    ('ductPort',2),('ductEval',2),('ductShift',2),
    ('mask',1),('alpha',1),('pn',1),('omega',1),('roof',1),('enc',3),('encHole',4),
    ('vx',1),('vz',1),('temperature',1),('Y',2),('F0',2),('components',3),
    ('componentGrilles',3),('componentCounts',3),('componentStarts',3),('componentOffsets',3),
)
GRID = set('X Z beta rhs mx mz ms bx bz bs pressureRead pressureWrite mask alpha pn omega roof enc encHole vx vz temperature'.split())
CHOKE = set(STATE_KEYS) | {'faces','holes'}
RECORD = {'pressureRead','Fs','FRecorded','PortEvalUnits','ductPort'}


def sized(r, cap):
    n=r.i32();need(0<n<=cap,'rollback section size');return r.take(n)


def snapshot(data, weighted=False):
    r=Reader(data);need(r.i32()==len(SLOTS),'rollback slot count')
    a={};refs={}
    for name,kind in SLOTS:
        need(r.string()==name,'rollback slot order')
        refs[name]=r.flag();k=r.u8();n=r.i32()
        if name=='omega' and weighted:
            need(k==0 and n==-1,'weighted null omega slot');a[name]=None;continue
        need(k==kind and 0<=n<=125000,'rollback slot type/length: '+name)
        if name in GRID:need(n==62500,'rollback grid shape: '+name)
        if name in ('Fs','FRecorded','PortEvalUnits','F0'):need(n==2,'rollback port shape: '+name)
        # Raw bytes, including signed zeros and any payload bits in unused scratch.
        a[name]=r.take(n*{1:4,2:8,3:4,4:1}[k])
    scalar=dict(stamp=r.i32(),any=r.flag(),active=r.flag(),recorded=r.flag(),
                coarse=r.flag(),sweeps=r.i32(),prepared=r.flag(),sameNet=r.flag(),
                dirty=r.flag(),airStamp=r.i32(),encStamp=r.i32())
    need(r.f.read()==b'','rollback snapshot trailer')
    return a,refs,scalar


def check_restoration(entry,failed,restored,fault,weighted=False):
    before,refs,sc=snapshot(entry,weighted);after,ref_after,sa=snapshot(restored,weighted);bad,ref_bad,sb=snapshot(failed,weighted)
    need(all(refs.values()) and all(ref_after.values()) and entry==restored,'rollback raw state/reference mismatch')
    need(all(ref_bad[k] or k in ('faces','holes') for k in before),'unexpected failure reference replacement')
    changed={k for k in before if before[k]!=bad[k]}
    need(changed <= CHOKE | (RECORD if fault=='Record' else set()),'unexpected failure mutation: '+str(sorted(changed)))
    need({'X','mx'}<=changed,'fault did not follow actual coefficient mutation')
    need(sc['active'] and sc['prepared'] and sc['sameNet'] and not sc['dirty'] and not sc['recorded'], 'entry transaction state')
    need(sb['active'] and sb['prepared'] and sb['sameNet'] and not sb['dirty'] and sb['any'], 'failure transaction state')
    need(all(sc[k]==sb[k] for k in ('active','prepared','sameNet','dirty','airStamp','encStamp','coarse')), 'failure immutable scalar changed')
    need(sb['recorded']==(fault=='Record'),'actual Record stage mismatch')
    if fault=='Record':
        need({'pressureRead','Fs','FRecorded','PortEvalUnits'}<=changed and sb['sweeps']==(23 if weighted else 24),'post-Record state did not change')
    else:need(sb['sweeps']==sc['sweeps'],'premature sweep commit')
    return before,bad,sc,sb,changed


def check_state_arrays(a,sc,s):
    for k in STATE_KEYS+('faces','holes'):
        need(a[k]==s[k].tobytes(),'actual snapshot differs from coefficient event: '+k)
    need(all(sc[k]==s[k] for k in ('stamp','any','active')),'actual snapshot differs from coefficient flags')


def inspect_binary(data,proof,launch,rid):
    r=Reader(data);need(r.i32()==0x42303352 and r.i32()==1,'rollback wire schema')
    mid=r.string();runid=r.string();fault=r.string();evaluations=r.i32()
    need(fault in FAULTS and fault==launch['dynamicPortFault'] and mid.lower()==launch['assemblyMvid'].lower() and runid==rid,'rollback binary identity')
    weighted=rollback_weighted(launch);sweeps=23 if weighted else 24
    count,ends,prefix_sha,pressure_sha,reason=(WEIGHTED_FAULTS if weighted else FAULTS)[fault]
    need(evaluations==count,'fault evaluation count')
    entry,failed,restored,prefix=[sized(r,64*1024*1024) for _ in range(4)]
    need(r.i32()==62500,'scratch pressure shape');last=r.vec('f',62500)
    need(r.i32()==2,'scratch flow shape');flow=r.vec('d',2)
    need(r.u8()==255 and r.f.read()==b'','rollback proof trailer')
    before,bad,sc,sb,changed=check_restoration(entry,failed,restored,fault,weighted)
    pr=Reader(prefix);h=read_header(pr,candidate=True);offset=pr.f.tell();n=h['n']
    need(h['mvid']==mid and h['runId']==rid and h['sweeps']==sweeps and h['resetVersion']==2 and h['width']==h['height']==250 and h['ambient']==2000 and h['ports']==[2578,2585] and h['pa']==12 and h['fq']==.101325,'candidate prefix identity')
    from inspect_b03b_weighted import WEIGHT
    need(('jacobiWeight' in h)==weighted and ('jacobiWeight' in proof)==weighted and (not weighted or h['jacobiWeight']==proof['jacobiWeight']==WEIGHT),'rollback weight identity')
    need(sha(b''.join(h[k] if isinstance(h[k],bytes) else h[k].tobytes() for k in FIXED_KEYS))==FIXED,'matched fixed rows/response')
    need(sha(prefix[offset:])==prefix_sha,'fault prefix differs from reviewed success arm')
    need(sha(last.tobytes())==pressure_sha,'last scratch pressure differs from matched success boundary')
    need(pr.i32()==1,'fault coarse count');group=pr.ints(4096)
    need(len(group)==35 and set(group)=={z*250+x for z in range(8,13) for x in range(74,81)},'fault coarse support')
    s=read_state(pr,n);p=pr.vec('f',n);initial_flow=pr.vec('d',2)
    need(sha(b''.join(s[k].tobytes() for k in STATE_KEYS))==INITIAL and mismatch(h,s)==0,'fault initial operator')
    check_normalized_initial(h,p);guard_field(h,p,initial_flow)
    check_state_arrays(before,sc,s)
    need(before['pressureRead']==p.tobytes() and before['Fs']==initial_flow.tobytes(),'entry pressure/flow differs from solver initial')
    for k in ('bx','bz','bs','mask','alpha','pn','roof','enc'):
        need(before[k]==h[k].tobytes(),'entry fixed field differs: '+k)
    need(before['encHole']==h['holes'],'entry hole mask differs')
    updates=proof['updates'];need(len(updates)==(6 if fault=='Record' else 1),'fault committed update count')
    transitions=[]
    for end in ends:
        p,t,m=read_event(pr,h,s,end,end==sweeps)
        if end!=sweeps:
            verify_update_json(updates[len(transitions)],s,t,m);transitions.append(m);s=t
    need(pr.f.read()==b'','unexpected candidate success trailer in fault prefix')
    check_state_arrays(bad,sb,s)
    guard_field(h,last,flow);same(flow,affine(h,last),'scratch affine flow mismatch')
    need(transitions[0]['changed']['X']>0 and transitions[0]['changed']['mx']>0,'missing actual nonunit transition')
    if fault=='Record':
        import struct
        port=struct.pack('<2d',*[last[c] for c in h['ports']]);raw=flow.tobytes()
        need(p.tobytes()==last.tobytes() and bad['pressureRead']==last.tobytes() and bad['Fs']==bad['FRecorded']==raw and bad['PortEvalUnits']==port and bad['ductPort'][:16]==port,'actual Record differs from last scratch epoch')
    need(proof['schema']=='ao.dynamic-guarded-port.v1' and proof['status']=='rejected' and proof['reason']==reason and proof['fault']==fault and proof['runId']==rid and proof['assemblyMvid'].lower()==mid.lower() and proof['injected'] is True and proof['restored'] is True and proof['recorded'] is False and proof['recordedBeforeRollback']==proof['commitStarted']==(fault=='Record'),'native rejection identity/stage')
    report=dict(fault=fault,runId=rid,restorationPassed=True,arraySlots=len(SLOTS),scalarSlots=len(sc),
                changedSlots=sorted(changed),changedReferences=sorted(k for k,v in snapshot(failed,weighted)[1].items() if not v),
                snapshotSha256=sha(entry),prefixSha256=prefix_sha,lastPressureSha256=pressure_sha,
                nativeEvaluations=evaluations,completedScratchSweeps={'Update':4,'Scratch':8,'Record':sweeps}[fault],
                actualRecordBeforeRollback=fault=='Record',nonunitTransition=True,transportAuthorized=False,completedCycle=False)
    if weighted:report.update(weightedJacobi=True,jacobiWeight=WEIGHT)
    return report


def inspect_rollback_run(read,rid,names):
    l=read_json(read,'launcher.json');run=read_json(read,'result/run.json');mid=l['assemblyMvid'].lower();fault=l.get('dynamicPortFault')
    weighted=rollback_weighted(l)
    need(fault in FAULTS and l.get('dynamicPort') is True and l.get('dynamicPortCoarse') is True and l.get('b03bLive') is True and l['solver']=='RhsOnly' and l['matrixTrace'] is False,'rollback dispatch request')
    need(not any(l.get(k) for k in ('b03bObserve','b03bManufactured','guardedPortBlock','nativeProbe','stiffnessDivisor','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','temporalProbe','ventTransition','e4Timing','cBaseSweep')),'conflicting rollback probe')
    need(l['schema']=='ao.regression-launch.v1' and l['operation']=='run' and l['fixture']=='C' and l['scenario']=='Default' and l['profile']=='Off' and l['measure']==1 and l['warmup']==0 and l['gameVersion']=='1.7.5028 rev893' and l['baseSaveSha256'].lower()==SAVE and re.fullmatch(r'[0-9a-f]{64}',l['assemblySha256'].lower()),'matched rollback request')
    need([l[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,1,1600],'rollback fixture seeds')
    need(run['schema']=='ao.regression-window.v1' and run['status']=='aborted' and run['reason']=='simulation_failed' and run['measurementCompleted']==0 and run['measurementTarget']==1 and run['warmupCompleted']==run['warmupTarget']==0 and run['solver']=='RhsOnly' and run['profile']=='Off' and run['scenario']=='Default' and run['pressureIterations']==(23 if weighted else 24) and run['jacobiConfigured'] is weighted and run['assemblyMvid'].lower()==mid,'rollback zero-cycle stop')
    need(not {'result/b03b-live-stop.json','result/b03b-candidate.bin','result/b03b-candidate.bin.tmp','result/b03b-rollback.bin.tmp','result/b03b-transport.bin'} & set(names),'unexpected accepted or partial candidate proof')
    values={}
    for name in ('seed','prepared','quarantine'):
        m=read_json(read,'result/b03b-live-'+name+'.json');need(m['schema']=='ao.b03b-live-'+name+'.v1' and m['runId']==rid and m['assemblyMvid'].lower()==mid,'rollback marker identity');values[name]=m
    seed,prep,q=(values[k] for k in ('seed','prepared','quarantine'))
    need(seed['ambientPa']==2000 and seed['ductSeedPa']==1 and seed['lobeDifferencePa']==1600 and seed['nodeCount']==8 and seed['nodePressureAbs']==[2000]*8 and seed['nodeAmount']==[.5]*8 and seed['zeroFlowHistory'] is True and seed['unitThrottle'] is True,'rollback node initialization')
    need(prep['ambientPa']==2000 and all(prep[k] is True for k in ('sameNetwork','zeroFlowHistory','unitThrottle')),'rollback prepared ownership')
    need(q['expectedStop'] is False and q['hadRecorded'] is False and all(q[k] is True for k in ('hadPrepared','noPendingDuctGas','clearedDucts','normalSynchronizationSkipped')) and q['completedCycle'] is False,'rollback quarantine')
    need(FAULTS[fault][4].split(': ',1)[1] in read('result/b03b-live-rejection.txt').decode('utf-8-sig').splitlines()[0],'rollback exception propagation')
    pressure_initialization(read,rid,mid,True)
    desc=read('fixture-base.txt').decode('utf-8-sig').strip();need(desc.split(',')[:-1]==['ao.fixture-base.v1','C','12','12','9','1','71','5','1','0','250','250'] and desc.split(',')[-1].lower()==SAVE and read('fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc and read('isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'rollback handshake')
    for file,count in (('trajectory.csv',4),('flows.csv',2)):
        rows=list(csv.DictReader(io.StringIO(read('result/'+file).decode('utf-8-sig'))));need(len(rows)==count and all(int(x['cycle'])==0 for x in rows),'unexpected completed rollback cycle')
    return inspect_binary(read('result/b03b-rollback.bin'),read_json(read,'result/dynamic-guarded-port.json'),l,rid)


def inspect_rollback_root(root):
    root=Path(root);return inspect_rollback_run(lambda n:(root/n).read_bytes(),root.name,{p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()})


def inspect_rollback_export(path,expected):
    with zipfile.ZipFile(path) as z:
        m=jread(z,'manifest.json');need(m['schema']=='ao.regression-export.v1' and len(m['runs'])==3,'rollback export count');entries={}
        for run in m['runs']:
            for f in run['files']:
                n=run['runId']+'/'+f['path'];need(n not in entries,'duplicate archive entry');entries[n]=dict(size=f['bytes'],sha256=f['sha256'])
        check_files(z,entries);arms=[];seen=set()
        for run in m['runs']:
            rid=run['runId'];read=lambda n:z.read(rid+'/'+n);l=read_json(read,'launcher.json')
            a=inspect_rollback_run(read,rid,{f['path'] for f in run['files']});fault=a['fault'];need(fault not in seen,'duplicate rollback fault');seen.add(fault)
            for k,e in (('assemblyMvid','assemblyMvid'),('assemblySha256','assemblySha256'),('baseSaveSha256','fixtureSha256'),('revision','revision')):
                need(str(run[k]).lower()==str(l[k]).lower()==str(expected[e]).lower(),'rollback export identity '+k)
            need(run['runtimeStatus']=='aborted' and run['reason']=='simulation_failed' and run['measurementCompleted']==0 and run['measurementTarget']==1,'rollback manifest abort')
            need(a.get('weightedJacobi',False)==expected.get('weightedJacobiRollback',False),'rollback matrix relaxation')
            match=[x for x in expected['arms'] if x.get('fault')==fault];need(len(match)==1 and match[0]['runIds']==[rid] and match[0]['exitCode']==0,'rollback arm binding');arms.append(a)
        need(seen==set(FAULTS),'rollback arm matrix')
        return dict(status='NATIVE_ROLLBACK_ONLY',arms=arms,transportAuthorized=False,completedCycles=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',required=True);a=p.parse_args()
    try:print(json.dumps(inspect_rollback_root(a.run_root),indent=2,allow_nan=False))
    except (ValueError,KeyError,OSError,TypeError,OverflowError) as ex:print(str(ex),file=sys.stderr);raise SystemExit(1)
