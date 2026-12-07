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


def verify_frames(proof, sweeps):
    w, h = proof['width'], proof['height']
    need(type(w) is int and type(h) is int and w >= 3 and h >= 3 and w*h <= 262144, 'map size')
    ports, cells = proof['ports'], proof['cells']
    need(len(ports) == 2 and all(type(c) is int and 0 < c%w < w-1 and 0 < c//w < h-1 for c in ports), 'nominal port identity')
    need(cells == sorted(set(ports)), 'unique port-cell grouping')
    n = len(cells); slot = {c:i for i,c in enumerate(cells)}
    Y = [vec(row, 2) for row in proof['Y']]
    need(len(Y) == 2 and Y[0][1] == Y[1][0] <= 0 and all(Y[i][i] >= -Y[i][1-i] for i in range(2)), 'passive symmetric response')
    F0 = vec(proof['F0'], 2)
    need(F0 == [0, 0], 'nonpassive source')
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
        B[i][i] += diag
        for c, face in zip(neighbours(cells[i]), faces):
            if c in slot: B[i][slot[c]] -= face
    for g in range(2):
        for k in range(2): B[slot[ports[g]]][slot[ports[k]]] += Y[g][k]
    need(all(B[i][j] == B[j][i] for i in range(n) for j in range(n)), 'asymmetric block')
    need(B[0][0] > 0 and (n == 1 or B[0][0]*B[1][1]-B[0][1]**2 > 0), 'non-SPD block')
    def flow(p): return [F0[g]+sum(Y[g][k]*p[slot[ports[k]]] for k in range(2)) for g in range(2)]
    def flow_check(p, f):
        f = vec(f,2); exact = flow(p)
        need(all(close(x,y) for x,y in zip(f,exact)), 'affine flow mismatch')
        return max(abs(v)/fq for v in f)
    p = vec(proof['initialPortPressure'],n,f32)
    bound(proof['initialMaxPa'], float(max(abs(v)*pa for v in p))*(1-1e-12), MAX_PA, 'initial pressure envelope')
    bound(proof['initialMaxQ'], float(flow_check(p,proof['initialFlow']))*(1-1e-12), MAX_Q, 'initial flow envelope')
    frames = proof['frames']; need(len(frames)==sweeps, 'sweep count')
    descents = 0; stores = 0; rounded_reference_matches = 0; max_pa = proof['initialMaxPa']; max_q=proof['initialMaxQ']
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
            r.append(rhs+alpha*pn-diag*before[i]+sum(a*b for a,b in zip(faces,near))-sum(f[g] for g in range(2) if slot[ports[g]]==i))
        d=[q-p0 for q,p0 in zip(after,before)]
        change=sum(d[i]*(-r[i]+sum(B[i][j]*d[j] for j in range(n))/2) for i in range(n))
        upper=number(frame['energyUpper'])
        need(change<=upper<=0, 'uncertified actual float32 block energy')
        if change<0: descents+=1
        # Exact direct target; count exact binary32 agreement, and independently
        # enforce an absolute residual bound at the local rounding scale.
        if n==1: delta=[r[0]/B[0][0]]
        else:
            det=B[0][0]*B[1][1]-B[0][1]*B[1][0]
            delta=[(B[1][1]*r[0]-B[0][1]*r[1])/det,(B[0][0]*r[1]-B[1][0]*r[0])/det]
        for i in range(n):
            ideal=before[i]+delta[i]; exact_store=round32(ideal)
            rounded_reference_matches += after[i]==exact_store
            # 2 float32 ulps at the scale of the original/target (including
            # cancellation). This is a reference agreement test, not the energy gate.
            scale=max(abs(before[i]),abs(ideal),F(2)**-126)
            need(abs(after[i]-ideal)<=scale*F(2)**-22+F(2)**-148, 'port block direct-reference mismatch')
            stores+=1
        bound(frame['maxPa'], float(max(abs(v)*pa for v in before+after+ns))*(1-1e-12), MAX_PA, 'reported pressure envelope')
        bound(frame['maxQ'], float(max(flow_check(after,frame['flow']),max(abs(v)/fq for v in f)))*(1-1e-12),MAX_Q,'reported flow envelope')
        max_pa=max(max_pa,frame['maxPa']);max_q=max(max_q,frame['maxQ']);p=after
    need(descents>0, 'nominal seeded solve has no measured port descent')
    need(vec(proof['recordedPorts'],2,f32)==[p[slot[c]] for c in ports], 'recorded port pressure mismatch')
    need(proof['recordedFlow']==frames[-1]['flow'], 'recorded flow differs from final working flow')
    return dict(sweeps=sweeps, portStores=stores, exactRoundedReferenceMatches=rounded_reference_matches, descents=descents, maxPa=max_pa,maxQ=max_q)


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
    need(launch['operation']=='run' and launch['loadMethod']=='ExplicitGameDataSaveLoader' and launch['fixture']=='C' and launch['scenario']=='Default' and launch['solver']=='RhsOnly' and launch['profile']=='Off' and launch['guardedPortBlock'] is True and launch['measure']==1 and launch['warmup']==0 and launch['repeatIndex']==1 and launch['matrixTrace'] is False and launch['ductPressurePa']==launch['lobePressureDifferencePa']==200 and [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')]==[12,12,9,1], 'nominal request')
    need(all(not launch.get(k) for k in ('stiffnessDivisor','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','atmosphericCorrection','ventTransition','multiAggregate','temporalProbe','cBaseSweep','e4Timing')) and launch.get('nativeProbe','None')=='None','incompatible request')
    need((root/'ao-regression.marker').read_text(encoding='utf-8-sig').strip()=='ao-regression-v1' and (root/'background-confirmed.txt').read_text(encoding='utf-8-sig').strip()=='true' and (root/'autoload-dispatched.txt').read_text(encoding='utf-8-sig').strip()==launch['assemblyMvid'] and (root/'autoload-identity-confirmed.txt').read_text(encoding='utf-8-sig').strip()==(root/'baseline.txt').read_text(encoding='utf-8-sig').strip() and (root/'fixture-replay-confirmed.txt').is_file(),'replay handshake')
    desc=(root/'fixture-base.txt').read_text(encoding='utf-8-sig').strip()
    fields=desc.split(',')
    need(desc==(root/'fixture-replay-confirmed.txt').read_text(encoding='utf-8-sig').strip() and len(fields)==13 and fields[:6]==['ao.fixture-base.v1','C','12','12','9','1'] and all(v.isdigit() for v in fields[2:12]) and re.fullmatch('[0-9a-fA-F]{64}',fields[12]) and fields[12].lower()==launch['baseSaveSha256'].lower() and ','.join(fields[8:12])==(root/'baseline.txt').read_text(encoding='utf-8-sig').strip() and int(fields[9])==run['mapId'] and [int(fields[10]),int(fields[11])]==[proof['width'],proof['height']], 'prepared fixture descriptor mismatch')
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
    need(proof['method']==('Jacobi' if sweeps==23 else 'Sor') and proof['sweeps']==sweeps and proof['coarseCorrections']==0 and proof['recorded'] is True and proof['writeBufferUnchanged'] is True and proof['precommitUnchanged'] is True,'native proof flags')
    metrics=verify_frames(proof,sweeps); sample=evidence['samples'][0]
    need(sample['mode']=='RhsOnly' and sample['localSolver']==('Jacobi' if sweeps==23 else 'SOR') and sample['sweeps']==sweeps and sample['validFinalSample'] is True and sample['recorded'] is True and sample['corrections']==[] and sample['portCount']==2 and len(sample['ports'])==2 and sample['paPerUnit']==proof['paPerUnit'] and sample['fPerQ']==proof['fPerQ'],'ordinary sample mismatch')
    for g,port in enumerate(sample['ports']):
        need(port['grille']==g and port['cell']==proof['ports'][g] and port['recordedFlowSolverUnits']==proof['recordedFlow'][g] and port['exactFlowSolverUnits']==proof['recordedFlow'][g] and close(port['absolutePressurePa'],sample['ambientPa']+proof['recordedPorts'][g]*proof['paPerUnit']),'ordinary port sample mismatch')
    return dict(status='accepted',**metrics)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('--expect-rejection',action='store_true');args=parser.parse_args()
    try: print(json.dumps(inspect_root(args.root,args.expect_rejection),allow_nan=False));
    except (OSError,ValueError,KeyError,IndexError,TypeError,ArithmeticError,csv.Error) as exc:
        print('FAIL:',exc);raise SystemExit(1)
