"""Selected bridge transfer witness. No bulk mass or physical acceptance claim."""
import base64
import math
from pathlib import Path
from inspect_b07b_accounting import rows, need

SPECIES = 'AO_BlindSmoke'

def close(a, b):
    return math.isclose(a, b, rel_tol=2e-9, abs_tol=2e-8)

def enqueue_by_port(queue):
    entries=[r for r in queue if r['stage']=='enqueue']
    result={int(r['port']):r for r in entries}
    need(len(entries)==len(result)==2 and set(result)=={0,1}, 'duplicate/missing enqueue ports')
    return result

def thermal_series(accounting, port, field):
    ts=sorted((r for r in accounting['thermalContent'] if str(r['port'])==port and r['field']==field), key=lambda r:r['cycle'])
    need([r['cycle'] for r in ts]==list(range(1,41)), 'repeat thermal coverage')
    return [r['proposedContent']-r['acceptedContent'] for r in ts]

def validate(tracer, queue, gas, record, queued, launch_tick, *, high_seed_tracer=False):
    import numpy as np
    table = {}
    for row in tracer:
        need(int(row['cycle']) == 1 and int(row['launchTick']) == launch_tick, 'tracer clock')
        stage, i, cell = row['stage'], int(row['index']), int(row['cell'])
        values = tuple(float(row[k]) for k in 'abcdefgh')
        need(all(map(math.isfinite, values)) and (stage, i) not in table, 'finite unique tracer row')
        table[stage, i] = (cell, values)
    used = set()
    def get(stage, i, cell=-1):
        key = stage, i
        need(key in table and table[key][0] == cell, 'missing/wrong tracer row '+repr(key))
        used.add(key)
        return table[key][1]
    seed = get('seed', 0, 2578)
    need(seed[:3] == (0, 100, 100) and 100 <= seed[3] <= 255 and seed[4:] == (1,0,0,0), 'bridge seed')
    cap = seed[3]
    ports = [get('port', i, c) for i,c in enumerate((2578,2585))]
    qrows = enqueue_by_port(queue)
    need(set(qrows)=={0,1} and record['portCells']==[2578,2585], 'port identity')
    for i, p in enumerate(ports):
        q=qrows[i]
        need(all(close(a,float(q[b])) for a,b in zip(p[1:4],('standardFlow','dt','portAbsPa'))) and close(p[1],record['recordedFlow'][i]/record['fPerQ']) and close(p[1],queued['grilleQ'][i]), 'port queue/record identity')
        need(p[0].is_integer() and p[0]>=0 and p[4:]==((100 if i==0 else 0),0,0,cap), 'initial port values')
    p0,p1=ports
    limit=40 if high_seed_tracer else 20
    need(0<p0[1]<=limit and -limit<=p1[1]<0 and close(p0[2],.2) and p0[3]>=1000, 'flow/dt scope')
    volume=p0[1]*p0[2]; represented=5*max(1000,p0[3])/101325; fraction=volume/represented
    need(type(high_seed_tracer) is bool and (fraction>1 if high_seed_tracer else 0<fraction<1), 'donor envelope')
    take=get('take',0,2578); demand=100*fraction; expected_take=min(math.floor(demand),100)
    need(expected_take>0 and all(close(a,b) for a,b in zip(take,(100,demand,0,expected_take,min(1,demand-expected_take),100-expected_take,volume,expected_take/volume))), 'bridge take/carry/readback law')
    if high_seed_tracer: need(expected_take==100 and take[4]==1 and take[5]==0, 'saturated donor/carry')
    give=get('give',1,2585)
    need(give[1]>0 and give[0]==give[2]==0 and give[3]==cap, 'receiver initial room')
    expected_give=min(math.floor(give[1]),math.floor(cap))
    need(expected_give>0 and all(close(a,b) for a,b in zip(give,(0,give[1],0,cap,expected_give,give[1]-expected_give,expected_give,give[1]))), 'bridge give/carry/readback law')
    # Independently solve the existing algebraic mixing law from actual operands.
    n=len(queued['nodeAmount']); need(n==8,'node shape')
    before=[];after=[]
    for i in range(n):
        amount=get('amount',i); b=get('nodeBefore',i); a=get('nodeAfter',i)
        need(amount[0] in (0,1) and (amount[1]>0 if amount[0] else amount[1]==0) and amount[2]>0 and close(amount[2],queued['nodeAmount'][i]), 'amount ref')
        need(b[0]==0 and a[0]>=0 and close(a[1],amount[2]) and close(b[1],amount[2]) and b[2:]==a[2:], 'node state/identity')
        before.append(b);after.append(a)
    keycount=sum(stage=='key' for stage,i in table); need(1<=keycount<=n,'key shape')
    keys=[get('key',i) for i in range(keycount)]
    need(all(k[0].is_integer() and 0<=k[0]<n and before[int(k[0])][2]==i for i,k in enumerate(keys)), 'key mapping')
    chains=[]
    for i,q in enumerate(queued['chainQ']):
        a,b,flow,*_=get('chain',i)
        need(a.is_integer() and b.is_integer() and 0<=a<keycount and 0<=b<keycount and close(flow,q),'chain mapping')
        chains.append((int(a),int(b),flow))
    need(not queued['skyQ'] and all(0<=p[0]<keycount for p in ports),'passive mapping')
    mat=np.eye(keycount)*1e-6; rhs=np.array([before[int(k[0])][0]*1e-6 for k in keys]); k=int(p0[0]);mat[k,k]+=volume;rhs[k]+=expected_take
    for a,b,q in chains:
        if a!=b and q!=0:
            f,t=(a,b) if q>0 else (b,a);v=abs(q)*p0[2];mat[t,t]+=v;mat[t,f]-=v
    solution=np.linalg.solve(mat,rhs);need(np.isfinite(solution).all(),'mix solution finite')
    offered=-p1[1]*p1[2]*solution[int(p1[0])];need(close(offered,give[1]), 'mix outlet offered mismatch')
    for i,(b,a) in enumerate(zip(before,after)):
        key,chain=b[2:4];need(key.is_integer() and chain.is_integer(),'node mapping integer')
        if key<0:
            if chain<0: expected=b[0]
            else:
                need(chain<len(chains),'node chain mapping');f,t,q=chains[int(chain)];expected=solution[f if q>=0 else t]
        else:
            need(key<keycount,'node key mapping');expected=solution[int(key)]
        need(close(a[0],max(0,expected)), 'node mix mismatch')
    for i,c in enumerate((2578,2585)):
        f=get('finalPort',i,c)
        exp=(take[5],take[4],0,take[7],0) if i==0 else (give[6],0,give[5],0,give[1])
        need(all(close(a,b) for a,b in zip(f,exp+(0,0,0))), 'final port readback')
    need(used==set(table),'unexpected tracer rows')
    writes=[r for r in gas if base64.b64decode(r['species64']).decode()==SPECIES and r['stage']!='visit']
    need(len(writes)==2,'selected species write count')
    for stage,port,cell,exp in [('take',0,2578,(take[3],take[0],take[5])),('give',1,2585,(give[4],give[0],give[6]))]:
        matches=[r for r in writes if r['stage']==stage and int(r['port'])==port and int(r['cell'])==cell]
        need(len(matches)==1 and all(close(float(matches[0][k]),v) for k,v in zip(('requested','before','after'),exp)), 'selected write crosscheck '+stage)
    return dict(disposition='BRIDGE_TRANSFER_LAW_COLLECTED_NOT_PHYSICAL_APPROVAL',species=SPECIES,seed=100,withdrawalFraction=fraction,requested=demand,taken=take[3],takeCarry=take[4],donorAfter=take[5],offered=give[1],given=give[4],giveCarry=give[5],receiverAfter=give[6],nodeConcentrationAfter=[a[0] for a in after],nodeAmountRef=[a[1] for a in after],mixingReference=True,fullConservation=False,physicalApproval=False)

def inspect(root,clock,record,queued,*,high_seed_tracer=False):
    d=Path(root)/'result'
    return validate(rows(d/'b09-tracer.csv'),rows(d/'b07b-queue.csv'),rows(d/'b07b-gas.csv'),record,queued,clock['launchTicks'][0],high_seed_tracer=high_seed_tracer)


def validate_followup(tracer, queue, gas, record, queued, cycle, launch_tick):
    """Actual operands, both directions, zero-take carry and idle handling.

    Grid values may change between cycles from other simulation stages; compare
    within the authenticated queue only. Never sum node concentrations as mass.
    """
    import numpy as np
    table = {}
    for row in tracer:
        need(int(row['cycle']) == cycle and int(row['launchTick']) == launch_tick, 'repeat tracer clock')
        key = row['stage'], int(row['index'])
        v = tuple(float(row[k]) for k in 'abcdefgh')
        need(all(map(math.isfinite, v)) and key not in table, 'repeat finite unique row')
        table[key] = (int(row['cell']), v)
    used = set()
    def get(stage,i,cell=-1):
        key=stage,i
        need(key in table and table[key][0]==cell, 'repeat missing/wrong row '+repr(key))
        used.add(key)
        return table[key][1]
    def same(actual,expected,label):
        need(len(actual)==len(expected) and all(close(a,b) for a,b in zip(actual,expected)),label)
    def integer(v): return v>=0 and v.is_integer()
    cells=(2578,2585)
    ports=[get('port',i,c) for i,c in enumerate(cells)]
    qrows=enqueue_by_port(queue)
    need(set(qrows)=={0,1} and record['portCells']==list(cells) and len(queued['grilleQ'])==2,'repeat queue identity')
    n=len(queued['nodeAmount']); need(n==8 and not queued['skyQ'],'repeat passive node shape')
    before=[]; after=[]; amounts=[]
    for i in range(n):
        a=get('amount',i); b=get('nodeBefore',i); f=get('nodeAfter',i)
        need(a[0] in (0,1) and (a[1]>0 if a[0] else a[1]==0) and a[2]>0 and close(a[2],queued['nodeAmount'][i]),'repeat amount reference')
        need(b[0]>=0 and f[0]>=0 and close(b[1],a[2]) and close(f[1],a[2]) and b[2:]==f[2:], 'repeat node state')
        before.append(b);after.append(f);amounts.append(a)
    kcount=sum(stage=='key' for stage,_ in table); need(1<=kcount<=n,'repeat key shape')
    keys=[get('key',i) for i in range(kcount)]
    need(all(integer(k[0]) and k[0]<n and before[int(k[0])][2]==i for i,k in enumerate(keys)),'repeat key map')
    mat=np.eye(kcount)*1e-6; rhs=np.array([before[int(k[0])][0]*1e-6 for k in keys]); chains=[]
    dt=ports[0][2]
    for i,q in enumerate(queued['chainQ']):
        a,b,flow,*_=get('chain',i)
        need(integer(a) and integer(b) and a<kcount and b<kcount and close(q,flow),'repeat chain map')
        a,b=int(a),int(b);chains.append((a,b,flow))
        if a!=b and flow!=0:
            f,t=(a,b) if flow>0 else (b,a);v=abs(flow)*dt;mat[t,t]+=v;mat[t,f]-=v
    takes=[]; carries=[]; densities=[]; sources=[]; writes={}
    for i,p in enumerate(ports):
        key,q,d,pa,density,tc,gc,cap=p
        same(p[1:4],tuple(float(qrows[i][k]) for k in ('standardFlow','dt','portAbsPa')),'repeat port/queue')
        need(close(q,queued['grilleQ'][i]) and close(q,record['recordedFlow'][i]/record['fPerQ']) and abs(q)<=40 and close(d,.2) and pa>=1000 and integer(key) and key<kcount and integer(density) and density<=cap and 100<=cap<=255 and 0<=tc<=1 and gc>=0,'repeat port state')
        take=0.; src=0.
        if q>0:
            vol=q*d;mat[int(key),int(key)]+=vol
            if density>0:
                demand=density*vol/5*101325/max(1000,pa)
                receipt=get('take',i,cells[i]);need(close(receipt[1],demand),'repeat demand reference')
                actual_demand=receipt[1];take=min(math.floor(actual_demand+tc),math.floor(density));tc2=min(1,actual_demand+tc-take);src=take/vol
                same(receipt,(density,demand,tc,take,tc2,density-take,vol,src),'repeat take law')
                if take>0: writes['take',i]=(take,density,density-take)
                tc=tc2;density-=take;rhs[int(key)]+=take
        takes.append(take);carries.append(tc);densities.append(density);sources.append(src)
    active=any(b[0]>0 for b in before) or any(t>0 for t in takes)
    if active:
        solution=np.linalg.solve(mat,rhs);need(np.isfinite(solution).all(),'repeat mix finite')
        for i,(b,f) in enumerate(zip(before,after)):
            k,ch=b[2:4];need(k.is_integer() and ch.is_integer(),'repeat node map integer')
            if k<0:
                if ch<0: expected=b[0]
                else:
                    need(ch<len(chains),'repeat chain index');a,z,q=chains[int(ch)];expected=solution[a if q>=0 else z]
            else:
                need(k<kcount,'repeat key index');expected=solution[int(k)]
            need(close(f[0],max(0,expected)),'repeat mix node')
    else:
        need(get('idle',0)==(0,)*8 and all(b==f for b,f in zip(before,after)),'repeat idle state')
    finals=[]; offers=[]; gives=[]
    for i,p in enumerate(ports):
        key,q,d,pa,_,_,gc,cap=p; density=densities[i];reference_offer=max(0,-q*d)*solution[int(key)] if active else 0.; give=0.
        f=get('finalPort',i,cells[i]);offer=f[4];need(offer>=0 and close(offer,reference_offer),'repeat mix outlet reference')
        total=offer+gc
        if active and total>0:
            room=max(0,cap-density);give=min(math.floor(total),math.floor(room));gc2=total-give
            same(get('give',i,cells[i]),(density,offer,gc,room,give,gc2,density+give,total),'repeat give law')
            if give>0:writes['give',i]=(give,density,density+give)
            density+=give;gc=gc2
        same(f,(density,carries[i],gc,sources[i],offer,0,0,0),'repeat final port');finals.append(f);offers.append(offer);gives.append(give)
    need(used==set(table),'unexpected repeat rows (including reseed)')
    actual={}
    for r in gas:
        if base64.b64decode(r['species64']).decode()==SPECIES and r['stage']!='visit':
            k=r['stage'],int(r['port']);need(k not in actual and k in writes and int(r['cell'])==cells[k[1]],'repeat gas write identity');actual[k]=tuple(float(r[f]) for f in ('requested','before','after'))
    need(set(actual)==set(writes),'repeat actual write coverage')
    for k,v in writes.items():same(actual[k],v,'repeat gas write readback')
    return dict(cycle=cycle,launchTick=launch_tick,portBefore=ports,portAfter=finals,nodeBefore=[b[0] for b in before],nodeAfter=[a[0] for a in after],amountRefs=amounts,taken=takes,offered=offers,given=gives,mixingActive=active,writeCount=len(writes))


def inspect_repeat(root, clock, accounting):
    import json
    d=Path(root)/'result'; launches=clock['launchTicks'];need(len(launches)==40,'repeat launch coverage')
    def group(name):
        out={i:[] for i in range(1,41)}
        for r in rows(d/name):
            c=int(r['cycle']);need(c in out and int(r['launchTick'])==launches[c-1],'repeat table clock');out[c].append(r)
        return out
    tracer,queue,gas=[group(n) for n in ('b09-tracer.csv','b07b-queue.csv','b07b-gas.csv')]
    need(sum(r['stage']=='seed' for rs in tracer.values() for r in rs)==1,'exactly one tracer seed')
    series=[];endpoints=[];follow=[];first=None;maxq=0.
    for i in range(1,41):
        record=json.loads((d/f'b06-r10-record-{i:04d}.json').read_text(encoding='utf-8-sig'));queued=json.loads((d/f'b06-r10-queued-{i:04d}.json').read_text(encoding='utf-8-sig'))
        p=record['recordedPressure'];v=(p[0]-p[1])*record['paPerUnit'];need(math.isfinite(v),'repeat pressure difference');series.append(v);maxq=max(maxq,*map(abs,queued['grilleQ']))
        endpoints.append(dict(cycle=i,launchTick=launches[i-1],syncTick=clock['syncTicks'][i-1],insidePa=p[0]*record['paPerUnit'],outsidePa=p[1]*record['paPerUnit'],exactQ=[f/record['fPerQ'] for f in record['exactFlow']],recordQ=[f/record['fPerQ'] for f in record['recordedFlow']],queuedQ=queued['grilleQ'],dt=queued['dt']))
        if i==1:first=validate(tracer[i],queue[i],gas[i],record,queued,launches[0],high_seed_tracer=True)
        else:follow.append(validate_followup(tracer[i],queue[i],gas[i],record,queued,i,launches[i-1]))
    initial=series[0];last=max(map(abs,series[-5:]));ratio=last/initial if initial>0 else None
    absolute=list(map(abs,series)); nonzero=[v for v in series if v!=0]
    decay=dict(terminalDeltaPa=series,endpoints=endpoints,firstTerminalPa=initial,lastTerminalPa=series[-1],maxAbsPa=max(absolute),minPa=min(series),negativeCount=sum(v<0 for v in series),maxAdjacentIncreasePa=max(0.,*(b-a for a,b in zip(absolute,absolute[1:]))),maxReboundPa=max(0.,*(absolute[i]-min(absolute[:i]) for i in range(1,40))),lastFiveMaxAbsPa=last,lastFiveRatio=ratio,signReversals=sum(a*b<0 for a,b in zip(nonzero,nonzero[1:])),maxRecordQ=maxq,diagnosticPass=initial>0 and max(absolute)<=initial and ratio<=.01)
    thermal={}
    for port in ('0','1'):
        for field in ('temperature','moisture'):
            residual=thermal_series(accounting,port,field)
            thermal[port+'/'+field]=dict(signedUnapplied=sum(residual),absoluteUnapplied=sum(map(abs,residual)),maxAbsUnapplied=max(map(abs,residual)),unappliedByCycle=residual)
    intercycle=[]
    prev_ports=[(first['donorAfter'],first['takeCarry'],0),(first['receiverAfter'],0,first['giveCarry'])]
    prev_nodes=first['nodeConcentrationAfter'];prev_amount=first['nodeAmountRef']
    for f in follow:
        # Report changes outside the authenticated queue, do not impose grid/whole-domain conservation.
        intercycle.append(dict(cycle=f['cycle'],gridDensityDelta=[p[4]-prev_ports[i][0] for i,p in enumerate(f['portBefore'])],
            takeCarryDelta=[p[5]-prev_ports[i][1] for i,p in enumerate(f['portBefore'])],giveCarryDelta=[p[6]-prev_ports[i][2] for i,p in enumerate(f['portBefore'])],
            nodeRescaleResidual=[f['nodeBefore'][i]-prev_nodes[i]*prev_amount[i]/a[2] for i,a in enumerate(f['amountRefs'])],
            amountRefMatchesPrevious=all(a[0]==1 and close(a[1],prev_amount[i]) for i,a in enumerate(f['amountRefs']))))
        prev_ports=[p[:3] for p in f['portAfter']];prev_nodes=f['nodeAfter'];prev_amount=[a[2] for a in f['amountRefs']]
    return dict(first=first,followup=follow,intercycle=intercycle,decay=decay,thermal=thermal,seedCount=1,cycles=40,fullConservation=False,physicalApproval=False)
