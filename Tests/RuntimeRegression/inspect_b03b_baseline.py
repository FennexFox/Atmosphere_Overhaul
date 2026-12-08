"""Independent archive/identity and observed baseline envelope inspector.
No physical acceptance, full-grid sweep bounds or candidate authorization.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import zipfile

ARMS = {('Legacy',24),('Legacy',23),('CoupledCoarse',24),('CoupledCoarse',23)}


def need(ok, message):
    if not ok: raise ValueError(message)


def sha(data): return hashlib.sha256(data).hexdigest()
def jread(z,n): return json.loads(z.read(n).decode('utf-8-sig'))
def finite(x):
    v=float(x); need(math.isfinite(v),'nonfinite observation'); return v


def check_files(z, entries):
    names=z.namelist(); need(len(names)==len(set(n.casefold() for n in names)),'duplicate archive names')
    need(set(names)==set(entries)|{'manifest.json'},'archive membership')
    for n,v in entries.items():
        need(not n.startswith('/') and '..' not in n.split('/') and '\\' not in n,'unsafe archive path')
        b=z.read(n); need(len(b)==v['size'] and sha(b)==v['sha256'].lower(),'manifest mismatch: '+n)


def csvrows(z,n):
    return list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig'))))


def inspect_export(path, expected=None):
    with zipfile.ZipFile(path) as z:
        m=jread(z,'manifest.json'); need(m['schema']=='ao.regression-export.v1','export schema')
        entries={}; runs=m['runs']; need(len(runs)==4,'need exactly four completed baseline arms')
        for r in runs:
            rid=r['runId']; need(re.fullmatch(r'\d{8}_\d{6}_\d{3}_[0-9a-f]{32}',rid,re.I),'run id')
            for f in r['files']:
                n=rid+'/'+f['path']; need(n not in entries,'duplicate manifest path')
                entries[n]={'size':f['bytes'],'sha256':f['sha256']}
        check_files(z,entries)
        arms=set(); identities=set(); metrics=[]
        for r in runs:
            rid=r['runId']; pre=rid+'/'; l=jread(z,pre+'launcher.json'); run=jread(z,pre+'result/run.json'); trace=jread(z,pre+'result/matrix-trace.json')
            arm=(l['solver'],run['pressureIterations']); need(arm in ARMS and arm not in arms,'unexpected/duplicate arm');arms.add(arm)
            solver,sweeps=arm
            need(l['schema']=='ao.regression-launch.v1' and l['operation']=='run' and l['fixture']=='C' and l['scenario']=='Default' and l['profile']=='Off' and l['warmup']==0 and l['measure']==1 and l['matrixTrace'] is True,'baseline request')
            need([l[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth','ductPressurePa','lobePressureDifferencePa')]==[12,12,9,1,200,200],'geometry/seeds')
            need(not any(l.get(k) for k in ('guardedPortBlock','dynamicPort','nativeProbe','stiffnessDivisor','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','temporalProbe')),'conflicting probe')
            need(l.get('jacobiSweeps',0)==(23 if sweeps==23 else 0),'Jacobi override')
            need(run['schema']=='ao.regression-window.v1' and run['status']=='completed' and run['reason']=='target_reached' and run['measurementCompleted']==run['measurementTarget']==1 and run['warmupCompleted']==run['warmupTarget']==0,'incomplete baseline')
            need(run['solver']==solver and run['profile']=='Off' and run['scenario']=='Default' and run['jacobiConfigured']==(sweeps==23),'run settings')
            mid=l['assemblyMvid'].lower(); dll=l['assemblySha256'].lower(); save=l['baseSaveSha256'].lower()
            need(run['assemblyMvid'].lower()==trace['assemblyMvid'].lower()==mid,'MVID mismatch')
            for key,val in [('assemblyMvid',mid),('assemblySha256',dll),('baseSaveSha256',save),('revision',l['revision']),('gameVersion',l['gameVersion'])]:
                need(str(r[key]).lower()==str(val).lower(),'manifest/launcher '+key)
            need(l['gameVersion'].startswith('1.7.') and all(re.fullmatch('[0-9a-f]{64}',v) for v in (dll,save)),'runtime identity')
            desc=z.read(pre+'fixture-base.txt').decode('utf-8-sig').strip()
            need(desc.split(',')[:6]==['ao.fixture-base.v1','C','12','12','9','1'] and desc.split(',')[-1].lower()==save,'fixture descriptor')
            need(z.read(pre+'fixture-replay-confirmed.txt').decode('utf-8-sig').strip()==desc,'fixture replay handshake')
            need(z.read(pre+'isolated-ready.txt').decode('utf-8-sig').strip().lower()==mid,'isolation handshake')
            identity=(l['revision'],mid,dll,save,l['gameVersion'],run['intervalTicks']);identities.add(identity)
            if expected:
                need((l['revision'],mid,dll,save)==(expected['revision'],expected['assemblyMvid'].lower(),expected['assemblySha256'],expected['fixtureSha256']),'bundle identity')
                wanted=[a for a in expected['arms'] if (a['solver'],a['sweeps'])==arm]
                need(len(wanted)==1 and wanted[0]['exitCode']==0 and wanted[0]['runIds']==[rid],'launcher exit/run id')
            end=trace['solveEnds']; corr=trace['corrections']
            need(len(end)==trace['solvesStarted']==1 and end[0]['sweeps']==sweeps,'trace sweep count')
            need([x['sweep'] for x in corr]==[8,16,sweeps] and all(x['solve']==1 for x in corr),'trace correction cadence')
            peak_p=peak_q=peak_work=0.0
            for x in corr:
                pa,fq=finite(x['paPerUnit']),finite(x['fPerQ']); need(pa>0 and fq>0,'trace scales')
                for key in ('before','after'):
                    state=x[key]
                    for k in ('portPressureUnits','exactFlow','workingFlow'):need(len(state[k])==2,'port vector shape')
                    peak_p=max(peak_p,*(abs(finite(v))*pa for v in state['portPressureUnits']))
                    peak_q=max(peak_q,*(abs(finite(v))/fq for v in state['exactFlow']))
                    peak_work=max(peak_work,*(abs(finite(v))/fq for v in state['workingFlow']))
            need(all(x['paPerUnit']==corr[0]['paPerUnit'] and x['fPerQ']==corr[0]['fPerQ'] for x in corr),'scale changed')
            final=end[0]['final'];need(final['recorded'] is True,'missing final record')
            for k in ('portPressureUnits','exactFlow','workingFlow','recordedFlow','recordedPressureUnits'):need(len(final[k])==2,'final vector shape')
            final_q=max(abs(finite(v))/fq for v in final['recordedFlow'])
            peak_p=max(peak_p,*(abs(finite(v))*pa for v in final['portPressureUnits']))
            peak_q=max(peak_q,*(abs(finite(v))/fq for v in final['exactFlow']))
            peak_work=max(peak_work,*(abs(finite(v))/fq for v in final['workingFlow']))
            gap=max(abs(finite(x)-finite(y))/fq for x,y in zip(final['exactFlow'],final['recordedFlow']))
            trajectory=csvrows(z,pre+'result/trajectory.csv'); flows=csvrows(z,pre+'result/flows.csv')
            # Existing inspector validates region and port membership/ticks.
            need(trajectory and flows,'missing trajectory')
            metrics.append(dict(runId=rid,solver=solver,sweeps=sweeps,
                sampledPortPressurePa=peak_p,sampledExactFlowQ=peak_q,sampledWorkingFlowQ=peak_work,
                finalRecordedFlowQ=final_q,finalExactRecordedGapQ=gap,
                regionalPressurePa=max(abs(finite(x[k])) for x in trajectory for k in ('minGaugePa','maxGaugePa')),
                regionalWindMps=max(finite(x['maxWindMps']) for x in trajectory),
                regionalMinTempC=min(finite(x['minTempC']) for x in trajectory),
                trajectoryFlowQ=max(abs(finite(x['standardVolumeFlow'])) for x in flows)))
        need(arms==ARMS and len(identities)==1,'unmatched baseline identities')
        return dict(status='BASELINE_OBSERVATIONS_ONLY',arms=metrics,manifestFiles=len(entries),
                    missing=['all-sweep whole-grid pressure/flow maxima','actual choke multiplier/base/RHS transitions','nonlinear terminal drift','independent transport ledger'],candidateAuthorized=False)


def inspect_bundle(path):
    with zipfile.ZipFile(path) as z:
        check_files(z,jread(z,'manifest.json')); r=jread(z,'result.json')
        need(r['status']=='BASELINE_COLLECTED' and r['candidate']=='NOT_RUN' and r['sourceUnchanged'] is True,'bundle incomplete or invalid')
        before=jread(z,'before/source.json');after=jread(z,'after/source.json');need(before==after,'source snapshots differ')
        for stage in ('before','after'):
            for name,key in [('staged.diff','stagedSha256'),('unstaged.diff','unstagedSha256'),('untracked.z','untrackedPathsSha256')]:
                need(sha(z.read(stage+'/'+name))==before[key],'snapshot digest mismatch')
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'runtime.zip';p.write_bytes(z.read('runtime.zip')); m=inspect_export(p,r)
        need(m==jread(z,'baseline-metrics.json'),'metrics mismatch')
        return m


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');a=p.parse_args()
    print(json.dumps(inspect_bundle(a.archive),indent=2,allow_nan=False))
