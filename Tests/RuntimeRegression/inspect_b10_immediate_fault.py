"""Check the two bounded Immediate solve-local failures and ordinary quarantine."""
import sys
from pathlib import Path
from inspect_b10_cycle_fault import BASE_SHA, need, obj, read


def inspect(root, fault, mvid, sha):
    d = root / 'result'
    launch, run = obj(root/'launcher.json'), obj(d/'run.json')
    need(fault in ('AfterUpdate','AfterRecord') and launch['b10ImmediateFault'] == fault
         and launch['fixture'] == 'C' and launch['baseSaveSha256'].upper() == BASE_SHA
         and launch['b10CycleFault'] == 'OrdinaryDirect'
         and launch['b10Schedule'] == run['b10Schedule'] == 'ImmediateGmres'
         and launch['scenario'] == run['scenario'] == 'R10OpenPassive'
         and launch['solver'] == run['solver'] == 'RhsOnly'
         and launch['ductPressurePa'] == launch['lobePressureDifferencePa'] == 20
         and launch['assemblySha256'].lower() == sha.lower()
         and launch['assemblyMvid'].lower() == run['assemblyMvid'].lower() == mvid.lower(), 'scope')
    need(run['status'] == 'aborted' and run['reason'] == 'ordinary_quarantined'
         and run['measurementCompleted'] == run['warmupCompleted'] == 0
         and run['measurementTarget'] == 40 and not list(d.glob('b10-direct-terminal-*')), 'failed cycle published')
    failure = read(d/'failure.txt')
    need(failure.startswith('stage=ordinary_collection\n') and
         '\nSystem.InvalidOperationException: B10 immediate fault: '+fault+'\n' in failure, 'original cause')
    recorded = str(fault == 'AfterRecord')
    need(read(d/'b10-immediate-restoration.txt').splitlines() ==
         ['recordStarted='+recorded, 'wasRecorded='+recorded, 'restored=True'], 'restoration')
    lines = read(d/'b10-ordinary-fault.txt').splitlines()
    receipt = dict(line.split('=',1) for line in lines)
    need(len(lines) == len(receipt) and receipt['completedSteps'] == receipt['observedSteps']
         and int(receipt['lastSyncTick']) < int(receipt['launchTick']) == run['startTick']
         and receipt['gasTask'] in ('null','RanToCompletion'), 'worker completion')
    for k,v in dict(fault=fault, ordinaryScheduler='True', paced='False', settled='True', paused='True',
                    saveEntryRejected='True', reentryBlocked='True', workerCause='True', pendingGas='False',
                    localTask='Faulted', patchTask='null').items():
        need(receipt[k] == v, 'quarantine '+k)


if __name__ == '__main__':
    inspect(Path(sys.argv[1]), *sys.argv[2:])
