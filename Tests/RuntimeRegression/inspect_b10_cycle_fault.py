"""B10 exact isolated first-cycle abort evidence; not a conservation/recovery test."""
import argparse
import csv
import json
from pathlib import Path

BASE_SHA = '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D'
FAULTS = {'AfterQueue': ('tick_gate', 'paced_quarantined', 'Faulted', 'True'),
          'AfterDrain': ('paced_collection', 'harness_exception', 'RanToCompletion', 'False')}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def obj(path):
    return json.loads(read(path))


def rows(path):
    return list(csv.DictReader(read(path).splitlines()))


def inspect_ordinary(root, fault, mvid, sha256):
    stage = 'ordinary_collection'
    need(fault in ('OrdinaryAfterQueue', 'OrdinaryAfterDrain'), 'ordinary fault scope')
    where = fault[len('Ordinary'):]
    queue = where == 'AfterQueue'
    d = root / 'result'
    launch, run = obj(root / 'launcher.json'), obj(d / 'run.json')
    need(launch['operation'] == 'run' and launch['fixture'] == 'C' and launch['baseSaveSha256'].upper() == BASE_SHA
         and not launch.get('b07bPacing') and not run.get('b07bPacing') and launch['b10CycleFault'] == fault
         and launch['b05Affine'] is True and launch['ductPressurePa'] == launch['lobePressureDifferencePa'] == 200
         and launch['measure'] == 40 and launch['warmup'] == 0 and launch['profile'] == 'Off', 'ordinary launch scope')
    need(launch['assemblySha256'].lower() == sha256.lower() and launch['assemblyMvid'].lower() == run['assemblyMvid'].lower() == mvid.lower()
         and read(root / 'isolated-ready.txt').strip().lower() == mvid.lower(), 'ordinary assembly identity')
    need(launch['solver'] == run['solver'] == 'RhsOnly' and launch['scenario'] == run['scenario'] == 'R10'
         and run['b06R10Aggregate'] is True and run['status'] == 'aborted' and run['reason'] == 'ordinary_quarantined'
         and run['warmupTarget'] == run['warmupCompleted'] == run['measurementCompleted'] == 0
         and run['measurementTarget'] == 40 and run['pressureIterations'] == 24 and run['intervalTicks'] == 6, 'ordinary abort classification')
    need(not (root / 'bootstrap-error.txt').exists() and not list(d.glob('b07b-*')), 'unexpected bootstrap failure or paced evidence')
    failure = read(d / 'failure.txt')
    cause = 'System.InvalidOperationException: B10 cycle fault: ' + where
    need(failure.startswith('stage=' + stage + '\n') and ('\n' + cause) in failure, 'ordinary original exception missing')
    pairs = [line.split('=', 1) for line in read(d / 'b10-ordinary-fault.txt').splitlines()]
    need(all(len(p) == 2 for p in pairs) and len({p[0] for p in pairs}) == len(pairs), 'invalid ordinary receipt')
    receipt = dict(pairs)
    for key, value in {'schema': 'ao.b10.ordinary-fault.v1', 'fault': where, 'ordinaryScheduler': 'True',
                       'paced': 'False', 'settled': 'True', 'paused': 'True', 'saveEntryRejected': 'True',
                       'reentryBlocked': 'True', 'workerCause': str(queue), 'pendingGas': str(queue),
                       'localTask': 'Faulted' if queue else 'RanToCompletion', 'patchTask': 'null'}.items():
        need(receipt.get(key) == value, 'ordinary receipt mismatch: ' + key)
    need(receipt.get('gasTask') in ('null', 'RanToCompletion'), 'ordinary independent gas worker not settled successfully')
    tick = int(receipt['launchTick'])
    need(tick == run['startTick'] and run['armTick'] < tick <= run['armTick'] + 6
         and int(receipt['lastSyncTick']) < tick and int(receipt['completedSteps']) == int(receipt['observedSteps']), 'ordinary completion advanced')
    need(run['endTick'] >= tick, 'ordinary abort clock')
    expected = {'b06-r10-record-0001.json', 'b06-r10-queued-0001.json'}
    need({p.name for p in d.glob('b06-r10-*')} == expected, 'ordinary one Record/Finish/queue generation')
    for name in ('record', 'queued'):
        item = obj(d / f'b06-r10-{name}-0001.json')
        need(item['schema'] == f'ao.b06.r10.{name}.v1' and item['assemblyMvid'].lower() == mvid.lower()
             and item['runId'] == root.name and item['arm'] == 'R10' and item['protocol'] == 'b06-r10-v2-aggregate'
             and item['solve'] == item['generation'] == 1, 'ordinary Record/Finish identity')
        need(item['sweeps'] == 24 if name == 'record' else item['substeps'] > 0, 'ordinary work before fault')
    for name in ('trajectory.csv', 'flows.csv', 'scenario.csv', 'thermo.csv'):
        path = d / name
        if path.exists():
            need(all(int(row['cycle']) == 0 for row in rows(path)), 'ordinary completed cycle in ' + name)
    return dict(disposition='ORDINARY_CONTAINMENT_SAVE_ENTRY_ONLY_NOT_RECOVERY', fault=fault, stage=stage,
                completedCycles=0, attemptedCycles=1, sweeps=24, producerTicks=run['endTick']-run['armTick'], receipt=receipt)


def inspect(root, fault, mvid, sha256):
    if fault in ('OrdinaryAfterQueue', 'OrdinaryAfterDrain'):
        return inspect_ordinary(root, fault, mvid, sha256)
    need(fault in FAULTS, 'fault scope')
    stage, reason, status, pending = FAULTS[fault]
    d = root / 'result'
    launch, run = obj(root / 'launcher.json'), obj(d / 'run.json')
    need(launch['operation'] == 'run' and launch['fixture'] == 'C' and launch['baseSaveSha256'].upper() == BASE_SHA
         and launch['b07bPacing'] == 'PreTickV1' and launch['b10CycleFault'] == fault
         and launch['b05Affine'] is True and launch['ductPressurePa'] == launch['lobePressureDifferencePa'] == 200
         and launch['measure'] == 40 and launch['warmup'] == 0 and launch['profile'] == 'Off', 'launch scope')
    need(launch['assemblySha256'].lower() == sha256.lower() and launch['assemblyMvid'].lower() == run['assemblyMvid'].lower() == mvid.lower()
         and read(root / 'isolated-ready.txt').strip().lower() == mvid.lower(), 'assembly identity')
    need(launch['solver'] == run['solver'] == 'RhsOnly' and launch['scenario'] == run['scenario'] == 'R10'
         and run['b06R10Aggregate'] is True and run['status'] == 'aborted' and run['reason'] == reason
         and run['warmupTarget'] == run['warmupCompleted'] == run['measurementCompleted'] == 0
         and run['measurementTarget'] == 40 and run['pressureIterations'] == 24 and run['intervalTicks'] == 6, 'abort classification')
    marker = read(root / 'bootstrap-error.txt')
    failure = read(d / 'failure.txt')
    cause = 'System.InvalidOperationException: B10 cycle fault: ' + fault
    need(marker.startswith('stage=' + stage + '\n' + cause) and failure.startswith('stage=' + stage + '\n')
         and ('\n' + cause) in failure, 'original exception/stage missing')
    pairs = [line.split('=', 1) for line in read(d / 'b10-cycle-fault.txt').splitlines()]
    need(all(len(p) == 2 for p in pairs) and len({p[0] for p in pairs}) == len(pairs), 'invalid receipt')
    receipt = dict(pairs)
    for key, value in {'schema': 'ao.b10.cycle-fault.v1', 'fault': fault, 'quarantined': 'True', 'settled': 'True',
                       'firstCause': 'True', 'disposition': 'ContainPartialCycle', 'synced': '0', 'pendingGas': pending,
                       'localTask': status, 'patchTask': 'null', 'gasTask': 'null'}.items():
        need(receipt.get(key) == value, 'receipt mismatch: ' + key)
    tick = int(receipt['launchTick'])
    need(tick == run['startTick'] and run['armTick'] < tick <= run['armTick'] + 6
         and int(receipt['lastSyncTick']) < tick and int(receipt['completedSteps']) == int(receipt['observedSteps']), 'completion advanced')
    need(run['endTick'] == tick + (fault == 'AfterDrain'), 'abort tick')
    need(not rows(d / 'b07b-cycles.csv'), 'unexpected synchronized cycle')
    ticks = rows(d / 'b07b-ticks.csv')
    expected_ticks = list(range(run['armTick'], run['endTick']))
    need([int(t['beforeTick']) for t in ticks] == expected_ticks, 'unexpected tick coverage')
    local = [t for t in ticks if t['localCompleted'] == '1']
    need((not local if fault == 'AfterQueue' else len(local) == 1 and int(local[0]['beforeTick']) == tick
          and local[0]['pendingDuctGas'] == '1'), 'local collection gate')
    expected = {'b06-r10-record-0001.json', 'b06-r10-queued-0001.json'}
    need({p.name for p in d.glob('b06-r10-*')} == expected, 'exact one Record/Finish/queue generation')
    record, queued = (obj(d / f'b06-r10-{name}-0001.json') for name in ('record', 'queued'))
    for item, name in ((record, 'record'), (queued, 'queued')):
        need(item['schema'] == f'ao.b06.r10.{name}.v1' and item['assemblyMvid'].lower() == mvid.lower()
             and item['runId'] == root.name and item['arm'] == 'R10' and item['protocol'] == 'b06-r10-v2-aggregate'
             and item['solve'] == item['generation'] == 1, 'Record/Finish identity')
    need(record['sweeps'] == 24 and queued['substeps'] > 0, 'unexpected work before fault')
    return dict(disposition='EXPECTED_ABORT_CONTAINED_NOT_RECOVERY', fault=fault, stage=stage,
                completedCycles=0, attemptedCycles=1, sweeps=24, producerTicks=run['endTick']-run['armTick'], receipt=receipt)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--fault', choices=tuple(FAULTS)+('OrdinaryAfterQueue', 'OrdinaryAfterDrain'), required=True)
    p.add_argument('--mvid', required=True)
    p.add_argument('--sha256', required=True)
    a = p.parse_args()
    print(json.dumps(inspect(a.root, a.fault, a.mvid, a.sha256), allow_nan=False))
