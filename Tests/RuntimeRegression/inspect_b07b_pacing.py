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


def validate_ticks(ticks, cycles, arm, end, count=40, *, tracer_control=False, tracer_repeat=False):
    need(not tracer_repeat or tracer_control, "repeat pacing scope")
    need(count in ((40,) if tracer_repeat else (1,) if tracer_control else (40,350)), "unsupported pacing length")
    need(type(arm) is int and type(end) is int and 0 < end-arm <= 6*count+1, "invalid pre-tick window")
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


def inspect(root, scenario="R10", *, tracer_control=False, tracer_repeat=False):
    need(scenario in ("R10", "R12Jet"), "unsupported pacing scenario")
    r=root/'result'
    run=json.loads((r/'run.json').read_text(encoding='utf-8-sig'))
    launch=json.loads((root/'launcher.json').read_text(encoding='utf-8-sig'))
    need(launch.get('b07bPacing')=='PreTickV1' and not (root/'bootstrap-error.txt').exists(), 'pacing admission/failure')
    need(run['scenario']==scenario and launch['scenario']==scenario, 'pacing scenario')
    need(type(tracer_control) is bool and all(a.get('b09TracerControl',False) is tracer_control for a in (run,launch)) and (not tracer_control or (scenario=='R10' and all(a.get('b09R01RecordEnvelope') is True for a in (run,launch)))), 'tracer pacing identity')
    need(type(tracer_repeat) is bool and (not tracer_repeat or (tracer_control and all(a.get("b09R01HighSeedTracer") is True for a in (run,launch)))) and all(a.get("b09TracerRepeat",False) is tracer_repeat for a in (run,launch)), "repeat tracer pacing identity")
    count=1 if tracer_control and not tracer_repeat else 40
    need(run['status']=='completed' and run['reason']=='target_reached' and run['measurementTarget']==run['measurementCompleted']==count and run['intervalTicks']==6, 'incomplete run')
    out=validate_ticks(read_rows(r/'b07b-ticks.csv'),read_rows(r/'b07b-cycles.csv'),run['armTick'],run['endTick'],count,tracer_control=tracer_control,tracer_repeat=tracer_repeat)
    need(run['startTick']==out['launchTicks'][0], 'measurement start')
    return observations(r, out, count, scenario)


def observations(r, out, count, scenario):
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
            need(0 <= c <= count and int(x['gameTick'])==expected[c] and k in ids, 'cross-table clock/identity '+name)
            need((c,k) not in seen, 'duplicate row '+name)
            values={f:float(x[f]) for f in fields};need(all(math.isfinite(v) for v in values.values()), 'nonfinite '+name)
            seen[c,k]=values
        need(set(seen)=={(c,k) for c in range(count+1) for k in ids}, 'cross-table cycle/region coverage '+name)
        out['initialState'][name]={k:seen[0,k] for k in sorted(ids)}
        out['observations'][name]=[dict(cycle=c,gameTick=expected[c],values={k:seen[c,k] for k in sorted(ids)}) for c in range(count+1)]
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
