"""B04d-control-v1 archive review; not a candidate/physical acceptance gate."""
import argparse
import csv
import hashlib
import io
import json
import math
from fractions import Fraction
from pathlib import Path
import zipfile

HEAD = '1b68cd63b3cc05604f18223beb977214dd61d4ca'
MVID = 'fc9f527e-c9d3-4895-8ab6-b4e1612f498a'
DLL = '652b1412aeb2066e21134cfaf722012633774bd005ca1079194d68ea05e43ec2'
SAVES = {'B': '989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd',
         'C': '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'}
ARCHIVE = '79096407f1bc68d3a4026a659250690dabb2c8b1fc87a6028920877e27cabb26'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(z, name):
    return json.loads(z.read(name).decode('utf-8-sig'))


def rows(z, name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig'))))


def verify_files(z, entries, prefix='', name_key='path'):
    names = set()
    for e in entries:
        n = prefix + e[name_key]
        need(n not in names, 'duplicate manifest path: ' + n)
        names.add(n)
        data = z.read(n)
        need(len(data) == e['bytes'] and digest(data) == e['sha256'].lower(), 'manifest mismatch: ' + n)
    need(len(z.namelist()) == len(set(z.namelist())) and set(z.namelist()) == names | {'manifest.json'}, 'archive coverage')
    return len(names)


def rational_response(y, f0, before, after):
    """Exact identity for the duct-port term only; no inferred atmospheric rows."""
    n = len(y)
    need(n > 0 and len(f0) == len(before) == len(after) == n and all(len(row) == n for row in y), 'response shape')
    need(all(math.isfinite(v) for row in y for v in row) and all(math.isfinite(v) for v in f0+before+after), 'nonfinite response')
    a = [[Fraction(v) for v in row] for row in y]
    p, q, f = ([Fraction(v) for v in values] for values in (before, after, f0))
    h = [[(a[i][j]+a[j][i])/2 for j in range(n)] for i in range(n)]
    k = [[(a[i][j]-a[j][i])/2 for j in range(n)] for i in range(n)]
    d = [q[i]-p[i] for i in range(n)]
    def mv(b, v): return [sum(b[i][j]*v[j] for j in range(n)) for i in range(n)]
    def dot(u, v): return sum(a*b for a,b in zip(u,v))
    def e(v): return dot(f,v)+dot(v,mv(h,v))/2
    raw_gradient = [a+b for a,b in zip(f,mv(a,p))]
    raw_delta = dot(d,raw_gradient)+dot(d,mv(a,d))/2
    skew = dot(d,mv(k,p))
    need(dot(d,mv(k,d)) == 0 and e(q)-e(p) == raw_delta-skew, 'exact energy identity failed')
    return abs(skew), max(sum(abs(v) for v in row) for row in k), min(sum(row) for row in h)


def run_review(path, expected_digest=None):
    snapshot=Path(path).read_bytes()
    archive_sha256=digest(snapshot)
    if expected_digest is not None: need(archive_sha256==expected_digest,'unexpected 0006 archive identity')
    with zipfile.ZipFile(io.BytesIO(snapshot)) as z:
        outer_count = verify_files(z, read_json(z,'manifest.json'), name_key='name')
        completed = read_json(z,'completed.json')
        expected = {f'R{i:02}-{m}-{s}' for i in range(5,10) for m in (['SOR24'] if i==9 else ['SOR24','UnitJacobi23']) for s in ['Legacy','CoupledCoarse']}
        need(len(completed)==len(expected) and {c['label'] for c in completed}==expected, 'control matrix coverage')
        need(len({c['runId'] for c in completed})==18 and len({c['archive'] for c in completed})==18, 'duplicate runs')
        arms = {}; inner_files = 0
        for c in completed:
            label, run_id = c['label'], c['runId']
            case, method, solver = label.split('-'); fixture = 'C' if case=='R09' else 'B'; sweeps = 24 if method=='SOR24' else 23
            with zipfile.ZipFile(io.BytesIO(z.read(c['archive']))) as sub:
                manifest = read_json(sub,'manifest.json'); need(manifest['schema']=='ao.regression-export.v1' and len(manifest['runs'])==1, 'inner schema')
                item = manifest['runs'][0]; need(item['runId']==run_id, 'run ID'); prefix=run_id+'/'
                inner_files += verify_files(sub,item['files'],prefix)
                launch=read_json(sub,prefix+'launcher.json'); run=read_json(sub,prefix+'result/run.json')
                need(launch['revision']==HEAD and launch['assemblyMvid'].lower()==MVID and launch['assemblySha256'].lower()==DLL and launch['baseSaveSha256'].lower()==SAVES[fixture], 'launch identity '+label)
                need(launch['fixture']==fixture and launch['solver']==solver and launch['scenario']==('R09' if fixture=='C' else 'Default') and launch['warmup']==0 and launch['measure']==40 and launch['profile']=='Off' and launch['ductPressurePa']==launch['lobePressureDifferencePa']==200, 'launch settings '+label)
                need(launch['matrixTrace']==(fixture=='B') and not any(launch.get(k,False) for k in ('dynamicPort','b03bLive','guardedPortBlock','temporalProbe','multiAggregate')), 'probe scope')
                need(run['assemblyMvid'].lower()==MVID and run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==40 and run['pressureIterations']==sweeps and run['jacobiConfigured']==(sweeps==23), 'completion/config '+label)
                trajectory=rows(sub,prefix+'result/trajectory.csv'); flows=rows(sub,prefix+'result/flows.csv')
                need(set(int(r['cycle']) for r in trajectory)==set(range(41)) and set(int(r['cycle']) for r in flows)==set(range(41)), 'trajectory coverage')
                need(all(math.isfinite(float(r[k])) for r in trajectory for k in ('meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')) and all(math.isfinite(float(r['standardVolumeFlow'])) for r in flows), 'nonfinite trajectory row')
                a={'max_region_abs_pa':max(abs(float(r[k])) for r in trajectory for k in ('minGaugePa','maxGaugePa')), 'max_region_wind_mps':max(float(r['maxWindMps']) for r in trajectory), 'min_region_temp_c':min(float(r['minTempC']) for r in trajectory),'max_region_temp_c':max(float(r['maxTempC']) for r in trajectory),'max_accepted_grille_q':max(abs(float(r['standardVolumeFlow'])) for r in flows)}
                need(all(math.isfinite(v) for v in a.values()), 'nonfinite trajectory')
                if fixture=='C':
                    ev=read_json(sub,prefix+'result/evidence.json'); scenario=rows(sub,prefix+'result/scenario.csv')
                    need(ev['completedSolves']==40 and len(ev['samples'])==40 and all(r['path'] in ('Sor','PackedSor','AdaptiveSor','Jacobi') and r['sweeps']==24 for r in ev['samples']), 'inactive dispatch')
                    need(a['max_accepted_grille_q']==0 and all(int(r['openGrilles'])==int(r['activeSkyPorts'])==0 for r in scenario), 'inactive flow')
                    a['dispatch_paths']=sorted({r['path'] for r in ev['samples']}); arms[label]=a;continue
                need(launch['fanSchedule']==('0:0' if case=='R08' else '0:100') and launch['ventSchedule']=='0:0', 'fan/vent schedule')
                need(launch['doorSchedule']==('0:0,10:1,30:0' if case=='R05' else '0:0') and launch['grilleSchedule']==('0:1,10:0,30:1' if case in ('R06','R07') else '0:1') and launch['ductSchedule']==('0:1,10:0,30:1' if case=='R08' else '0:1') and launch['grillePort']==('outside' if case=='R07' else 'insideA'), 'event schedule')
                top=rows(sub,prefix+'result/topology.csv');need([int(r['cycle']) for r in top]==list(range(41)), 'topology coverage')
                for r in top:
                    changed=11<=int(r['cycle'])<=30
                    need(int(r['doorOpen'])==int(case=='R05' and changed) and int(r['roomSealed'])==int(not(case=='R05' and changed)) and int(r['grilleOpen'])==int(not(case in ('R06','R07') and changed)) and int(r['ductConnected'])==int(not(case=='R08' and changed)) and int(r['ductComponents'])==(2 if case=='R08' and changed else 1),'topology event '+label)
                if case in ('R06','R07'):
                    need(all(float(r['standardVolumeFlow'])==0 for r in flows if r['port']==launch['grillePort'] and 11<=int(r['cycle'])<=30), 'closed port flow')
                trace=read_json(sub,prefix+'result/matrix-trace.json');cor=trace['corrections']; ends=trace['solveEnds']
                need(trace['assemblyMvid'].lower()==MVID and trace['errors']==0 and trace['solvesStarted']==40 and len(cor)==120 and [v['solve'] for v in ends]==list(range(1,41)), 'trace coverage')
                need(all(v['sweeps']==sweeps for v in ends),'trace sweep budget')
                accepted={(int(r['cycle']),int(r['x']),int(r['z'])):float(r['standardVolumeFlow']) for r in flows}
                need(len(accepted)==len(flows),'duplicate flow cell/cycle')
                max_record_gap=0.;
                asym=nonzero=0; max_diff=max_ulp=max_skew=max_defect=max_f0=max_q=max_p=0.; min_h_row=0.
                for i in range(40):
                    window=cor[i*3:i*3+3];v=window[0];y=v['Y']; f=v['F0'];n=len(y);changed=10<=i<30
                    need([w['solve'] for w in window]==[i+1]*3 and [w['sweep'] for w in window]==[8,16,sweeps] and all(w['Y']==y and w['F0']==f and w['fPerQ']==v['fPerQ'] and w['paPerUnit']==v['paPerUnit'] for w in window),'prepared response changed in trace')
                    need(len(v['ports'])==n==4 and len(f)==n and all(len(row)==n for row in y) and v['fPerQ']>0 and v['paPerUnit']>0, 'port/scale shape')
                    need(len(v['groups'])==(2 if case=='R05' and changed else 3) and v['ductComponents']==(2 if case=='R08' and changed else 1), 'support/component trace')
                    need(sum(bool(p['open']) for p in v['ports'])==(3 if case in ('R06','R07') and changed else 4),'port count')
                    for g,p in enumerate(v['ports']):
                        if not p['open']:need(f[g]==0 and all(y[g][j]==y[j][g]==0 for j in range(n)), 'closed response')
                        for j in range(n):
                            need(p['ductComponent']==v['ports'][j]['ductComponent'] or y[g][j]==0, 'cross-component response')
                            need(y[g][j]>=0 if g==j else y[g][j]<=0,'response sign')
                    final=ends[i]['final'];need(final['recorded'] and len(final['recordedFlow'])==n, 'missing final Record')
                    need(all(final['recordedFlow'][g]/v['fPerQ']==accepted[(i+1,p['x'],p['z'])] for g,p in enumerate(v['ports'])), 'record to accepted grille Q')
                    max_record_gap=max(max_record_gap,max(abs(x-y) for x,y in zip(final['recordedFlow'],final['exactFlow'])))
                    if solver=='CoupledCoarse':need(final['recordedFlow']==final['exactFlow']==final['workingFlow'] and final['recordedPressureUnits']==final['portPressureUnits'],'coupled final Record mismatch')
                    differences=[(abs(y[g][j]-y[j][g]),max(math.ulp(y[g][j]),math.ulp(y[j][g]))) for g in range(n) for j in range(g)]
                    asym+=any(d!=0 for d,_ in differences);nonzero+=any(f)
                    max_diff=max(max_diff,max(d for d,_ in differences));max_ulp=max(max_ulp,max(d/u for d,u in differences));max_f0=max(max_f0,max(abs(x)/v['fPerQ'] for x in f))
                    for w in window:
                        for side in ('before','after'):
                            b=w[side];max_q=max(max_q,max(abs(x)/v['fPerQ'] for x in b['exactFlow']+b['workingFlow']));max_p=max(max_p,max(abs(x)*v['paPerUnit'] for x in b['portPressureUnits']))
                        defect,skew,row=rational_response(y,f,w['before']['portPressureUnits'],w['after']['portPressureUnits']);max_defect=max(max_defect,float(defect));max_skew=max(max_skew,float(skew));min_h_row=min(min_h_row,float(row))
                a.update(max_record_exact_gap_solver_units=max_record_gap,solves=40,asymmetric_solves=asym,nonzero_f0_solves=nonzero,max_pair_difference=max_diff,max_pair_ulp=max_ulp,max_skew_row_sum=max_skew,min_symmetric_response_row_sum=min_h_row,max_sampled_port_pa=max_p,max_sampled_q=max_q,max_affine_q=max_f0,max_duct_energy_skew_term=max_defect,exact_duct_energy_identities=120)
                if solver=='CoupledCoarse':
                    ev=read_json(sub,prefix+'result/evidence.json'); summary=ev['summary']; samples=ev['samples']
                    need(summary['completedCoupledSolves']==40 and summary['coarseOutcomes']['Accepted']==120 and summary['invalidSamples']==0 and len(samples)==5,'coupled evidence')
                    a.update(max_projected_residual_after=summary['maxAcceptedProjectedResidualAfter'],sampled_full_cell_rms=max(v['finalCellResidual']['rms'] for v in samples),sampled_group_rms=max(g['rms'] for v in samples for g in v['finalGroupResiduals']),residual_sample_solves=[v['solve'] for v in samples])
                arms[label]=a
        return dict(schema='ao.b04d-control-review.v1', archive_sha256=archive_sha256, outer_files=outer_count,inner_files=inner_files,arms=arms,asymmetric_solves=sum(a.get('asymmetric_solves',0) for a in arms.values()),nonzero_f0_solves=sum(a.get('nonzero_f0_solves',0) for a in arms.values()), exact_duct_energy_identities=sum(a.get('exact_duct_energy_identities',0) for a in arms.values()), disposition='CONTROLS ONLY; native affine candidate blocked; no physical approval')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    report=run_review(args.archive, expected_digest=ARCHIVE)
    need(report['asymmetric_solves']==243 and report['nonzero_f0_solves']==636 and report['exact_duct_energy_identities']==1920,'review totals differ')
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    print('18/18 control arms, 640 traced solves, 243 asymmetric, 636 nonzero F0; 1920 exact duct energy identities. Candidate NOT RUN.')

if __name__=='__main__': main()
