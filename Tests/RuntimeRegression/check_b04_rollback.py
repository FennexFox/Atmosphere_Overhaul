"""Check only an explicitly requested B04 first-solve rollback, never a normal run pass."""
import argparse
import json
from pathlib import Path


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def validate(run, launch, evidence, reject, files, fault, mvid, head, sha, run_id):
    need(fault in ('AfterUpdate', 'AfterRecord'), 'unknown fault')
    for k, v in dict(schema='ao.regression-launch.v1', operation='run', fixture='B',
                     scenario='Default', solver='RhsOnly', profile='Off', warmup=0,
                     measure=40, roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
                     ductPressurePa=200, lobePressureDifferencePa=200, geometryVersion=4,
                     ventSchedule='0:0', doorSchedule='0:0', grillePort='insideA',
                     grilleSchedule='0:1,10:0,30:1', ductSchedule='0:1', fanSchedule='0:100',
                     matrixTrace=False, gameVersion='1.7.5028 rev893', revision=head,
                     assemblyMvid=mvid, assemblySha256=sha,
                     baseSaveSha256='989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD').items():
        need(launch.get(k) == v, 'launcher '+k)
    for k, v in dict(schema='ao.regression-window.v1', status='aborted', reason='simulation_failed',
                     solver='RhsOnly', scenario='Default', profile='Off', assemblyMvid=mvid,
                     warmupTarget=0, warmupCompleted=0, measurementTarget=40,
                     measurementCompleted=0, pressureIterations=24, jacobiConfigured=False).items():
        need(run.get(k) == v, 'run '+k)
    need(evidence.get('schema')=='ao.coupled-diagnostics.v1' and evidence.get('enabled') is False
         and evidence.get('mapId')==run['mapId'] and evidence.get('startGameTick')==run['startTick']
         and evidence.get('exportGameTick')==run['endTick'], 'diagnostic identity')
    summary=evidence['summary']
    for k,v in dict(completedCoupledSolves=0, failedCoupledSolves=1, sampledSolves=0,
                    invalidSamples=0, recordedSamples=0, retainedSamples=0).items():
        need(type(summary.get(k)) is int and summary[k]==v, 'diagnostic '+k)
    outcomes=summary['coarseOutcomes']
    need(evidence['samples']==[] and set(outcomes)=={'Accepted','Rejected','Skipped','AlreadyConverged','Error'} and all(type(v) is int and v==0 for v in outcomes.values()), 'published diagnostics')
    need(set(files)=={'b04-reject-0001.json'}, 'unexpected Record/queue/rejection or temporary evidence')
    after_record=fault=='AfterRecord'
    expected=dict(schema='ao.b04.rejection.v1', assemblyMvid=mvid, runId=run_id, arm='R06',
                  protocol='v2', solve=1, fault=fault, stageAtFault='Recorded' if after_record else 'Solving',
                  updatesCompleted=6 if after_record else 1, recordStarted=after_record,
                  recordedAtFault=after_record, receiptAtFault=after_record, recordedAfterRollback=False,
                  ownedRestored=True, coefficientsRestored=True, pressureAndRecordRestored=True,
                  fixedInputsUnchanged=True, leaseRetired=True, noPendingHandoff=True, published=False)
    for k,v in expected.items():
        need(type(reject.get(k)) is type(v) and reject[k]==v, 'rejection '+k)
    need(type(reject.get('generation')) is int and reject['generation']>0, 'generation')
    reason=('System.InvalidOperationException: B04Affine: injected after Record receipt' if after_record
            else 'System.InvalidOperationException: DynamicGuardedSolve: injected after update')
    need(reject['reason'].splitlines()[0]==reason and 'envelopeCaptureError' not in reject, 'fault not reached')
    return dict(status='EXPECTED_ROLLBACK_PASS_NOT_CANDIDATE_PASS', fault=fault, solve=1,
                generation=reject['generation'], stageAtFault=reject['stageAtFault'],
                updatesCompleted=reject['updatesCompleted'], completedCycles=0,
                ownedRestored=True, leaseRetired=True, noPublishedRecordOrQueue=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('fault',choices=['AfterUpdate','AfterRecord'])
    p.add_argument('mvid');p.add_argument('head');p.add_argument('sha');a=p.parse_args()
    r=a.root/'result'
    print(json.dumps(validate(read(r/'run.json'),read(a.root/'launcher.json'),read(r/'evidence.json'),
        read(r/'b04-reject-0001.json'),[f.name for f in r.glob('b04-*')],a.fault,a.mvid,a.head,a.sha,a.root.name),allow_nan=False))

if __name__=='__main__': main()
