"""Audit one existing Native transport cycle on the accepted B03b projections.
Not a general transport model, long-run stability proof or production enablement.
"""
import argparse
import csv
import io
import json
import math
from pathlib import Path
import sys
import zipfile
from fractions import Fraction as F

from inspect_b03b_baseline import need, sha, check_files, jread
from inspect_b03b_observation import Reader, SAVE, inspect_observation, f32
from inspect_b03b_candidate import inspect_proof
from inspect_b03b_live import read_json, pressure_initialization
from screen_b03b_pretransport import mixing_certificate, port_demand, HOLD

# Accepted 0020/0024 and 0032 binary digests, excluding ONLY MVID/run ID strings.
REFERENCE = {
    'Legacy': 'f284cbc9be36e32bfd3118cda87471c02345be65e0bd0ba3568eb7cb5df534fe',
    'CoupledCoarse': '181584f2e3dff08aa4a54cf60e874a6ad0cb9b9b48a47b14a09b6dfdb921bd17',
    'RhsOnly': '6df42372437ccd1f7d0a4077c719ee196f1bb91c620ca79bac0939ce5d4b0fc3',
}
WEIGHTED_REFERENCE = '8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c'
PORTS = (2578, 2585)


def canonical(data, rid, mid, candidate, weighted=False):
    r = Reader(data)
    need((not weighted or candidate) and r.i32() == (0x42303344 if candidate else 0x42303342) and r.i32() == (3 if weighted else 2), 'projection wire')
    need(r.string().lower() == mid and r.string() == rid, 'projection identity')
    return sha(data[:8] + data[r.f.tell():])


def wire(data, stage, rid, mid):
    r = Reader(data)
    need(r.i32() == 0x42303354 and r.i32() == 1 and r.i32() == stage, 'transport wire/stage')
    need(r.string().lower() == mid and r.string() == rid, 'transport wire identity')
    return r


def trailer(r):
    need(r.u8() == 255 and r.f.read() == b'', 'transport trailer')


def before_advection(data, rid, mid):
    r = wire(data, 1, rid, mid)
    dt, steps, fq, keys, nodes, chains = r.f64(), r.i32(), r.f64(), r.i32(), r.i32(), r.i32()
    need(dt == f32(.2) and steps == 1 and fq == .101325 and nodes == 8 and 1 <= keys <= 8 and 0 <= chains <= 8, 'transport scale/shape')
    d = dict(dt=dt, steps=steps, fq=fq, keys=keys, nodes=nodes, chains=chains)
    for name, n in [('grilleKey',2),('chainStart',chains),('chainEnd',chains),('keyNode',keys),('nodeKey',nodes),('nodeChain',nodes)]:
        v = list(r.ints(64)); need(len(v) == n, 'transport topology length: '+name); d[name] = v
    for name, n in [('grilleQ',2),('chainQ',chains),('recorded',2),('recordedPorts',2),('nodePressure',nodes),('amount',nodes),('portAbs',2)]:
        d[name] = list(r.vec('d', n))
    d['fields'], d['source'] = [], []
    for k in range(4):
        d['fields'].append(list(r.vec('d', nodes))); d['source'].append(list(r.vec('d',2)))
    trailer(r)
    return d


def close(a,b): return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10)


def compare(a,b,label):
    need(len(a)==len(b) and all(close(x,y) for x,y in zip(a,b)),label)


def check_flow(d, recorded, recorded_ports):
    need(d['recorded']==list(recorded) and d['recordedPorts']==list(recorded_ports),'FinishStep differs from projection Record')
    need(d['grilleQ']==[x/d['fq'] for x in recorded],'actual grille flow differs from Record')
    need(all(abs(x)<=.1 for x in d['chainQ']), 'chain envelope')
    need(all(1000<=v<=4000 for v in d['nodePressure']) and d['amount']==[.5]*d['nodes'], 'node pressure/amount')
    fractions=[port_demand(q,d['dt'],p,20)['modelCellExchangeFraction'] for q,p in zip(d['grilleQ'],d['portAbs'])]
    need(max(fractions)<=.1,'actual port exchange fraction')
    cert=mixing_certificate(d['keys'],list(zip(d['grilleKey'],d['grilleQ'])),list(zip(d['chainStart'],d['chainEnd'],d['chainQ'])),d['dt'])
    need(len(set(d['keyNode']))==d['keys'] and all(0<=n<d['nodes'] and d['nodeKey'][n]==k for k,n in enumerate(d['keyNode'])),'key/node topology')
    for n,k in enumerate(d['nodeKey']):
        need((-1==k and 0<=d['nodeChain'][n]<d['chains']) or 0<=k<d['keys'],'node/key/chain topology')
    return cert, fractions


def scalar_valid(k,v):
    return math.isfinite(v) and (-273.15<=v<=100 if k==0 else v>=0 and (k!=3 or v<=100))


def check_advection(d, cert, nodes, outlet):
    """Independent small exact-rational mixing solve using represented input.
    Check raw post-Advect fields, BEFORE the model's sanitizing clamps.
    """
    keys=d['keys']; dt=F(d['dt']); hold=F(HOLD)
    # Reconstruct the represented balance matrix in exact arithmetic, not
    # the candidate's no-pivot elimination or its reported output.
    A=[[F(0) for _ in range(keys)] for _ in range(keys)]
    for k in range(keys): A[k][k]=hold
    for key,q in zip(d['grilleKey'],d['grilleQ']):
        if q>0:A[key][key]+=F(q)*dt
    for a,b,q in zip(d['chainStart'],d['chainEnd'],d['chainQ']):
        if q:
            src,dst=(a,b) if q>0 else (b,a);v=abs(F(q))*dt
            A[dst][dst]+=v;A[dst][src]-=v
    for k in range(keys):compare([float(v) for v in A[k]],cert['matrix'][k],'mixing matrix identity')
    max_error=0.
    for k in range(4):
        need(all(scalar_valid(k,v) for v in d['fields'][k]+d['source'][k]+nodes[k]), 'raw scalar envelope')
        rhs=[hold*F(d['fields'][k][n]) for n in d['keyNode']]
        for g,(key,q) in enumerate(zip(d['grilleKey'],d['grilleQ'])):
            if q>0:rhs[key]+=F(q)*dt*F(d['source'][k][g])
        # This matrix is generally nonsymmetric. Exact Gaussian elimination
        # with positive pivots is independent of the Native double arithmetic.
        a=[row[:]+[b] for row,b in zip(A,rhs)]
        for i in range(keys):
            need(a[i][i]>0,'exact mixing pivot')
            for j in range(i+1,keys):
                f=a[j][i]/a[i][i]
                for c in range(i,keys+1):a[j][c]-=f*a[i][c]
        solution=[F(0)]*keys
        for i in range(keys-1,-1,-1):solution[i]=(a[i][-1]-sum(a[i][j]*solution[j] for j in range(i+1,keys)))/a[i][i]
        exp=[]
        for n,key in enumerate(d['nodeKey']):
            if key<0:
                c=d['nodeChain'][n];key=d['chainStart'][c] if d['chainQ'][c]>=0 else d['chainEnd'][c]
            exp.append(float(solution[key]))
        out=[float(-F(q)*dt*solution[key]) if q<0 else 0. for key,q in zip(d['grilleKey'],d['grilleQ'])]
        compare(nodes[k],exp,'raw Advect node result');compare(outlet[k],out,'raw Advect outlet content')
        max_error=max(max_error,max(abs(x-y) for x,y in zip(nodes[k]+outlet[k],exp+out)))
    return max_error


def read_advect(data,d,rid,mid):
    r=wire(data,2,rid,mid);nodes=[];outlet=[]
    for _ in range(4):nodes.append(list(r.vec('d',d['nodes'])));outlet.append(list(r.vec('d',2)))
    trailer(r);return nodes,outlet


def check_gas(data,d,rid,mid):
    r=wire(data,4,rid,mid);need(r.i32()==1 and r.f64()==d['dt'] and r.i32()==d['steps'],'one pending gas step')
    for key in ('chainQ','grilleQ','amount','portAbs'):
        n=r.i32();need(n==len(d[key]),'gas ledger shape: '+key)
        need(list(r.vec('d',n))==d[key],'gas ledger differs from FinishStep: '+key)
    trailer(r)


def check_grid(gauge,mask,vx,vz,t,vapor,mist,oxygen,cap,minimum):
    need(0<cap<=120 and math.isfinite(minimum),'field cap identity')
    active=[i for i,v in enumerate(mask) if v>0]
    need(active and all(math.isfinite(x) for a in (gauge,mask,vx,vz,t,vapor,mist) for x in a),'nonfinite final grid')
    need(all(abs(p)<=2000 for p in gauge) and all(gauge[i]+2000>=1000 for i in active),'final pressure envelope')
    speeds=[math.hypot(vx[i],vz[i]) for i in active]
    need(max(speeds)<=cap+.001,'final wind envelope')
    need(all(minimum<=t[i]<=100 and vapor[i]>=0 and mist[i]>=0 and 0<=oxygen[i]<=100 for i in active),'final scalar envelope')
    return dict(activeCells=len(active),maxGaugePa=max(map(abs,gauge)),minAbsPa=min(2000+gauge[i] for i in active),maxWindMps=max(speeds),windCapMps=cap,
                minTemperatureC=min(t[i] for i in active),maxTemperatureC=max(t[i] for i in active),minOxygen=min(oxygen[i] for i in active),maxOxygen=max(oxygen[i] for i in active),maxVapor=max(vapor[i] for i in active),maxMist=max(mist[i] for i in active))


def final_field(data,d,nodes,rid,mid):
    r=wire(data,3,rid,mid);n=r.i32();need(n==62500,'final grid shape');cap,minimum=r.f32(),r.f32()
    gauge,mask,vx,vz,t,vapor,mist=[r.vec('f',n) for _ in range(7)];oxygen=r.take(n)
    metric=check_grid(gauge,mask,vx,vz,t,vapor,mist,oxygen,cap,minimum)
    for k in range(4):need(list(r.vec('d',d['nodes']))==nodes[k],'final node differs from raw Advect')
    for key in ('nodePressure','grilleQ','chainQ'):
        need(list(r.vec('d',len(d[key])))==d[key],'final network differs from FinishStep: '+key)
    trailer(r)
    # Same fixture geometry as 0020/0024: record regional outcomes from actual
    # trajectory CSV separately, no fabricated new acceptance tolerance.
    return metric


def region_metrics(row, final):
    # Preserve the historical guard exceedance as an explicit diagnostic,
    # even for an otherwise accepted bounded one-cycle transport trial.
    v = {k:float(row[k]) for k in ('minGaugePa','maxGaugePa','meanGaugePa','minTempC','maxTempC','maxWindMps')}
    need(all(math.isfinite(q) for q in v.values()), 'regional finite fields')
    need(0 <= v['maxWindMps'] <= final['maxWindMps'] + .001
         and v['maxWindMps'] <= final['windCapMps'] + .001, 'regional wind outside verified final field')
    v['legacyWindGuardExceeded'] = v['maxWindMps'] > 50
    return v


def marker(read,name,rid,mid):
    value=read_json(read,'result/b03b-'+name+'.json')
    need(value['schema']=='ao.b03b-'+name+'.v1' and value['runId']==rid and value['assemblyMvid'].lower()==mid,'marker identity: '+name)
    return value


def transport_configuration(l):
    mode=l['solver'];candidate=mode=='RhsOnly';weighted=l.get('b03bWeightedJacobi',False)
    need(type(weighted) is bool and mode in REFERENCE and l.get('b03bTransport') is True and l.get('b03bLive') is True
         and l.get('jacobiSweeps',0)==(23 if weighted else 0) and l.get('dynamicPortFault','None')=='None'
         and (not weighted or (candidate and l.get('dynamicPortCoarse') is True)), 'transport dispatch')
    return (23 if weighted else 24), weighted, (WEIGHTED_REFERENCE if weighted else REFERENCE[mode])


def inspect_run(read,rid):
    l=read_json(read,'launcher.json');run=read_json(read,'result/run.json');mid=l['assemblyMvid'].lower();mode=l['solver'];candidate=mode=='RhsOnly'
    sweeps,weighted,reference=transport_configuration(l)
    need(l['schema']=='ao.regression-launch.v1' and l['operation']=='run' and l['fixture']=='C' and l['scenario']=='Default' and l['profile']=='Off' and l['measure']==1 and l['warmup']==0 and l['gameVersion']=='1.7.5028 rev893' and l['baseSaveSha256'].lower()==SAVE,'matched transport request')
    need([l[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,1,1600],'transport fixture seed')
    need(not any(l.get(k) for k in ('b03bManufactured','guardedPortBlock','nativeProbe','stiffnessDivisor','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','temporalProbe','ventTransition','e4Timing','cBaseSweep')),'transport conflicting probe')
    need((l.get('dynamicPort') is True)==candidate and (l.get('b03bObserve') is True)==(not candidate) and l['matrixTrace']==(not candidate) and (not candidate or l.get('dynamicPortCoarse') is True),'transport arm flags')
    need(run['schema']=='ao.regression-window.v1' and run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==1 and run['warmupCompleted']==run['warmupTarget']==0 and run['pressureIterations']==sweeps and run['jacobiConfigured'] is weighted and run['solver']==mode and run['profile']=='Off' and run['scenario']=='Default' and run['assemblyMvid'].lower()==mid,'actual one-cycle completion')
    seed=marker(read,'live-seed',rid,mid);prep=marker(read,'live-prepared',rid,mid)
    need(seed['ambientPa']==2000 and seed['ductSeedPa']==1 and seed['lobeDifferencePa']==1600 and seed['nodeCount']==8 and seed['nodePressureAbs']==[2000]*8 and seed['nodeAmount']==[.5]*8 and seed['zeroFlowHistory'] is True and seed['unitThrottle'] is True,'transport seed marker')
    need(prep['ambientPa']==2000 and all(prep[k] is True for k in ('sameNetwork','zeroFlowHistory','unitThrottle')),'transport prepare marker')
    pressure_initialization(read,rid,mid,True)
    desc=read('fixture-base.txt').decode('utf-8-sig').strip();need(desc.split(',')[:-1]==['ao.fixture-base.v1','C','12','12','9','1','71','5','1','0','250','250'] and desc.split(',')[-1].lower()==SAVE and read('fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc and read('isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'transport fixture handshake')
    for name in ('result/b03b-live-stop.json','result/b03b-live-quarantine.json','result/b03b-transport-sync-rejection.txt'):
        try:read(name)
        except (FileNotFoundError,KeyError):pass
        else:need(False,'contradictory stop/rejection marker: '+name)
    auth=marker(read,'transport-authorized',rid,mid);data=read('result/'+('b03b-candidate.bin' if candidate else 'b03b-observation.bin'))
    need(auth['solver']==mode and auth['sweeps']==sweeps and auth.get('weightedJacobi',False) is weighted and auth['transportAuthorized'] is True and canonical(data,rid,mid,candidate,weighted)==auth['projectionSha256']==reference,'matched pre-gradient proof')
    if candidate:
        p=read_json(read,'result/dynamic-guarded-port.json');o=inspect_proof(data,p,l,rid,sweeps,allow_transport=weighted)
        need(o['qualityPassed'] and o['nonunitTransition'] and o['epoch']==7 and o.get('weightedJacobi',False) is weighted,'candidate quality/epoch gate');recorded=p['recordedFlow'];ports=p['recordedPorts']
    else:
        capture={};o=inspect_observation(data,l,read_json(read,'result/matrix-trace.json'),capture=capture)
        recorded=capture['sample']['frec'];ports=capture['sample']['prec']
    d=before_advection(read('result/b03b-transport-before.bin'),rid,mid)
    need(d['keys']==1 and d['chains']==0 and d['nodeKey']==[0]*8 and d['grilleKey']==[0,0],'actual passive C single mixing key')
    cert,fractions=check_flow(d,recorded,ports)
    nodes,outlet=read_advect(read('result/b03b-transport-advect.bin'),d,rid,mid)
    error=check_advection(d,cert,nodes,outlet)
    check_gas(read('result/b03b-transport-gas.bin'),d,rid,mid)
    final=final_field(read('result/b03b-transport-final.bin'),d,nodes,rid,mid)
    sync=marker(read,'transport-sync',rid,mid)
    need(sync['completedCycles']==1 and sync['pendingGas']==0 and sync['normalSynchronization'] is True and sync['gasAmountRef']==d['amount'] and type(sync['gasConcentrationFields']) is int and sync['gasConcentrationFields']>=0,'gas sync completion')
    rows=list(csv.DictReader(io.StringIO(read('result/trajectory.csv').decode('utf-8-sig'))))
    regions={'ductRoom':35,'A':144,'B':144,'corridor':9};need(len(rows)==8 and {(int(x['cycle']),x['region']) for x in rows}=={(c,k) for c in (0,1) for k in regions},'transport trajectory cadence')
    final_regions={}
    for x in rows:
        need(int(x['cells'])==regions[x['region']],'region size')
        if int(x['cycle'])==1:
            final_regions[x['region']]=region_metrics(x,final)
    flow=list(csv.DictReader(io.StringIO(read('result/flows.csv').decode('utf-8-sig'))))
    need(len(flow)==4 and {(int(x['cycle']),x['port']) for x in flow}=={(c,p) for c in (0,1) for p in ('inside','outside')},'transport flow cadence')
    q=[float(x['standardVolumeFlow']) for x in flow if int(x['cycle'])==1]
    compare(sorted(q),sorted(d['grilleQ']),'trajectory actual flow')
    result=dict(runId=rid,solver=mode,completedCycles=1,projectionSha256=reference,projectionMatched=True,qualityPassed=o['qualityPassed'] if candidate else None,
                actualGrilleQ=d['grilleQ'],actualChainQ=d['chainQ'],modelCellExchangeFraction=fractions,minMixingPivot=cert['minPivot'],maxRawAdvectError=error,final=final,regions=final_regions,
                gasStepConsumed=True,gasConcentrationFields=sync['gasConcentrationFields'],transportCompatible=True,productionAuthorized=False,
                legacyRegionalWindGuardExceeded=any(v['legacyWindGuardExceeded'] for v in final_regions.values()))
    if weighted:result.update(weightedJacobi=True,sweeps=23,jacobiWeight=o['jacobiWeight'],fullPressureReplayBoundaries=o['fullPressureReplayBoundaries'])
    return result


def inspect_root(root):
    root=Path(root);return inspect_run(lambda n:(root/n).read_bytes(),root.name)


def inspect_export(path,expected):
    weighted_matrix=expected.get('weightedJacobiTransport',False)
    need(type(weighted_matrix) is bool,'weighted transport matrix flag')
    matrix={('RhsOnly',True)} if weighted_matrix else {(mode,False) for mode in REFERENCE}
    with zipfile.ZipFile(path) as z:
        m=jread(z,'manifest.json');need(m['schema']=='ao.regression-export.v1' and len(m['runs'])==len(matrix),'transport export count')
        entries={}
        for run in m['runs']:
            for f in run['files']:
                n=run['runId']+'/'+f['path'];need(n not in entries,'duplicate export entry');entries[n]=dict(size=f['bytes'],sha256=f['sha256'])
        check_files(z,entries);arms=[];seen=set()
        for run in m['runs']:
            rid=run['runId'];read=lambda n:z.read(rid+'/'+n);l=read_json(read,'launcher.json');a=inspect_run(read,rid);mode=a['solver'];key=(mode,a.get('weightedJacobi',False));need(key in matrix and key not in seen,'unexpected/duplicate transport arm');seen.add(key)
            for k,e in (('assemblyMvid','assemblyMvid'),('assemblySha256','assemblySha256'),('baseSaveSha256','fixtureSha256'),('revision','revision')):
                need(str(run[k]).lower()==str(l[k]).lower()==str(expected[e]).lower(),'transport export identity '+k)
            need(run['runtimeStatus']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==1,'transport manifest completion')
            match=[x for x in expected['arms'] if (x['solver'],x.get('weightedJacobi',False))==key and x['sweeps']==(23 if key[1] else 24)];need(len(match)==1 and match[0]['runIds']==[rid] and match[0]['exitCode']==0,'transport arm binding');arms.append(a)
        need(seen==matrix,'transport arm matrix')
        if weighted_matrix:return dict(status='WEIGHTED_JACOBI_ONE_CYCLE_TRANSPORT_ONLY',arms=arms,transportCompatible=True,productionAuthorized=False,jacobiDisposition='UNIT_JACOBI_HOLD_WEIGHTED_BOUNDED_PASS')
        return dict(status='ONE_CYCLE_TRANSPORT_ONLY',arms=arms,transportCompatible=True,productionAuthorized=False,jacobiDisposition='HOLD')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',required=True);a=p.parse_args()
    try:print(json.dumps(inspect_root(a.run_root),indent=2,allow_nan=False))
    except Exception as e:print(str(e),file=sys.stderr);sys.exit(1)
