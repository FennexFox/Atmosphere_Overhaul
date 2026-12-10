"""Review the dedicated R01 pre-sweep witness, never a solver admission."""
import argparse
import csv
import json
import math
from pathlib import Path

SAVE='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
PROTOCOL='b08-r01-v1-admission'
STOP='System.InvalidOperationException: B08 R01 admission witness stop before sweep'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def equal(obj, expected):
    for key, value in expected.items():
        need(key in obj and obj[key] == value, 'identity/field '+key)
        actual=obj[key]
        if type(value) is bool:
            need(type(actual) is bool, 'boolean field '+key)
        elif type(value) is int:
            numeric = key.endswith(('Pa','Q'))
            need(type(actual) in (int,float) if numeric else type(actual) is int,
                 'numeric field '+key if numeric else 'integer field '+key)
        elif isinstance(value,list) and all(type(x) is int for x in value):
            need(isinstance(actual,list) and all(type(x) is int for x in actual),'integer array '+key)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def numbers(obj, key, count):
    a=obj[key]
    need(isinstance(a,list) and len(a)==count and all(type(v) in (int,float) and math.isfinite(v) for v in a), 'finite shape '+key)
    return a


def classify(w):
    equal(w,dict(stage='prepared_before_first_sweep',width=250,height=250,configuredSweeps=24,
                 recorded=False,transportAuthorized=False,pressureLimitPa=2000,flowLimitQ=20,recordLimitQ=6))
    for key in ('paPerUnit','fPerQ','dt'):
        need(type(w[key]) in (int,float) and math.isfinite(w[key]) and w[key]>0, 'positive finite '+key)
    need(abs(w['dt']-.2)<1e-7,'expected timestep')
    ports=w['portCells'];need(isinstance(ports,list) and all(type(x) is int for x in ports) and (ports==[2578,2585] or ports==[2585,2578]),'exact port cells')
    equal(w,dict(activeGrilles=[0,1] if ports==[2578,2585] else [1,0],components=[0,0]))
    p=numbers(w,'pressure',62500);y=numbers(w,'y',4);f0=numbers(w,'f0',2)
    native=numbers(w,'nativeFlow',2);stored=numbers(w,'storedFlow',2)
    pa=[abs(v)*w['paPerUnit'] for v in p];affine=[]
    for g in range(2):
        v=f0[g]
        for h in range(2):
            v+=y[g*2+h]*p[ports[h]]
        need(math.isfinite(v),'nonfinite represented flow')
        affine.append(v)
    nq=[v/w['fPerQ'] for v in native];aq=[v/w['fPerQ'] for v in affine]
    need(all(math.isfinite(v) for v in pa+nq+aq),'nonfinite converted units')
    # Original Observe checks pressure first, then for each port checks Q before disagreement.
    pressure_bad=[i for i,v in enumerate(pa) if v>w['pressureLimitPa']]
    flow_bad=[g for g in range(2) if max(abs(nq[g]),abs(aq[g]))>w['flowLimitQ']]
    mismatch=[g for g in range(2) if abs(native[g]-affine[g])>1e-12*max(1.,abs(affine[g]))]
    first=None
    if pressure_bad:
        first={'guard':'pressure envelope','cell':pressure_bad[0],'pa':pa[pressure_bad[0]]}
    else:
        for g in range(2):
            if g in flow_bad:
                first={'guard':'working flow envelope','port':g,'nativeQ':nq[g],'affineQ':aq[g]};break
            if g in mismatch:
                first={'guard':'native affine disagreement','port':g};break
    return dict(disposition='INITIAL_WITNESS_ONLY_CANDIDATE_ADMISSION_OPEN',completedCycles=0,executedSweeps=0,
                maxPressurePa=max(pa),maxPressureCell=pa.index(max(pa)),pressureViolationCount=len(pressure_bad),
                portPressurePa=[p[c]*w['paPerUnit'] for c in ports],nativeQ=nq,affineQ=aq,
                storedQ=[v/w['fPerQ'] for v in stored],maxInitialQ=max(map(abs,nq+aq)),
                flowViolationPorts=flow_bad,affineMismatchPorts=mismatch,firstObserveRejection=first,
                initialObserveWouldPass=first is None,storedNativeExactlyEqual=[stored[g]==native[g] for g in range(2)],initialNativeOverRecordLimit=[g for g in range(2) if abs(nq[g])>w['recordLimitQ']],
                terminalRecordLimitEvaluated=False,fullOperatorValidationEvaluated=False)


def validate(launch,run,evidence,w,reject,files,run_id,detached=False,high_seed=False):
    mvid=launch['assemblyMvid'];need(isinstance(mvid,str) and mvid,'MVID')
    equal(launch,dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='R10',solver='RhsOnly',profile='Off',warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=4000 if high_seed else 600,lobePressureDifferencePa=200,geometryVersion=1,matrixTrace=False,b05Affine=True,b06R10Affine=True,b06R10Aggregate=True,b08R01Admission=True,gameVersion='1.7.5028 rev893'))
    need(str(launch.get('baseSaveSha256','')).lower()==SAVE,'fixture SHA256')
    need(not any(launch.get(k) or run.get(k) for k in ('temporalProbe','b05Jet','b05JetFault','b04Affine','b06VentAffine','b06Projection','b06R10ControlRows','jacobiSweeps','stiffnessDivisor','multiAggregate','guardedPortBlock','dynamicPort','b06AggregateOverflow','b07Timing','b07bPacing','b07bAccounting')),'conflicting probe')
    equal(run,dict(schema='ao.regression-window.v1',status='aborted',reason='simulation_failed',solver='RhsOnly',scenario='R10',profile='Off',assemblyMvid=mvid,warmupTarget=0,warmupCompleted=0,measurementTarget=40,measurementCompleted=0,pressureIterations=24,jacobiConfigured=False,intervalTicks=6,b05Affine=True,b06R10Affine=True,b06R10Aggregate=True,b08R01Admission=True))
    need(type(run['mapId']) is int and type(run['startTick']) is int and type(run['endTick']) is int,'run integer identity')
    equal(evidence,dict(schema='ao.coupled-diagnostics.v1',enabled=False,mapId=run['mapId'],startGameTick=run['startTick'],exportGameTick=run['endTick']))
    need(launch.get("b08R01Detached",False) is detached and run.get("b08R01Detached",False) is detached,"detached request identity")
    need(not high_seed or detached,"high seed must be detached")
    need(launch.get("b09R01HighSeedDetached",False) is high_seed and run.get("b09R01HighSeedDetached",False) is high_seed,"high seed identity")
    need(not any(a.get(k) for a in (launch,run) for k in ("b08R01Transport","b09R01Initialization","b09R01RecordEnvelope")),"transport protocol conflict")
    summary=evidence['summary'];equal(summary,dict(completedCoupledSolves=0,failedCoupledSolves=1,sampledSolves=0,invalidSamples=0,recordedSamples=0,retainedSamples=0))
    outcomes=summary['coarseOutcomes']
    need(evidence['samples']==[] and set(outcomes)=={'Accepted','Rejected','Skipped','AlreadyConverged','Error'}
         and all(type(v) is int and v==0 for v in outcomes.values()),'unexpected sample')
    expected={'b06-r10-admission-0001.json','b06-r10-reject-0001.json'}
    if detached: expected.add('b06-r10-detached-0001.json')
    need(set(files)==expected,'unexpected record/queue/temporary evidence')
    common=dict(protocol="b09-r01-v6-high-seed-detached" if high_seed else "b08-r01-v2-detached" if detached else PROTOCOL,arm='R10',assemblyMvid=mvid,runId=run_id,solve=1)
    equal(w,dict(common,schema='ao.b06.r10.admission.v1'));equal(reject,dict(common,schema='ao.b06.r10.rejection.v1',fault='R01Detached' if detached else 'R01Admission',stageAtFault='Solving',updatesCompleted=6 if detached else 0,recordStarted=False,recordedAtFault=False,receiptAtFault=False,recordedAfterRollback=False,ownedRestored=True,coefficientsRestored=True,pressureAndRecordRestored=True,fixedInputsUnchanged=True,leaseRetired=True,noPendingHandoff=True,published=False))
    need(type(w['generation']) is int and w['generation']>0 and w['generation']==reject['generation'],'generation')
    need(reject['reason'].splitlines()[0]==('System.InvalidOperationException: B09 R01 high seed detached witness stop before Record' if high_seed else 'System.InvalidOperationException: B08 R01 detached witness stop before Record' if detached else STOP),'not dedicated witness stop')
    return dict(classify(w),ownedRestored=True,leaseRetired=True,noPublishedRecordOrQueue=True)


def check(root,detached=False,high_seed=False):
    r=root/'result';files=[p.name for p in r.iterdir() if p.name.startswith(('b04-','b05-','b06-'))]
    out=validate(read(root/'launcher.json'),read(r/'run.json'),read(r/'evidence.json'),read(r/'b06-r10-admission-0001.json'),read(r/'b06-r10-reject-0001.json'),files,root.name,detached=detached,high_seed=high_seed)
    for name in ('trajectory.csv','scenario.csv','flows.csv','topology.csv','fan.csv'):
        f=r/name
        if not f.exists():continue
        with f.open(encoding='utf-8-sig',newline='') as stream:
            rows=csv.DictReader(stream);need(rows.fieldnames is not None and 'cycle' in rows.fieldnames,'cycle column '+name)
            need(all(int(row['cycle'])==0 for row in rows),'unexpected completed cycle '+name)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
