"""B05a observation integrity only; not a numerical or transport acceptance gate."""
import argparse
import json
from pathlib import Path
from inspect_b04_candidate import need, finite, vector, ints, close, packed_flow, read

ARMS=('R11Sky','R11Open','R12Inlet','R12Outlet','R12Zero')
SELECTED=(1,20,40)
FIXTURE_SHA='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
FIELDS=('pressure','mask','x','z','alpha','beta','pn','rhs','omega','roof')
FIXED=('airStamp','paPerUnit','fPerQ','ambientPa','dt','nozzlePaPerUnit','nozzleAmbientPa','airComponent','enclosure','portIds','portCells','components','order','counts','starts','offsets','open','packedY','f0','skyTerminals')+tuple(k for k in FIELDS if k!='pressure')

def snapshot(s,w,h,arm,solve,stage):
    n=w*h
    need(s['scenario']==arm and s['solve']==solve and s['stage']==stage,'sample identity')
    for k in FIELDS: need(vector(s[k],n),'array '+k)
    for k in ('airComponent','enclosure'): need(ints(s[k],n),'membership '+k)
    for k in ('paPerUnit','fPerQ','ambientPa','dt','nozzlePaPerUnit','nozzleAmbientPa'):
        need(finite(s[k]) and s[k]>0,'unit '+k)
    need(all(x>=0 for k in ('x','z','alpha','beta') for x in s[k]),'negative row coefficient')
    need(all(1<=v<=1.950001 for v in s['omega']),'SOR omega')
    cells=s['portCells']; m=len(cells)
    need(0<m<=64 and ints(cells,m) and all(0<=c<n for c in cells) and ints(s['portIds'],m) and len(set(s['portIds']))==m,'port incidence')
    need(vector(s['exactFlow'],m) and vector(s['workingFlow'],m),'flow shape')
    port=[s['pressure'][c] for c in cells]
    flow=packed_flow(dict(s,recordedPressure=port))
    need(all(close(a,b) for a,b in zip(flow,s['exactFlow'])),'packed affine response mismatch')
    if stage=='recorded':
        need(s['recordedPressure']==port and s['recordedFlow']==s['exactFlow'] and s['workingFlow']==s['exactFlow'],'terminal Record mismatch')
    else: need('recordedPressure' not in s and 'recordedFlow' not in s,'unexpected setup Record')
    sky=arm.startswith('R11'); nozzles=s['nozzlePumps']; skies=s['skyTerminals']
    need(len(skies)==int(sky) and len(nozzles)==int(not sky),'sky/nozzle scope')
    need(sum(s['open'])==(1 if sky else 2),'active grille count')
    if sky:
        v=skies[0];g=v['grille']; need(v['active'] is True and 0<=g<m and s['open'][g]==0 and v['key']>=0 and 0<=v['duct']<n,'sky/room grille ownership')
        need(finite(v['opening']) and v['opening']>.5 and finite(v['windHeadPa']),'sky input')
    for p in nozzles:
        need(p['pinInlet'] is False and p['pinOutlet'] is False and 0<=p['inlet']<n and 0<=p['outlet']<n and p['inlet']!=p['outlet'],'manufactured nozzle endpoints')
        for k in ('pinInletPressure','pinOutletPressure','requested','head','rate','sweptPerPa'):need(finite(p[k]),'nozzle '+k)
        need(p['head']>0 and p['sweptPerPa']>=0 and 0<=p['rate']<=p['requested'],'nozzle rate bounds')
        need(close(p['requested'],0) if arm=='R12Zero' else abs(p['requested']-.02)<1e-8,'manufactured requested rate')
        fp=p['footprint']; weights=p['weights'];need(ints(fp,len(fp)) and len(set(fp))==len(fp) and all(0<=c<n for c in fp) and vector(weights,len(fp)),'footprint shape')
        if arm=='R12Outlet':need(not fp,'unexpected outlet spread')
        else:need(len(fp)>1 and p['inlet'] in fp and all(v>0 for v in weights) and abs(sum(weights)-1)<2e-6,'inlet spread')
    return {'maxPressurePa':max(map(abs,s['pressure']))*s['paPerUnit'],'maxExactQ':max(map(abs,flow))/s['fPerQ'],'activeSky':len(skies),'nozzleRate':nozzles[0]['rate'] if nozzles else None}

def pair(a,b,w,h,arm,solve):
    snapshot(a,w,h,arm,solve,'setup'); out=snapshot(b,w,h,arm,solve,'recorded')
    need(all(a[k]==b[k] for k in FIXED),'CoupledCoarse fixed operator changed')
    need([{k:v for k,v in p.items() if k!='rate'} for p in a['nozzlePumps']]==[{k:v for k,v in p.items() if k!='rate'} for p in b['nozzlePumps']],'nozzle identity changed')
    return out

def check(root,arm,solver):
    launch=read(root/'launcher.json'); r=root/'result'; run=read(r/'run.json'); trace=read(r/'matrix-trace.json')
    need(launch['operation']=='run' and launch['fixture']=='C' and launch['scenario']==arm and launch['solver']==solver and launch['gameVersion']=='1.7.5028 rev893' and launch['baseSaveSha256'].lower()==FIXTURE_SHA and launch['matrixTrace'] is True,'launch scope')
    need((launch['roomWidth'],launch['roomHeight'],launch['corridorLength'],launch['corridorWidth'],launch['ductPressurePa'],launch['lobePressureDifferencePa'],launch['warmup'],launch['measure'],launch['profile'])==(12,12,9,1,200,200,0,40,'Off'),'fixture geometry/settings')
    need(run['scenario']==arm and run['solver']==solver,'run scenario/solver identity')
    need(run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==40 and run['pressureIterations']==24 and run['jacobiConfigured'] is False,'completion/method')
    need(trace['schema']=='ao.coarse-matrix-trace.v1' and trace['assemblyMvid']==run['assemblyMvid']==launch['assemblyMvid'] and trace['solvesStarted']==40 and trace['errors']==0,'trace identity/error')
    need('b04ControlRows' not in trace,'unexpected B04 trace')
    ends=trace['solveEnds'];need([e['solve'] for e in ends]==list(range(1,41)) and all(e['sweeps']==24 for e in ends),'terminal coverage')
    for e in ends:
        need(e['path'] in (('Sor','PackedSor') if solver=='Legacy' else ('CoupledCoarseSor',)),'actual dispatch')
        need(e['activeSkyPorts']==int(arm.startswith('R11')) and len(e['nozzles'])==int(arm.startswith('R12')),'terminal sky/nozzle coverage')
    out={'status':'CONTROL_COLLECTED_NOT_CANDIDATE_PASS','scenario':arm,'solver':solver,'cycles':40,'snapshots':[]}
    if solver=='Legacy':need('b05ControlRows' not in trace,'unexpected full-row probe on Legacy')
    else:
        payload=trace['b05ControlRows'];need(payload['schema']=='ao.b05.control-rows.v1','B05 schema');samples=payload['samples'];need(len(samples)==2*len(SELECTED),'snapshot coverage')
        for i,solve in enumerate(SELECTED):
            a,b=samples[2*i:2*i+2]; values=pair(a,b,trace['width'],trace['height'],arm,solve); final=ends[solve-1]['final'];need(final['recorded'] is True and final['recordedFlow']==b['recordedFlow'] and final['recordedPressureUnits']==b['recordedPressure'],'terminal trace binding')
            out['snapshots'].append(dict(solve=solve,**values))
        corrections=trace['corrections'];need([(c['solve'],c['sweep']) for c in corrections]==[(i,s) for i in range(1,41) for s in (8,16,24)],'correction cadence')
        if arm!='R11Sky':need(all(not c['groups'] for c in corrections),'excluded duct group selected')
        else:need(all(c['groups'] for c in corrections),'missing eligible sky-arm group')
        for c in corrections:
            if c['solve'] in SELECTED:
                need(all(len(g['cellIds'])==g['cells'] and len(set(g['cellIds']))==g['cells'] for g in c['groups']),'selected group membership')
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('root',type=Path);ap.add_argument('scenario',choices=ARMS);ap.add_argument('solver',choices=('Legacy','CoupledCoarse'));a=ap.parse_args();print(json.dumps(check(a.root,a.scenario,a.solver),allow_nan=False))
