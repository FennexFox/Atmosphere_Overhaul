"""B08 paced ordinary FanLong controls; no new physics tolerance or release claim."""
import math
from inspect_b07b_pacing import validate_ticks, need, read_rows
from inspect_b06_vent_candidate import read, request, SAVE, PORTS, PHYSICAL_LIMITS, fan_long_report

SCHEMAS = {
    'trajectory.csv': ('region', {'ductRoom','A','B','bathroom'}, ('cells','meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')),
    'flows.csv': ('port', set(PORTS), ('x','z','standardVolumeFlow')),
    'fan.csv': (None, {''}, ('commandPercent','sampledSpeed','spinFraction','fanHeadPa','fanFlowM3s','chainStandardFlow','fanWatts')),
    'vent.csv': (None, {''}, ('commandOpen','actualOpen','portCells','bathroomCells','aggregateCount','speedLimitMps','ventGaugePa','ventWindMps')),
    'topology.csv': (None, {''}, ('doorOpen','roomSealed','roomCells','grilleOpen','ductConnected','ductNodes','ductComponents','insideComponent','outsideComponent','insideAComponent','insideBComponent')),
}

def control_request(l,r,solver):
    need(solver in ('Legacy','CoupledCoarse'),'control solver')
    expected=dict(operation='run',fixture='B',scenario='Default',solver=solver,profile='Off',gameVersion='1.7.5028 rev893',geometryVersion=4,warmup=0,measure=350,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,matrixTrace=False,ventSchedule='0:0',fanSchedule='0:0,50:10,100:50,150:100,250:0',doorSchedule='0:0',grillePort='insideA',grilleSchedule='0:1',ductSchedule='0:1')
    for k,v in expected.items():need(l.get(k)==v,'control launcher '+k)
    need(l['baseSaveSha256'].lower()==SAVE and not any(l.get(k) for k in ('b06VentAffine','b05Affine','b06Projection','b06R10ControlRows','b03bLive','dynamicPort','guardedPortBlock','temporalProbe','frozenPressure','jacobiSweeps','stiffnessDivisor','multiAggregate')),'control protocol')
    for k,v in dict(status='completed',reason='target_reached',solver=solver,scenario='Default',profile='Off',warmupTarget=0,warmupCompleted=0,measurementTarget=350,measurementCompleted=350,pressureIterations=24,jacobiConfigured=False,intervalTicks=6).items():need(r.get(k)==v,'control run '+k)
    need(not r.get('b06VentAffine') and l['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'control identity')


def observations(root,solver):
    d=root/'result'; l=read(root/'launcher.json'); r=read(d/'run.json')
    if solver=='RhsOnly':request(l,r,'FanLong')
    else:
        control_request(l,r,solver)
        need(not any(d.glob('b06-vent-*')) and not any(d.glob('b04-record-*')),'unexpected affine receipts')
    need(l.get('b07bPacing')=='PreTickV1' and not l.get('b07bAccounting') and not l.get('b07Timing') and not (root/'bootstrap-error.txt').exists(),'pacing protocol')
    need(r['intervalTicks']==6,'interval')
    clock=validate_ticks(read_rows(d/'b07b-ticks.csv'),read_rows(d/'b07b-cycles.csv'),r['armTick'],r['endTick'],350)
    need(r['startTick']==clock['launchTicks'][0],'start')
    tables={}; raw={}; ticks=[clock['armTick'],*clock['syncTicks']]
    for name,(key,ids,fields) in SCHEMAS.items():
        seen={};raw[name]=read_rows(d/name)
        for row in raw[name]:
            c=int(row['cycle']); k=row[key] if key else ''
            need(0<=c<=350 and k in ids and (c,k) not in seen and int(row['gameTick'])==ticks[c],'coverage '+name)
            v={f:float(row[f]) for f in fields};need(all(math.isfinite(x) for x in v.values()),'nonfinite '+name)
            if name=='flows.csv':need((v['x'],v['z'])==(PORTS[k]%250,PORTS[k]//250),'port identity')
            if name=='topology.csv':need(row['grillePort']=='insideA' and all(v[f]==x for f,x in dict(doorOpen=0,roomSealed=1,grilleOpen=1,ductConnected=1,ductNodes=42,ductComponents=1).items()),'topology')
            if name=='vent.csv':need(v['commandOpen']==v['actualOpen']==0 and v['portCells']==15,'closed vent')
            if name=='trajectory.csv':need(v['cells']>0 and v['minGaugePa']<=v['meanGaugePa']<=v['maxGaugePa'] and v['minTempC']<=v['maxTempC'] and v['maxWindMps']>=0,'trajectory ordering')
            seen[c,k]=v
        need(set(seen)=={(c,k) for c in range(351) for k in ids},'missing rows '+name)
        tables[name]=[{k:seen[c,k] for k in sorted(ids)} for c in range(351)]
    tr=raw['trajectory.csv'];f=raw['flows.csv']
    metrics=dict(maxGaugePa=max(max(abs(float(t['minGaugePa'])),abs(float(t['maxGaugePa']))) for t in tr),maxWindMps=max(float(t['maxWindMps']) for t in tr),minTempC=min(float(t['minTempC']) for t in tr),maxTempC=max(float(t['maxTempC']) for t in tr),maxGrilleQ=max(abs(float(t['standardVolumeFlow'])) for t in f))
    physical=all(metrics[k]>=v if k=='minTempC' else metrics[k]<=v for k,v in PHYSICAL_LIMITS.items())
    fan=fan_long_report(raw['fan.csv'],tr,f)
    return dict(solver=solver,clock=clock,tables=tables,physicalScreens=metrics,physicalWithinScreen=physical,**fan)


def compare(arms):
    need([a['solver'] for a in arms]==['Legacy','CoupledCoarse','RhsOnly'],'arm order')
    first=arms[0]; keys=('armTick','endTick','launchTicks','syncTicks','producerTicks')
    need(all(all(a['clock'][k]==first['clock'][k] for k in keys) for a in arms),'local clocks differ')
    need(all(all(a['tables'][n][0]==first['tables'][n][0] for n in SCHEMAS) for a in arms),'initial recorded states differ')
    gas=all(a['clock']['gasCompletedBeforeTicks']==first['clock']['gasCompletedBeforeTicks'] for a in arms)
    settings=all(a['clock']['observedLaunchSettings']==first['clock']['observedLaunchSettings'] for a in arms)
    diffs={}
    for control in arms[:2]:
        report={};candidate=arms[2]
        for table in ('trajectory.csv','flows.csv','fan.csv'):
            report[table]={}
            for k in candidate['tables'][table][0]:
                report[table][k]={}
                for field in candidate['tables'][table][0][k]:
                    delta=[a[k][field]-b[k][field] for a,b in zip(candidate['tables'][table],control['tables'][table])]
                    i=max(range(len(delta)),key=lambda i:abs(delta[i]))
                    report[table][k][field]=dict(maxAbs=abs(delta[i]),cycle=i,final=delta[-1],rms=math.sqrt(sum(x*x for x in delta)/len(delta)))
        diffs[control['solver']]=report
    return dict(disposition='PACED_FANLONG_COMPARISON_PHYSICAL_REVIEW_OPEN',localClockMatched=True,gasScheduleMatched=gas,observedLaunchSettingsMatch=settings,fullExogenousHistoryMatched=False,acceptedTransportLedgerComplete=False,comparisons=diffs,arms=[{k:v for k,v in a.items() if k!='tables'} for a in arms])
