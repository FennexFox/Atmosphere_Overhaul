"""Independent boundary, epoch, exact block/coarse and terminal audit of B03b candidate.
The quality screen is reported separately. No completed-cycle or promotion claim.
"""
import argparse
import csv
import io
import json
import math
from fractions import Fraction as F
from pathlib import Path
import re
import sys
import zipfile

from inspect_b03b_baseline import need, sha, check_files, jread
from inspect_b03b_observation import Reader, SAVE, read_header, read_state, read_update, state_equal, mismatch, residual, f32
from inspect_b03b_live import read_json, validate_markers, pressure_initialization, check_normalized_initial

# All four normalized 0020 baseline headers and initial represented rows had
# these identical ordered-byte digests. Little endian wire; not build hashes.
FIXED = '35f931586db9cdc8346215638d89dfc8fe0f542b49d9db06218d6c2eee8a95d5'
INITIAL = 'f6d87a074408a82bfbb24cccddd9c6a91995306a1b01e1ff5e84f6e28d438297'
NOMINAL_FIXED = '88fe9f9ef15ad81fc67f202a823d47db77e2a98d2ef9f566a9ccdbe020bfd79e'
FIXED_KEYS = ('Y','F0','mask','roof','enc','holes','alpha','pn','bx','bz','bs')
ROW_KEYS = ('X','Z','beta','rhs')
STATE_KEYS = ROW_KEYS + ('mx','mz','ms')
ARMS = {(24,False),(24,True),(23,False),(23,True)}
QUALITY = {24:(.30,5.5,.02),23:(.95,38.,.10)}


def close(a,b): return math.isclose(float(a),float(b),rel_tol=2e-12,abs_tol=2e-12)
def numbers(v):
    need(isinstance(v,list) and all(type(x) in (int,float) and math.isfinite(x) for x in v),'nonfinite/invalid proof vector')
    return v

def same(a,b,label):
    need(len(a)==len(b) and all(close(x,y) for x,y in zip(a,b)),label)

def rounded(x): return F(f32(float(x)))
def affine(h,p):
    return [h['F0'][g]+sum(h['Y'][2*g+j]*p[c] for j,c in enumerate(h['ports'])) for g in range(2)]
def affine_ports(h,p):
    return [h['F0'][g]+sum(h['Y'][2*g+j]*p[j] for j in range(2)) for g in range(2)]
def neighbours(h,c):
    w=h['width'];return [c-1,c+1,c-w,c+w]
def row(h,s,c):
    w=h['width'];faces=[s['X'][c-1],s['X'][c],s['Z'][c-w],s['Z'][c]]
    d=0.
    for x in faces+[h['alpha'][c],s['beta'][c]]:d=f32(d+x)
    need(h['alpha'][c]>0 and s['beta'][c]>=0 and all(x>=0 for x in faces) and F(d)>sum(map(F,faces)), 'nonpositive represented row')
    return [c,d,s['rhs'][c],h['alpha'][c],h['pn'][c],s['beta'][c],*faces]

def exact_solve(B,r):
    n=len(r);need(n and all(len(x)==n for x in B) and all(B[i][j]==B[j][i] for i in range(n) for j in range(n)),'asymmetric exact block')
    A=[list(map(F,x))+[F(v)] for x,v in zip(B,r)]
    for i in range(n):
        need(A[i][i]>0,'nonpositive exact pivot')
        for j in range(i+1,n):
            v=A[j][i]/A[i][i]
            for k in range(i,n+1):A[j][k]-=v*A[i][k]
    out=[F(0)]*n
    for i in range(n-1,-1,-1):out[i]=(A[i][-1]-sum(A[i][j]*out[j] for j in range(i+1,n)))/A[i][i]
    return out

def direct_store(old,new,target):
    # Same two-binary32-ulp reference agreement contract as C. Exact
    # nonpositive stored-energy certificate below has no positive tolerance.
    need(abs(new-target)<=max(abs(old),abs(target),F(2)**-126)*F(2)**-22+F(2)**-148,'direct-reference store mismatch')

def exact_row_residual(spec,p,near,flow):
    _,d,r,a,pn,b,*faces=map(F,spec)
    return r+a*pn-d*p+sum(f*q for f,q in zip(faces,near))-flow

def matrix(h,s,cells):
    idx={c:i for i,c in enumerate(cells)};B=[[F(0) for _ in cells] for _ in cells]
    for i,c in enumerate(cells):
        rr=row(h,s,c);B[i][i]=F(rr[1])
        for j,f in zip(neighbours(h,c),rr[6:]):
            if j in idx:B[i][idx[j]]-=F(f)
    for g,c in enumerate(h['ports']):
        if c in idx:
            for j,b in enumerate(h['ports']):
                if b in idx:B[idx[c]][idx[b]]+=F(h['Y'][2*g+j])
    return B

def check_port_frame(h,s,frame,old,rows):
    cells=sorted(h['ports']);idx={c:i for i,c in enumerate(cells)}
    before=list(map(rounded,numbers(frame['before'])));after=list(map(rounded,numbers(frame['after'])))
    ns=list(map(rounded,numbers(frame['neighbours'])))
    need(len(before)==len(after)==2 and len(ns)==8 and before==list(map(rounded,old)),'port continuity')
    port=[before[idx[c]] for c in h['ports']]
    f=[F(h['F0'][g])+sum(F(h['Y'][2*g+j])*port[j] for j in range(2)) for g in range(2)]
    r=[]
    for i,c in enumerate(cells):
        near=ns[4*i:4*i+4]
        for j,v in zip(neighbours(h,c),near):
            if j in idx:need(v==before[idx[j]],'adjacent port mismatch')
        r.append(exact_row_residual(rows[i],before[i],near,f[h['ports'].index(c)]))
    B=matrix(h,s,cells);d=[a-b for a,b in zip(after,before)];target=exact_solve(B,r)
    energy=sum(d[i]*(-r[i]+sum(B[i][j]*d[j] for j in range(2))/2) for i in range(2))
    need(energy<=F(frame['energyUpper'])<=0,'uncertified port energy')
    for i in range(2):direct_store(before[i],after[i],before[i]+target[i])
    p=[after[idx[c]] for c in h['ports']];same(affine_ports(h,p),numbers(frame['flow']),'port affine flow')
    pa,q=frame['maxPa'],frame['maxQ'];need(math.isfinite(pa) and math.isfinite(q) and max(abs(float(v))*h['pa'] for v in before+after+ns)*(1-1e-12)<=pa<=2000 and max(abs(float(v))/h['fq'] for v in f+list(frame['flow']))*(1-1e-12)<=q<=.1,'frame envelope')
    return after

def check_coarse(h,s,c,groups,after):
    cells=sorted(h['ports']);ports=h['ports'];idx={v:i for i,v in enumerate(cells)}
    members={i:g for g,group in enumerate(groups) for i in group};n=len(groups)
    records={};values={};near={}
    for a in c['rows']:
        need(len(a)==17 and type(a[0]) is int and a[0] in members and a[0] not in records and a[1]==members[a[0]],'coarse membership')
        i=a[0];need(a[2:11]==row(h,s,i)[1:],'stale coarse row');records[i]=a
        values[i]=tuple(map(rounded,a[11:13]));near[i]=list(map(rounded,a[13:17]))
    need(set(records)==set(members),'coarse row coverage')
    pp=[after[idx[i]] for i in ports];ff=[F(h['F0'][g])+sum(F(h['Y'][2*g+j])*pp[j] for j in range(2)) for g in range(2)]
    order=list(members);B=matrix(h,s,order);r=[]
    for i in order:
        old,new=values[i]
        if i in idx:need(old==after[idx[i]],'coarse pre-port mismatch')
        for j,v in zip(neighbours(h,i),near[i]):
            if j in values:need(v==values[j][0],'coarse neighbour mismatch')
            if j in idx:need(v==after[idx[j]],'coarse neighbour port mismatch')
        r.append(exact_row_residual(row(h,s,i),old,near[i],ff[ports.index(i)] if i in ports else F(0)))
    C=[[F(0) for _ in groups] for _ in groups];pr=[F(0) for _ in groups]
    for a,i in enumerate(order):
        pr[members[i]]+=r[a]
        for b,j in enumerate(order):C[members[i]][members[j]]+=B[a][b]
    shift=exact_solve(C,pr);actual=list(map(F,numbers(c['shift'])));need(len(actual)==n,'coarse shift count')
    delta=[values[i][1]-values[i][0] for i in order]
    energy=sum(delta[a]*(-r[a]+sum(B[a][b]*delta[b] for b in range(len(order)))/2) for a in range(len(order)))
    need(energy<=F(c['energyUpper'])<=0,'uncertified coarse energy')
    for i in order:
        old,new=values[i];direct_store(old,new,old+shift[members[i]])
        direct_store(old,new,old+actual[members[i]])
    post=[values[i][1] if i in values else after[idx[i]] for i in cells]
    need(list(map(rounded,c['ports']))==[post[idx[i]] for i in ports],'coarse post-port mismatch')
    same(affine_ports(h,[post[idx[i]] for i in ports]),numbers(c['flow']),'coarse affine flow')
    need(all(abs(v)/h['fq']<=.1 for v in c['flow']), 'coarse flow envelope')
    return post,values

def guard_field(h,p,flow):
    need(all(math.isfinite(v) and abs(v*h['pa'])<=2000 and (h['mask'][i]<=0 or h['ambient']+v*h['pa']>=1000) for i,v in enumerate(p)),'candidate pressure guard')
    need(all(math.isfinite(v) and abs(v)/h['fq']<=.1 for v in flow),'candidate flow guard')
    same(affine(h,p),flow,'full pressure affine mismatch')

def scaled_residual(h,s,p,flow):
    by=dict(zip(h['ports'],flow));ss=0.;mx=0.;count=0;w=h['width']
    for z in range(1,h['height']-1):
        for x in range(1,w-1):
            c=z*w+x
            if h['mask'][c]<=0:continue
            a=row(h,s,c);v=a[2]+a[3]*a[4]-a[1]*p[c]-by.get(c,0.)
            for j,f in zip(neighbours(h,c),a[6:]):v+=f*p[j]
            v=abs(v/a[1])*h['pa'];ss+=v*v;mx=max(mx,v);count+=1
    need(count>0,'no active rows');return [count,math.sqrt(ss/count),mx]

def read_event(r,h,s,sweep,terminal):
    pos=r.f.tell();need(r.u8()==2 and r.i32()==sweep and r.flag()==terminal,'candidate update order')
    p=r.vec('f',h['n']);r.f.seek(pos)
    updated,metric=read_update(r,h,s,{'p':p},sweep,terminal)
    need(metric['representationMismatchBefore']==metric['representationMismatchAfter']==0,'choke representation mismatch')
    return p,updated,metric

def verify_update_json(j,s,t,m):
    need(j['completedSweeps']==m['sweep'] and j['terminalProbe'] is m['terminal'] and j['reset'] is m['reset'] and f32(j['reportedChange'])==m['reportedChange'] and j['oldCandidateStamp']==s['stamp'] and j['newCandidateStamp']==t['stamp'],'update JSON/binary metadata')
    for key,wire in zip(('X','Z','beta','rhs','multiplierX','multiplierZ','multiplierSky'),STATE_KEYS):
        need(j[key]==[[i,a,b] for i,(a,b) in enumerate(zip(s[wire],t[wire])) if a!=b],'update JSON/binary differences: '+key)

def quality(sweeps,rr,probe):
    lim=QUALITY[sweeps];return rr['rmsPa']<=lim[0] and rr['maxPa']<=lim[1] and probe['reportedChange']<=lim[2]

def nominal_request(launch,sweeps):
    nominal=launch.get('lobePressureDifferencePa')==200
    if nominal:
        need(launch.get('dynamicPort') is True and launch.get('dynamicPortCoarse') is True
             and launch.get('b03bLive') is True and launch.get('ductPressurePa')==1
             and not launch.get('b03bTransport') and launch.get('dynamicPortFault','None')=='None'
             and (sweeps,launch.get('b03bWeightedJacobi',False)) in ((24,False),(23,True)), 'nominal request scope')
    return nominal

def check_nominal_event(m):
    need(m['reportedChange']==m['multiplierDrift']==0 and not any(m['changed'].values()), 'nominal operator changed')

def check_nominal_reference(proof,final,exact):
    need(proof.get('nominalReferencePressureSha256')==sha(final.tobytes())
         and proof.get('nominalReferenceFlowSha256')==sha(exact.tobytes()), 'nominal fixed reference mismatch')

def inspect_proof(data,proof,launch,rid,sweeps,*,replay_unit_jacobi=False,allow_transport=False):
    from inspect_b03b_weighted import Replay, WEIGHT, weight_identity
    r=Reader(data);h=read_header(r,candidate=True);n=h['n'];coarse=launch['dynamicPortCoarse']
    need(h['runId']==rid and h['mvid'].lower()==launch['assemblyMvid'].lower() and h['sweeps']==sweeps and h['resetVersion']==2 and h['width']==h['height']==250,'candidate wire identity')
    nominal=nominal_request(launch,sweeps);need(not nominal or not allow_transport,'nominal transport forbidden')
    ambient=90883.6484375 if nominal else 2000.
    need((h['h'],h['dt'],h['toPa'],h['k'],h['ambient'],h['discharge'],h['pa'],h['fq'],h['ports'])==(1.,f32(.2),12.000000953674316,f32(.4),ambient,f32(.42),12.,.101325,[2578,2585]),'matched baseline scales/ports')
    keys=tuple(k for k in FIXED_KEYS if not nominal or k!='pn')
    need(sha(b''.join(h[k] if isinstance(h[k],bytes) else h[k].tobytes() for k in keys))==(NOMINAL_FIXED if nominal else FIXED),'matched baseline fixed rows/response')
    weighted=weight_identity(h,proof,launch,sweeps,allow_transport=allow_transport)
    need(not replay_unit_jacobi or (sweeps==23 and not weighted),'unit Jacobi replay control only')
    groups_count=r.i32();need(groups_count==(1 if coarse else 0),'matched coarse support count')
    groups=[list(r.ints(4096)) for _ in range(groups_count)]
    if coarse:need(set(groups[0])=={z*250+x for z in range(8,13) for x in range(74,81)} and len(groups[0])==35,'matched coarse support membership')
    s=read_state(r,n);p=r.vec('f',n);flow=r.vec('d',2)
    initial_digest=sha(b''.join(s[k].tobytes() for k in STATE_KEYS))
    need(not s['faces'] and not s['holes'] and not s['any'] and s['stamp']==-2147483648,'matched initial cache state')
    if nominal:
        need(all(s[k].tobytes()==h[b].tobytes() for k,b in (('X','bx'),('Z','bz'),('beta','bs')))
             and all(v==1. for k in ('mx','mz','ms') for v in s[k]) and all(math.isfinite(v) for v in s['rhs']), 'nominal initial coefficients')
    else:need(initial_digest==INITIAL,'matched initial coefficient/cache state')
    check_normalized_initial(h,p,nominal=nominal);guard_field(h,p,flow);need(mismatch(h,s)==0,'initial representation')
    if nominal:initial_digest=sha(bytes.fromhex(initial_digest)+h['pn'].tobytes()+p.tobytes()+flow.tobytes())
    need(proof['schema']=='ao.dynamic-guarded-port.v1' and proof['status']=='accepted' and proof['runId']==rid and proof['assemblyMvid'].lower()==h['mvid'].lower() and proof['sweeps']==sweeps and proof['coarseRequested'] is coarse and proof['pressureLimitPa']==2000 and proof['flowLimitQ']==.1 and proof['recorded'] is True,'candidate JSON identity')
    need(proof['ports']==h['ports'] and proof['Y']==[list(h['Y'][:2]),list(h['Y'][2:])] and proof['F0']==list(h['F0']) and proof['paPerUnit']==h['pa'] and proof['fPerQ']==h['fq'],'candidate JSON response')
    ends=[4,8,12,16,20,sweeps-1,sweeps];windows=proof['windows'];updates=proof['updates'];need(len(windows)==7 and len(updates)==6,'candidate window count')
    epoch=1;done=0;transitions=[];corrections=[];ports=sorted(h['ports']);probe=None
    for w,end in zip(windows,ends):
        need((w['first'],w['last'],w['epoch'])==(done+1,end,epoch),'stale/wrong coefficient epoch')
        rows=[row(h,s,c) for c in ports];need(w['rows']==rows,'stale port block rows')
        same(w['initialResidual'],scaled_residual(h,s,p,flow),'window initial residual mismatch')
        post=[p[c] for c in ports];frames=w['frames'];need(len(frames)==end-done,'sweep budget');last_values={}
        replay=Replay(h,s,p,WEIGHT if weighted else 1.) if weighted or replay_unit_jacobi else None
        for sweep,frame in zip(range(done+1,end+1),frames):
            post=check_port_frame(h,s,frame,post,rows)
            if replay is not None:
                replay.smooth();guard_field(h,replay.p,affine(h,replay.p))
                replay.port(frame);guard_field(h,replay.p,affine(h,replay.p))
            do_coarse=coarse and sweep in (8,16,sweeps);need(('coarse' in frame)==do_coarse,'coarse schedule')
            if do_coarse:
                post,last_values=check_coarse(h,s,frame['coarse'],groups,post);corrections.append(sweep)
                if replay is not None:
                    replay.coarse(frame['coarse']);guard_field(h,replay.p,affine(h,replay.p))
        # The pressure at the update boundary is the preceding window's final
        # state. The final event is a diagnostic probe, not a seventh epoch.
        q,t,m=read_event(r,h,s,end,end==sweeps);f=affine(h,q);guard_field(h,q,f)
        if nominal:check_nominal_event(m)
        if replay is not None:replay.boundary(q)
        need([F(q[c]) for c in ports]==post,'boundary pressure/port frame mismatch')
        need(all(F(q[c])==pair[1] for c,pair in last_values.items()),'boundary/coarse store mismatch')
        same(w['finalResidual'],scaled_residual(h,s,q,f),'window final residual mismatch')
        if end==sweeps:
            verify_update_json(proof['terminalProbe'],s,t,m);probe=m
            hypothetical=residual(h,t,q,f)
            restored=read_state(r,n);need(state_equal(s,restored),'terminal coefficient restoration')
            final=r.vec('f',n);exact=r.vec('d',2);working=r.vec('d',2);recorded=r.flag();frec=r.vec('d',2);prec=r.vec('d',2)
            need(final.tobytes()==q.tobytes() and recorded and exact==working==frec and list(prec)==[final[c] for c in h['ports']],'final pressure/Record mismatch')
            same(exact,f,'final affine flow');need(proof['recordedFlow']==list(frec) and proof['recordedPorts']==list(prec) and proof['epoch']==epoch,'final JSON epoch/Record')
            need(r.u8()==255 and r.f.read()==b'','candidate trailer');rr=residual(h,s,final,exact)
        else:
            verify_update_json(updates[len(transitions)],s,t,m)
            changed=any(s[k]!=t[k] for k in ROW_KEYS);m['beforeEpoch']=epoch;epoch+=int(changed);m['afterEpoch']=epoch
            transitions.append(m);s=t;p=q;flow=f
        done=end
    need(proof['nativeEvaluations']==7+(3 if sweeps==24 else 2)*sweeps+len(corrections),'native affine evaluation count')
    result=dict(runId=rid,sweeps=sweeps,coarse=coarse,epoch=epoch,updates=transitions,coarseCorrections=corrections,finalResidual=rr,terminalProbe=probe,terminalHypotheticalResidual=hypothetical,qualityPassed=quality(sweeps,rr,probe),nonunitTransition=any(any(m['changed'][k] for k in ('mx','mz','ms')) for m in transitions),rhsTransition=any(m['changed']['rhs'] for m in transitions),transportAuthorized=False)
    if weighted:result.update(weightedJacobi=True,jacobiWeight=WEIGHT,fullPressureReplayBoundaries=7)
    if nominal:
        need(epoch==1 and not result['nonunitTransition'] and not result['rhsTransition'],'nominal epoch')
        check_nominal_reference(proof,final,exact)
        result.update(nominalNoOp=True,ambientPa=ambient,initialSha256=initial_digest,fixedReferenceBitwise=True,
                      fixedReferencePressureSha256=proof['nominalReferencePressureSha256'],fixedReferenceFlowSha256=proof['nominalReferenceFlowSha256'])
    else:need(not any(k.startswith('nominalReference') for k in proof),'unexpected nominal reference')
    return result

def inspect_candidate_run(read,rid):
    l=read_json(read,'launcher.json');run=read_json(read,'result/run.json');mid=l['assemblyMvid'].lower();sweeps=run['pressureIterations']
    need(l.get('dynamicPortFault','None')=='None' and l.get('dynamicPort') is True and type(l.get('dynamicPortCoarse')) is bool and l.get('b03bLive') is True and l['solver']=='RhsOnly' and l['matrixTrace'] is False and l.get('jacobiSweeps',0)==(23 if sweeps==23 else 0) and sweeps in (23,24),'candidate dispatch request')
    need(not any(l.get(k) for k in ('b03bObserve','b03bManufactured','guardedPortBlock','nativeProbe','stiffnessDivisor','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','temporalProbe','ventTransition','e4Timing','cBaseSweep')),'conflicting candidate probe')
    need(l['schema']=='ao.regression-launch.v1' and l['operation']=='run' and l['fixture']=='C' and l['scenario']=='Default' and l['profile']=='Off' and l['measure']==1 and l['warmup']==0 and l['gameVersion']=='1.7.5028 rev893' and l['baseSaveSha256'].lower()==SAVE and re.fullmatch(r'[0-9a-f]{64}',l['assemblySha256'].lower()),'matched candidate request')
    nominal=nominal_request(l,sweeps)
    need([l[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,1,200 if nominal else 1600],'candidate seed request')
    need(run['schema']=='ao.regression-window.v1' and run['status']=='aborted' and run['reason']=='simulation_failed' and run['measurementCompleted']==0 and run['measurementTarget']==1 and run['warmupCompleted']==run['warmupTarget']==0 and run['solver']=='RhsOnly' and run['profile']=='Off' and run['scenario']=='Default' and run['jacobiConfigured']==(sweeps==23) and run['assemblyMvid'].lower()==mid,'candidate zero-cycle stop')
    q=read_json(read,'result/b03b-live-quarantine.json')
    if q.get('expectedStop') is False:
        reason=read('result/b03b-live-rejection.txt').decode('utf-8-sig').splitlines()[0];raise ValueError('Native candidate rejected: '+reason)
    validate_markers(read,rid,mid,sweeps,candidate=True,nominal=nominal);pressure_initialization(read,rid,mid,True)
    desc=read('fixture-base.txt').decode('utf-8-sig').strip();need(desc.split(',')[:-1]==['ao.fixture-base.v1','C','12','12','9','1','71','5','1','0','250','250'] and desc.split(',')[-1].lower()==SAVE and read('fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc and read('isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'candidate handshake')
    for file,count in (('trajectory.csv',4),('flows.csv',2)):
        rows=list(csv.DictReader(io.StringIO(read('result/'+file).decode('utf-8-sig'))));need(len(rows)==count and all(int(x['cycle'])==0 for x in rows),'unexpected completed transport row')
    proof=read_json(read,'result/dynamic-guarded-port.json')
    return inspect_proof(read('result/b03b-candidate.bin'),proof,l,rid,sweeps)

def inspect_candidate_root(root):
    root=Path(root);return inspect_candidate_run(lambda n:(root/n).read_bytes(),root.name)

def inspect_candidate_export(path,expected):
    from inspect_b03b_weighted import canonical_control
    weighted_matrix=expected.get('weightedJacobiProjection',False)
    nominal_matrix=expected.get('nominalNoOp',False)
    need(not (nominal_matrix and weighted_matrix),'conflicting candidate matrices')
    matrix={(24,True,False),(23,True,True)} if nominal_matrix else ({(s,c,False) for s,c in ARMS} | ({(23,c,True) for c in (False,True)} if weighted_matrix else set()))
    with zipfile.ZipFile(path) as z:
        m=jread(z,'manifest.json');need(m['schema']=='ao.regression-export.v1' and len(m['runs'])==len(matrix),'candidate export count');entries={}
        for run in m['runs']:
            rid=run['runId']
            for f in run['files']:
                n=rid+'/'+f['path'];need(n not in entries,'duplicate archive entry');entries[n]=dict(size=f['bytes'],sha256=f['sha256'])
        check_files(z,entries);arms=[];seen=set()
        for run in m['runs']:
            rid=run['runId'];read=lambda n:z.read(rid+'/'+n);l=read_json(read,'launcher.json');a=inspect_candidate_run(read,rid);key=(a['sweeps'],a['coarse'],a.get('weightedJacobi',False));need(key in matrix and key not in seen,'duplicate/unexpected candidate arm');seen.add(key)
            need(a.get('nominalNoOp',False)==nominal_matrix,'nominal matrix arm mismatch')
            if weighted_matrix and not key[2]:
                a['controlProjectionSha256']=canonical_control(read('result/b03b-candidate.bin'),rid,l['assemblyMvid'],key[:2])
            for k,e in (('assemblyMvid','assemblyMvid'),('assemblySha256','assemblySha256'),('baseSaveSha256','fixtureSha256'),('revision','revision')):
                need(str(run[k]).lower()==str(l[k]).lower()==str(expected[e]).lower(),'candidate export identity '+k)
            need(run['runtimeStatus']=='aborted' and run['reason']=='simulation_failed' and run['measurementCompleted']==0 and run['measurementTarget']==1,'candidate manifest stop')
            match=[x for x in expected['arms'] if (x['sweeps'],x['coarse'],x.get('weightedJacobi',False))==key];need(len(match)==1 and match[0]['runIds']==[rid] and match[0]['exitCode']==0,'candidate arm binding');arms.append(a)
        need(seen==matrix,'candidate arm matrix')
        if nominal_matrix:
            need(len({a['initialSha256'] for a in arms})==1,'nominal arm initial mismatch')
            return dict(status='NOMINAL_NO_OP_PROJECTIONS_ONLY',arms=arms,fixedReferenceBitwise=True,
                        qualityPassed=all(a['qualityPassed'] for a in arms),nonunitCoverage=False,transportAuthorized=False)
        if weighted_matrix:
            weighted=[a for a in arms if a.get('weightedJacobi')]
            return dict(status='WEIGHTED_JACOBI_PROJECTIONS_ONLY',arms=arms,controlReproduced=4,
                        qualityPassed=all(a['qualityPassed'] for a in weighted) and all(a['qualityPassed'] for a in arms if a['sweeps']==24),
                        nonunitCoverage=all(a['nonunitTransition'] for a in weighted),transportAuthorized=False)
        coverage=all(any(a['sweeps']==s and a['nonunitTransition'] for a in arms) for s in (23,24))
        return dict(status='CANDIDATE_PROJECTIONS_ONLY',arms=arms,qualityPassed=all(a['qualityPassed'] for a in arms),nonunitCoverage=coverage,transportAuthorized=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',required=True);a=p.parse_args()
    try:print(json.dumps(inspect_candidate_root(a.run_root),indent=2,allow_nan=False))
    except (ValueError,KeyError,OSError,TypeError,OverflowError) as ex:print(str(ex),file=sys.stderr);raise SystemExit(1)
