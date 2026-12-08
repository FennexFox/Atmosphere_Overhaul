"""Audit nominal guarded-port proof (not full-map smoothing or transport proof).

Reconstruct the exact represented port operator and residual independently.
Abort evidence is a successful fault-path test, never a successful solve.
"""
import argparse
import csv
import json
import math
import re
from fractions import Fraction as F
from pathlib import Path

from audit_roundoff_history import f32
from audit_sor_arithmetic import add, round32

MAX_PA, MAX_Q = 2000, 200
R14_PA, R14_Q = 16, 32
R14_SAVE = '989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd'
R14_TARGET = {1: .0445005, 128: 5.696066}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    need(type(x) in (int, float) and math.isfinite(x), 'nonfinite or invalid number')
    return F(x)


def vec(v, n, convert=number):
    need(isinstance(v, list) and len(v) == n, 'vector shape')
    return [convert(x) for x in v]


def read(path):
    need(path.stat().st_size <= 4*1024*1024, 'proof file cap')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bound(value, lower, upper, label):
    v = number(value)
    need(lower <= v <= upper, label)


def close(a, b):
    return math.isclose(float(a), float(b), rel_tol=2e-12, abs_tol=2e-12)


def exact_solve(matrix, rhs):
    # Symmetric positive pivots give an exact LDL/Schur-complement certificate.
    # Fractions keep the reference independent of the native Cholesky.
    n=len(rhs); a=[list(row)+[v] for row,v in zip(matrix,rhs)]
    for i in range(n):
        need(a[i][i]>0, 'non-SPD block')
        for j in range(i+1,n):
            ratio=a[j][i]/a[i][i]
            for k in range(i,n+1): a[j][k]-=ratio*a[i][k]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):
        x[i]=(a[i][-1]-sum(a[i][j]*x[j] for j in range(i+1,n)))/a[i][i]
    return x


def verify_coarse(coarse, ports, cells, Y, F0, w, h, after, row_spec, previous_basis):
    # Reconstruct Z^T B Z and Z^T r from native rows and actual stores;
    # do not trust the candidate's rounded projected matrix or energy sum.
    rows=coarse['rows']; shifts=coarse['shift']; n=len(shifts)
    need(0<n<=16 and 0<len(rows)<=4096, 'coarse dimensions')
    slots={c:i for i,c in enumerate(cells)}
    group={}; values={}; coefficients={}; neighbours={}
    for row in rows:
        need(len(row)==17, 'coarse row shape')
        c,g=row[:2]
        need(type(c) is int and type(g) is int and 0<c%w<w-1 and 0<c//w<h-1 and c not in group and 0<=g<n,'coarse membership')
        diag,rhs,alpha,pn,beta,*faces=map(f32,row[2:11])
        need(alpha>0 and beta>=0 and all(f>=0 for f in faces) and add(*faces,alpha,beta)==diag and diag>sum(faces),'coarse row operator')
        if c in slots:
            need(list(map(f32,row[2:11]))==list(map(f32,row_spec[slots[c]][1:])), 'coarse port coefficient mismatch')
        old,new=map(f32,row[11:13]); near=list(map(f32,row[13:17]))
        group[c]=g; values[c]=(old,new); coefficients[c]=(diag,rhs,alpha,pn,beta,tuple(faces));neighbours[c]=near
    need(set(group.values())==set(range(n)), 'empty coarse group')
    basis=tuple(sorted((c,group[c],coefficients[c]) for c in group))
    need(previous_basis is None or basis==previous_basis,'coarse basis changed')
    mat=[[F(0) for _ in range(n)] for _ in range(n)]; r=[F(0)]*n; residual={}
    pp=[after[slots[c]] for c in ports]
    ff=[F0[i]+sum(y*x for y,x in zip(Y[i],pp)) for i in range(len(ports))]
    def adjacent(c):return [c-1,c+1,c-w,c+w]
    for c,g in group.items():
        diag,rhs,alpha,pn,beta,faces=coefficients[c]; old,new=values[c]
        if c in slots:need(old==after[slots[c]],'coarse pre-port mismatch')
        mat[g][g]+=diag;v=rhs+alpha*pn-diag*old
        for j,f,p in zip(adjacent(c),faces,neighbours[c]):
            if j in group:
                need(values[j][0]==p,'coarse neighbour pressure mismatch')
                mat[g][group[j]]-=f
            if j in slots:need(p==after[slots[j]],'coarse neighbour port mismatch')
            v+=f*p
        v-=sum(ff[i] for i,k in enumerate(ports) if k==c)
        r[g]+=v;residual[c]=v
    for i,c in enumerate(ports):
        if c in group:
            for j,d in enumerate(ports):
                if d in group:mat[group[c]][group[d]]+=Y[i][j]
    need(all(mat[i][j]==mat[j][i] for i in range(n) for j in range(n)), 'asymmetric coarse matrix')
    exact=exact_solve(mat,r); delta={c:new-old for c,(old,new) in values.items()}
    energy=F(0)
    for c,g in group.items():
        old,new=values[c];d=delta[c];diag,_,_,_,_,faces=coefficients[c]
        actual=number(shifts[g]);target=old+exact[g]
        scale=max(abs(old),abs(target),F(2)**-126)
        need(abs(new-target)<=scale*F(2)**-22+F(2)**-148,'coarse direct-reference mismatch')
        need(new==round32(old+actual) or abs(new-(old+actual))<=scale*F(2)**-23,'coarse stored shift mismatch')
        bd=diag*d-sum(f*delta.get(j,F(0)) for j,f in zip(adjacent(c),faces))
        for i,k in enumerate(ports):
            if k==c:bd+=sum(y*delta.get(j,F(0)) for y,j in zip(Y[i],ports))
        energy+=d*(-residual[c]+bd/2)
    need(energy<=number(coarse['energyUpper'])<=0,'uncertified actual coarse energy')
    post=[values[c][1] if c in group else after[slots[c]] for c in cells]
    need(vec(coarse['ports'],len(ports),f32)==[post[slots[c]] for c in ports],'coarse final port mismatch')
    return post,basis,energy,values,neighbours


def verify_frames(proof, sweeps, r14=False, *, rejected_scratch=False):
    # Offline audit only; the normal completion inspector never enables this.
    need(not rejected_scratch or r14, 'rejected scratch requires R14')
    count=4 if r14 else 2
    integrated=proof.get('coarseCandidate')=='native-component-rounded-galerkin-v1'
    need(not integrated or r14, 'coarse candidate scope')
    max_pa_limit,max_q_limit=(R14_PA,R14_Q) if r14 else (MAX_PA,MAX_Q)
    w, h = proof['width'], proof['height']
    need(type(w) is int and type(h) is int and w >= 3 and h >= 3 and w*h <= 262144, 'map size')
    ports, cells = proof['ports'], proof['cells']
    need(len(ports) == count and all(type(c) is int and 0 < c%w < w-1 and 0 < c//w < h-1 for c in ports), 'nominal port identity')
    need(cells == sorted(set(ports)), 'unique port-cell grouping')
    n = len(cells); slot = {c:i for i,c in enumerate(cells)}
    Y = [vec(row, count) for row in proof['Y']]
    need(len(Y)==count and all(Y[i][i]>=0 and all(Y[i][j]==Y[j][i]<=0 for j in range(count) if i!=j) for i in range(count)), 'passive symmetric response')
    if not r14: need(all(sum(row)>=0 for row in Y), 'response not certified PSD')
    F0 = vec(proof['F0'], count)
    need(F0 == [0]*count, 'nonpassive source')
    pa, fq = number(proof['paPerUnit']), number(proof['fPerQ'])
    need(pa > 0 and fq > 0, 'scales')
    rows = proof['rows']; need(len(rows) == n, 'port row count')
    B = [[F(0) for _ in cells] for _ in cells]
    def neighbours(c): return [c-1,c+1,c-w,c+w]
    for i, row in enumerate(rows):
        need(len(row) == 10 and row[0] == cells[i], 'port row shape/order')
        diag, rhs, alpha, pn, beta, *faces = map(f32, row[1:])
        need(alpha > 0 and beta >= 0 and all(x >= 0 for x in faces) and diag > sum(faces), 'native row positivity')
        need(add(*faces, alpha, beta) == diag, 'native rounded diagonal mismatch')
        if r14:
            need(diag-sum(faces)+sum(sum(Y[g]) for g,c in enumerate(ports) if c==cells[i])>0, 'combined operator not certified SPD')
        B[i][i] += diag
        for c, face in zip(neighbours(cells[i]), faces):
            if c in slot: B[i][slot[c]] -= face
    for g in range(count):
        for k in range(count): B[slot[ports[g]]][slot[ports[k]]] += Y[g][k]
    need(all(B[i][j] == B[j][i] for i in range(n) for j in range(n)), 'asymmetric block')
    exact_solve(B,[F(0)]*n)
    def flow(p): return [F0[g]+sum(Y[g][k]*p[slot[ports[k]]] for k in range(count)) for g in range(count)]
    def flow_check(p, f):
        f = vec(f,count); exact = flow(p)
        need(all(close(x,y) for x,y in zip(f,exact)), 'affine flow mismatch')
        return max(abs(v)/fq for v in f)
    p = vec(proof['initialPortPressure'],n,f32)
    bound(proof['initialMaxPa'], float(max(abs(v)*pa for v in p))*(1-1e-12), max_pa_limit, 'initial pressure envelope')
    bound(proof['initialMaxQ'], float(flow_check(p,proof['initialFlow']))*(1-1e-12), max_q_limit, 'initial flow envelope')
    frames = proof['frames']; need(len(frames)==sweeps, 'sweep count')
    descents = 0; stores = 0; rounded_reference_matches = 0; max_pa = proof['initialMaxPa']; max_q=proof['initialMaxQ']
    basis=None; coarse_count=0; coarse_descents=0; last_flow=None; final_coarse_values={}
    for k, frame in enumerate(frames,1):
        need(frame['sweep'] == k, 'sweep ordering')
        before=vec(frame['before'],n,f32); after=vec(frame['after'],n,f32)
        ns=vec(frame['neighbours'],n*4,f32)
        need(before==p, 'port changed during nonport smoothing')
        r=[]; f=flow(before)
        for i,row in enumerate(rows):
            diag,rhs,alpha,pn,beta,*faces=map(f32,row[1:])
            near=ns[4*i:4*i+4]
            for c,v in zip(neighbours(cells[i]),near):
                if c in slot: need(v==before[slot[c]], 'adjacent port pressure mismatch')
            r.append(rhs+alpha*pn-diag*before[i]+sum(a*b for a,b in zip(faces,near))-sum(f[g] for g in range(count) if slot[ports[g]]==i))
        d=[q-p0 for q,p0 in zip(after,before)]
        change=sum(d[i]*(-r[i]+sum(B[i][j]*d[j] for j in range(n))/2) for i in range(n))
        upper=number(frame['energyUpper'])
        need(change<=upper<=0, 'uncertified actual float32 block energy')
        if change<0: descents+=1
        # Exact direct target; count exact binary32 agreement, and independently
        # enforce an absolute residual bound at the local rounding scale.
        delta=exact_solve(B,r)
        for i in range(n):
            ideal=before[i]+delta[i]; exact_store=round32(ideal)
            rounded_reference_matches += after[i]==exact_store
            # 2 float32 ulps at the scale of the original/target (including
            # cancellation). This is a reference agreement test, not the energy gate.
            scale=max(abs(before[i]),abs(ideal),F(2)**-126)
            need(abs(after[i]-ideal)<=scale*F(2)**-22+F(2)**-148, 'port block direct-reference mismatch')
            stores+=1
        bound(frame['maxPa'], float(max(abs(v)*pa for v in before+after+ns))*(1-1e-12), max_pa_limit, 'reported pressure envelope')
        bound(frame['maxQ'], float(max(flow_check(after,frame['flow']),max(abs(v)/fq for v in f)))*(1-1e-12),max_q_limit,'reported flow envelope')
        expected_coarse=integrated and (k%8==0 or k==sweeps)
        need(('coarse' in frame)==expected_coarse,'coarse cadence mismatch')
        p=after; last_flow=frame['flow']
        if expected_coarse:
            c=frame['coarse']
            p,basis,energy,values,near=verify_coarse(c,ports,cells,Y,F0,w,h,after,rows,basis)
            coarse_count+=1;coarse_descents+=energy<0
            bound(frame['maxQ'],float(flow_check(p,c['flow']))*(1-1e-12),max_q_limit,'coarse flow envelope')
            observed=[x for pair in values.values() for x in pair]+[x for vals in near.values() for x in vals]
            bound(frame['maxPa'],float(max(abs(x)*pa for x in observed))*(1-1e-12),max_pa_limit,'coarse pressure envelope')
            last_flow=c['flow'];final_coarse_values=values
        max_pa=max(max_pa,frame['maxPa']);max_q=max(max_q,frame['maxQ'])
    need(descents>0, 'nominal seeded solve has no measured port descent')
    port_key, flow_key = ('finalScratchPorts','finalScratchFlow') if rejected_scratch else ('recordedPorts','recordedFlow')
    need(vec(proof[port_key],count,f32)==[p[slot[c]] for c in ports], 'final port pressure mismatch')
    need(proof[flow_key]==last_flow, 'final flow differs from final working flow')
    out=dict(sweeps=sweeps, portStores=stores, exactRoundedReferenceMatches=rounded_reference_matches, descents=descents, maxPa=max_pa,maxQ=max_q)
    if r14:
        divisor=proof['stiffnessDivisor'];need(type(divisor) is int and divisor in R14_TARGET,'historical stiffness divisor')
        stiffness=max(Y[g][g]/f32(rows[slot[ports[g]]][1]) for g in range(count))
        target=R14_TARGET[divisor];need(abs(float(stiffness)-target)<=.01*target,'historical stiffness mismatch')
        if not rejected_scratch:
            need(proof['pressureLimitPa']==R14_PA and proof['flowLimitQ']==R14_Q,'R14 cap identity')
        final_q=max(abs(v)/fq for v in vec(proof[flow_key],count))
        bound(proof['finalMaxPa'],float(max(abs(v)*pa for v in p))*(1-1e-12),R14_PA if rejected_scratch or integrated else 5,'R14 final pressure envelope')
        regional_pa=proof['finalMaxPa']
        if integrated:
            need(coarse_count==3,'R14 integrated coarse count')
            rc=proof['regionCells']; rp=vec(proof['regionPressure'],len(rc),f32)
            need(0<len(rc)<=4096 and rc==sorted(set(rc)) and all(type(c) is int and 0<=c<w*h for c in rc),'R14 regional membership')
            for c,v in zip(rc,rp):
                if c in final_coarse_values:need(v==final_coarse_values[c][1],'R14 regional/coarse pressure mismatch')
                if c in slot:need(v==p[slot[c]],'R14 regional/port pressure mismatch')
            regional_pa=float(max(abs(v)*pa for v in rp))
            need(close(proof['finalRegionalMaxPa'],regional_pa) and regional_pa<=proof['finalMaxPa']+2e-12,'R14 regional pressure mismatch')
            if not rejected_scratch:need(regional_pa<=5,'R14 final regional pressure envelope')
            out.update(coarseCorrections=coarse_count,coarseDescents=coarse_descents,finalRegionalMaxPa=regional_pa,regionCellCount=len(rc))
        if not rejected_scratch:
            need(final_q<=F('0.05'),'R14 final flow envelope')
        initial,final=(vec(proof[k],3) for k in ('initialResidual','finalResidual'))
        need(initial[0]==final[0] and initial[0].denominator==1 and 0<initial[0]<=w*h and 0<=initial[1]<=initial[2] and 0<=final[1]<=final[2], 'R14 full-row residual')
        if rejected_scratch:
            need(close(proof['stiffness'],stiffness) and close(proof['finalMaxQ'],final_q), 'rejected scratch metric mismatch')
            need(number(proof['finalMaxPa'])<=number(frames[-1]['maxPa']), 'rejected scratch pressure exceeds final frame envelope')
            need(type(proof['maxPressureCell']) is int and 0<=proof['maxPressureCell']<w*h and close(abs(number(proof['maxPressureSignedPa'])),proof['finalMaxPa']), 'rejected scratch pressure location')
            gates=(regional_pa<=5, float(final_q)<=.05, final[1]<=initial[1])
            need(all(proof[key] is value for key,value in zip(('pressureGate','flowGate','residualGate'),gates)) and not all(gates), 'rejected scratch gate mismatch')
            out.update(status='rejected_scratch_audited', pressureGate=gates[0], flowGate=gates[1], residualGate=gates[2])
        else:
            need(final[1]<=initial[1], 'R14 full-row residual')
        out.update(stiffness=float(stiffness),finalMaxPa=proof['finalMaxPa'],finalMaxQ=float(final_q),initialResidual=proof['initialResidual'],finalResidual=proof['finalResidual'])
    return out


def verify_abort_baseline(directory, baseline_tick):
    # The fixture records one row per region/port at cycle zero, before
    # starting the measured solve. Count cycles, not physical CSV lines.
    for filename, key, labels, header in (
        ('trajectory.csv', 'region', {'ductRoom', 'A', 'B', 'corridor'},
         'cycle,gameTick,region,cells,meanGaugePa,minGaugePa,maxGaugePa,minTempC,maxTempC,maxWindMps'),
        ('flows.csv', 'port', {'inside', 'outside'},
         'cycle,gameTick,port,x,z,standardVolumeFlow'),
    ):
        path = directory / filename
        need(path.is_file() and path.stat().st_size <= 65536, 'missing/oversized abort baseline: ' + filename)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            need(reader.fieldnames == header.split(','), 'abort baseline header: ' + filename)
            rows = list(reader)
        need(all(None not in row and all(v is not None and v != '' for v in row.values()) for row in rows), 'malformed abort baseline: ' + filename)
        need(all(row['cycle'] == '0' for row in rows), 'unexpected completed fixture cycle: ' + filename)
        need(len(rows) == len(labels) and {row[key] for row in rows} == labels, 'abort baseline membership: ' + filename)
        need(all(row['gameTick'] == str(baseline_tick) for row in rows), 'abort baseline tick: ' + filename)
        for row in rows:
            for field in reader.fieldnames:
                if field not in ('cycle', 'gameTick', key):
                    need(math.isfinite(float(row[field])), 'nonfinite abort baseline: ' + filename)


def inspect_root(root, expect_rejection=False):
    root=Path(root); launch=read(root/'launcher.json'); run=read(root/'result/run.json')
    proof=read(root/'result/guarded-port-block.json'); evidence=read(root/'result/evidence.json')
    need(re.fullmatch(r'\d{8}_\d{6}_\d{3}_[0-9a-fA-F]{32}',root.name) is not None and proof['runId']==root.name, 'run identity')
    need(launch['schema']=='ao.regression-launch.v1' and run['schema']=='ao.regression-window.v1' and proof['schema']=='ao.guarded-port.v1' and evidence['schema']=='ao.coupled-diagnostics.v1','schema')
    need(proof['assemblyMvid']==run['assemblyMvid']==launch['assemblyMvid'] and (root/'isolated-ready.txt').read_text(encoding='utf-8-sig').strip()==launch['assemblyMvid'],'build identity')
    r14=launch['fixture']=='B'; count=4 if r14 else 2
    need(launch['operation']=='run' and launch['loadMethod']=='ExplicitGameDataSaveLoader' and launch['fixture'] in ('C','B') and launch['scenario']=='Default' and launch['solver']=='RhsOnly' and launch['profile']=='Off' and launch['guardedPortBlock'] is True and launch['measure']==1 and launch['warmup']==0 and launch['repeatIndex']==1 and launch['matrixTrace'] is False, 'guarded request')
    need(all(not launch.get(k) for k in ('frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','atmosphericCorrection','ventTransition','multiAggregate','temporalProbe','cBaseSweep','e4Timing')) and launch.get('nativeProbe','None')=='None','incompatible request')
    if r14:
        need(not expect_rejection and launch['guardedPortFault']=='None' and launch.get('stiffnessDivisor') in (1,128) and type(launch['stiffnessDivisor']) is int and launch.get('jacobiSweeps')==23 and launch['ductPressurePa']==launch['lobePressureDifferencePa']==1 and launch.get('geometryVersion')==4 and launch['baseSaveSha256'].lower()==R14_SAVE, 'historical R14 request')
        need(all(launch.get(k)==v for k,v in dict(fanSchedule='0:0',ventSchedule='0:0',doorSchedule='0:0',grilleSchedule='0:1',ductSchedule='0:1',grillePort='insideA').items()), 'R14 topology schedule')
    else:
        need(not launch.get('stiffnessDivisor') and launch['ductPressurePa']==launch['lobePressureDifferencePa']==200 and [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')]==[12,12,9,1], 'nominal request')
    need((root/'ao-regression.marker').read_text(encoding='utf-8-sig').strip()=='ao-regression-v1' and (root/'background-confirmed.txt').read_text(encoding='utf-8-sig').strip()=='true' and (root/'autoload-dispatched.txt').read_text(encoding='utf-8-sig').strip()==launch['assemblyMvid'] and (root/'autoload-identity-confirmed.txt').read_text(encoding='utf-8-sig').strip()==(root/'baseline.txt').read_text(encoding='utf-8-sig').strip() and (root/'fixture-replay-confirmed.txt').is_file(),'replay handshake')
    desc=(root/'fixture-base.txt').read_text(encoding='utf-8-sig').strip()
    fields=desc.split(',')
    need(desc==(root/'fixture-replay-confirmed.txt').read_text(encoding='utf-8-sig').strip() and len(fields)==13 and fields[:6]==(['ao.fixture-base.v4','B']+[str(launch[k]) for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')] if r14 else ['ao.fixture-base.v1','C','12','12','9','1']) and all(v.isdigit() for v in fields[2:12]) and re.fullmatch('[0-9a-fA-F]{64}',fields[12]) and fields[12].lower()==launch['baseSaveSha256'].lower() and ','.join(fields[8:12])==(root/'baseline.txt').read_text(encoding='utf-8-sig').strip() and int(fields[9])==run['mapId'] and [int(fields[10]),int(fields[11])]==[proof['width'],proof['height']], 'prepared fixture descriptor mismatch')
    sweeps=launch.get('jacobiSweeps',24); need(sweeps in (23,24) and ('jacobiSweeps' not in launch or sweeps==23),'sweep request')
    need(run['solver']=='RhsOnly' and run['profile']=='Off' and run['scenario']=='Default' and run['pressureIterations']==sweeps and run['jacobiConfigured']==(sweeps==23) and run['measurementTarget']==1 and run['warmupTarget']==run['warmupCompleted']==0,'run settings')
    need(evidence['enabled'] is False and evidence['mapId']==run['mapId'] and evidence['startGameTick']==run['startTick'] and evidence['exportGameTick']==run['endTick'] and evidence['width']==proof['width'] and evidence['height']==proof['height'],'coupled evidence identity')
    fault=launch['guardedPortFault']; summary=evidence['summary']; need(sum(summary['coarseOutcomes'].values())==0,'unexpected coarse correction')
    if expect_rejection:
        need(fault in ('Scratch','Record') and proof['status']=='rejected' and proof['fault']==fault and proof['injected'] is True and proof['restored'] is True and proof['recorded'] is False and proof['commitStarted']==(fault=='Record') and proof['recordedBeforeRollback']==(fault=='Record') and proof['completedScratchSweeps']==(2 if fault=='Scratch' else sweeps),'injected rollback mismatch')
        need(run['status']=='aborted' and run['reason']=='simulation_failed' and run['measurementCompleted']==0 and summary['completedCoupledSolves']==summary['recordedSamples']==summary['sampledSolves']==0 and summary['failedCoupledSolves']==1 and evidence['samples']==[],'failed solve was completed or recorded')
        verify_abort_baseline(root/'result', int(fields[8]))
        return dict(status='expected_rejection',fault=fault,restored=True,completedSolves=0)
    need(fault=='None' and proof['status']=='accepted' and run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==1 and summary['completedCoupledSolves']==summary['recordedSamples']==summary['sampledSolves']==1 and summary['failedCoupledSolves']==0 and len(evidence['samples'])==1,'normal solve completion')
    need(proof['method']==('Jacobi' if sweeps==23 else 'Sor') and proof['sweeps']==sweeps and proof['coarseCorrections']==(3 if r14 else 0) and proof['recorded'] is True and proof['writeBufferUnchanged'] is True and proof['precommitUnchanged'] is True,'native proof flags')
    if r14: need(proof['stiffnessDivisor']==launch['stiffnessDivisor'] and proof.get('coarseCandidate')=='native-component-rounded-galerkin-v1','actual divisor or integrated candidate mismatch')
    metrics=verify_frames(proof,sweeps,r14); sample=evidence['samples'][0]
    need(sample['mode']=='RhsOnly' and sample['localSolver']==('Jacobi' if sweeps==23 else 'SOR') and sample['sweeps']==sweeps and sample['validFinalSample'] is True and sample['recorded'] is True and sample['corrections']==[] and sample['portCount']==count and len(sample['ports'])==count and sample['paPerUnit']==proof['paPerUnit'] and sample['fPerQ']==proof['fPerQ'],'ordinary sample mismatch')
    for g,port in enumerate(sample['ports']):
        need(port['grille']==g and port['cell']==proof['ports'][g] and port['recordedFlowSolverUnits']==proof['recordedFlow'][g] and port['exactFlowSolverUnits']==proof['recordedFlow'][g] and close(port['absolutePressurePa'],sample['ambientPa']+proof['recordedPorts'][g]*proof['paPerUnit']),'ordinary port sample mismatch')
    if r14:
        # Existing inspect_run independently checks complete B fixture membership,
        # seeds, time and topology. Apply predeclared final physical ceilings here.
        for filename,key,labels,columns,cap in (
            ('trajectory.csv','region',{'ductRoom','A','B','bathroom'},('minGaugePa','maxGaugePa'),5),
            ('flows.csv','port',{'inside','outside','insideA','insideB'},('standardVolumeFlow',),.05),
        ):
            path=root/'result'/filename
            need(path.stat().st_size<=65536,'R14 trajectory size')
            with path.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f,strict=True))
            final=[row for row in rows if row['cycle']=='1']
            need(len(final)==len(labels) and {row[key] for row in final}==labels,'R14 final trajectory membership')
            need(all(math.isfinite(float(row[c])) and abs(float(row[c]))<=cap for row in final for c in columns),'R14 final trajectory envelope')
            if filename=='trajectory.csv':
                need(all(0<=float(row['maxWindMps'])<=.2 for row in final),'R14 final wind envelope')
                metrics['finalRegionalMaxWind']=max(float(row['maxWindMps']) for row in final)
                need(sum(int(row['cells']) for row in final)==metrics['regionCellCount'],'R14 regional cell count mismatch')
    return dict(status='accepted',**metrics)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('--expect-rejection',action='store_true');args=parser.parse_args()
    try: print(json.dumps(inspect_root(args.root,args.expect_rejection),allow_nan=False));
    except (OSError,ValueError,KeyError,IndexError,TypeError,ArithmeticError,csv.Error) as exc:
        print('FAIL:',exc);raise SystemExit(1)
