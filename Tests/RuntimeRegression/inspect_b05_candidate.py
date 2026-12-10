"""R11/R12 shared affine trial: reuse B04 row/flow checks and existing run validator.
Completion/structural consistency is not numerical or physical acceptance.
"""
import csv
import json
import sys
import struct
from pathlib import Path
from review_observation_checks import samples, window, TRAJECTORY, C_REGIONS
from inspect_b04_candidate import need, read, finite, vector, ints, close, packed_flow, check_atmospheric_support, FIELDS

SELECTED=(1,20,40)
FIXTURE='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
# Predeclared trial quality gates; separate from hard per-solve rejection guards.
REFERENCE_LIMITS={'R11Sky':(6,90,.011,.2,.01),'R11Open':(6.7,150,.034,1.75,.1),'R12Zero':(6.7,165,.017,.65,.1),'R12Inlet':(6.7,165,.017,.65,.1),'R12Outlet':(6.7,165,.017,.65,.1),'R12Jet':(6.7,165,.017,.65,.1)}
REFERENCE_KEYS=('control_error_rms_pa','control_error_max_pa','control_res_rms_pa','control_res_max_pa','control_flow_error_q')

def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def check_frames(s,count,flow_limit=20):
    need(s['coarse'] is bool(count),'coarse policy')
    need([x[0] for x in s['updates']]==[4,8,12,16,20,23],'update schedule')
    port_floor=s.get('portStoreFloorDiscard',False)
    need(port_floor is False or (port_floor is True and s.get('arm')=='FanLong' and s.get('protocol')=='b06-vent-v3-fan-long' and not s.get('blockCells')),'port store-floor scope')
    epoch=1; updates={x[0]:x for x in s['updates']}; frames=s['frames']
    need([f['sweep'] for f in frames]==list(range(1,25)),'sweep coverage')
    for f in frames:
        j=f['sweep']; need(f['epoch']==epoch and f['coarse']==(count>0 and j in (8,16,24)),'epoch/coarse schedule')
        need(finite(f['maxPa']) and 0<=f['maxPa']<=2000 and finite(f['maxQ']) and 0<=f['maxQ']<=flow_limit,'intermediate envelope')
        if f['coarse']: need(f.get('jointRows')==count,'joint correction rows')
        skipped='coarseSkippedEnergyUpper' in f or 'coarseUnchanged' in f
        if skipped:
            need(f['coarse'] and f['residualGuard'] is False and f.get('coarseUnchanged') is True and finite(f.get('coarseSkippedEnergyUpper')) and f['coarseSkippedEnergyUpper']>0 and f.get('coarseEnergyUpper') is None,'discarded coarse trial')
        block_skip_keys=('blockSkippedEnergyUpper','blockSkipResidualBefore','blockSkipResidualTrial','blockSkipResidualFloor','blockUnchanged')
        if any(k in f for k in block_skip_keys):
            need((bool(s.get('blockCells')) or port_floor is True) and f['residualGuard'] is False and f.get('blockUnchanged') is True
                 and f['blockEnergyUpper']==0 and finite(f.get('blockSkippedEnergyUpper')) and f['blockSkippedEnergyUpper']>0
                 and all(finite(f.get(k)) for k in block_skip_keys[1:4])
                 and 0<=f['blockSkipResidualBefore']<=f['blockSkipResidualFloor']
                 and 0<=f['blockSkipResidualTrial']<=f['blockSkipResidualFloor'],'discarded eligible block trial')
        for k in ('block','coarse') if f['coarse'] else ('block',):
            if k=='coarse' and skipped: continue
            if f['residualGuard']:
                need(f[k+'EnergyUpper'] is None and finite(f[k+'ResidualAfter']) and finite(f[k+'ResidualLimit']) and 0<=f[k+'ResidualAfter']<=f[k+'ResidualLimit'],'local residual screen')
            else: need(finite(f[k+'EnergyUpper']) and f[k+'EnergyUpper']<=0,'stored energy guard')
        if j in updates:
            _,before,after=updates[j]; need(before==epoch and after in (epoch,epoch+1),'epoch transition'); epoch=after
    need(epoch==s['finalEpoch'] and vector(s['initialResidual'],3) and vector(s['finalResidual'],3),'terminal epoch/residual')
    return epoch

def check_sky(s,q,scenario):
    g=s['skyGrille']; need(g in (0,1) and s['skyActive'] is True and s['skyKey']>=0 and s['open'][g]==0 and s['open'][1-g]==1,'prepared sky/cowl mask')
    need(q['skyId']==s['skyId'] and q['skyGrille']==g and vector(q['skyQ'],1) and vector(q['grilleQ'],2),'finished sky identity')
    need(q['grilleQ'][g]==0 and abs(sum(q['grilleQ'])+q['skyQ'][0])<=1e-9,'sky/grille signed balance')
    need(close(q['skyQ'][0],float(scenario['skyStandardFlow'])) and int(scenario['activeSkyPorts'])==1,'queue/synchronized sky')

def f32(v):
    return struct.unpack('<f',struct.pack('<f',v))[0]

def loaded_inlet(p,pressure):
    if not p['footprint']: return pressure[p['inlet']]
    value=0.
    for c,w in zip(p['footprint'],p['weights']): value=f32(value+f32(w*pressure[c]))
    return value

def rate_law(p,a,b):
    return f32(max(0.,min(p['requested'],p['requested']-(p['requested']/p['head'])*f32(b-a))))

def check_source_rows(s,p):
    need(vector(s['baseRhs'],s['width']*s['height']),'base RHS')
    r=list(s['baseRhs']); rate=p['rate']
    for c,w in zip(p['footprint'] or [p['inlet']],p['weights'] or [1.]): r[c]=f32(r[c]-f32(rate*w))
    r[p['outlet']]=f32(r[p['outlet']]+rate)
    need(r==s['rhs'],'represented nozzle source RHS')
    a=loaded_inlet(p,s['pressure']); b=s['pressure'][p['outlet']]
    need(a==s['nozzleLoadedInlet'] and b==s['nozzleLoadedOutlet'],'terminal nozzle endpoint pressure')

def check_zero(s,q,scenario,inside,outside,arm='R12Zero'):
    positive=arm!='R12Zero'; outlet=arm=='R12Outlet'
    need(s['open']==[1,1] and q.get('skyQ')==[] and 'skyId' not in s
         and int(scenario['activeSkyPorts'])==int(scenario['skyPorts'])==0
         and float(scenario['skyStandardFlow'])==0,'nozzle arm sky/port mask')
    pumps=s['nozzlePumps']; need(isinstance(pumps,list) and len(pumps)==1,'nozzle pump count')
    p=pumps[0]; fp=p['footprint']; weights=p['weights']; w=s['width']; size=w*s['height']
    need((p['inlet'],p['outlet'])==((outside,inside) if outlet else (inside-1,outside))
         and p['inlet']//w==inside//w and p['requested']==(f32(.02) if positive else 0.)
         and finite(p['rate']) and 0<=p['rate']<=p['requested']
         and p['sweptPerPa']==p['pinInletPressure']==p['pinOutletPressure']==0
         and p['head']==100 and p['pinInlet'] is False and p['pinOutlet'] is False,'nozzle law/identity')
    if outlet: need(fp==[] and weights==[],'outlet unspread')
    else:
        need(ints(fp,13) and len(set(fp))==13 and all(0<=c<size for c in fp)
             and p['inlet'] in fp and inside in fp and outside not in fp
             and vector(weights,13) and min(weights)>0 and abs(sum(weights)-1)<=1e-6,'nozzle spread')
    need(finite(s['nozzlePaPerUnit']) and abs(s['nozzlePaPerUnit']-s['paPerUnit'])<=1e-6*s['paPerUnit']
         and finite(s['nozzleAmbientPa']) and close(s['nozzleAmbientPa'],s['ambientPa']),'nozzle scales')
    if positive:
        rates=s['nozzleRateUpdates']; need(vector(rates,7) and all(0<=x<=p['requested'] for x in rates) and rates[-1]==p['rate'],'source rate history')
        a,b=s['nozzleLoadedInlet'],s['nozzleLoadedOutlet'];law=s['nozzleTerminalLaw']
        need(finite(a) and finite(b) and finite(law) and abs(law-rate_law(p,a,b))<=2e-8 and abs(law-p['rate'])<=1e-6
             and s['legacyDiagnosticNozzleExcluded'] is True,'terminal nozzle rate consistency')
    return p

def jet_law(p,a,b,ambient,scale):
    return min(max(0.,min(p['requested'],p['requested']-(p['requested']/p['head'])*(b-a))),p['sweptPerPa']*max(0.,ambient+a*scale))

def check_jet_scales(s,acceleration):
    dt=f32(s['dt']); accel=f32(acceleration)
    need(finite(dt) and dt>0 and finite(accel) and accel>0,'real jet scale input')
    factor=f32(f32(accel*f32(1.2))*1.)
    need(s['paPerUnit']==f32(factor/dt) and s['nozzlePaPerUnit']==f32(1./f32(dt/factor)) and s['nozzleAmbientPa']==s['ambientPa'],'real jet represented scales')

def check_real_jet(s,q,scenario,inside,outside,transport,acceleration):
    need(s['open']==[1,1] and q['skyQ']==[] and int(scenario['activeSkyPorts'])==int(scenario['skyPorts'])==0,'real jet duct topology')
    ps=s['nozzlePumps']; n=len(ps); w=s['width'];size=w*s['height']; a=s['jetLoadedInlet']; bs=s['jetLoadedOutlets']; laws=s['jetTerminalLaw']; hist=s['jetRateUpdates']
    need(1<n<=39 and len(transport)==n and len(hist)==7 and all(vector(x,n) for x in hist) and vector(bs,n) and vector(laws,n) and finite(a),'real jet history')
    need(s['legacyDiagnosticNozzleExcluded'] is True,'real jet legacy residual scope')
    check_jet_scales(s,acceleration)
    first=ps[0];fp=first['footprint'];weights=first['weights']; need(ints(fp,14) and len(set(fp))==14 and vector(weights,14) and min(weights)>0 and abs(sum(weights)-1)<=1e-6 and first['inlet'] in fp,'shared footprint')
    need(len({p['outlet'] for p in ps})==n,'distinct outlets')
    for j,p in enumerate(ps):
        need(p['inlet']==inside-4 and p['footprint']==fp and p['weights']==weights and 0<=p['outlet']<size and p['outlet'] not in fp and not p['pinInlet'] and not p['pinOutlet'] and p['pinInletPressure']==p['pinOutletPressure']==0 and p['requested']>0 and p['head']>0 and p['sweptPerPa']>0,'real jet pump')
        need(all(0<=v[j]<=p['requested'] for v in hist) and hist[-1][j]==p['rate'] and abs(laws[j]-jet_law(p,a,bs[j],s['nozzleAmbientPa'],s['nozzlePaPerUnit']))<=2e-8 and abs(laws[j]-p['rate'])<=1e-6,'real jet terminal law')
        t=transport[j]; need(int(t['index'])==j and int(t['inlet'])==p['inlet'] and int(t['outlet'])==p['outlet'] and all(f32(float(t[k]))==p[v] for k,v in (('rate','rate'),('requestedRate','requested'),('head','head'),('sweptPerPa','sweptPerPa'))) and [int(c) for c in t['footprint'].split(';')]==fp and [f32(float(v)) for v in t['weights'].split(';')]==weights,'Record to real transport identity')
    return ps

def check_jet_source_rows(s,ps):
    need(vector(s['baseRhs'],s['width']*s['height']),'real jet base RHS')
    r=list(s['baseRhs']); p=s['pressure']; need(loaded_inlet(ps[0],p)==s['jetLoadedInlet'],'shared inlet pressure')
    for j,pump in enumerate(ps):
        for c,w in zip(pump['footprint'],pump['weights']): r[c]=f32(r[c]-f32(pump['rate']*w))
        r[pump['outlet']]=f32(r[pump['outlet']]+pump['rate'])
        need(p[pump['outlet']]==s['jetLoadedOutlets'][j],'loaded outlet pressure')
    need(r==s['rhs'],'real jet represented RHS')

def check(root,arm,reference=False):
    root=Path(root); result=root/'result'; launch=read(root/'launcher.json'); run=read(result/'run.json')
    need(arm in REFERENCE_LIMITS and launch.get('b05Affine') is True and run.get('b05Affine') is True and launch['scenario']==run['scenario']==arm and launch['solver']==run['solver']=='RhsOnly' and run['profile']==launch['profile']=='Off' and not launch['matrixTrace'],'explicit candidate request')
    jet=arm=='R12Jet'; zero=arm=='R12Zero'; positive=arm in ('R12Inlet','R12Outlet'); nozzle=zero or positive or jet
    need(launch.get('b05Jet',False) is jet and run.get('b05Jet',False) is jet,'explicit real Jet protocol')
    jet_rows=rows(result/'jet-control.csv') if jet else []
    jet_windows={int(r['cycle']):r for r in rows(result/'jet-window.csv')} if jet else {}
    need(launch.get('b05Positive',False) is positive and run.get('b05Positive',False) is positive,'explicit positive protocol')
    need(launch.get('b05Zero',False) is zero and run.get('b05Zero',False) is zero,'explicit zero protocol')
    need(launch['baseSaveSha256'].lower()==FIXTURE and launch['fixture']=='C' and launch['measure']==40 and launch['warmup']==0 and [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,200,200],'fixture identity')
    need(run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==40 and run['pressureIterations']==24 and run['jacobiConfigured'] is False and launch['assemblyMvid'].lower()==run['assemblyMvid'].lower(),'run identity')
    need(not list(result.glob('b05-reject-*')) and not list(result.glob('b05-*.tmp')),'unexpected rejection/temp')
    need(len(list(result.glob('b05-record-*.json')))==len(list(result.glob('b05-queued-*.json')))==40,'Record/queue coverage')
    flow=rows(result/'flows.csv'); scenario={int(r['cycle']):r for r in rows(result/'scenario.csv')}
    epochs=[]; refs=[]; all_groups=[]; max_sky=0; positive_seen=False
    for i in range(1,41):
        def load(stage):
            s=read(result/f'b05-{stage}-{i:04d}.json'); need(s['schema']==f'ao.b05.{stage}.v1' and s['protocol']==('b05-v4-jet' if jet else 'b05-v3-source' if positive else 'b05-v2-zero' if zero else 'b05-v1') and s['arm']==arm and s['solve']==i and s['runId']==root.name and s['assemblyMvid'].lower()==run['assemblyMvid'].lower(),stage+' identity'); return s
        s,q=load('record'),load('queued'); w,h=s['width'],s['height']; size=w*h
        need(s['generation']==q['generation']==i and s['sweeps']==24 and s['airStamp']>=0 and s['pressureLimitPa']==2000 and s['flowLimitQ']==20 and s['recordLimitQ']==6 and 'fixedOmega' not in s,'generation/policy')
        need(all(finite(s[k]) and s[k]>0 for k in ('paPerUnit','fPerQ','ambientPa','dt')),'scales')
        need(ints(s['portCells'],2) and all(0<=c<size for c in s['portCells']) and ints(s['portIds'],2) and len(set(s['portIds']))==2,'ports')
        need(vector(s['recordedFlow'],2) and s['recordedFlow']==s['exactFlow'] and all(close(a,b) for a,b in zip(packed_flow(s),s['recordedFlow'])),'exact Record')
        need(vector(q['grilleQ'],2) and all(a==b/s['fPerQ'] for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=6,'Record to Finish flow')
        need(q['dt']==s['dt'] and type(q['substeps']) is int and q['substeps']>0 and vector(q['chainQ'],len(q['chainQ'])) and vector(q['nodeAmount'],len(q['nodeAmount'])) and min(q['nodeAmount'])>0,'queue state')
        if not nozzle:
            check_sky(s,q,scenario[i]); max_sky=max(max_sky,abs(q['skyQ'][0]))
        f={int(r['z'])*w+int(r['x']):r for r in flow if int(r['cycle'])==i}; need(set(f)==set(s['portCells']),'fixture mapping')
        need(all(close(float(f[c]['standardVolumeFlow']),q['grilleQ'][j]) for j,c in enumerate(s['portCells'])),'grille sync')
        if nozzle:
            inside=next(c for c,r in f.items() if r['port']=='inside'); outside=next(c for c,r in f.items() if r['port']=='outside')
            pumps=check_real_jet(s,q,scenario[i],inside,outside,[r for r in jet_rows if int(r['cycle'])==i],float(jet_windows[i]['acceleration'])) if jet else [check_zero(s,q,scenario[i],inside,outside,arm)]
            pump=pumps[0]
            positive_seen |= any(p['rate']>0 for p in pumps)
        else: need(f[s['portCells'][s['skyGrille']]]['port']=='outside','cowl mapping')
        groups=s['groups']; extra=s['atmosphericGroups']; cells=[c for g in groups+extra for c in g['cells']]
        need(len(groups)==(1 if arm=='R11Sky' else 0) and len(groups)+len(extra)<=16 and len(cells)<=4096 and len(set(cells))==len(cells) and all(type(c) is int and 0<c%w<w-1 and 0<c//w<h-1 for c in cells),'disjoint support')
        active=s['portCells'].index(inside) if nozzle else 1-s['skyGrille']; expected=[-1,-1]
        if groups:
            expected[active]=0; need(len(groups[0]['cells'])==35 and s['portCells'][active] in groups[0]['cells'],'sealed duct support')
        need(s['portGroup']==expected and s['portCells'][1-active] not in cells and not (set(s['portCells'])&{c for g in extra for c in g['cells']}),'port exclusions')
        if nozzle: need(not {c for p in pumps for c in p['footprint']+[p['inlet'],p['outlet']]}&set(cells),'nozzle coarse exclusion')
        need(all(g['cells'] and type(g['enclosure']) is int and g['enclosure']>0 for g in extra) and len({g['enclosure'] for g in extra})==len(extra),'atmospheric groups')
        block=s.get('blockCells')
        extended=launch.get('b05OpenBlock',False)
        if nozzle:
            need(not extended and isinstance(block,list) and ints(block,36) and block==sorted(set(block))
                 and set(s['portCells']+pump['footprint'])<=set(block) and not set(block)&set(cells)
                 and all(0<c%w<w-1 and 0<c//w<h-1 for c in block),'zero implicit block membership')
        elif extended:
            need(arm=='R11Open' and isinstance(block,list) and 1<len(block)<=64 and ints(block,len(block))
                 and block==sorted(set(block)) and s['portCells'][active] in block
                 and s['portCells'][s['skyGrille']] not in block and not set(block)&set(cells)
                 and all(0<c%w<w-1 and 0<c//w<h-1 for c in block),'open implicit block membership')
        else: need(block is None,'unexpected extended implicit block')
        epochs.append(check_frames(s,len(cells))); all_groups.append([len(groups),len(extra)])
        if i in SELECTED:
            need(all(vector(s[k],size) for k in FIELDS) and ints(s['airComponent'],size) and ints(s['enclosure'],size),'reference arrays')
            need(s['recordedPressure']==[s['pressure'][c] for c in s['portCells']],'full recorded pressure')
            need(all(s['mask'][c]>0 for c in cells) and all(all(s['enclosure'][c]==g['enclosure'] for c in g['cells']) for g in extra),'actual support membership')
            check_atmospheric_support(s,extra)
            if nozzle:
                eid=s['enclosure'][inside]; comp=s['airComponent'][inside]; room=[c for c,v in enumerate(s['enclosure']) if v==eid]
                need(eid>0 and comp>0 and len(room)==35 and outside not in room and block==sorted(set(room+[outside]))
                     and set(pump['footprint'])<=set(room) and s['airComponent'][outside]>0 and s['airComponent'][outside]!=comp
                     and all(s['mask'][c]>0 and s['roof'][c]>.5 and s['airComponent'][c]==comp for c in room),'actual nozzle room block')
                if jet:
                    need(all(p['outlet'] not in block and s['mask'][p['outlet']]>0 and s['airComponent'][p['outlet']]==s['airComponent'][outside] for p in pumps),'actual real jet external outlets')
                    check_jet_source_rows(s,pumps)
                elif positive: check_source_rows(s,pump)
            elif extended:
                port=s['portCells'][active]; eid=s['enclosure'][port]; comp=s['airComponent'][port]
                need(eid>0 and comp>0 and block==[c for c,v in enumerate(s['enclosure']) if v==eid]
                     and all(s['mask'][c]>0 and s['roof'][c]>.5 and s['airComponent'][c]==comp for c in block),'actual open enclosure block')
                members=set(block)
                need(any(n not in members and face>0 for c in block for n,face in
                         ((c-1,s['x'][c-1]),(c+1,s['x'][c]),(c-w,s['z'][c-w]),(c+w,s['z'][c]))),'actual open boundary crossing')
            if reference:
                from audit_b04d_reference import reference as solve_reference
                v=solve_reference(s,s,w,h); v['solve']=i; v['withinGate']=all(v[k]<=limit for k,limit in zip(REFERENCE_KEYS,REFERENCE_LIMITS[arm])) and (not (positive or jet) or v['rateError']<=2e-5); refs.append(v)
        else: need('pressure' not in s,'unexpected reference array')
    need(not (positive or jet) or positive_seen,'positive pump never achieved rate')
    t=rows(result/'trajectory.csv'); ticks=samples(t,40,'region',C_REGIONS,TRAJECTORY);window(ticks,run)
    need(samples(flow,40,'port',('inside','outside'),('standardVolumeFlow',))==ticks,'flow/trajectory clocks')
    metrics={'maxGaugePa':max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in t),'maxWindMps':max(float(r['maxWindMps']) for r in t),'minTempC':min(float(r['minTempC']) for r in t),'maxTempC':max(float(r['maxTempC']) for r in t),'maxGrilleQ':max(abs(float(r['standardVolumeFlow'])) for r in flow),'maxSkyQ':max_sky}
    need(all(finite(v) for v in metrics.values()),'nonfinite trajectory')
    physical=(metrics['maxGaugePa']<=800 and metrics['maxWindMps']<=8 and metrics['minTempC']>=17 and metrics['maxTempC']<=25 and metrics['maxGrilleQ']<=(2.5 if positive or jet else 2)) if nozzle else (metrics['maxGaugePa']<=1800 and metrics['maxWindMps']<=8 and metrics['minTempC']>=(17 if arm=='R11Sky' else 12) and metrics['maxTempC']<=25 and max(metrics['maxGrilleQ'],max_sky)<=2)
    return dict(arm=arm,cycles=40,structural='PASS',terminalEpochs=epochs,groups=all_groups,physicalScreens=metrics,physicalWithinGate=physical,reference=refs,referenceWithinGate=all(r['withinGate'] for r in refs) if reference else None,disposition='TRIAL_COLLECTED_NOT_QUALITY_PASS')

if __name__=='__main__':
    try:
        need(len(sys.argv) in (3,4) and (len(sys.argv)==3 or sys.argv[3]=='--reference'),'arguments')
        print(json.dumps(check(Path(sys.argv[1]),sys.argv[2],len(sys.argv)==4),allow_nan=False))
    except Exception as ex:
        print('B05 candidate rejected:',ex,file=sys.stderr);sys.exit(1)
