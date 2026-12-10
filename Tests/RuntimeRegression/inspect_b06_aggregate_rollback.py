"""Explicit first-solve R10 manufactured group-cap rejection, not a solver PASS."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from inspect_b05_jet_rollback import equal_fields, need, read
from inspect_b06_r10_candidate import REGIONS, AUX_SHA256, SAVE


def validate(launch, run, evidence, reject, files, run_id):
    equal_fields(launch, dict(schema='ao.regression-launch.v1', operation='run', fixture='C',
        scenario='R10', solver='RhsOnly', profile='Off', warmup=0, measure=40,
        roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
        ductPressurePa=200, lobePressureDifferencePa=200, geometryVersion=1,
        matrixTrace=False, b05Affine=True, b06R10Affine=True, b06R10Aggregate=True,
        b06AggregateOverflow=True, gameVersion='1.7.5028 rev893'))
    need(str(launch.get('baseSaveSha256','')).lower()==SAVE,'fixture SHA256')
    need(not any(launch.get(k) or run.get(k) for k in ('temporalProbe','b05Jet','b05JetFault',
        'b04Affine','b06VentAffine','b06Projection','b06R10ControlRows','jacobiSweeps',
        'stiffnessDivisor','multiAggregate','guardedPortBlock','dynamicPort')),'conflicting probe')
    mvid=launch.get('assemblyMvid');need(isinstance(mvid,str) and bool(mvid),'MVID')
    equal_fields(run, dict(schema='ao.regression-window.v1', status='aborted', reason='simulation_failed',
        solver='RhsOnly', scenario='R10', profile='Off', assemblyMvid=mvid,
        warmupTarget=0, warmupCompleted=0, measurementTarget=40, measurementCompleted=0,
        pressureIterations=24, jacobiConfigured=False, intervalTicks=6,
        b05Affine=True, b06R10Affine=True, b06R10Aggregate=True))
    equal_fields(evidence, dict(schema='ao.coupled-diagnostics.v1', enabled=False,
        mapId=run['mapId'], startGameTick=run['startTick'], exportGameTick=run['endTick']))
    summary=evidence['summary']
    equal_fields(summary, dict(completedCoupledSolves=0, failedCoupledSolves=1,
        sampledSolves=0, invalidSamples=0, recordedSamples=0, retainedSamples=0))
    need(evidence['samples']==[] and all(v==0 for v in summary['coarseOutcomes'].values()),'no published sample')
    need(set(files)=={'b06-r10-reject-0001.json'},'unexpected Record/queue/temporary evidence')
    equal_fields(reject, dict(schema='ao.b06.r10.rejection.v1',protocol='b06-r10-v2-aggregate',arm='R10',
        assemblyMvid=mvid,runId=run_id,solve=1,fault='GroupCap',stageAtFault='Solving',updatesCompleted=0,
        recordStarted=False,recordedAtFault=False,receiptAtFault=False,recordedAfterRollback=False,
        ownedRestored=True,coefficientsRestored=True,pressureAndRecordRestored=True,
        fixedInputsUnchanged=True,leaseRetired=True,noPendingHandoff=True,published=False,
        aggregateGroupCap=16,aggregateCellCap=4096))
    need(type(reject.get('generation')) is int and reject['generation']>0,'generation')
    need(reject['reason'].splitlines()[0]=='System.InvalidOperationException: AffineDynamicSolve: aggregate group cap','real cap rejection not reached')
    original=reject['originalGroups'];proposed=reject['proposedGroups']
    for groups,n in ((original,13),(proposed,17)):
        need(isinstance(groups,list) and len(groups)==n and all(isinstance(g,list) and g for g in groups),'group count/shape')
        flat=[c for group in groups for c in group]
        need(len(flat)==len(set(flat))==495 and all(type(c) is int and 0<=c<62500 for c in flat),'complete disjoint cell membership')
    need(set(original[0])==set(REGIONS['ductRoom']) and len(original[1])==163 and
        hashlib.sha256(','.join(map(str,sorted(original[1]))).encode()).hexdigest()==AUX_SHA256 and
        sorted(tuple(sorted(g)) for g in original[2:])==sorted(tuple(sorted(g)) for g in [REGIONS['A'],REGIONS['B']]+[[c] for c in REGIONS['corridor']]),'original native support')
    split=original[1]
    expected=original[:1]+[[c] for c in split[:4]]+[split[4:]]+original[2:]
    need(proposed==expected,'exact manufactured partition (not truncation or altered membership)')
    return dict(disposition='EXPECTED_GROUP_CAP_ROLLBACK_NOT_CANDIDATE_PASS',completedCycles=0,
        originalGroups=13,proposedGroups=17,supportCells=495,ownedRestored=True,
        leaseRetired=True,noPublishedRecordOrQueue=True)


def check(root):
    r=root/'result'
    files=[p.name for p in r.iterdir() if p.name.startswith(('b04-','b05-','b06-'))]
    out=validate(read(root/'launcher.json'),read(r/'run.json'),read(r/'evidence.json'),
        read(r/'b06-r10-reject-0001.json'),files,root.name)
    for name in ('trajectory.csv','scenario.csv','flows.csv','topology.csv','fan.csv','thermo.csv'):
        f=r/name
        if not f.exists():continue
        with f.open(encoding='utf-8-sig',newline='') as stream:
            rows=csv.DictReader(stream)
            need(rows.fieldnames is not None and 'cycle' in rows.fieldnames,'cycle column '+name)
            need(all(int(row['cycle'])==0 for row in rows),'unexpected completed cycle '+name)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root),allow_nan=False))
