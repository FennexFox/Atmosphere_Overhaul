"""B06 B-v4 isolated affine trial. Structural consistency, numerical screens,
and physical trajectory screens are separate; no production or conservation PASS.
"""
import argparse
import csv
import json
import math
import struct
from pathlib import Path
from review_observation_checks import samples, window, port_cells, TRAJECTORY, B_REGIONS

ARMS={'Closed':('0:0','0:0'),'Open':('0:1','0:0'),
      'Cycle':('0:0,10:1,30:0','0:0'),'FanRamp':('0:0','0:0,8:10,16:50,24:100,32:0'),
      'OpenAggregate':('0:1','0:0'),'CycleAggregate':('0:0,10:1,30:0','0:0'),
      'FanLong':('0:0','0:0,50:10,100:50,150:100,250:0')}
REFINED=('OpenAggregate','CycleAggregate')
SAVE='989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd'
SELECTED=(1,10,11,30,31,40)
LONG_SELECTED=(1,50,51,100,101,150,151,250,251,350)
LONG_STAGES=((0,50,0),(50,100,10),(100,150,50),(150,250,100),(250,350,0))

def coverage(arm):
    need(arm in ARMS,"unknown arm")
    return (350,LONG_SELECTED,"b06-vent-v3-fan-long") if arm=="FanLong" else (40,SELECTED,"b06-vent-v2-aggregate" if arm in REFINED else "b06-vent-v1")
REFERENCE_LIMITS=dict(control_error_rms_pa=1.,control_error_max_pa=16.,control_res_rms_pa=.001,control_res_max_pa=.04,control_flow_error_q=.01)
PHYSICAL_LIMITS=dict(maxGaugePa=2000.,maxWindMps=8.,minTempC=17.,maxTempC=24.,maxGrilleQ=4.)
PROJECTED_LIMIT=1e-4
FIXED_OMEGA=struct.unpack('<f',struct.pack('<f',1.65))[0]
PORTS={'inside':2346,'outside':2355,'insideA':4846,'insideB':7346}

def need(ok,why):
    if not ok: raise ValueError(why)
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def close(a,b):return finite(a) and finite(b) and abs(a-b)<=1e-12*max(1.,abs(a),abs(b))
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def rect(x1,x2,z1,z2):return {z*250+x for z in range(z1,z2+1) for x in range(x1,x2+1)}
BATH=rect(92,94,27,31)
B=rect(96,98,27,31)
VENT=7345

def opened(arm,i):
    need(arm in ARMS and type(i) is int and 0<=i<=coverage(arm)[0],'vent arm/ordinal')
    return arm in ('Open','OpenAggregate') or (arm in ('Cycle','CycleAggregate') and 10<i<=30)

def request(l,r,arm):
    n,_,_=coverage(arm);vent,fan=ARMS[arm]
    for k,v in dict(operation='run',fixture='B',scenario='Default',solver='RhsOnly',profile='Off',gameVersion='1.7.5028 rev893',geometryVersion=4,warmup=0,measure=n,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,matrixTrace=False,b06VentAffine=arm,ventSchedule=vent,fanSchedule=fan,doorSchedule='0:0',grillePort='insideA',grilleSchedule='0:1',ductSchedule='0:1').items():need(l.get(k)==v,'launcher '+k)
    need(l['baseSaveSha256'].lower()==SAVE and not any(l.get(k) for k in ('b05Affine','b06Projection','b06R10ControlRows','b03bLive','dynamicPort','guardedPortBlock','temporalProbe','frozenPressure','jacobiSweeps','stiffnessDivisor','multiAggregate')),'request scope')
    for k,v in dict(status='completed',reason='target_reached',solver='RhsOnly',scenario='Default',profile='Off',b06VentAffine=arm,warmupTarget=0,warmupCompleted=0,measurementTarget=n,measurementCompleted=n,pressureIterations=24,jacobiConfigured=False).items():need(r.get(k)==v,'run '+k)
    need(l['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'MVID')

def support(s,is_open):
    ports=s['portCells'];pg=s['portGroup'];g=s['groups'];a=s['atmosphericGroups']
    need(len(ports)==len(set(ports))==4 and set(ports)==set(PORTS.values()) and len(pg)==4,'port membership')
    need(len(g)==3 and len({x['component'] for x in g})==3,'duct group count')
    expected={2346:rect(92,98,7,11),4846:rect(92,98,17,21),7346:B|BATH|{VENT} if is_open else B}
    groups=[]
    for c,i in zip(ports,pg):
        if c==2355:need(i==-1,'outside exclusion');continue
        need(type(i) is int and 0<=i<3,'port group index')
        cells=g[i]['cells'];need(len(cells)==len(set(cells)) and set(cells)==expected[c],'exact duct support');groups.append(i)
    need(len(set(groups))==3,'duplicate duct membership')
    need(sorted(len(x['cells']) for x in a)==([163] if is_open else [15,163]),'atmospheric group counts')
    need(len({x['enclosure'] for x in a})==len(a) and all(type(x['enclosure']) is int and x['enclosure']>0 for x in a),'atmospheric enclosure ids')
    if not is_open:need(set(next(x['cells'] for x in a if len(x['cells'])==15))==BATH,'bathroom support')
    allcells=[c for x in g+a for c in x['cells']]
    need(len(allcells)==len(set(allcells)) and all(type(c) is int and 0<c%250<249 and 0<c//250<249 for c in allcells) and len(allcells)==(264 if is_open else 263),'disjoint full basis')
    need(not any(c in x['cells'] for x in a for c in ports),'atmospheric port overlap')
    return len(allcells)

def refined_support(s,is_open):
    # Original support() owns enclosure eligibility and physical incidence.
    # The actual coarse partition is a second, disjoint membership witness.
    support(s,is_open)
    fixed=[g['cells'] for g in s['groups'] if not (is_open and 7346 in g['cells'])]
    atm=[g['cells'] for g in s['atmosphericGroups']]
    actual=s.get('coarseGroups')
    need(isinstance(actual,list) and len(actual)==(6 if is_open else 5) and
         all(isinstance(g,list) and g and all(type(c) is int for c in g) for g in actual),'refined group shape')
    need(actual[:len(fixed)]==fixed and actual[-len(atm):]==atm,'unchanged group order/membership')
    middle=actual[len(fixed):len(actual)-len(atm)]
    if is_open:
        need(len(middle)==3 and sorted(tuple(sorted(g)) for g in middle)==
             sorted(tuple(sorted(g)) for g in (B,BATH,{VENT})),'exact refined vent membership')
    else:need(not middle,'closed vent has no extra partition')
    flat=[c for g in actual for c in g]
    expected=[c for g in s['groups']+s['atmosphericGroups'] for c in g['cells']]
    need(len(flat)==len(set(flat))==len(expected) and set(flat)==set(expected),'refined coverage')
    return len(actual)

def projected(s,groups=None):
    import numpy as np
    n=s['width']*s['height'];w=s['width'];p,x,z,alpha,beta,pn,rhs=[np.asarray(s[k],dtype=np.float32) for k in ('pressure','x','z','alpha','beta','pn','rhs')]
    need(all(v.shape==(n,) and np.isfinite(v).all() for v in (p,x,z,alpha,beta,pn,rhs)),'row arrays')
    out=[]
    for cells in ([g['cells'] for g in s['groups']] if groups is None else groups):
        c=np.asarray(cells,dtype=int)
        diag=(x[c-1]+x[c]+z[c-w]+z[c]+alpha[c]+beta[c]).astype(float)
        r=rhs[c].astype(float)+alpha[c].astype(float)*pn[c].astype(float)-diag*p[c].astype(float)
        for j,f in ((-1,x[c-1]),(1,x[c]),(-w,z[c-w]),(w,z[c])):r+=f.astype(float)*p[c+j].astype(float)
        for port,flow in zip(s['portCells'],s['recordedFlow']):r[c==port]-=flow
        out.append(float(r.sum()))
    return out

def quality(refs,metrics,selected=SELECTED):
    need([r['solve'] for r in refs]==list(selected),'reference sample coverage')
    direct=all(all(finite(r['reference'][k]) and 0<=r['reference'][k]<=lim for k,lim in REFERENCE_LIMITS.items()) for r in refs)
    proj=all(len(r['projected'])==3 and all(finite(v) and abs(v)<=PROJECTED_LIMIT for v in r['projected']) for r in refs)
    phys=all(finite(metrics[k]) and (metrics[k]>=lim if k=='minTempC' else 0<=metrics[k]<=lim or k=='maxTempC' and metrics[k]<=lim) for k,lim in PHYSICAL_LIMITS.items())
    return dict(referenceWithinGate=direct,projectedWithinGate=proj,physicalWithinScreen=phys,allScreensPass=direct and proj and phys)

def fan_long_report(fans,tr,flows):
    # Match the requested schedule and report signed passive flow separately
    # from the fan's head/flow. Physical response remains a separate gate.
    need([int(r['cycle']) for r in fans]==list(range(351)), 'long fan coverage')
    ticks=samples(tr,350,'region',B_REGIONS,TRAJECTORY)
    need(samples(flows,350,'port',PORTS,('standardVolumeFlow',))==ticks and [int(r['gameTick']) for r in fans]==ticks,'fan/trajectory/flow clocks')
    port_cells(flows,PORTS)
    keys=('sampledSpeed','spinFraction','fanHeadPa','fanWatts','fanFlowM3s','chainStandardFlow')
    need(all(all(math.isfinite(float(r[k])) for k in keys) for r in fans),'nonfinite fan state')
    need(all(0<=float(r['spinFraction'])<=1 and float(r['fanHeadPa'])>=0 and float(r['fanWatts'])>=0 for r in fans),'invalid fan state')
    stages=[]
    for start,end,command in LONG_STAGES:
        need(all(int(r['commandPercent'])==command for r in fans[start+1:end+1]),'long fan command coverage')
        last=fans[end]
        t=[r for r in tr if start<int(r['cycle'])<=end]; f=[r for r in flows if start<int(r['cycle'])<=end]
        need(bool(t) and bool(f),'missing stage trajectory')
        stages.append(dict(firstCycle=start+1,lastCycle=end,commandPercent=command,
            endSpin=float(last['spinFraction']),endHeadPa=float(last['fanHeadPa']),endWatts=float(last['fanWatts']),
            endFanFlowM3s=float(last['fanFlowM3s']),endChainStandardFlow=float(last['chainStandardFlow']),
            endRoomGaugePa={r['region']:float(r['meanGaugePa']) for r in t if int(r['cycle'])==end},
            endGrilleQ={r['port']:float(r['standardVolumeFlow']) for r in f if int(r['cycle'])==end},
            maxGaugePa=max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in t),
            minTempC=min(float(r['minTempC']) for r in t),maxTempC=max(float(r['maxTempC']) for r in t),
            maxWindMps=max(float(r['maxWindMps']) for r in t),maxQ=max(abs(float(r['standardVolumeFlow'])) for r in f),
            endGameTick=int(last['gameTick'])))
    # Existing controls establish spin settling within 0.01 at stage ends.
    # Do not compare equal cycles as equal physical time or require zero
    # passive duct flow after the fan has stopped.
    spin=all(abs(s['endSpin']-s['commandPercent']/100)<=.01 for s in stages)
    stopped=all(stages[i][k]==0 for i in (0,4) for k in ('endSpin','endHeadPa','endWatts','endFanFlowM3s'))
    powered=0<stages[1]['endHeadPa']<stages[2]['endHeadPa']<stages[3]['endHeadPa'] and all(s['endWatts']>0 for s in stages[1:4])
    recovery=all(abs(stages[4]['endRoomGaugePa'][r])<abs(stages[3]['endRoomGaugePa'][r]) for r in ('ductRoom','A','B'))
    return dict(fanStages=stages,fanSpinWithinGate=spin,fanStoppedWithinGate=stopped,fanHeadWithinGate=powered,fanRecoveryWithinGate=recovery,fanResponseWithinGate=spin and stopped and powered and recovery)

def check(root,arm):
    from inspect_b04_candidate import packed_flow, check_atmospheric_support, vector, FIELDS
    from inspect_b05_candidate import check_frames
    from audit_b04d_reference import reference
    l=read(root/'launcher.json');d=root/'result';r=read(d/'run.json');request(l,r,arm)
    n,selected,protocol=coverage(arm)
    expected={f'b06-vent-{stage}-{i:04d}.json' for stage in ('record','queued') for i in range(1,n+1)}
    need({p.name for p in d.glob('b06-vent-*')}==expected and not any(d.glob('b04-record-*')),'record/queue inventory')
    f=rows(d/'flows.csv');tr=rows(d/'trajectory.csv');vents=rows(d/'vent.csv');top=rows(d/'topology.csv');fans=rows(d/'fan.csv');
    need(len(f)==4*(n+1) and {(int(x['cycle']),x['port']) for x in f}=={(i,k) for i in range(n+1) for k in PORTS},'flow coverage')
    need(len(tr)==4*(n+1) and {(int(x['cycle']),x['region']) for x in tr}=={(i,k) for i in range(n+1) for k in ('ductRoom','A','B','bathroom')},'trajectory coverage')
    ticks=samples(tr,n,'region',B_REGIONS,TRAJECTORY);window(ticks,r)
    need(samples(f,n,'port',PORTS,('standardVolumeFlow',))==ticks,'flow/trajectory clocks');port_cells(f,PORTS)
    for data in (vents,top,fans):need([int(t['cycle']) for t in data]==list(range(n+1)) and [int(t['gameTick']) for t in data]==ticks,'topology/fan coverage/clocks')
    if arm=='FanLong':fan_report=fan_long_report(fans,tr,f)
    elif arm!='FanRamp':need(all(float(t[k])==0 for t in fans for k in ('sampledSpeed','spinFraction','fanHeadPa','fanWatts')),'fan stopped witness')
    else:need(any(float(t['spinFraction'])>0 and float(t['fanWatts'])>0 for t in fans[25:33]),'active fan witness')
    refs=[];skips=0;over=0;partitions=[]
    for i in range(1,n+1):
        def load(stage):
            s=read(d/f'b06-vent-{stage}-{i:04d}.json');need(s['schema']==f'ao.b06.vent.{stage}.v1' and s['protocol']==protocol and s['runId']==root.name and s['arm']==arm and s['solve']==s['generation']==i and s['assemblyMvid'].lower()==r['assemblyMvid'].lower(),'receipt identity');return s
        s,q=load('record'),load('queued');is_open=opened(arm,i);count=support(s,is_open);partitions.append(count)
        if arm in REFINED:
            refined_support(s,is_open)
            need(all(fr.get('jointGroups')==(6 if is_open else 5) for fr in s['frames'] if fr['coarse']),'refined coarse frame groups')
        else:need('coarseGroups' not in s,'historical protocol with refined partition')
        need(int(vents[i]['actualOpen'])==int(is_open) and int(vents[i]['portCells'])==(31 if is_open else 15),'actual vent command/support')
        need(s['width']==s['height']==250 and s['sweeps']==24 and s['airStamp']>=0 and s['pressureLimitPa']==2000 and s['fixedOmega']==FIXED_OMEGA and all(finite(s[k]) and s[k]>0 for k in ('paPerUnit','fPerQ')),'solver policy')
        need(s['open']==[1]*4 and s['components']==[0]*4 and len(s['portIds'])==len(set(s['portIds']))==4,'all open one-network ports')
        need(vector(s['recordedFlow'],4) and s['recordedFlow']==s['exactFlow'] and all(close(a,b) for a,b in zip(packed_flow(s),s['recordedFlow'])),'exact Record')
        check_frames(s,count,flow_limit=40);skips+=sum('coarseSkippedEnergyUpper' in fr for fr in s['frames']);over+=sum(fr['maxPa']>500 for fr in s['frames'])
        need(vector(q['grilleQ'],4) and all(a==b/s['fPerQ'] for a,b in zip(q['grilleQ'],s['recordedFlow'])) and max(map(abs,q['grilleQ']))<=4,'queue flow')
        need(type(q['substeps']) is int and q['substeps']>0 and finite(q['dt']) and q['dt']>0 and vector(q['chainQ'],1 if arm=='FanLong' else len(q['chainQ'])) and len(q['nodeAmount'])==42 and all(finite(v) and v>0 for v in q['nodeAmount']),'gas batch')
        measured={int(t['z'])*250+int(t['x']):float(t['standardVolumeFlow']) for t in f if int(t['cycle'])==i};need(set(measured)==set(PORTS.values()) and all(close(measured[c],v) for c,v in zip(s['portCells'],q['grilleQ'])),'completed flow ownership')
        need(int(top[i]['ductNodes'])==42 and int(top[i]['ductComponents'])==1 and int(top[i]['grilleOpen'])==1 and int(top[i]['doorOpen'])==0,'topology ownership')
        if i in selected:
            need(all(vector(s[k],62500) for k in FIELDS) and all(v==FIXED_OMEGA for v in s['omega']),'reference fields')
            need(s['recordedPressure']==[s['pressure'][c] for c in s['portCells']],'selected Record pressure')
            need(all(s['mask'][c]>0 for g in s['groups'] for c in g['cells']),'active support')
            check_atmospheric_support(s,s['atmosphericGroups'])
            for g in s['groups']:
                cells=g['cells'];need(all(s['airComponent'][c]==g['component'] for c in cells),'actual duct component')
            sample=dict(solve=i,reference=reference(s,s,250,250),projected=projected(s))
            if arm in REFINED:
                if is_open:
                    from inspect_b06_r10_candidate import native_aggregate_partition
                    target=next(g['cells'] for g in s['groups'] if 7346 in g['cells'])
                    need({frozenset(g) for g in native_aggregate_partition(s,target)}=={frozenset(B),frozenset(BATH),frozenset({VENT})},'refined topology independent reconstruction')
                sample['aggregateProjected']=projected(s,s['coarseGroups'])
            refs.append(sample)
        else:need('pressure' not in s,'unexpected selected fields')
    metrics=dict(maxGaugePa=max(max(abs(float(t['minGaugePa'])),abs(float(t['maxGaugePa']))) for t in tr),maxWindMps=max(float(t['maxWindMps']) for t in tr),minTempC=min(float(t['minTempC']) for t in tr),maxTempC=max(float(t['maxTempC']) for t in tr),maxGrilleQ=max(abs(float(t['standardVolumeFlow'])) for t in f))
    verdict=quality(refs,metrics,selected)
    if arm in REFINED:
        refined=all(len(a['aggregateProjected'])==(6 if opened(arm,a['solve']) else 5) and all(finite(v) and abs(v)<=PROJECTED_LIMIT for v in a['aggregateProjected']) for a in refs)
        verdict.update(aggregateProjectedWithinGate=refined,allScreensPass=verdict['allScreensPass'] and refined)
    if arm=='FanLong':
        verdict.update(fan_report)
        verdict['allScreensPass']=verdict['allScreensPass'] and fan_report['fanResponseWithinGate']
    return dict(arm=arm,cycles=n,recordedAndQueued=n,coarseAttempts=3*n,skippedCoarse=skips,framesOver500Pa=over,supportCells=partitions,references=refs,physicalScreens=metrics,elapsedTicks=r['endTick']-r['startTick'],**verdict)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('arm',choices=tuple(ARMS));a=p.parse_args()
    print(json.dumps(check(a.root,a.arm),indent=2,allow_nan=False))
