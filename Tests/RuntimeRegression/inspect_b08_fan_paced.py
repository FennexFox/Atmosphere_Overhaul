"""Exact B-v4 FanLong pacing witness; no new physical tolerance."""
import json
from pathlib import Path
from inspect_b07b_pacing import validate_ticks, need, read_rows
from inspect_b06_vent_candidate import request, check, SAVE


def clock(root):
    directory = root/'result'
    launch = json.loads((root/'launcher.json').read_text(encoding='utf-8-sig'))
    run = json.loads((directory/'run.json').read_text(encoding='utf-8-sig'))
    request(launch, run, 'FanLong')
    need(launch.get('b07bPacing')=='PreTickV1' and not launch.get('b07bAccounting')
         and not launch.get('b07Timing') and not (root/'bootstrap-error.txt').exists(), 'FanLong pacing identity')
    need(run['intervalTicks']==6, 'FanLong interval')
    report = validate_ticks(read_rows(directory/'b07b-ticks.csv'), read_rows(directory/'b07b-cycles.csv'),
                            run['armTick'], run['endTick'], count=350)
    need(run['startTick']==report['launchTicks'][0], 'FanLong start')
    expected = [report['armTick'], *report['syncTicks']]
    for name, column, keys in [('trajectory.csv','region',{'ductRoom','A','B','bathroom'}),
                              ('flows.csv','port',{'inside','outside','insideA','insideB'}),
                              ('fan.csv',None,{None}),('vent.csv',None,{None}),('topology.csv',None,{None})]:
        seen=set()
        for row in read_rows(directory/name):
            c=int(row['cycle']); k=row[column] if column else None
            need(0<=c<=350 and k in keys and (c,k) not in seen and int(row['gameTick'])==expected[c], 'FanLong clock '+name)
            seen.add((c,k))
        need(seen=={(c,k) for c in range(351) for k in keys}, 'FanLong coverage '+name)
    return report


def collect(root, require_port_floor=False):
    timing=clock(root)
    candidate=check(root,'FanLong')
    need(candidate['referenceWithinGate'] and candidate['projectedWithinGate'], 'FanLong independent numerical gate')
    skips=[]
    for i in range(1,351):
        s=json.loads((root/'result'/f'b06-vent-record-{i:04d}.json').read_text(encoding='utf-8-sig'))
        if require_port_floor:need(s.get('portStoreFloorDiscard') is True,'missing recovery policy identity')
        for f in s['frames']:
            if 'blockSkippedEnergyUpper' in f:skips.append(dict(solve=i,**f))
    return dict(clock=timing,candidate=candidate,portStoreFloorSkips=skips,fullExogenousHistoryMatched=False,
                acceptedTransportLedgerComplete=False,matchedControlsRun=False)
