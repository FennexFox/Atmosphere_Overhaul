"""R10 PreTickV1 pacing pilot. Validate clocks, not physical conservation."""
import csv
import json
import math
from pathlib import Path


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def validate_ticks(ticks, cycles, arm, end, count=40):
    need(count in (40,350), "unsupported pacing length")
    expected = list(range(arm, end))
    need([int(x['beforeTick']) for x in ticks] == expected, 'pre-tick coverage')
    need(len(cycles) == count and [int(x['cycle']) for x in cycles] == list(range(1, count+1)), 'cycle coverage')
    launches = [int(x['launchTick']) for x in cycles]
    syncs = [int(x['syncTick']) for x in cycles]
    need(launches == list(range(launches[0], launches[0]+6*count, 6)), 'launch spacing')
    need(arm < launches[0] <= arm+6 and syncs == [t+1 for t in launches] and syncs[-1] == end, 'sync timing')
    need([int(x['beforeTick']) for x in ticks if x['localCompleted']=='1'] == launches, 'local handle coverage')
    for row in ticks:
        need(all(row[k] in ('0','1') for k in ('localCompleted','gasCompleted','pendingDuctGas')), 'task/queue flag')
        hold = float(row['holdMs'])
        need(math.isfinite(hold) and 0 <= hold < 15000, 'hold duration')
    keys = ('dt','ambientTempC','ambientHumidity','ambientWindX','ambientWindZ')
    for row in cycles:
        need(int(row['elapsedTicks']) == 6 and row['pendingDuctGasAfterSync']=='0', 'elapsed/queue')
        need(all(math.isfinite(float(row[k])) for k in keys) and abs(float(row['dt'])-.2) < 1e-7, 'settings')
    return dict(armTick=arm,endTick=end,launchTicks=launches,syncTicks=syncs,producerTicks=6*count,
                gasCompletedBeforeTicks=[int(x['beforeTick']) for x in ticks if x['gasCompleted']=='1'],
                pendingDuctGasBeforeTicks=[int(x['beforeTick']) for x in ticks if x['pendingDuctGas']=='1'],
                observedLaunchSettings=[[float(x[k]) for k in keys] for x in cycles],
                holdMs=sum(float(x['holdMs']) for x in ticks))


def inspect(root, scenario="R10"):
    need(scenario in ("R10", "R12Jet"), "unsupported pacing scenario")
    r=root/'result'
    run=json.loads((r/'run.json').read_text(encoding='utf-8-sig'))
    launch=json.loads((root/'launcher.json').read_text(encoding='utf-8-sig'))
    need(launch.get('b07bPacing')=='PreTickV1' and not (root/'bootstrap-error.txt').exists(), 'pacing admission/failure')
    need(run['scenario']==scenario and launch['scenario']==scenario, 'pacing scenario')
    need(run['status']=='completed' and run['measurementCompleted']==40 and run['intervalTicks']==6, 'incomplete run')
    out=validate_ticks(read_rows(r/'b07b-ticks.csv'),read_rows(r/'b07b-cycles.csv'),run['armTick'],run['endTick'])
    need(run['startTick']==out['launchTicks'][0], 'measurement start')
    regions={'ductRoom','A','B','corridor'}
    schemas={
        'trajectory.csv':('region',regions,('cells','meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')),
        'thermo.csv':('region',regions,('cells','ambientPa','meanTempC','idealDryMassProxyKg')),
        'flows.csv':('port',{'inside','outside'},('x','z','standardVolumeFlow')),
        'scenario.csv':(None,{scenario},('roomSealed','roomCells','openGrilles','skyPorts','activeSkyPorts','skyStandardFlow','ductNodes','ductComponents')),
    }
    out['initialState']={};out['observations']={}
    for name,(group,ids,fields) in schemas.items():
        rows=read_rows(r/name)
        expected=[out['armTick'],*out['syncTicks']]
        seen={}
        for x in rows:
            c=int(x['cycle']);k=x[group] if group else x['scenario']
            need(0 <= c <= 40 and int(x['gameTick'])==expected[c] and k in ids, 'cross-table clock/identity '+name)
            need((c,k) not in seen, 'duplicate row '+name)
            values={f:float(x[f]) for f in fields};need(all(math.isfinite(v) for v in values.values()), 'nonfinite '+name)
            seen[c,k]=values
        need(set(seen)=={(c,k) for c in range(41) for k in ids}, 'cross-table cycle/region coverage '+name)
        out['initialState'][name]={k:seen[0,k] for k in sorted(ids)}
        out['observations'][name]=[dict(cycle=c,gameTick=expected[c],values={k:seen[c,k] for k in sorted(ids)}) for c in range(41)]
    return out


def require_matched_schedule(arms):
    need(len(arms) in (2,3), 'two or three arms required')
    keys=('armTick','endTick','launchTicks','syncTicks','producerTicks','gasCompletedBeforeTicks')
    need(all(all(a[k]==arms[0][k] for k in keys) for a in arms[1:]), 'unmatched local/gas schedule')
    need(all(a.get('initialState')==arms[0].get('initialState') for a in arms[1:]), 'unmatched initial recorded state')


def compare(arms):
    need(len(arms)==3, 'three arms required')
    require_matched_schedule(arms)
    return dict(disposition='CLOCKS_MATCHED_ONLY_PHYSICAL_ACCOUNTING_OPEN',clockMatched=True,
                observedLaunchSettingsMatch=all(a['observedLaunchSettings']==arms[0]['observedLaunchSettings'] for a in arms[1:]),
                fullExogenousHistoryMatched=False,acceptedTransportLedgerComplete=False,
                limitations=['same-tick callback visibility not controlled','launch settings are not full applied source history','gas completion and queue-empty observations are not accepted transfer amounts'])
