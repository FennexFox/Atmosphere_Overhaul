"""R10 observation integrity and direct reference, not a candidate or physical pass."""
import argparse
import csv
import json
import math
from pathlib import Path
from audit_b06_projection import row_math
from inspect_affine_epoch import need, read
import numpy as np
from review_observation_checks import window

SAVE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
SELECTED = (1, 20, 40)
REGIONS = ('ductRoom', 'A', 'B', 'corridor')
FIXED = ('airStamp', 'paPerUnit', 'fPerQ', 'ambientPa', 'dt', 'portIds',
         'portCells', 'components', 'order', 'counts', 'starts', 'offsets',
         'open', 'packedY', 'f0', 'mask', 'x', 'z', 'alpha', 'beta', 'pn',
         'rhs', 'omega', 'roof', 'airComponent', 'enclosure', 'skyTerminals',
         'nozzlePumps')


def control_pair(a, b, w, h, cycle):
    n = w*h
    for s, stage in ((a, 'setup'), (b, 'recorded')):
        need(s.get('scenario') == 'R10' and s.get('solve') == cycle and s.get('stage') == stage, 'R10 sample identity')
        need(s.get('skyTerminals') == [] and s.get('nozzlePumps') == []
             and s.get('open') == [1, 1]
             and s.get('counts') == [2] and s.get('portCells') == [2578, 2585], 'passive R10 port scope')
        f0 = s.get('f0')
        need(isinstance(f0, list) and len(f0) == 2
             and all(type(v) in (float, int) and math.isfinite(v) for v in f0), 'finite passive intercept')
        need(abs(f0[0] + f0[1]) <= 1e-10 * max(1., abs(f0[0]), abs(f0[1])), 'balanced passive intercept')
        for name in ('mask','pressure','x','z','alpha','beta','pn','rhs','omega','roof','airComponent','enclosure'):
            v = np.asarray(s[name], dtype=float)
            need(v.shape == (n,) and np.isfinite(v).all(), 'invalid full row field '+name)
        need(all(type(v) is int for k in ('airComponent','enclosure') for v in s[k]), 'invalid topology IDs')
        need(len(set(s['portIds'])) == 2 and s['components'] == [0,0], 'port ownership')
        need(math.isfinite(s['ambientPa']) and s['ambientPa'] > 1000 and math.isfinite(s['dt']) and s['dt'] > 0, 'invalid physical scales')
        need(all(math.isfinite(v) for k in ('exactFlow','workingFlow') for v in s[k]) and len(s['exactFlow'])==len(s['workingFlow'])==2, 'flow shape')
        if stage == 'setup':
            need('recordedFlow' not in s and 'recordedPressure' not in s, 'premature Record')
    need(all(a[k] == b[k] for k in FIXED), 'control operator or support changed between setup and Record')
    need(b['workingFlow'] == b['recordedFlow'] == b['exactFlow'], 'terminal flow mismatch')
    # Independent affine check at setup, and one direct solve of the final (identical) operator.
    need(a['order']==[0,1] and a['starts']==[0] and a['offsets']==[0], 'passive response ordering')
    y=np.asarray(a['packedY'],dtype=float).reshape(2,2)
    flow=np.asarray(a['f0'],dtype=float) + y @ np.asarray(a['pressure'],dtype=np.float32)[a['portCells']].astype(float)
    need(np.allclose(flow,a['exactFlow'],rtol=1e-9,atol=1e-10),'setup affine mismatch')
    return dict(solve=cycle, terminal=row_math(dict(b,width=w,height=h)), setupMaxGaugePa=max(map(abs,a['pressure']))*a['paPerUnit'], setupMaxQ=max(map(abs,a['exactFlow']))/a['fPerQ'])


def identity(launch, run, trace, solver):
    need(solver in ('Legacy','CoupledCoarse'), 'control solver')
    for k,v in dict(operation='run',fixture='C',scenario='R10',solver=solver,gameVersion='1.7.5028 rev893',profile='Off',warmup=0,measure=40,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,geometryVersion=1,matrixTrace=True).items():
        need(launch.get(k)==v, 'launcher '+k)
    need(str(launch['baseSaveSha256']).lower()==SAVE,'fixture hash')
    need(bool(launch.get('b06R10ControlRows'))==(solver=='CoupledCoarse'),'row observer request')
    need(not any(launch.get(k) for k in ('b06Projection','b05Affine','b03bLive','dynamicPort','guardedPortBlock','temporalProbe','multiAggregate','frozenPressure')), 'conflicting probe')
    for k,v in dict(status='completed',reason='target_reached',solver=solver,scenario='R10',profile='Off',warmupCompleted=0,measurementTarget=40,measurementCompleted=40,pressureIterations=24,jacobiConfigured=False).items():
        need(run.get(k)==v,'run '+k)
    need(trace.get('schema')=='ao.coarse-matrix-trace.v1' and trace.get('assemblyMvid')==run.get('assemblyMvid')==launch['assemblyMvid'] and trace.get('width')==trace.get('height')==250 and trace.get('solvesStarted')==40 and trace.get('errors')==0, 'trace identity')
    need('b04ControlRows' not in trace and 'b05ControlRows' not in trace,'historical observation mixed')
    need(('b06R10ControlRows' in trace)==(solver=='CoupledCoarse'),'B06 row envelope')


def summarize(root, solver):
    launch=read(root/'launcher.json'); r=root/'result'; run=read(r/'run.json'); trace=read(r/'matrix-trace.json')
    identity(launch,run,trace,solver)
    ends=trace['solveEnds']; need([e['solve'] for e in ends]==list(range(1,41)), 'solve coverage')
    for e in ends:
        need(e['sweeps']==24 and e['path'] in (('Sor','PackedSor') if solver=='Legacy' else ('CoupledCoarseSor',)), 'actual dispatch')
        need(e['activeSkyPorts']==0 and e['nozzles']==[] and set(e['regionResiduals'])==set(REGIONS),'regional evidence')
        for q in e['regionResiduals'].values():
            need(q['nonfiniteCells']==0 and all(math.isfinite(q[k]) for k in ('rms','maxAbsResidual','signedSum','meanAbsolutePressurePa')) and q['rms']>=0 and q['maxAbsResidual']>=0, 'regional residual')
    out=dict(disposition='CONTROL_COLLECTED_NOT_CANDIDATE_PASS',scenario='R10',solver=solver,cycles=40,startTick=run['startTick'],endTick=run['endTick'],regionResiduals={name:{'maxRms':max(e['regionResiduals'][name]['rms'] for e in ends),'maxAbs':max(e['regionResiduals'][name]['maxAbsResidual'] for e in ends)} for name in REGIONS},references=[])
    with (r/'trajectory.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    need(len(rows)==164 and {(int(a['cycle']),a['region']) for a in rows}=={(c,name) for c in range(41) for name in REGIONS},'trajectory coverage')
    out['trajectory']={}
    ticks={}
    for name in REGIONS:
        a=sorted((x for x in rows if x['region']==name),key=lambda x:int(x['cycle']))
        values={k:[float(x[k]) for x in a] for k in ('meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')}
        need(all(math.isfinite(v) for vs in values.values() for v in vs),'nonfinite trajectory')
        for x in a:
            c=int(x['cycle']); t=int(x['gameTick']); need(ticks.setdefault(c,t)==t,'region tick mismatch')
        out['trajectory'][name]=dict(initialMeanGaugePa=values['meanGaugePa'][0],finalMeanGaugePa=values['meanGaugePa'][-1],peakAbsGaugePa=max(map(abs,values['minGaugePa']+values['maxGaugePa'])),minTempC=min(values['minTempC']),maxTempC=max(values['maxTempC']),maxWindMps=max(values['maxWindMps']))
    out['trajectoryTicks']=[ticks[i] for i in range(41)]
    window(out['trajectoryTicks'],run)
    if solver=='CoupledCoarse':
        payload=trace['b06R10ControlRows'];need(payload['schema']=='ao.b06.r10-control-rows.v1','control row schema')
        samples=payload['samples'];need(len(samples)==6,'selected row coverage')
        corrections=trace['corrections'];need([(x['solve'],x['sweep']) for x in corrections]==[(i,s) for i in range(1,41) for s in (8,16,24)],'coarse cadence')
        for i,cycle in enumerate(SELECTED):
            a,b=samples[2*i:2*i+2]; final=ends[cycle-1]['final']
            need(final['recorded'] is True and final['recordedFlow']==b['recordedFlow'] and final['recordedPressureUnits']==b['recordedPressure'],'terminal trace binding')
            ref=control_pair(a,b,250,250,cycle)
            # Compare actual selected eligible duct membership, not transient group ID.
            for c in corrections:
                if c['solve']!=cycle: continue
                expected={z*250+x for z in range(8,13) for x in range(74,81)}
                need(len(c['groups'])==1 and c['groups'][0]['cells']==35 and set(c['groups'][0]['cellIds'])==expected and len(c['groups'][0]['cellIds'])==35,'eligible duct support')
            ref['regionResiduals']=ends[cycle-1]['regionResiduals'];out['references'].append(ref)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('solver',choices=('Legacy','CoupledCoarse'));a=p.parse_args()
    print(json.dumps(summarize(a.root,a.solver),allow_nan=False))
