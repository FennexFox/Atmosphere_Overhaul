"""R11 shared affine trial: reuse B04 row/flow checks and existing run validator.
Completion/structural consistency is not numerical or physical acceptance.
"""
import csv
import json
import sys
from pathlib import Path
from inspect_b04_candidate import need, read, finite, vector, ints, close, packed_flow, check_atmospheric_support, FIELDS

SELECTED=(1,20,40)
FIXTURE='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
# Predeclared trial quality gates; separate from hard per-solve rejection guards.
REFERENCE_LIMITS={'R11Sky':(6,90,.011,.2,.01),'R11Open':(6.7,150,.034,1.75,.1)}
REFERENCE_KEYS=('control_error_rms_pa','control_error_max_pa','control_res_rms_pa','control_res_max_pa','control_flow_error_q')

def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def check_frames(s,count):
    need(s['coarse'] is bool(count),'coarse policy')
    need([x[0] for x in s['updates']]==[4,8,12,16,20,23],'update schedule')
    epoch=1; updates={x[0]:x for x in s['updates']}; frames=s['frames']
    need([f['sweep'] for f in frames]==list(range(1,25)),'sweep coverage')
    for f in frames:
        j=f['sweep']; need(f['epoch']==epoch and f['coarse']==(count>0 and j in (8,16,24)),'epoch/coarse schedule')
        need(finite(f['maxPa']) and 0<=f['maxPa']<=2000 and finite(f['maxQ']) and 0<=f['maxQ']<=20,'intermediate envelope')
        if f['coarse']: need(f.get('jointRows')==count,'joint correction rows')
        skipped='coarseSkippedEnergyUpper' in f or 'coarseUnchanged' in f
        if skipped:
            need(f['coarse'] and f['residualGuard'] is False and f.get('coarseUnchanged') is True and finite(f.get('coarseSkippedEnergyUpper')) and f['coarseSkippedEnergyUpper']>0 and f.get('coarseEnergyUpper') is None,'discarded coarse trial')
        block_skip_keys=('blockSkippedEnergyUpper','blockSkipResidualBefore','blockSkipResidualTrial','blockSkipResidualFloor','blockUnchanged')
        if any(k in f for k in block_skip_keys):
            need(bool(s.get('blockCells')) and f['residualGuard'] is False and f.get('blockUnchanged') is True
                 and f['blockEnergyUpper']==0 and finite(f.get('blockSkippedEnergyUpper')) and f['blockSkippedEnergyUpper']>0
                 and all(finite(f.get(k)) for k in block_skip_keys[1:4])
                 and 0<=f['blockSkipResidualBefore']<=f['blockSkipResidualFloor']
                 and 0<=f['blockSkipResidualTrial']<=f['blockSkipResidualFloor'],'discarded extended block trial')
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

def check(root,arm,reference=False):
    root=Path(root); result=root/'result'; launch=read(root/'launcher.json'); run=read(result/'run.json')
    need(arm in REFERENCE_LIMITS and launch.get('b05Affine') is True and run.get('b05Affine') is True and launch['scenario']==run['scenario']==arm and launch['solver']==run['solver']=='RhsOnly' and run['profile']==launch['profile']=='Off' and not launch['matrixTrace'],'explicit candidate request')
    need(launch['baseSaveSha256'].lower()==FIXTURE and launch['fixture']=='C' and launch['measure']==40 and launch['warmup']==0 and [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,200,200],'fixture identity')
    need(run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==40 and run['pressureIterations']==24 and run['jacobiConfigured'] is False and launch['assemblyMvid'].lower()==run['assemblyMvid'].lower(),'run identity')
    need(not list(result.glob('b05-reject-*')) and not list(result.glob('b05-*.tmp')),'unexpected rejection/temp')
    need(len(list(result.glob('b05-record-*.json')))==len(list(result.glob('b05-queued-*.json')))==40,'Record/queue coverage')
    flow=rows(result/'flows.csv'); scenario={int(r['cycle']):r for r in rows(result/'scenario.csv')}
    epochs=[]; refs=[]; all_groups=[]; max_sky=0
    for i in range(1,41):
        def load(stage):
            s=read(result/f'b05-{stage}-{i:04d}.json'); need(s['schema']==f'ao.b05.{stage}.v1' and s['protocol']=='b05-v1' and s['arm']==arm and s['solve']==i and s['runId']==root.name and s['assemblyMvid'].lower()==run['assemblyMvid'].lower(),stage+' identity'); return s
        s,q=load('record'),load('queued'); w,h=s['width'],s['height']; size=w*h
        need(s['generation']==q['generation']==i and s['sweeps']==24 and s['airStamp']>=0 and s['pressureLimitPa']==2000 and s['flowLimitQ']==20 and s['recordLimitQ']==6 and 'fixedOmega' not in s,'generation/policy')
        need(all(finite(s[k]) and s[k]>0 for k in ('paPerUnit','fPerQ','ambientPa','dt')),'scales')
        need(ints(s['portCells'],2) and all(0<=c<size for c in s['portCells']) and ints(s['portIds'],2) and len(set(s['portIds']))==2,'ports')
        need(vector(s['recordedFlow'],2) and s['recordedFlow']==s['exactFlow'] and all(close(a,b) for a,b in zip(packed_flow(s),s['recordedFlow'])),'exact Record')
        need(vector(q['grilleQ'],2) and all(a==b/s['fPerQ'] for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=6,'Record to Finish flow')
        need(q['dt']==s['dt'] and type(q['substeps']) is int and q['substeps']>0 and vector(q['chainQ'],len(q['chainQ'])) and vector(q['nodeAmount'],len(q['nodeAmount'])) and min(q['nodeAmount'])>0,'queue state')
        check_sky(s,q,scenario[i]); max_sky=max(max_sky,abs(q['skyQ'][0]))
        f={int(r['z'])*w+int(r['x']):r for r in flow if int(r['cycle'])==i}; need(set(f)==set(s['portCells']),'fixture mapping')
        need(f[s['portCells'][s['skyGrille']]]['port']=='outside' and all(close(float(f[c]['standardVolumeFlow']),q['grilleQ'][j]) for j,c in enumerate(s['portCells'])),'grille sync')
        groups=s['groups']; extra=s['atmosphericGroups']; cells=[c for g in groups+extra for c in g['cells']]
        need(len(groups)==(1 if arm=='R11Sky' else 0) and len(groups)+len(extra)<=16 and len(cells)<=4096 and len(set(cells))==len(cells) and all(type(c) is int and 0<c%w<w-1 and 0<c//w<h-1 for c in cells),'disjoint support')
        active=1-s['skyGrille']; expected=[-1,-1]
        if groups:
            expected[active]=0; need(len(groups[0]['cells'])==35 and s['portCells'][active] in groups[0]['cells'],'sealed duct support')
        need(s['portGroup']==expected and s['portCells'][s['skyGrille']] not in cells and not (set(s['portCells'])&{c for g in extra for c in g['cells']}),'port exclusions')
        need(all(g['cells'] and type(g['enclosure']) is int and g['enclosure']>0 for g in extra) and len({g['enclosure'] for g in extra})==len(extra),'atmospheric groups')
        block=s.get('blockCells')
        extended=launch.get('b05OpenBlock',False)
        if extended:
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
            if extended:
                port=s['portCells'][active]; eid=s['enclosure'][port]; comp=s['airComponent'][port]
                need(eid>0 and comp>0 and block==[c for c,v in enumerate(s['enclosure']) if v==eid]
                     and all(s['mask'][c]>0 and s['roof'][c]>.5 and s['airComponent'][c]==comp for c in block),'actual open enclosure block')
                members=set(block)
                need(any(n not in members and face>0 for c in block for n,face in
                         ((c-1,s['x'][c-1]),(c+1,s['x'][c]),(c-w,s['z'][c-w]),(c+w,s['z'][c]))),'actual open boundary crossing')
            if reference:
                from audit_b04d_reference import reference as solve_reference
                v=solve_reference(s,s,w,h); v['solve']=i; v['withinGate']=all(v[k]<=limit for k,limit in zip(REFERENCE_KEYS,REFERENCE_LIMITS[arm])); refs.append(v)
        else: need('pressure' not in s,'unexpected reference array')
    t=rows(result/'trajectory.csv'); metrics={'maxGaugePa':max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in t),'maxWindMps':max(float(r['maxWindMps']) for r in t),'minTempC':min(float(r['minTempC']) for r in t),'maxTempC':max(float(r['maxTempC']) for r in t),'maxGrilleQ':max(abs(float(r['standardVolumeFlow'])) for r in flow),'maxSkyQ':max_sky}
    need(all(finite(v) for v in metrics.values()),'nonfinite trajectory')
    physical=(metrics['maxGaugePa']<=1800 and metrics['maxWindMps']<=8 and metrics['minTempC']>=(17 if arm=='R11Sky' else 12) and metrics['maxTempC']<=25 and max(metrics['maxGrilleQ'],max_sky)<=2)
    return dict(arm=arm,cycles=40,structural='PASS',terminalEpochs=epochs,groups=all_groups,physicalScreens=metrics,physicalWithinGate=physical,reference=refs,referenceWithinGate=all(r['withinGate'] for r in refs) if reference else None,disposition='TRIAL_COLLECTED_NOT_QUALITY_PASS')

if __name__=='__main__':
    try:
        need(len(sys.argv) in (3,4) and (len(sys.argv)==3 or sys.argv[3]=='--reference'),'arguments')
        print(json.dumps(check(Path(sys.argv[1]),sys.argv[2],len(sys.argv)==4),allow_nan=False))
    except Exception as ex:
        print('B05 candidate rejected:',ex,file=sys.stderr);sys.exit(1)
