"""Matched clocks for actual Jet; no physical gate waiver."""
import json
import math
from pathlib import Path
from inspect_b07b_pacing import inspect, require_matched_schedule, need, read_rows
from inspect_b05_jet import verify


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def commands(directory):
    windows = read_rows(directory/'jet-window.csv')
    sources = read_rows(directory/'jet-control.csv')
    return [dict(cycle=i, elapsed=int(windows[i]['elapsedGameTicks']),
                 commands=sorted((int(s['inlet']), int(s['outlet']), int(s['commandCount']),
                                  float(s['commandTicks']), float(s['nominalVolumes']))
                                 for s in sources if int(s['cycle'])==i),
                 accepted=sum(float(s['acceptedVolumes']) for s in sources if int(s['cycle'])==i))
            for i in range(1,41)]


def collect(root, candidate):
    directory=root/'result'
    run, fixture = read(directory/'run.json'), read(directory/'fixture.json')
    launch=read(root/'launcher.json')
    need(launch['solver']==run['solver']==('RhsOnly' if candidate else 'Legacy')
         and not launch.get('b07bAccounting') and not launch.get('matrixTrace')
         and launch.get('b05Affine',False) is candidate, 'Jet pacing identity')
    need(isinstance(launch.get('assemblyMvid'),str) and bool(launch['assemblyMvid']) and launch['assemblyMvid'].lower()==str(run.get('assemblyMvid','')).lower(), 'Jet loaded assembly identity')
    clock=inspect(root,'R12Jet')
    jet=verify(directory,run,fixture,dict(enumerate([clock['armTick'],*clock['syncTicks']])))
    history=commands(directory)
    need(all(r['elapsed']==6 for r in history), 'Jet elapsed ticks differ from paced producer')
    reference=None
    if candidate:
        from inspect_b05_candidate import check
        reference=check(root,'R12Jet',reference=True)
        need(reference['referenceWithinGate'] and len(reference['reference'])==3,'Jet independent numerical reference')
    rows=read_rows(directory/'trajectory.csv'); flow=read_rows(directory/'flows.csv')
    physical=dict(maxGaugePa=max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in rows),
                  maxWindMps=max(float(r['maxWindMps']) for r in rows),minTempC=min(float(r['minTempC']) for r in rows),
                  maxTempC=max(float(r['maxTempC']) for r in rows),maxGrilleQ=max(abs(float(r['standardVolumeFlow'])) for r in flow))
    need(all(math.isfinite(v) for v in physical.values()), 'Jet physical values')
    screen=physical['maxGaugePa']<=800 and physical['maxWindMps']<=8 and physical['minTempC']>=17 and physical['maxTempC']<=25 and physical['maxGrilleQ']<=2.5
    return dict(clock=clock,jet=jet,history=history,reference=reference,physical=physical,physicalWithinScreen=screen)


def compare(legacy, affine):
    require_matched_schedule([legacy['clock'],affine['clock']])
    a,b=legacy['history'],affine['history']
    need(len(a)==len(b)==40 and all(x['cycle']==y['cycle']==i and x['elapsed']==y['elapsed']==6 for i,(x,y) in enumerate(zip(a,b),1)), 'Jet history coverage')
    return dict(disposition='JET_PACED_OBSERVATIONS_PHYSICAL_REVIEW_OPEN',clockMatched=True,
                observedLaunchSettingsMatch=legacy['clock']['observedLaunchSettings']==affine['clock']['observedLaunchSettings'],
                observedCommandHistoryMatchingCycles=sum(x['commands']==y['commands'] for x,y in zip(a,b)),
                acceptedVolumeDifferenceByCycle=[y['accepted']-x['accepted'] for x,y in zip(a,b)],
                legacyPhysical=legacy['physical'],affinePhysical=affine['physical'],
                legacyScreen=legacy['physicalWithinScreen'],affineScreen=affine['physicalWithinScreen'],
                fullExogenousHistoryMatched=False,acceptedTransportLedgerComplete=False)
