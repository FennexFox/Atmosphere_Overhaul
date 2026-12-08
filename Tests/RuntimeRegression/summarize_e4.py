"""E4 attribution, with separate clean and capture-heavy timing strata."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from summarize_performance import read_export, inspect_profile, json_bytes, require, integer

EVENTS = ('Solve','CoupledCoarse','AtmosphericTotal','AtmosphericPhysicalSnapshot',
          'AtmosphericSupport','AtmosphericRows','AtmosphericProposal',
          'AtmosphericReportAndVerification','AtmosphericCommit','AtmosphericSolveReport',
          'FrozenHistory','FrozenCoupledSnapshot','FrozenTerminalTotal','FrozenTerminalTargets')
EXPECTED = {(kind, arm): n for kind, arms, n in (
    ('Summary', ('Legacy','Coarse'), 2), ('Detailed', ('Legacy','Coarse'), 1),
    ('RuntimeC', ('Legacy','Coarse','Atmospheric','Multi'), 2),
    ('TraceB', ('Atmospheric','Multi'), 1), ('Frozen', ('Baseline','PostSmooth','Terminal'), 1))
    for arm in arms}


def classify(launch):
    require(launch['scenario']=='Default' and launch['ductPressurePa']==launch['lobePressureDifferencePa']==200,
            'unplanned seed/scenario')
    require(not any(launch.get(k) for k in ('jacobiSweeps','temporalProbe','nativeProbe','stiffnessDivisor')),
            'unplanned probe')
    arm = 'Legacy' if launch['solver']=='Legacy' else 'Coarse'
    require(launch['solver'] in ('Legacy','CoupledCoarse'), 'unplanned solver')
    if launch['profile'] in ('Summary','Detailed'):
        require(launch['fixture']=='C' and not any(launch.get(k) for k in
            ('e4Timing','matrixTrace','atmosphericCorrection','multiAggregate','frozenPressure','frozenCoupled','frozenPostSmooth','frozenTerminalProjection','ventTransition')), 'capture in clean profile')
        require((launch['warmup'],launch['measure'])==(100,400),'profile budget')
        return launch['profile'],arm
    require(launch['profile']=='Off' and launch.get('e4Timing') is True and launch['warmup']==0,'missing bounded timing request')
    if launch.get('frozenPressure'):
        require(arm=='Coarse' and launch['fixture']=='C' and launch['measure']==1 and launch.get('frozenCoupled') is True
                and launch.get('atmosphericCorrection') is True and not launch.get('multiAggregate') and not launch['matrixTrace'] and not launch.get('ventTransition'),'frozen timing contract')
        post = launch.get('frozenPostSmooth',False); term = launch.get('frozenTerminalProjection',False)
        require(type(post) is bool and type(term) is bool and (not term or post),'terminal request')
        return 'Frozen', 'Terminal' if term else 'PostSmooth' if post else 'Baseline'
    require(not any(launch.get(k) for k in ('frozenCoupled','frozenPostSmooth','frozenTerminalProjection')), 'unexpected frozen override')
    if launch.get('atmosphericCorrection'):
        require(arm=='Coarse','atmospheric solver'); arm='Multi' if launch.get('multiAggregate') else 'Atmospheric'
    else: require(not launch.get('multiAggregate'),'multi without atmospheric')
    if launch['fixture']=='B':
        require(launch['matrixTrace'] is True and launch['measure']==40 and arm in ('Atmospheric','Multi')
                and launch.get('ventTransition') is True and launch.get('fanSchedule')=='0:100'
                and launch.get('ventSchedule')=='0:0,10:1,30:0' and launch.get('doorSchedule')=='0:0'
                and launch.get('grillePort')=='insideA' and launch.get('grilleSchedule')==launch.get('ductSchedule')=='0:1','trace contract')
        return 'TraceB',arm
    require(launch['fixture']=='C' and not launch.get('ventTransition') and launch['matrixTrace'] is False and launch['measure']==100,'C timing contract')
    return 'RuntimeC',arm


def timing(launch, run, data, rid, kind, arm):
    require(data['schema']=='ao.e4-timing.v1' and data['runId']==rid and data['assemblyMvid']==run['assemblyMvid']==launch['assemblyMvid']
            and data['mapId']==run['mapId'],'timing identity')
    freq=integer(data['stopwatchFrequency'],'frequency'); require(freq>0,'invalid timer frequency')
    n=launch['measure']; require(run['pressureIterations']==24 and not run.get('jacobiConfigured'),'not SOR24')
    rows={}
    for event in data['events']:
        name=event['name']; require(name in EVENTS and name not in rows,'unknown/duplicate scope')
        count=integer(event['count'],'count'); ticks=integer(event['ticks'],'ticks'); maximum=integer(event['maxTicks'],'maximum'); allocated=integer(event['threadBytes'],'allocated')
        require((count>0 and maximum<=ticks<=maximum*count) or (count==ticks==maximum==allocated==0),'scope bounds')
        rows[name]={'count':count,'msPerSolve':ticks*1000/freq/n,'meanMs':ticks*1000/freq/count if count else None,
                    'maxMs':maximum*1000/freq,'threadBytesPerSolve':allocated/n}
    require(set(rows)==set(EVENTS),'missing timing scopes')
    expected={'Solve':n,'CoupledCoarse':0 if arm=='Legacy' else n*3,
              'AtmosphericTotal':n*3 if arm in ('Atmospheric','Multi') else 0,
              'AtmosphericPhysicalSnapshot':n if arm in ('Atmospheric','Multi') else 0,
              'AtmosphericSolveReport':n if arm in ('Atmospheric','Multi') else 0,
              'FrozenHistory': (52 if arm=='Terminal' else 51) if kind=='Frozen' else 0,
              'FrozenTerminalTotal':int(kind=='Frozen' and arm in ('PostSmooth','Terminal')),
              'FrozenTerminalTargets':2 if kind=='Frozen' and arm=='Terminal' else 0}
    for name,count in expected.items(): require(rows[name]['count']==count, f'{name} count {rows[name]["count"]}, expected {count}')
    require(rows['Solve']['msPerSolve']>0,'no solver timing')
    for child,parent in [('AtmosphericSupport','AtmosphericTotal'),('AtmosphericRows','AtmosphericTotal'),
                         ('AtmosphericProposal','AtmosphericTotal'),('AtmosphericReportAndVerification','AtmosphericTotal'),
                         ('AtmosphericCommit','AtmosphericReportAndVerification'),('FrozenTerminalTargets','FrozenTerminalTotal')]:
        require(rows[child]['msPerSolve']<=rows[parent]['msPerSolve']+1e-9,f'{child} exceeds {parent}')
    return rows


def validate_numerical(rid,files,launch):
    # The archive loader has already checked canonical relative names and hashes.
    with tempfile.TemporaryDirectory(prefix='ao-e4-') as tmp:
        root=Path(tmp)/rid
        for name,data in files.items():
            p=root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        cmd=[sys.executable,str(Path(__file__).with_name('inspect_run.py')),str(root/'result'),
             '--expect-launcher',str(root/'launcher.json'),'--expect-fixture',launch['fixture'],
             '--expect-mvid',launch['assemblyMvid'],'--expect-duct-pressure-pa','200','--expect-lobe-pressure-difference-pa','200']
        result=subprocess.run(cmd,capture_output=True,text=True)
        require(result.returncode==0,f'{rid} numerical validation failed: {result.stderr[-2000:]} {result.stdout[-1000:]}')
        if launch['matrixTrace']:
            result=subprocess.run([sys.executable,str(Path(__file__).with_name('inspect_matrix_trace.py')),
                str(root/'result/matrix-trace.json'),'--expect-mvid',launch['assemblyMvid'],'--expect-mode',launch['solver'],
                '--expect-solves',str(launch['measure'])],capture_output=True,text=True)
            require(result.returncode==0,f'{rid} trace validation failed: {result.stderr[-2000:]}')


def summarize(path, *, allow_partial=False):
    groups=defaultdict(list); identities=set(); fixture_ids=defaultdict(set); clean_contexts=[]; seen=set(); rows=[]
    for entry,files in read_export(path):
        rid=entry['runId']; launch=json_bytes(files['launcher.json']); run=json_bytes(files['result/run.json']); kind,arm=classify(launch)
        require(rid not in seen and run['status']=='completed' and run['reason']=='target_reached' and entry['runtimeStatus']=='completed','duplicate/incomplete run')
        seen.add(rid)
        require(not launch['dirtyStatus'] and not entry['dirtyStatus'],'dirty build')
        for key in ('revision','assemblyMvid','assemblySha256','baseSaveSha256','gameVersion','solver','profile','fixture','scenario'):
            require(entry[key]==launch[key],f'{rid} identity {key}')
        require(run['measurementCompleted']==run['measurementTarget']==launch['measure'] and run['warmupCompleted']==run['warmupTarget']==launch['warmup'],'window mismatch')
        identities.add(tuple(launch[k] for k in ('revision','assemblyMvid','assemblySha256','gameVersion')))
        fixture_ids[launch['fixture']].add(tuple(launch[k] for k in ('baseSaveSha256','roomWidth','roomHeight','corridorLength','corridorWidth')))
        require(run['pressureIterations']==24 and not run.get('jacobiConfigured'),'SOR24 budget')
        if kind in ('Summary','Detailed'):
            require('result/e4-timing.json' not in files,'E4 capture in clean profile')
            profile=inspect_profile(entry,files); clean_contexts.append(profile['context']); value=profile['metrics']; metrics={'solveMs':value['solveCompressible.inclusiveMean'],'solveP95Ms':value['solveCompressible.p95'],'stepMs':value['localSimulationStep.inclusiveMean'],'processBytesPerCycle':value['processBytesPerCycle']}
            require(profile['context']['compressibleSolverSetting']>=0.5 and profile['context']['compressibleAdaptiveSetting']<0.5 and value['meanSweeps']==24,'nonfixed SOR profile')
            row={'runId':rid,'kind':kind,'arm':arm,'metrics':metrics,'profile':profile}
        else:
            validate_numerical(rid,files,launch)
            if arm=='Legacy':
                legacy=json_bytes(files['result/evidence.json'])
                require(all(x['path'] in ('Sor','PackedSor') and x['sweeps']==24 for x in legacy['samples']),'nonfixed legacy SOR')
            events=timing(launch,run,json_bytes(files['result/e4-timing.json']),rid,kind,arm)
            row={'runId':rid,'kind':kind,'arm':arm,'metrics':{'solveMs':events['Solve']['msPerSolve'],'solveThreadBytes':events['Solve']['threadBytesPerSolve']},'events':events}
            if kind=='TraceB':
                trace=json_bytes(files['result/matrix-trace.json'])
                refined=sum(len(c['groups'])>len({g['component'] for g in c['groups']}) for c in trace['corrections'])
                row['refinedCorrections']=refined
                require(refined==(60 if arm=='Multi' else 0),'expected refined OriginalVent exposure')
        rows.append(row); groups[kind,arm].append(row)
    require(len(identities)==1 and all(len(v)==1 for v in fixture_ids.values()),'mixed build or fixture identity')
    require(not clean_contexts or all(c==clean_contexts[0] for c in clean_contexts),'unmatched clean profile context')
    counts=Counter((r['kind'],r['arm']) for r in rows)
    require(all(k in EXPECTED and v<=EXPECTED[k] for k,v in counts.items()),'unplanned/duplicate arm')
    complete=counts==Counter(EXPECTED); require(allow_partial or complete,'incomplete E4 plan')
    result=[]
    for (kind,arm),items in sorted(groups.items()):
        metrics={key:{'median':statistics.median(r['metrics'][key] for r in items),'minimum':min(r['metrics'][key] for r in items),'maximum':max(r['metrics'][key] for r in items)} for key in items[0]['metrics']}
        group={'kind':kind,'arm':arm,'count':len(items),'metrics':metrics}
        if 'events' in items[0]:
            group['scopeMsPerSolveMedian']={name:statistics.median(r['events'][name]['msPerSolve'] for r in items) for name in EVENTS}
        result.append(group)
    by_key={(g['kind'],g['arm']):g for g in result}
    for g in result:
        control={'TraceB':'Atmospheric','Frozen':'Baseline'}.get(g['kind'],'Legacy')
        ref=by_key.get((g['kind'],control))
        if ref and ref['metrics']['solveMs']['median']>0:
            g['solveRatioToStratumControl']=g['metrics']['solveMs']['median']/ref['metrics']['solveMs']['median']
    return {'schema':'ao.e4-report.v1','completePlan':complete,'groups':result,'runs':rows,
            'limitations':['Capture-heavy and clean profile strata are not directly comparable; do not subtract them.',
                'Nested inclusive scopes are not additive. ReportAndVerification includes commit; earlier serialization is outside that scope.',
                'Thread allocation excludes worker threads; single-solve Frozen and one-run TraceB/Detailed are exploratory, not steady state.',
                'No uninstrumented candidate production timing or game-wide MSPT conclusion.']}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('archive',type=Path); p.add_argument('--output',type=Path); p.add_argument('--allow-partial',action='store_true'); a=p.parse_args()
    try:
        report=summarize(a.archive,allow_partial=a.allow_partial)
        for g in report['groups']:
            m=g['metrics']['solveMs']; print(f'{g["kind"]:9} {g["arm"]:12} n={g["count"]}: solve {m["median"]:.4f} ms [{m["minimum"]:.4f}, {m["maximum"]:.4f}]')
        for x in report['limitations']: print('NOTE:',x)
        if a.output:
            with a.output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
        return 0
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as e: print('FAIL:',e,file=sys.stderr); return 1

if __name__=='__main__': sys.exit(main())
