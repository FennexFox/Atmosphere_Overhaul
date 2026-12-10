"""Bounded first-solve R12Jet fault evidence; never a candidate or physical PASS."""
import argparse
import csv
import json
import math
from pathlib import Path
import struct

FIXTURE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
# Exact prepared C-v1 real building footprint observed in 0009/0010/0011a.
OUTLETS = [z * 250 + x for z in (11, 10, 9) for x in range(70, 58, -1)]


def need(ok, label):
    if not ok:
        raise ValueError('B05 Jet rollback: ' + label)


def equal_fields(obj, fields):
    for key, val in fields.items():
        need(type(obj.get(key)) is type(val) and obj[key] == val, key)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bits(v):
    return struct.pack('<f', v)


def validate(launch, run, evidence, reject, files, fault, run_id):
    need(fault in ('AfterUpdate', 'AfterRecord'), 'explicit fault')
    equal_fields(launch, dict(schema='ao.regression-launch.v1', operation='run', fixture='C',
        scenario='R12Jet', solver='RhsOnly', profile='Off', warmup=0, measure=40,
        roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
        ductPressurePa=200, lobePressureDifferencePa=200, geometryVersion=1,
        matrixTrace=False, b05Affine=True, b05Jet=True, b05JetFault=fault,
        gameVersion='1.7.5028 rev893'))
    need(str(launch.get('baseSaveSha256','')).lower()==FIXTURE, 'fixture SHA256')
    mvid=launch.get('assemblyMvid'); need(isinstance(mvid,str) and bool(mvid),'MVID')
    equal_fields(run, dict(schema='ao.regression-window.v1', status='aborted', reason='simulation_failed',
        solver='RhsOnly', scenario='R12Jet', profile='Off', assemblyMvid=mvid,
        warmupTarget=0, warmupCompleted=0, measurementTarget=40, measurementCompleted=0,
        pressureIterations=24, jacobiConfigured=False, intervalTicks=6,
        b05Affine=True, b05Jet=True, b05JetFault=fault))
    equal_fields(evidence, dict(schema='ao.coupled-diagnostics.v1', enabled=False,
        mapId=run['mapId'], startGameTick=run['startTick'], exportGameTick=run['endTick']))
    summary=evidence['summary']
    equal_fields(summary, dict(completedCoupledSolves=0, failedCoupledSolves=1,
        sampledSolves=0, invalidSamples=0, recordedSamples=0, retainedSamples=0))
    need(evidence['samples']==[] and all(v==0 for v in summary['coarseOutcomes'].values()),'no published sample')
    need(set(files)=={'b05-reject-0001.json'},'unexpected Record/queue/thermal/temporary evidence')
    record=fault=='AfterRecord'
    equal_fields(reject, dict(schema='ao.b05.rejection.v1', protocol='b05-v4-jet', arm='R12Jet',
        assemblyMvid=mvid, runId=run_id, solve=1, fault=fault,
        stageAtFault='Recorded' if record else 'Solving', updatesCompleted=6 if record else 1,
        recordStarted=record, recordedAtFault=record, receiptAtFault=record, recordedAfterRollback=False,
        ownedRestored=True, coefficientsRestored=True, pressureAndRecordRestored=True,
        fixedInputsUnchanged=True, leaseRetired=True, noPendingHandoff=True,
        published=False, jetMembershipRestored=True))
    need(type(reject.get('generation')) is int and reject['generation']>0,'generation')
    reason=('System.InvalidOperationException: B04Affine: injected after Record receipt' if record
            else 'System.InvalidOperationException: DynamicGuardedSolve: injected after update')
    need(reject['reason'].splitlines()[0]==reason,'expected fault not reached')
    outlets=reject['jetOutlets']; n=len(OUTLETS)
    need(outlets==OUTLETS,'actual 36 outlet membership/order')
    def vector(key, v):
        need(isinstance(v,list) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) for x in v),key)
        try:
            result=[struct.unpack("<f", bits(x))[0] for x in v]
        except (OverflowError, struct.error) as exc:
            raise ValueError("invalid binary32 "+key) from exc
        need(all(math.isfinite(x) for x in result),key)
        return result
    requested=vector('jetRequested',reject['jetRequested']); need(all(x>0 for x in requested),'positive demand')
    before,at,after=(vector(k,reject[k]) for k in ('jetRatesBefore','jetRatesAtFault','jetRatesAfter'))
    history=reject['jetRateProposals']
    need(isinstance(history,list) and len(history)==(7 if record else 2),'proposal coverage')
    history=[vector("proposal",h) for h in history]
    for h in history:
        need(all(0<=x<=q for x,q in zip(h,requested)),'proposal domain')
    need(any(x>0 for x in history[-1]),'no positive proposal at fault')
    need(all(bits(x)==bits(0.) for x in before+after),'zero rates restored bitwise')
    expected=history[-1] if record else before
    need(all(bits(x)==bits(y) for x,y in zip(at,expected)), 'live rates at fault')
    if record:
        need(any(x>0 for x in at),'Record did not mutate live rates')
    return dict(disposition='EXPECTED_ROLLBACK_PASS_NOT_CANDIDATE_PASS',fault=fault,
        solve=1,generation=reject['generation'],stageAtFault=reject['stageAtFault'],
        updatesCompleted=reject['updatesCompleted'],completedCycles=0,pumps=n,
        maxProposedRate=max(history[-1]),maxLiveRateAtFault=max(at),maxRestoredRate=max(after),
        ownedRestored=True,leaseRetired=True,noPublishedRecordOrQueue=True)


def check(root, fault):
    r=root/'result'
    out=validate(read(root/'launcher.json'),read(r/'run.json'),read(r/'evidence.json'),
        read(r/'b05-reject-0001.json'),[p.name for p in r.glob('b05-*')],fault,root.name)
    # A synchronized seed row may exist; a measured transport row must not.
    for name in ('jet-window.csv','jet-sync-thermal.csv','jet-control.csv','trajectory.csv','scenario.csv','flows.csv','thermo.csv'):
        f=r/name
        if not f.exists():
            continue
        with f.open(encoding='utf-8-sig',newline='') as stream:
            rows=csv.DictReader(stream)
            need(rows.fieldnames is not None and 'cycle' in rows.fieldnames,'cycle column '+name)
            need(all(int(row['cycle'])==0 for row in rows),'unexpected completed cycle '+name)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
    p.add_argument('--fault',required=True,choices=('AfterUpdate','AfterRecord'));a=p.parse_args()
    print(json.dumps(check(a.root,a.fault),allow_nan=False))
