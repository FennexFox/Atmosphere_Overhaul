"""Actual passive open-port ordinary witness. No physical approval or new solver gate."""
import argparse
import json
import math
from pathlib import Path
from inspect_b07b_accounting import need, rows

SCENARIO = 'R10OpenPassive'
SELECTED = (1, 20, 40)
PORTS = {2578: 'inside', 2585: 'outside'}


def verify(scenario, flows, samples, immediate=False):
    need(len(scenario) == 41 and len(samples) == 40 and len(flows) == 82, 'cycle coverage')
    by_cycle = {}
    for r in flows:
        c = int(r['cycle'])
        cell = int(r['z']) * 250 + int(r['x'])
        need(c in range(41) and cell in PORTS and r['port'] == PORTS[cell], 'flow identity')
        key = (c, cell)
        q = float(r['standardVolumeFlow'])
        need(key not in by_cycle and math.isfinite(q), 'flow uniqueness/finite')
        by_cycle[key] = (int(r['gameTick']), q)
    need(set(by_cycle) == {(c, p) for c in range(41) for p in PORTS}, 'flow coverage')
    max_q = 0.
    no_joint = 0
    for c, r in enumerate(scenario):
        tick = int(r['gameTick'])
        need(int(r['cycle']) == c and r['scenario'] == SCENARIO and int(r['roomSealed']) == 0
             and int(r['roomCells']) > 35 and int(r['openGrilles']) == 2 and int(r['skyPorts']) == 0
             and int(r['activeSkyPorts']) == 0 and float(r['skyStandardFlow']) == 0
             and int(r['ductNodes']) == 8 and int(r['ductComponents']) == 1, 'actual open passive topology')
        q = [by_cycle[c, p][1] for p in PORTS]
        need(all(by_cycle[c,p][0] == tick for p in PORTS), 'flow tick')
        need(math.isclose(q[0], -q[1], rel_tol=1e-10, abs_tol=1e-10), 'closed duct paired flow')
        max_q = max(max_q, abs(q[0]), abs(q[1]))
        d, g, n, i = (int(r[k]) for k in ('ductGroups','jointGroups','corrections','initialCoarse'))
        if c == 0:
            need((d,g,n,i) == (-1,-1,-1,-1) and q == [0,0], 'initial witness')
            continue
        s = samples[c-1]
        need((s.get('numericalSchedule') == 'ImmediateGmres') == immediate, 'immediate sample identity')
        if immediate:
            need(g == 0 and "portFloorMask" not in s and
                 all(type(s.get(k)) is int and s[k] >= 0 for k in
                     ('factorBuilds','krylovSteps','fullProducts','gridSolves','projectionProducts')) and
                 s['projectionProducts'] == 0 and
                 1 <= s['factorBuilds'] <= 7 and s['krylovSteps'] <= 36, 'immediate work receipt')
        need(s['cycle'] == c and s['gameTick'] == tick and s['path'] == 'CoupledRhsSor' and s['sweeps'] == (7 if immediate else 24),
             'ordinary synchronized dispatch')
        need(d == 0 and g >= 0 and n == (3 if g else 0) and i == 0, 'actual coarse cadence')
        no_joint += g == 0
    need(max_q > 0, 'no nonzero active flow observed')
    return {'cycles':40, 'noDuctCoarseCycles':40, 'noJointCoarseCycles':no_joint,
            'maxAbsStandardFlow':max_q}, by_cycle


def admitted_seed(duct, lobe):
    return (duct, lobe) in ((200, 200), (20, 20))


def join_record_flows(records, by_cycle):
    seen = set()
    for row in records:
        key = int(row['cycle']), int(row['cell'])
        need(key in by_cycle and key not in seen and key[0] > 0 and
             float(row['standardFlow']) == by_cycle[key][1], 'Record / synchronized grille flow')
        seen.add(key)
    need(seen == {key for key in by_cycle if key[0] > 0}, 'Record coverage')


def inspect(root):
    result = root / 'result'
    def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
    launch, run, evidence = load(root/'launcher.json'), load(result/'run.json'), load(result/'evidence.json')
    accounting = launch.get('b07bAccounting') == 'SelectedOrdinaryV1'
    need(launch.get('b07bAccounting') == run.get('b07bAccounting') and
         (not accounting or launch.get('b10Schedule') == 'ImmediateGmres'), 'accounting scope')
    need(launch['fixture']=='C' and launch['scenario']==run['scenario']==SCENARIO
         and launch['solver']==run['solver']=='RhsOnly' and launch['profile']==run['profile']=='Off'
         and launch['baseSaveSha256'].lower()=='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
         and admitted_seed(launch['ductPressurePa'], launch['lobePressureDifferencePa'])
         and launch['b10CycleFault']=='OrdinaryDirect' and not launch['matrixTrace']
         and not launch.get('b07bPacing') and (accounting or not launch.get('b07bAccounting')) and not launch.get('b05Affine')
         and run['b10DirectAffine'] is True and not run.get('b05Affine') and not run.get('temporalProbe')
         and run['status']=='completed' and run['reason']=='target_reached'
         and run['measurementCompleted']==run['measurementTarget']==launch['measure']==40
         and run['warmupTarget']==run['warmupCompleted']==launch['warmup']==0
         and run['pressureIterations']==24 and not run['jacobiConfigured']
         and evidence['schema']=='ao.b10.independent-dispatch.v1' and evidence['completedSolves']==40,
         'ordinary protocol')
    nominal = dict(l.split('=',1) for l in (result/'b10-ordinary-nominal.txt').read_text(encoding='utf-8-sig').splitlines())
    need(nominal=={'schema':'ao.b10.ordinary-nominal.v1','collections':'40','pendingGas':'False',
                   'localConsumed':'True','gasConsumed':'True','failure':'False'}, 'ordinary queue/drain completion')
    scenario, flows = rows(result/'scenario.csv'), rows(result/'flows.csv')
    immediate = launch.get('b10Schedule') == 'ImmediateGmres'
    need(launch.get('b10Schedule') == run.get('b10Schedule') and
         (not immediate or launch['ductPressurePa'] == 20 or (accounting and not launch.get('b10ImmediateFault'))), 'schedule identity')
    report, by_cycle = verify(scenario, flows, evidence['samples'], immediate)
    if immediate:
        report['numericalSchedule'] = 'ImmediateGmres'
        report['work'] = {k:sum(s[k] for s in evidence['samples']) for k in
                          ('factorBuilds','krylovSteps','fullProducts','gridSolves','projectionProducts','sweeps')}
    if accounting:
        from inspect_b10_accounting import inspect as selected
        report['selected'] = selected(root, evidence, run)
        join_record_flows(rows(result/'b10-record-flow.csv'), by_cycle)
    refs=[]
    from audit_b04d_reference import reference
    from inspect_b05_candidate import REFERENCE_KEYS, REFERENCE_LIMITS
    for c in SELECTED:
        a=load(result/f'b10-direct-terminal-{c:04d}.json')
        need(a['schema']=='ao.b10.direct-terminal.v1' and a['solve']==c and a['width']==a['height']==250
             and set(a['portCells'])==set(PORTS) and len(a['portCells'])==2 and a['open']==[1,1]
             and len(a['ductGroups'])==0 and len(a['coarseGroups'])==int(scenario[c]['jointGroups'])
             and not a.get('nozzlePumps') and a['exactFlow']==a['recordedFlow'] and a['fPerQ']>0,
             'terminal actual reference identity')
        for g,cell in enumerate(a['portCells']):
            need(math.isclose(a['recordedFlow'][g]/a['fPerQ'],by_cycle[c,cell][1],rel_tol=1e-12,abs_tol=1e-12),
                 'terminal Record / actual grille flow')
        v=reference(a,a,a['width'],a['height'])
        v['solve']=c
        v['withinExistingOpenReferenceScreen']=all(math.isfinite(v[k]) and v[k]<=lim for k,lim in zip(REFERENCE_KEYS,REFERENCE_LIMITS['R11Open']))
        refs.append(v)
    tr=rows(result/'trajectory.csv')
    need(len(tr)==164 and {(int(r['cycle']),r['region']) for r in tr}=={(i,reg) for i in range(41) for reg in ('ductRoom','A','B','corridor')}, 'trajectory coverage')
    for r in tr:
        need(all(math.isfinite(float(r[k])) for k in ('minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')), 'finite trajectory')
    report.update(ductPressurePa=launch['ductPressurePa'], lobePressureDifferencePa=launch['lobePressureDifferencePa'],
                  references=refs,referenceScreen='existing B05 R11Open (diagnostic for new geometry)',
                  maxAbsGaugePa=max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in tr),
                  maxWindMps=max(float(r['maxWindMps']) for r in tr), minTempC=min(float(r['minTempC']) for r in tr),
                  maxTempC=max(float(r['maxTempC']) for r in tr), physicalDisposition='HOLD')
    report['qualification']='PASS_BOUNDED_NO_COARSE' if report['noJointCoarseCycles']==40 and all(v['withinExistingOpenReferenceScreen'] for v in refs) else 'HOLD_NO_COARSE_OR_REFERENCE'
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();report=inspect(args.root)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(report['qualification'])
