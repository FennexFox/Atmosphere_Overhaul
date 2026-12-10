"""Validate bounded B07 R10 timing, not numerical or physical approval."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import re

SCHEMA = 'ao.b07.r10-timing.v1'
BOUND_SCHEMA = 'ao.b07.r10-timing.v2'
FIELDS = ('solve,path,sweeps,total,setup,dispatch,finish,admission,lease,assembly,'
          'affineRun,terminal,record,evidence,complete,dispatchRemainder,epoch,epochAudit').split(',')
SPANS = FIELDS[7:16]
PATHS = {'Legacy': {'Sor', 'PackedSor'}, 'CoupledCoarse': {'CoupledCoarseSor'}, 'RhsOnly': {'CoupledRhsSor'}}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def inspect_rows(rows, mode, solver, frequency):
    need(mode in ('Summary', 'Detailed') and solver in PATHS, 'request')
    need(mode != 'Detailed' or solver == 'RhsOnly', 'detailed scope')
    need(type(frequency) is int and frequency > 0, 'stopwatch frequency')
    need(len(rows) == 40, 'timing row count')
    samples = []
    for i, row in enumerate(rows, 1):
        need(len(row) == len(FIELDS), 'timing row width')
        need(row[0] == str(i) and row[1] in PATHS[solver] and row[2] == '24', 'solve identity/path/sweeps')
        try:
            values = dict(zip(FIELDS[3:], map(int, row[3:])))
        except (TypeError, ValueError) as ex:
            raise ValueError('noninteger stopwatch ticks') from ex
        need(all(v >= 0 for v in values.values()) and values['total'] > 0 and values['dispatch'] > 0, 'nonpositive total or negative interval')
        need(values['total'] == sum(values[k] for k in ('setup', 'dispatch', 'finish')), 'common partition')
        need(values['dispatch'] == sum(values[k] for k in SPANS), 'dispatch partition')
        if mode == 'Summary':
            need(all(values[k] == 0 for k in SPANS[:-1]+['epoch','epochAudit']), 'summary has detailed timings')
        else:
            need(values['affineRun'] > 0 and values['epoch'] > 0 and values['evidence'] > 0, 'missing detailed span')
            need(values['epochAudit'] <= values['epoch'] <= values['affineRun'], 'nested span containment')
        samples.append(values)
    def stats(k):
        values = sorted(v[k]*1000/frequency for v in samples)
        return dict(totalMs=sum(values), medianMs=statistics.median(values), p95Ms=values[37], maxMs=values[-1])
    keys = ['total','setup','dispatch','finish'] + (SPANS+['epoch','epochAudit'] if mode == 'Detailed' else [])
    return dict(schema=SCHEMA, timingMode=mode, solver=solver, frequency=frequency, count=len(samples),
                actualPaths=sorted({row[1] for row in rows}), stageStats={k:stats(k) for k in keys},
                nestedSpans=['epoch subset of affineRun','epochAudit subset of epoch'],
                perSolveMs=[{k:v[k]*1000/frequency for k in keys} for v in samples])


def timing_identity(header, launch, run):
    need(len(header) in (4,5) and header[1]==launch.get('b07Timing') and
         header[2].lower()==run['assemblyMvid'].lower(),'timing header identity')
    if header[0]==SCHEMA:
        need(len(header)==4 and 'b07TimingCaptureId' not in run,'legacy timing header identity')
        return None
    need(header[0]==BOUND_SCHEMA and len(header)==5 and re.fullmatch(r'[0-9a-f]{32}',header[4]) is not None
         and run.get('b07TimingCaptureId')==header[4],'timing capture identity')
    return header[4]


def nested_identity(header, outer, common, kind):
    capture=common['captureId']
    version='v2' if capture is not None else 'v1'
    expected=['ao.b07.r10-'+kind+'.'+version,outer[2],outer[3]]
    if capture is not None: expected.append(capture)
    need(header==expected and outer[0]==common['schema'] and outer[4:]==expected[3:]
         and outer[2].lower()==common['assemblyMvid'].lower() and int(outer[3])==common['frequency'],kind+' capture identity')
    return expected[0]


def inspect(root):
    launch = read(root/'launcher.json'); run = read(root/'result/run.json')
    need(launch.get('scenario') == run.get('scenario') == 'R10' and launch.get('fixture') == 'C', 'scenario')
    need(run.get('status') == 'completed' and run.get('measurementCompleted') == run.get('measurementTarget') == 40, 'incomplete run')
    need(launch.get('solver') == run.get('solver') and launch['assemblyMvid'].lower() == run['assemblyMvid'].lower(), 'run identity')
    with (root/'b07-timing.csv').open(encoding='utf-8-sig', newline='') as f:
        data = list(csv.reader(f))
    need(len(data)>=2,'timing header missing')
    capture=timing_identity(data[0],launch,run)
    need(data[1] == FIELDS, 'timing field schema')
    result = inspect_rows(data[2:], data[0][1], run['solver'], int(data[0][3]))
    result.update(schema=data[0][0],captureId=capture,captureIdentity='BOUND_TO_RUN' if capture is not None else 'HISTORICAL_UNBOUND')
    elapsed = run['endTick']-run['startTick']
    need(type(elapsed) is int and elapsed > 0, 'elapsed tick range')
    with (root/'result/trajectory.csv').open(encoding='utf-8-sig', newline='') as f:
        ticks = {}
        for row in csv.DictReader(f):
            cycle, tick = int(row['cycle']), int(row['gameTick'])
            need(ticks.setdefault(cycle,tick) == tick, 'cycle tick disagreement')
    need(set(ticks) == set(range(41)) and ticks[0] == run['armTick'] and ticks[40] == run['endTick'], 'trajectory tick coverage')
    deltas = [ticks[i]-ticks[i-1] for i in range(1,41)]
    need(all(v > 0 for v in deltas), 'non-increasing cadence')
    result.update(runId=root.name, assemblyMvid=run['assemblyMvid'], elapsedMeasuredTicks=elapsed,
                  measuredTicksPerCycle=elapsed/40, trajectoryTicks=[ticks[i] for i in range(41)],
                  trajectoryTickDeltas=deltas, medianCycleTicks=statistics.median(deltas),
                  disposition='TIMING_COLLECTED_NOT_PHYSICAL_OR_PERFORMANCE_APPROVAL')
    return result



CORE_STAGES = ('inputAndRowValidation','blockFactor','coarseAssembly','initialObservation',
               'initialResidual','smoothAndFrame','preBlockObservation','blockAndCertification',
               'postBlockObservation','coarseApply','finalResidual')
CORE_COUNTS = (7,7,7,7,7,48,48,24,24,3,7)


def inspect_core_rows(rows, common):
    need(len(common)==40 and len(rows)==40*len(CORE_STAGES), 'core row count')
    samples=[]
    for i, outer in enumerate(common,1):
        data={}
        for j,(name,count) in enumerate(zip(CORE_STAGES,CORE_COUNTS)):
            row=rows[(i-1)*len(CORE_STAGES)+j]
            need(len(row)==4 and row[:3]==[str(i),str(j),str(count)], 'core order/count')
            value=int(row[3]); need(value>=0,'negative core interval'); data[name]=value
        values=dict(zip(FIELDS[3:],map(int,outer[3:])))
        remainder=values['affineRun']-values['epoch']-sum(data.values())
        need(remainder>=0 and sum(data.values())>0,'core/epoch containment')
        data['adapterAndUnattributed']=remainder; data['epoch']=values['epoch']
        samples.append(data)
    return samples


def inspect_core(root):
    common=inspect(root)
    need(common['timingMode']=='Detailed','core requires Detailed')
    with (root/'b07-timing.csv').open(encoding='utf-8-sig',newline='') as f:
        outer=list(csv.reader(f))
    with (root/'b07-core.csv').open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.reader(f))
    need(len(data)>=2,'core header missing')
    schema=nested_identity(data[0],outer[0],common,'core')
    need(data[1]==['solve','stage','count','ticks'],'core schema')
    raw=inspect_core_rows(data[2:],outer[2:]); frequency=common['frequency']
    stats={}
    for k in raw[0]:
        v=sorted(s[k]*1000/frequency for s in raw)
        stats[k]=dict(totalMs=sum(v),medianMs=statistics.median(v),p95Ms=v[37],maxMs=v[-1])
    return dict(schema=schema,captureId=common['captureId'],captureIdentity=common['captureIdentity'],runId=common['runId'],assemblyMvid=common['assemblyMvid'],
                frequency=frequency,stageStats=stats,countsPerSolve=dict(zip(CORE_STAGES,CORE_COUNTS)),
                disposition='CORE_TIMING_COLLECTED_NOT_APPROVAL')


EVALUATION_STAGES = ('requireBefore','cloneAndInitialize','nativeEvaluateAndGuard',
                     'pressureMutationScan','requireAfter','projectFlows')


def inspect_evaluation_rows(rows, common, skipped_coarse):
    need(len(common)==40 and len(rows)==40*len(EVALUATION_STAGES), 'evaluation row count')
    need(type(skipped_coarse) is int and 0<=skipped_coarse<=120, 'skipped coarse count')
    samples=[]; calls=[]
    for i, outer in enumerate(common,1):
        data={}; count=None
        for j,name in enumerate(EVALUATION_STAGES):
            row=rows[(i-1)*len(EVALUATION_STAGES)+j]
            need(len(row)==4 and row[:2]==[str(i),str(j)], 'evaluation order')
            n,t=map(int,row[2:]);need(83<=n<=86 and t>=0,'evaluation count/ticks')
            if count is None: count=n
            need(count==n,'evaluation stage count mismatch');data[name]=t
        values=dict(zip(FIELDS[3:],map(int,outer[3:])))
        data['evaluationTotal']=sum(data.values())
        need(0<data['evaluationTotal']<=values['affineRun']-values['epoch'],'evaluation containment')
        calls.append(count);samples.append(data)
    need(sum(calls)==40*83+skipped_coarse,'evaluation/coarse skip count mismatch')
    return samples,calls


def inspect_evaluation(root, skipped_coarse):
    common=inspect(root)
    need(common['timingMode']=='Detailed','evaluation requires Detailed')
    with (root/'b07-timing.csv').open(encoding='utf-8-sig',newline='') as f:
        outer=list(csv.reader(f))
    with (root/'b07-evaluation.csv').open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.reader(f))
    need(len(data)>=2,'evaluation header missing')
    schema=nested_identity(data[0],outer[0],common,'evaluation')
    need(data[1]==['solve','stage','count','ticks'],'evaluation schema')
    raw,calls=inspect_evaluation_rows(data[2:],outer[2:],skipped_coarse)
    stats={}
    for k in raw[0]:
        v=sorted(s[k]*1000/common['frequency'] for s in raw)
        stats[k]=dict(totalMs=sum(v),medianMs=statistics.median(v),p95Ms=v[37],maxMs=v[-1])
    return dict(schema=schema,captureId=common['captureId'],captureIdentity=common['captureIdentity'],runId=common['runId'],assemblyMvid=common['assemblyMvid'],
                frequency=common['frequency'],stageStats=stats,callsPerSolve=calls,
                disposition='NESTED_EVALUATOR_ATTRIBUTION_NOT_ADDITIVE_TO_CORE_OR_APPROVAL')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path)
    print(json.dumps(inspect(parser.parse_args().root),indent=2,allow_nan=False))
